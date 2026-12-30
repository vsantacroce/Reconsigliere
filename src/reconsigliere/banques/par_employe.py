"""Les versements envoyés à chaque employé, tous comptes réunis : la même liste que les lignes sur fond vert de Travail, triée par personne."""

from __future__ import annotations

import re
import unicodedata

from . import travail

SANS_NOM = "Sans nom"
_DEBUT_COMMUN = 7   # lettres identiques au début : la banque coupe ou abîme parfois un nom ; en dessous, deux noms proches restent séparés


def _mots(texte: str) -> list[str]:
    sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z]+", sans_accents)


def _donne(l: dict) -> str:
    """Le nom écrit dans Travail : l'employé, ou « Salaire - NOM » en sous-catégorie."""
    trouve = re.match(r"salaires?\s*-\s*(.+)", l["sous_categorie"], re.IGNORECASE)
    return l["employe"] or (trouve.group(1).strip() if trouve else "")


def _pareils(a: str, b: str) -> bool:
    return a == b or min(len(a), len(b)) >= _DEBUT_COMMUN and (a.startswith(b) or b.startswith(a))


def noms(lignes: list[dict]) -> list[str]:
    """Le nom de l'employé de chaque ligne, vide s'il n'est écrit nulle part. Un nom de la banque rejoint un nom déjà donné dans Travail
    s'il est le seul possible ; sinon il reste comme la banque l'écrit, jusqu'à la virgule."""
    donnes = {" ".join(_mots(n)): n for l in lignes if (n := _donne(l))}

    def nom(l: dict) -> str:
        if n := _donne(l):
            return donnes[" ".join(_mots(n))]
        mots = _mots(l["contrepartie"])
        possibles = {n for cle, n in donnes.items() if cle and all(any(_pareils(m, x) for x in mots) for m in cle.split())}
        return possibles.pop() if len(possibles) == 1 else " ".join(l["contrepartie"].split(",")[0].split())

    trouves, ecrits = [nom(l) for l in lignes], {}
    return [ecrits.setdefault(" ".join(_mots(n)), n) for n in trouves]   # majuscules et espaces ne font pas deux personnes


def grouper(contenus: dict[str, dict]) -> list[dict]:
    """[{nom, lignes, totaux}] par nom de famille, « Sans nom » à la fin. `contenus` : {compte : ce que montre Travail}.
    Les montants sont ceux envoyés, en positif, et chaque monnaie a son total."""
    versements = []
    for compte, c in contenus.items():
        verts = travail.versements_employes(c["lignes"])
        versements += [{**l, "banque": compte, "devise": c["officiel"]["devise"]} for l in c["lignes"] if l["numero"] in verts and l["compte"]]
    groupes: dict[str, dict] = {}
    for l, nom in zip(versements, noms(versements)):
        g = groupes.setdefault(nom or SANS_NOM, {"nom": nom or SANS_NOM, "lignes": [], "totaux": {}})
        g["lignes"].append(l)
        g["totaux"][l["devise"]] = round(g["totaux"].get(l["devise"], 0) - l["montant"], 2)
    for g in groupes.values():
        g["lignes"].sort(key=lambda l: (l["date"], l["banque"]))
        g["totaux"] = dict(sorted(g["totaux"].items()))
    return sorted(groupes.values(), key=lambda g: (g["nom"] == SANS_NOM, _mots(g["nom"])[-1:]))
