"""Impôt à la source : le tableau d'une année, un fichier Excel par année, de la même forme que le tableau du programme de paie.

Quatre montants par employé et par mois (PBI, PNR, IS, Cor) et le barème. Une case vide veut dire « rien ce mois-là », pas zéro.
"""

from __future__ import annotations

import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

from . import config, verification

FEUILLE = "tableau"
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
MONTANTS = ["PBI", "PNR", "IS", "Cor"]
BAREME = "Barème"
RUBRIQUES = ["PBI", "PNR", "IS", BAREME, "Cor"]
ENTETES = ["Employé", "Rubrique", *MOIS, "Année"]
TOTAL = "Total"
TOLERANCE = config.CENTIME
ONGLET = "impot_source"


class FormatInconnu(Exception):
    """Le fichier de l'année n'a pas la forme attendue."""


class FichierOuvert(Exception):
    """Le fichier de l'année est ouvert dans Excel."""


def chemin(annee: int) -> Path:
    return config.DOSSIER_IMPOT_SOURCE / f"impot_source_{annee}.xlsx"


def page(annee: int) -> str:
    """Le nom de la page dans l'historique des vérifications."""
    return f"{ONGLET}/{annee}"


def annees() -> list[int]:
    """Années qui ont un tableau ou un historique de vérification : une page vérifiée reste visible sans son fichier."""
    noms = [f.name for f in config.DOSSIER_IMPOT_SOURCE.iterdir()] if config.DOSSIER_IMPOT_SOURCE.is_dir() else []
    trouvees = {int(m.group(1)) for m in (re.fullmatch(r"impot_source_(\d{4})\.xlsx", n) for n in noms) if m}
    return sorted(trouvees | {int(p.rsplit("/", 1)[1]) for p in verification.pages(ONGLET)})


def somme(mois: list) -> float:
    return round(sum(v for v in mois if v is not None), 2)


def _f(x: float) -> str:
    return f"{x:,.2f}".replace(",", "'")


def _montant(valeur, cellule: str) -> float | None:
    if valeur is None or str(valeur).strip() in ("", "-"):
        return None
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise FormatInconnu(f"La case {cellule} contient « {valeur} » : un montant est attendu.")
    return round(float(valeur), 2)


def _classeur(employes: list[dict]) -> openpyxl.Workbook:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = FEUILLE
    ws.append(ENTETES)
    for e in employes:
        for rubrique in RUBRIQUES:
            ws.append([e["nom"], rubrique, *e[rubrique], e["annee"].get(rubrique)])
    for cellule in ws[1]:
        cellule.font = Font(bold=True)
    for ligne in ws.iter_rows(min_row=2, min_col=3):
        for cellule in ligne:
            cellule.number_format = "#,##0.00"
    ws.column_dimensions["A"].width = 32
    for colonne in "CDEFGHIJKLMNO":
        ws.column_dimensions[colonne].width = 12
    ws.freeze_panes = "C2"
    return wb


def _enregistrer(wb: openpyxl.Workbook, cible: Path) -> Path:
    cible.parent.mkdir(parents=True, exist_ok=True)
    try:
        wb.save(cible)
    except PermissionError as e:
        raise FichierOuvert(f"Ferme {cible.name} dans Excel, puis recommence.") from e
    return cible


def ecrire(annee: int, employes: list[dict]) -> Path:
    """Écrit le tableau de l'année. `employes` : [{nom, PBI, PNR, IS, Cor, Barème : 12 valeurs chacun, annee : {rubrique: total}}].
    Refusé si la page de l'année est vérifiée ; le refus est noté dans son journal."""
    verification.exiger_modifiable(page(annee), f"Dépôt d'un nouveau tableau {annee}")
    return _enregistrer(_classeur(employes), chemin(annee))


def exporter_copie(annee: int, evenement: dict) -> Path:
    """Écrit en Excel la copie gardée par une vérification, pour la rouvrir sans toucher au tableau de l'année."""
    cible = config.DOSSIER_SORTIES_VERIFICATIONS / f"impot_source_{annee}_verifie_{evenement['le']:%Y%m%d-%H%M%S}.xlsx"
    return _enregistrer(_classeur(evenement["contenu"]["employes"]), cible)


