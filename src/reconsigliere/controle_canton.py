"""Contrôle canton : les contrats et la fiche du canton disent-ils la même chose ? Salaires, bonus, mois de début et de fin, par employé.

La page ne donne aucun montant aux autres : elle nomme les écarts, et un écart bloque la vérification de 6. Calcul.
« Égal » ne veut pas dire vérifié : le vert est décidé par la fenêtre, avec les badges des deux pages comparées.
"""

from __future__ import annotations

from datetime import date

from . import config, copies, impot_source

ONGLET = "controle_canton"
EGAL, ECART, VIDE = "égal", "différent", ""
PAS_AU_CANTON, PAS_SOUMIS, SANS_CONTRAT = "pas au canton", "pas soumis", "pas de contrat"   # la personne n'est que d'un côté
CASES = {"salaire": "Salaire", "bonus": "Bonus", "debut": "Début", "fin": "Fin"}
MONTANTS = {"salaire": ("du", "impot"), "bonus": ("du_primes", "impot_primes")}   # contrat, puis canton (voir impot_source.comparer)


def page(annee: int) -> str:
    """Le nom de la page dans l'historique des vérifications."""
    return f"{ONGLET}/{annee}"


def _bornes(mois: list[float]) -> tuple[int, int] | None:
    """(premier, dernier) mois avec un salaire. 0.00 n'en est pas un : le canton l'écrit aussi après un départ."""
    payes = [m for m, v in enumerate(mois) if v]
    return (payes[0], payes[-1]) if payes else None


def _comparer(x: dict, jusqu_a: int) -> dict | None:
    """La ligne d'un employé, ou None s'il n'a rien à comparer jusqu'à ce mois."""
    mois = {c: [x[cote][:jusqu_a] for cote in cotes] for c, cotes in MONTANTS.items()}
    contrat, canton = (any(any(m[cote]) for m in mois.values()) for cote in (0, 1))
    if not contrat and not canton:
        return None
    ligne = {"employe": x["employe"], "nom": x["nom"], **dict.fromkeys(CASES, VIDE), "bornes": [None] * 4,
             "totaux": [impot_source.somme(m[cote]) for m in mois.values() for cote in (0, 1)], "details": []}
    for c, (du, declare) in mois.items():
        ligne["details"] += [[impot_source.MOIS[m], CASES[c], a, b, round(b - a, 2)] for m, (a, b) in enumerate(zip(du, declare))
                             if abs(b - a) >= config.CENTIME]
    if not contrat or not canton:
        ligne["salaire"] = PAS_AU_CANTON if contrat else PAS_SOUMIS if x["connu"] else SANS_CONTRAT
        return ligne
    for i, (c, (du, declare)) in enumerate(mois.items()):
        a, b = ligne["totaux"][2 * i:2 * i + 2]
        if any(du) or any(declare):
            ligne[c] = ECART if abs(b - a) >= config.CENTIME else EGAL
    bornes = [_bornes(m) for m in mois["salaire"]]
    for i, c in enumerate(("debut", "fin")):
        a, b = (impot_source.MOIS[x[i]] if x else None for x in bornes)
        ligne["bornes"][2 * i:2 * i + 2] = [a, b]
        if a or b:
            ligne[c] = EGAL if a == b else ECART
            ligne["details"] += [] if a == b else [["", CASES[c], a, b, None]]
    return ligne


def contenu(annee: int, aujourdhui: date | None = None) -> dict | None:
    """La page de l'année, ou None sans fiche du canton. Une page source vérifiée est lue dans sa copie."""
    tableau = impot_source.du_jour(annee)
    if tableau is None:
        return None
    tableau = impot_source.comparer({**tableau, "annee": annee})
    jusqu_a = impot_source.dernier_mois(tableau, aujourdhui)
    lignes = [l for x in tableau["controle"] if (l := _comparer(x, jusqu_a))]
    colonnes = [("Employé", "texte"), *((t, "texte") for t in CASES.values()),
                *((f"{t} du {cote}", "chf" if c in MONTANTS else "texte") for c, t in CASES.items() for cote in ("contrat", "canton"))]
    return {"annee": annee, "employes": lignes, "tableaux": [
        copies.tableau("Contrôle", colonnes, [[x["nom"], *(x[c] for c in CASES), *x["totaux"], *x["bornes"]] for x in lignes]),
        copies.tableau("Différences", [("Employé", "texte"), ("Mois", "texte"), ("Quoi", "texte"), ("Contrat", "texte"), ("Canton", "texte"),
                                       ("Différence", "chf")], [[x["nom"], *d] for x in lignes for d in x["details"]], cle=3)]}


def differe(ligne: dict) -> list[str]:
    """Les cases de l'employé qui ne sont pas égales."""
    return [c for c in CASES if ligne[c] not in (EGAL, VIDE)]


def ecarts(c: dict) -> list[str]:
    """Ce qui empêche de vérifier cette page et le calcul : un texte par employé."""
    noms = [(x["nom"], [x[k] if x[k] != ECART else CASES[k].lower() for k in differe(x)]) for x in c["employes"]]
    return [f"l'écart entre l'impôt à la source et le contrat ({nom}, {', '.join(quoi)})" for nom, quoi in noms if quoi]
