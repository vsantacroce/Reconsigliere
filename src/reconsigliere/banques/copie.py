"""La page d'un compte et d'une année telle qu'elle est vérifiée : la mettre en copie, la relire, la comparer, l'exporter."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .. import config, verification
from . import export, officiel, travail
from .lecteurs import chf, jour

ONGLET = "banques"
_COMPAREES = {"date": "Date", "libelle": "Libellé", "contrepartie": "Contrepartie", "montant": "Montant", "solde": "Solde",
              **travail.CHAMPS, "etat": "État"}


def comptes() -> dict[str, list[int]]:
    """Comptes et années à montrer : ceux qui ont une liste officielle, et les pages vérifiées dont la liste aurait disparu."""
    trouves = {c: list(annees) for c, annees in officiel.comptes().items()}
    for nom in verification.pages(ONGLET):
        _onglet, compte, annee = nom.split("/")
        if int(annee) not in trouves.get(compte, []) and (e := verification.etat(nom)).verifiee and e.intacte:
            trouves[compte] = sorted([*trouves.get(compte, []), int(annee)])
    return dict(sorted(trouves.items()))


def _alertes(vue: dict) -> list[str]:
    off, n = vue["officiel"], vue["comptage"]
    alertes = [] if off["intact"] else ["La liste officielle a été modifiée en dehors de Reconsigliere."]
    alertes += [f"Ligne {r['numero']} du {jour(r['date'])} : le solde attendu est {chf(r['attendu'])}, le relevé donne {chf(r['trouve'])}."
                for r in off["ruptures"]]
    if vue["illisibles"]:
        alertes.append(f"{len(vue['illisibles'])} correction(s) pas encore lisible(s).")
    if n[travail.A_COMPLETER] or n[travail.PROPOSE]:
        alertes.append(f"{n[travail.A_COMPLETER]} ligne(s) à compléter et {n[travail.PROPOSE]} proposée(s) à confirmer.")
    return alertes + off["alertes"]


def contenu(vue: dict) -> dict:
    """La liste de travail sous une forme que JSON sait garder. Les lignes officielles y sont déjà : inutile de les répéter."""
    return {**vue, "officiel": {c: v for c, v in vue["officiel"].items() if c != "lignes"},
            "historique": [{**h, "le": h["le"].isoformat()} for h in vue["historique"]], "alertes": _alertes(vue)}


def relire(compte: str, annee: int) -> dict | None:
    """Le contenu du jour, ou None si la liste officielle n'existe pas."""
    if not (officiel.dossier(compte, annee) / "officiel.csv").exists():
        return None
    return contenu(travail.construire(compte, annee))


def vue(copie: dict) -> dict:
    """L'inverse de `contenu` : la forme qu'affichent l'onglet et l'Excel."""
    return {**copie, "historique": [{**h, "le": datetime.fromisoformat(h["le"])} for h in copie["historique"]]}


def valeurs(copie: dict) -> dict:
    """{« N° 12, Catégorie » : valeur}, pour comparer deux versions."""
    return {f"N° {l['numero']}, {titre}": l[champ] if l[champ] != "" else None for l in copie["lignes"] for champ, titre in _COMPAREES.items()}


def verifiees(annee: int) -> tuple[dict[str, dict], list[str]]:
    """({compte : contenu vérifié}, comptes de l'année encore à vérifier) : les seules transactions qui servent à une autre page."""
    etats = {c: verification.etat(officiel.page(c, annee)) for c, annees in comptes().items() if annee in annees}
    prets = {c: e.evenement["contenu"] for c, e in etats.items() if e.verifiee and e.intacte}
    return prets, [c for c in etats if c not in prets]


def affichee(compte: str, annee: int) -> tuple[dict | None, datetime | None]:
    """(contenu à montrer, date de la vérification) : la copie si la page est vérifiée, sinon le contenu du jour."""
    e = verification.etat(officiel.page(compte, annee))
    if e.verifiee and e.intacte:
        return e.evenement["contenu"], e.evenement["le"]
    return relire(compte, annee), None


def exporter(compte: str, annee: int) -> Path:
    """L'Excel de la page affichée."""
    copie, le = affichee(compte, annee)
    return export.ecrire(compte, annee, vue(copie), mention=_mention(le) if le else "Page non vérifiée.")


def exporter_copie(compte: str, annee: int, evenement: dict) -> Path:
    cible = config.DOSSIER_SORTIES_VERIFICATIONS / f"Banque_{compte}_{annee}_verifie_{evenement['le']:%Y%m%d-%H%M%S}.xlsx"
    return export.ecrire(compte, annee, vue(evenement["contenu"]), cible, _mention(evenement["le"]))


def _mention(le: datetime) -> str:
    return f"Copie de la page vérifiée le {le:%d.%m.%Y à %H:%M}."
