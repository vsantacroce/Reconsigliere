"""Copies des pages vérifiées, sous une forme commune : des tableaux que l'on garde, compare et rouvre en Excel.

Un tableau : {titre, colonnes: [[titre, genre]], lignes: [[valeurs]], cle}. Genre : « texte », « chf » ou « date ».
`cle` dit comment comparer deux versions : n = les n premières colonnes nomment la ligne ; None = la ligne entière est comparée
(écritures d'un grand livre, qui n'ont pas de nom).
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from . import config, nuage

_DATE = "$date"
_FORMATS = {"chf": "#,##0.00", "date": "DD.MM.YYYY"}
_LARGEURS = {"chf": 15, "date": 12, "texte": 28}


class FichierOuvert(Exception):
    """La copie est déjà ouverte dans Excel."""


def figer(x):
    """La même chose sous une forme que JSON sait garder et rendre à l'identique."""
    if isinstance(x, dict):
        return {str(c): figer(v) for c, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [figer(v) for v in x]
    if isinstance(x, (datetime, date)):
        return {_DATE: x.isoformat()}
    return x if x is None or isinstance(x, (str, int, float, bool)) else str(x)


def relever(x):
    """L'inverse de `figer` : les dates redeviennent des dates."""
    if isinstance(x, dict):
        return datetime.fromisoformat(x[_DATE]) if set(x) == {_DATE} else {c: relever(v) for c, v in x.items()}
    return [relever(v) for v in x] if isinstance(x, list) else x


def tableau(titre: str, colonnes: list, lignes: list, cle: int | None = 1) -> dict:
    return figer({"titre": titre, "colonnes": colonnes, "lignes": lignes, "cle": cle})


def _lisible(v) -> str:
    return "" if v is None else f"{v:%d.%m.%Y}" if isinstance(v, datetime) else str(v)


def valeurs(tableaux: list[dict]) -> dict:
    """{« Plan comptable, 1020, Nom » : valeur}, pour comparer deux versions d'une page."""
    trouvees: dict = {}
    for t in relever(tableaux):
        vues: Counter = Counter()
        for ligne in t["lignes"]:
            nom = ", ".join([t["titre"], *(_lisible(v) for v in (ligne[:t["cle"]] if t["cle"] else ligne) if v not in (None, ""))])
            vues[nom] += 1
            if t["cle"] is None:
                trouvees[nom] = "présente" if vues[nom] == 1 else f"présente {vues[nom]} fois"
                continue
            if vues[nom] > 1:
                nom = f"{nom} ({vues[nom]})"
            trouvees[nom] = "présente"   # une ligne ajoutée ou retirée se voit même si ses autres cases sont vides
            for (colonne, _genre), v in list(zip(t["colonnes"], ligne))[t["cle"]:]:
                trouvees[f"{nom}, {colonne}"] = v if v != "" else None
    return trouvees


def _titre_de_feuille(titre: str, pris: set[str]) -> str:
    base = re.sub(r"[\[\]:*?/\\]", " ", titre).strip()[:31] or "Feuille"
    nom, n = base, 2
    while nom.lower() in pris:
        nom, n = f"{base[:27]} ({n})", n + 1
    pris.add(nom.lower())
    return nom


def exporter(nom: str, titre: str, tableaux: list[dict], evenement: dict) -> Path:
    """Écrit en Excel la copie gardée par une vérification : une feuille par tableau, rien n'est recalculé."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    pris: set[str] = set()
    for t in relever(tableaux):
        ws = wb.create_sheet(_titre_de_feuille(t["titre"], pris))
        ws["A1"], ws["A2"] = f"{titre} : {t['titre']}", f"Copie de la page vérifiée le {evenement['le']:%d.%m.%Y à %H:%M}."
        ws["A1"].font = Font(bold=True, size=13)
        for c, (entete, genre) in enumerate(t["colonnes"], 1):
            ws.cell(4, c, entete).font = Font(bold=True)
            ws.column_dimensions[get_column_letter(c)].width = _LARGEURS[genre]
        for r, ligne in enumerate(t["lignes"], 5):
            for c, (v, (_entete, genre)) in enumerate(zip(ligne, t["colonnes"]), 1):
                cellule = ws.cell(r, c, None if v == "" else v)
                if isinstance(v, str) and v:
                    cellule.data_type = "s"   # un texte qui commence par « = » reste un texte
                elif genre in _FORMATS:
                    cellule.number_format = _FORMATS[genre]
        ws.freeze_panes = "A5"
    cible = config.DOSSIER_SORTIES_VERIFICATIONS / f"{nom.replace('/', '_')}_verifie_{evenement['le']:%Y%m%d-%H%M%S}.xlsx"
    cible.parent.mkdir(parents=True, exist_ok=True)
    try:
        nuage.reessayer(lambda: wb.save(cible))
    except PermissionError as e:
        raise FichierOuvert(f"Ferme {cible.name} dans Excel, puis recommence.") from e
    return cible
