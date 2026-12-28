"""Ajout de fichiers depuis la fenêtre : relevés de banque d'abord, listes annotées ensuite, puis propositions des règles."""

from __future__ import annotations

from pathlib import Path

from .. import verification
from . import officiel, regles, reprise
from .lecteurs import FormatInconnu

MONTREES = 3


def _s(n: int, mot: str = "ligne") -> str:
    return f"{n} {mot}{'s' if n > 1 else ''}"


def _liste(titre: str, elements: list[str]) -> str:
    if not elements:
        return ""
    suite = f"\n   … et {len(elements) - MONTREES} de plus" if len(elements) > MONTREES else ""
    return f"\n{titre}\n" + "\n".join(f"   {e}" for e in elements[:MONTREES]) + suite


def _releve(chemin: Path, demander_compte) -> tuple[str, set]:
    try:
        bilans = officiel.importer(chemin)
    except officiel.CompteInconnu:
        compte = demander_compte(chemin.name)
        if not compte:
            return f"{chemin.name} : pas ajouté, le compte n'a pas été indiqué.", set()
        bilans = officiel.importer(chemin, compte)
    texte = f"{chemin.name}"
    for b in bilans:
        ajoutees = f"{_s(b['ajoutees'])} ajoutée{'s' if b['ajoutees'] > 1 else ''}"
        texte += f"\n{b['compte']} {b['annee']} : {ajoutees}, {b['connues']} déjà connue{'s' if b['connues'] > 1 else ''}."
        if b["completees"]:
            texte += f" {_s(b['completees'])} complétée{'s' if b['completees'] > 1 else ''} (noms, références)."
    alertes = list(dict.fromkeys(a for b in bilans for a in b["alertes"]))
    reparations = list(dict.fromkeys(r for b in bilans for r in b["reparations"]))
    return (texte + _liste("À vérifier :", alertes) + _liste("Montants abîmés par Excel et rétablis :", reparations),
            {(b["compte"], b["annee"]) for b in bilans if b["ajoutees"] or b["completees"]})


def _annotee(chemin: Path) -> tuple[str, set]:
    b = reprise.reprendre(chemin)
    n = sum(b["reprises"].values())
    texte = f"{chemin.name}\nListe annotée : {_s(n)} reprise{'s' if n > 1 else ''}, {_s(b['valeurs'], 'valeur')} dans la page Travail."
    return (texte + _liste("Totaux de paiements déjà détaillés, non repris :", b["totaux_ignores"])
            + _liste("Paiements identiques, repris en partie :", b["partielles"])
            + _liste("Sans correspondance unique, non repris :", b["sans_correspondance"]),
            {(c.rsplit(" ", 1)[0], int(c.rsplit(" ", 1)[1])) for c in b["reprises"]})


def ajouter(fichiers: list, demander_compte) -> list[str]:
    """Un message par fichier. Un fichier refusé n'arrête pas les autres. demander_compte(nom) rend « BCV-CHF » ou None."""
    messages, touches, prets = [], set(), []
    for chemin in map(Path, fichiers):
        try:
            prets.append((reprise.est_liste_annotee(chemin), chemin))
        except (FormatInconnu, OSError) as e:
            messages.append(f"{chemin.name} : pas ajouté. {e}")
    for annotee, chemin in sorted(prets, key=lambda x: x[0]):
        try:
            message, comptes = _annotee(chemin) if annotee else _releve(chemin, demander_compte)
            messages.append(message)
            touches |= comptes
        except (FormatInconnu, officiel.CompteInconnu, officiel.ListeModifiee, verification.PageVerrouillee) as e:
            messages.append(f"{chemin.name} : pas ajouté. {e}")
        except officiel.RelevesDifferents as e:
            messages.append(f"{chemin.name} : rien n'a été ajouté, ce relevé contredit le relevé bancaire déjà enregistré.\n{e}")
        except OSError as e:
            messages.append(f"{chemin.name} : pas ajouté, fichier inaccessible (ouvert dans Excel ?). {e}")
    for compte, annee in sorted(touches):
        regles.proposer(compte, annee)
    return messages