def _lire_lignes(source: Path) -> list[tuple]:
    try:
        wb = openpyxl.load_workbook(source, data_only=True)
    except PermissionError as e:
        raise FichierOuvert(f"Ferme {source.name} dans Excel, puis recommence.") from e
    except Exception as e:  # noqa: BLE001 - fichier abîmé
        raise FormatInconnu(f"{source.name} est illisible : {e}") from e
    if FEUILLE not in wb.sheetnames:
        raise FormatInconnu(f"L'onglet « {FEUILLE} » manque dans {source.name}.")
    lignes = [tuple(r[:len(ENTETES)]) for r in wb[FEUILLE].iter_rows(values_only=True, max_col=len(ENTETES))]
    if not lignes or list(lignes[0]) != ENTETES:
        raise FormatInconnu(f"La première ligne de {source.name} doit être : {', '.join(ENTETES)}.")
    return lignes[1:]


def lire(annee: int) -> dict | None:
    """{employes, total, alertes} de l'année, ou None si le fichier n'existe pas.
    Les totaux sont recalculés ; un total « Année » différent dans le fichier devient une alerte."""
    source = chemin(annee)
    if not source.exists():
        return None
    employes: dict[str, dict] = {}
    alertes = []
    for n, (nom, rubrique, *valeurs) in enumerate(_lire_lignes(source), start=2):
        nom, rubrique = str(nom or "").strip(), str(rubrique or "").strip()
        if not nom and not rubrique:
            continue
        if not nom or rubrique not in RUBRIQUES:
            raise FormatInconnu(f"Ligne {n} de {source.name} : un employé et une rubrique ({', '.join(RUBRIQUES)}) sont attendus.")
        e = employes.setdefault(nom, {"nom": nom, **{r: [None] * 12 for r in RUBRIQUES}, "annee": {}})
        if rubrique in e["annee"]:
            raise FormatInconnu(f"Ligne {n} de {source.name} : {rubrique} apparaît deux fois pour {nom}.")
        if rubrique == BAREME:
            e[BAREME] = [str(v).strip() if v is not None else None for v in valeurs[:12]]
            e["annee"][BAREME] = None
            continue
        lettres = "CDEFGHIJKLMNO"
        montants = [_montant(v, f"{lettres[i]}{n}") for i, v in enumerate(valeurs)]
        e[rubrique], donne = montants[:12], montants[12]
        e["annee"][rubrique] = somme(e[rubrique])
        if donne is not None and abs(donne - e["annee"][rubrique]) > TOLERANCE:
            alertes.append(f"{nom}, {rubrique} : la colonne Année donne {_f(donne)}, la somme des mois donne "
                           f"{_f(e['annee'][rubrique])}.")
    total = {r: [somme([e[r][m] for e in employes.values()]) for m in range(12)] for r in MONTANTS}
    return {"employes": list(employes.values()), "total": total, "alertes": alertes}


def lignes(tableau: dict) -> list[dict]:
    """Lignes à afficher : le nom sur la première ligne de chaque employé, puis le total de tous les employés."""
    resultat = []
    for i, e in enumerate(tableau["employes"]):
        for r in RUBRIQUES:
            resultat.append({"valeurs": [e["nom"] if r == RUBRIQUES[0] else "", r, *e[r], e["annee"].get(r)],
                             "rubrique": r, "bloc": i})
    for r in MONTANTS:
        mois = tableau["total"][r]
        resultat.append({"valeurs": [TOTAL if r == MONTANTS[0] else "", r, *mois, somme(mois)], "rubrique": TOTAL,
                         "bloc": len(tableau["employes"])})
    return resultat


def valeurs(tableau: dict) -> dict:
    """{« employé, rubrique, mois » : valeur}, pour comparer deux versions du tableau."""
    return {f"{e['nom']}, {r}, {m}": v for e in tableau["employes"] for r in RUBRIQUES for m, v in zip(MOIS, e[r])}
