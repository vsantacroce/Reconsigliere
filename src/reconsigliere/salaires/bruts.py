"""Page « 1. Employés » de Salaires : le brut, les allocations et les primes de chaque employé par mois, calculés depuis ses contrats.

Rien n'est saisi ici : tout vient de « Données de l'employé ». Le classeur de paie ne sert qu'à comparer.
"""

from __future__ import annotations

from .. import config, copies, employes, verification

RUBRIQUES = employes.MONTANTS


def somme(mois: list) -> float:
    return round(sum(v or 0 for v in mois), 2)


def contenu(annee: int) -> dict:
    """{bruts : {annee, employes : [{employe, nom, mois : {salaire, allocations, primes}}], erreur}, vide}. Un fichier d'employé
    illisible vide cette page et le dit ; les autres pages de Salaires restent lisibles."""
    erreur, dus = "", {}
    try:
        dus = employes.dus(annee)
    except employes.FormatInconnu as e:
        erreur = str(e)
    lignes = [{"employe": e, "nom": c["nom"], "mois": {r: c["mois"][r] for r in RUBRIQUES}} for e, c in dus.items()]
    return {"bruts": {"annee": annee, "employes": sorted(lignes, key=lambda x: x["nom"].lower()), "erreur": erreur}, "vide": not lignes}


def verifies(annee: int) -> list[dict] | None:
    """Les employés de la page vérifiée et intacte, ou None : les seuls salaires qui servent au calcul."""
    e = verification.etat(f"salaires/employes/{annee}")
    contenu = e.evenement["contenu"] if e.verifiee and e.intacte else {}
    return contenu["bruts"]["employes"] if "bruts" in contenu else None   # une copie d'avant les contrats n'en a pas


def totaux(contenu: dict) -> dict[str, list]:
    """{rubrique : le total de l'entreprise, mois par mois}."""
    return {r: [somme([x["mois"][r][m] for x in contenu["bruts"]["employes"]]) for m in range(12)] for r in RUBRIQUES}


def comparer(contenu: dict, du_classeur: dict[str, list]) -> tuple[dict[str, dict], list[str]]:
    """({employé : {mois : bruts du classeur, ecart : vrai s'ils ne sont pas ceux du contrat}}, noms du classeur sans contrat)."""
    connus = {x["employe"]: x for x in contenu["bruts"]["employes"]}
    lus = {employes.cle(nom): (nom, mois) for nom, mois in du_classeur.items()}
    compares = {e: {"mois": mois, "ecart": any(round(abs((a or 0) - (b or 0)), 2) >= config.ARRONDI_SALAIRES
                                               for a, b in zip(connus[e]["mois"]["salaire"], mois))}
                for e, (_nom, mois) in lus.items() if e in connus}
    return compares, [nom for e, (nom, _mois) in lus.items() if e not in connus]


def tableaux(contenu: dict) -> list[dict]:
    lignes = [[x["nom"], titre, *x["mois"][r], somme(x["mois"][r])] for x in contenu["bruts"]["employes"]
              for r, titre in RUBRIQUES.items() if any(x["mois"][r]) or r == "salaire"]
    lignes += [["Total", RUBRIQUES[r], *mois, somme(mois)] for r, mois in totaux(contenu).items()]
    return [copies.tableau("Salaires et allocations", [("Employé", "texte"), ("Rubrique", "texte"), *((m, "chf") for m in employes.MOIS),
                                                       ("Année", "chf")], lignes, 2)]
