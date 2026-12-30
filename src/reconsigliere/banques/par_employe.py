"""Les versements envoyés à chaque employé, tous comptes réunis : la même liste que les lignes sur fond vert de Travail, triée par personne."""

from __future__ import annotations

import re
import unicodedata

from . import etiquettes, travail

SANS_NOM = "Sans nom"
DONNE, PROPOSE, RAPPROCHE, BANQUE = "donné", "proposé", "rapproché", "banque"   # d'où vient le nom
_ADRESSE = {"rue", "chemin", "chem", "ch", "avenue", "av", "route", "rte", "place", "pl", "quai", "boulevard", "bd", "epfl"}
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


def _de_la_banque(contrepartie: str) -> str:
    """Le nom entier écrit par la banque, sans l'adresse qui le suit : « Nom, Prénoms, Rue … »."""
    parties = [" ".join(p.split()) for p in contrepartie.split(",")]
    fin = next((i for i, p in enumerate(parties) if i and (re.search(r"\d", p) or set(_mots(p)[:1]) & _ADRESSE)), len(parties))
    return ", ".join(p for p in parties[:fin] if p)


def noms(lignes: list[dict]) -> list[tuple[str, str]]:
    """(nom de l'employé, origine) de chaque ligne, vides s'il n'est écrit nulle part. Un nom de la banque rejoint un nom déjà donné dans
    Travail s'il est le seul possible (RAPPROCHE) ; sinon il reste comme la banque l'écrit."""
    donnes = {" ".join(_mots(n)): n for l in lignes if (n := _donne(l))}
    ecrits: dict[str, str] = {}   # majuscules et espaces ne font pas deux personnes

    def nom(l: dict) -> tuple[str, str]:
        if n := _donne(l):
            return donnes[" ".join(_mots(n))], PROPOSE if l["employe"] and l["etats"]["employe"] == travail.PROPOSE else DONNE
        mots, banque = _mots(l["contrepartie"]), _de_la_banque(l["contrepartie"])
        possibles = {n for cle, n in donnes.items() if cle and all(any(_pareils(m, x) for x in mots) for m in cle.split())}
        if len(possibles) == 1:
            trouve = possibles.pop()
            return trouve, BANQUE if _mots(trouve) == _mots(banque) else RAPPROCHE
        return ecrits.setdefault(" ".join(_mots(banque)), banque), BANQUE if banque else ""

    return [nom(l) for l in lignes]


def nature(l: dict) -> str:
    """Salaire, prêt, remboursement… : la sous-catégorie sans le nom de la personne, sinon la catégorie."""
    return re.split(r"\s+-\s+", l["sous_categorie"])[0] or l["categorie"] or "à classer"


def _raisons(c: dict) -> dict[str, str]:
    """{numéro : pourquoi cet employé}, de la dernière correction acceptée."""
    return {h["numero"]: h["motif"] for h in c.get("historique", []) if h["champ"] == "employe" and h["resultat"] == "appliqué"}


def grouper(contenus: dict[str, dict]) -> list[dict]:
    """[{nom, lignes, totaux}] par nom de famille, « Sans nom » à la fin. `contenus` : {compte : ce que montre Travail}.
    Les montants sont ceux envoyés, en positif, et chaque monnaie a son total."""
    versements = []
    for compte, c in contenus.items():
        verts, raisons = travail.versements_employes(c["lignes"]), _raisons(c)
        versements += [{**l, "banque": compte, "devise": c["officiel"]["devise"], "raison": raisons.get(l["numero"], "")}
                       for l in c["lignes"] if l["numero"] in verts and l["compte"]]
    groupes: dict[str, dict] = {}
    for l, (nom, origine) in zip(versements, noms(versements)):
        g = groupes.setdefault(nom or SANS_NOM, {"nom": nom or SANS_NOM, "lignes": [], "totaux": {}})
        g["lignes"].append({**l, "origine": origine})
        g["totaux"][l["devise"]] = round(g["totaux"].get(l["devise"], 0) - l["montant"], 2)
    for g in groupes.values():
        g["lignes"].sort(key=lambda l: (l["date"], l["banque"]))
        for l, (siennes, pourquoi) in zip(g["lignes"], etiquettes.de(g["lignes"], g["nom"] != SANS_NOM)):
            l |= {"etiquettes": siennes, "pourquoi": pourquoi}
        g["totaux"] = dict(sorted(g["totaux"].items()))
    return sorted(groupes.values(), key=lambda g: (g["nom"] == SANS_NOM, _mots(g["nom"])[-1:]))
