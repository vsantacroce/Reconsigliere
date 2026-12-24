"""Reprise d'une liste annotée à la main (colonnes Banque, Date, Montant, Partenaire, Catégorie) comme premières corrections."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from .. import verification
from . import journal, lecteurs, officiel, travail
from .lecteurs import chf, jour, normaliser

_OBLIGATOIRES = {"banque", "date", "montant", "partenaire", "categorie"}
_REFERENCE = re.compile(r"\(([^()\s]+)\)\s*$")


def _feuille(chemin: Path) -> tuple[dict[str, int], list[list]] | None:
    if Path(chemin).suffix.lower() not in (".xlsx", ".xlsm"):
        return None
    for _nom, lignes in lecteurs.tableau(chemin):
        for i, entete in enumerate(lignes[:10]):
            titres = [normaliser(c) for c in entete]
            if _OBLIGATOIRES <= set(titres):
                return {t: n for n, t in reversed(list(enumerate(titres))) if t}, lignes[i + 1:]
    return None


def est_liste_annotee(chemin: Path) -> bool:
    return _feuille(chemin) is not None


def _lire(chemin: Path) -> list[dict]:
    trouve = _feuille(chemin)
    if trouve is None:
        raise lecteurs.FormatInconnu("Cet Excel n'a pas les colonnes Banque, Date, Montant, Partenaire et Catégorie.")
    col, lignes = trouve
    lues = []
    for brute in lignes:
        lu = lambda nom: str(brute[col[nom]] or "").strip() if nom in col and col[nom] < len(brute) else ""
        date = lecteurs.lire_date(brute[col["date"]])
        if not lu("banque") or date is None:
            continue
        piece = next((lu(n) for n in col if n.startswith("piece jointe")), "").lstrip("✅ ").strip()
        par = next((lu(n) for n in col if n.startswith("passe par")), "")
        categorie = lu("categorie")
        if "a identifier" in normaliser(categorie):
            categorie = ""
        reference = _REFERENCE.search(lu("ecriture comptable"))
        note = " ; ".join(t for t in (f"Passé par {par}" if par else "", f"pièce {piece}" if piece else "") if t)
        lues.append({
            "compte": lu("banque").upper(), "date": date, "libelle": lu("libelle"),
            "montant": lecteurs.lire_montant(brute[col["montant"]]),
            "solde": lecteurs.lire_montant(brute[col["solde courant"]]) if "solde courant" in col else None,
            "reference": reference.group(1) if reference else "",
            "valeurs": {"partenaire": lu("partenaire"), "categorie": categorie, "sous_categorie": lu("sous-categorie"),
                        "note": note}})
    return lues


def _proche(a: str, b: str) -> bool:
    return abs((datetime.fromisoformat(a) - datetime.fromisoformat(b)).days) <= 1


# Du plus sûr au moins sûr. Une ligne prise par un critère n'est plus disponible pour les suivants.
_CRITERES = [
    lambda x, l: bool(x["reference"]) and x["reference"] == l["id_banque"] and x["montant"] == l["montant"],
    lambda x, l: x["solde"] is not None and x["solde"] == l["solde"] and x["montant"] == l["montant"] and _proche(x["date"], l["date"]),
    lambda x, l: x["date"] == l["date"] and x["montant"] == l["montant"],
]


def _associer(lues: list[dict], lignes: list[dict]) -> list[tuple[dict, dict]]:
    """Paires certaines. Entre lignes jumelles (même date, même montant), rien ne dit laquelle est laquelle :
    seules les annotations communes à toutes sont reprises ; les autres vont dans x["ecartees"]."""
    paires, libres, restantes = [], list(lignes), list(lues)
    for critere in _CRITERES:
        possibles = [(x, [l["numero"] for l in libres if critere(x, l)]) for x in restantes]
        for numeros in dict.fromkeys(tuple(n) for _x, n in possibles if n):
            groupe = [x for x, n in possibles if tuple(n) == numeros]
            cibles = [l for l in libres if l["numero"] in numeros]
            if len(cibles) != len(numeros) or len(groupe) > len(cibles):
                continue
            if len(cibles) > 1:
                communes = {c: v for c, v in groupe[0]["valeurs"].items() if all(x["valeurs"][c] == v for x in groupe)}
                if not any(communes.values()):
                    continue
                for x in groupe:
                    x["ecartees"] = [v for c, v in x["valeurs"].items() if c not in communes and v]
                    x["valeurs"] = communes
            for x, l in zip(groupe, cibles):
                paires.append((x, l))
                libres.remove(l)
                restantes.remove(x)
    return paires


def _decrire(x: dict) -> str:
    return f"{x['compte']}, {jour(x['date'])}, {x['libelle']}, {chf(x['montant'])}"


def reprendre(chemin: Path) -> dict:
    """Dépose un lot validé par compte et par année. Une valeur déjà touchée n'est pas reprise.
    Rend : reprises {compte année: lignes}, valeurs, totaux_ignores, partielles (lignes jumelles), sans_correspondance."""
    lues = _lire(chemin)
    bilan = {"reprises": {}, "valeurs": 0, "totaux_ignores": [], "partielles": [], "sans_correspondance": []}
    regroupees: dict[tuple[str, int], list[dict]] = {}
    for x in lues:
        regroupees.setdefault((x["compte"], int(x["date"][:4])), []).append(x)
    ignorees, trouvees, lots = set(), set(), []
    for (compte, annee), du_compte in regroupees.items():
        if annee not in officiel.comptes().get(compte, []):
            continue
        vue = travail.construire(compte, annee)
        groupes = [l for l in vue["lignes"] if l["groupe"]]
        candidates = []
        for x in du_compte:
            # La ligne de total d'un paiement détaillé : ses détails portent déjà les annotations.
            if any((x["reference"] and x["reference"] == g["id_banque"] and x["montant"] in (None, g["montant"]))
                   or _CRITERES[1](x, g) for g in groupes):
                ignorees.add(id(x))
            elif x["montant"] is not None:
                candidates.append(x)
        touches = {(h["numero"], h["champ"]) for h in vue["historique"] if h["resultat"] == "appliqué"}
        changements = []
        paires = _associer(candidates, [l for l in vue["lignes"] if l["compte"]])
        for x, l in paires:
            trouvees.add(id(x))
            changements += [{"numero": l["numero"], "champ": champ, "ancienne": "", "nouvelle": valeur, "etat": travail.VALIDE,
                             "motif": f"Repris de {Path(chemin).name}"}
                            for champ, valeur in x["valeurs"].items() if valeur and (l["numero"], champ) not in touches]
        if paires:
            bilan["reprises"][f"{compte} {annee}"] = len(paires)
        bilan["valeurs"] += len(changements)
        if changements:
            lots.append((compte, annee, sorted(changements, key=lambda c: [int(p) for p in c["numero"].split(".")])))
    for compte, annee, _changements in lots:   # tout ou rien : aucun compte n'est écrit si l'un d'eux est vérifié
        verification.exiger_modifiable(officiel.page(compte, annee), f"Reprise de la liste annotée {Path(chemin).name}", f"{compte} {annee}")
    for compte, annee, changements in lots:
        journal.ecrire(compte, annee, changements, "reprise", f"Reprise de la liste annotée {Path(chemin).name}")
    for x in lues:
        if id(x) in ignorees:
            bilan["totaux_ignores"].append(_decrire(x))
        elif x.get("ecartees"):
            bilan["partielles"].append(f"{_decrire(x)} : non repris « {' ; '.join(x['ecartees'])} »")
        elif id(x) not in trouvees:
            bilan["sans_correspondance"].append(_decrire(x))
    return bilan
