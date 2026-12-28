"""Page « 1. Employés » de Salaires : le brut, les allocations et les primes de chaque employé par mois, calculés depuis ses contrats.

Rien n'est saisi ici : tout vient de « Données de l'employé ». Le classeur de paie ne sert qu'à comparer. Chaque employé se vérifie et se
verrouille seul, pour l'année ; la page est vérifiée quand tous le sont.
"""

from __future__ import annotations

from .. import config, copies, employes, verification

ONGLET = "salaires/employes"
RUBRIQUES = employes.MONTANTS


def somme(mois: list) -> float:
    return round(sum(v or 0 for v in mois), 2)


def page(employe: str, annee: int) -> str:
    """Le nom de la ligne d'un employé dans l'historique des vérifications."""
    return f"{ONGLET}/{employe}/{annee}"


def _page(annee: int, lignes: list[dict], erreur: str = "") -> dict:
    return {"bruts": {"annee": annee, "employes": lignes, "erreur": erreur}, "vide": not lignes}


def du_jour(annee: int) -> dict[str, dict]:
    """{employé : le contenu de sa ligne d'après ses contrats}. Chaque ligne se vérifie seule."""
    return {e: _page(annee, [{"employe": e, "nom": c["nom"], "mois": {r: c["mois"][r] for r in RUBRIQUES}}]) for e, c in employes.dus(annee).items()}


def verifiees(annee: int) -> dict[str, dict]:
    """{employé : copie de sa ligne} pour les copies intactes."""
    pages = [p.split("/") for p in verification.pages(ONGLET)]
    etats = {p[-2]: verification.etat("/".join(p)) for p in pages if len(p) == 4 and p[-1] == str(annee)}  # valeur fixe : salaires, employes, employé, année
    return {e: x.evenement["contenu"] for e, x in etats.items() if x.verifiee and x.intacte}


def contenu(annee: int) -> dict:
    """{bruts : {annee, employes : [{employe, nom, mois : {salaire, allocations, primes}}], erreur}, vide} : la copie de chaque ligne vérifiée,
    sinon ses chiffres du jour. Un fichier d'employé illisible vide cette page et le dit ; les autres pages de Salaires restent lisibles."""
    try:
        lignes = {**du_jour(annee), **verifiees(annee)}
    except employes.FormatInconnu as e:
        return _page(annee, [], str(e))
    return _page(annee, sorted((x for c in lignes.values() for x in c["bruts"]["employes"]), key=lambda x: x["nom"].lower()))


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
