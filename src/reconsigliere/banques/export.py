"""Excel d'un compte et d'une année : totaux, liste officielle, liste de travail, historique."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

from .. import config, nuage
from ..salaires.fiche import FichierOuvert
from ..salaires.reconciliation import CHF, _entetes, _titre
from . import travail
from .journal import AUTEURS

OFFICIELLE = [("N°", 7), ("Ligne", 11), ("Date", 12), ("Date valeur", 12), ("Libellé", 44), ("Contrepartie", 36), ("IBAN", 26),
              ("Référence", 32), ("Montant", 15), ("Solde", 15), ("Référence banque", 20), ("Fichier d'origine", 34)]
TRAVAIL = [("N°", 7), ("Date", 12), ("Libellé", 40), ("Montant", 15), ("Montant compté", 15), ("Partenaire", 34), ("Catégorie", 26),
           ("Sous-catégorie", 28), ("Employé", 20), ("Mois concerné", 14), ("Note", 40), ("État", 13)]
HISTORIQUE = [("Date", 17), ("N°", 7), ("Champ", 16), ("Ancienne valeur", 28), ("Nouvelle valeur", 28), ("État", 11),
              ("Auteur", 24), ("Motif", 40), ("Demande", 40), ("Résultat", 11), ("Raison du refus", 44)]
SANS_CATEGORIE = "(à compléter)"


def chemin_sortie(compte: str, annee: int) -> Path:
    return config.DOSSIER_SORTIES_BANQUES / f"Banque_{compte}_{annee}.xlsx"


def _date(iso: str) -> datetime | None:
    return datetime.fromisoformat(iso) if iso else None


def _feuille(wb, titre: str, forme_date: str, colonnes: list, lignes: list[list], montants: tuple = ()) -> None:
    ws = wb.create_sheet(titre)
    _entetes(ws, 1, [t for t, _l in colonnes])
    for r, valeurs in enumerate(lignes, 2):
        for c, v in enumerate(valeurs, 1):
            cellule = ws.cell(r, c, None if v == "" else v)
            if isinstance(v, str):
                cellule.data_type = "s"   # un libellé qui commence par « = » reste un texte
            elif isinstance(v, datetime):
                cellule.number_format = forme_date
            elif c in montants:
                cellule.number_format = CHF
    for c, (_t, largeur) in enumerate(colonnes, 1):
        ws.column_dimensions[ws.cell(1, c).column_letter].width = largeur
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions


def _totaux(ws, vue: dict, mention: str) -> None:
    off = vue["officiel"]
    _titre(ws, f"{off['compte']} {off['annee']}", f"Montants en {off['devise']}. Écrit par Reconsigliere le {datetime.now():%d.%m.%Y à %H:%M}."
           + (f" {mention}" if mention else ""))
    somme = "SUMIFS('Liste officielle'!I:I,'Liste officielle'!B:B,\"principale\",'Liste officielle'!I:I,\"{}0\")"
    lignes = [("Solde initial", off["solde_initial"]), ("Entrées", "=" + somme.format(">")), ("Sorties", "=" + somme.format("<")),
              ("Solde final calculé", "=B4+B5+B6"), ("Solde final de la banque", off["solde_final"]), ("Écart", "=ROUND(B8-B7,2)")]
    for r, (titre, valeur) in enumerate(lignes, 4):
        ws.cell(r, 1, titre)
        ws.cell(r, 2, valeur).number_format = CHF
    _entetes(ws, 11, ["Catégorie", "Total"])
    r = 12
    for categorie in vue["categories"]:
        cellule = ws.cell(r, 1, categorie or SANS_CATEGORIE)
        cellule.data_type = "s"
        ws.cell(r, 2, f"=SUMIFS('Liste de travail'!E:E,'Liste de travail'!G:G,A{r})").number_format = CHF
        r += 1
    ws.cell(r, 1, "Total des mouvements").font = Font(bold=True)
    total = ws.cell(r, 2, f"=SUM(B12:B{r - 1})" if r > 12 else 0)
    total.number_format, total.font = CHF, Font(bold=True)
    r += 2
    controles = [f"Rupture de solde à la ligne {x['numero']} : attendu {x['attendu']:.2f}, trouvé {x['trouve']:.2f}." for x in off["ruptures"]]
    for texte in [*controles, *off["alertes"], *off["reparations"]]:
        ws.cell(r, 1, texte).data_type = "s"
        r += 1
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 46, 18


def ecrire(compte: str, annee: int, vue: dict, cible: Path | None = None, mention: str = "") -> Path:
    """`vue` : la liste de travail à écrire, celle du jour ou une copie vérifiée. `mention` : ajoutée en haut de la feuille Totaux."""
    wb = openpyxl.Workbook()
    wb.active.title = "Totaux"
    _totaux(wb.active, vue, mention)
    _feuille(wb, "Liste officielle", "DD.MM.YYYY", OFFICIELLE,
             [[l["numero"], "détail" if l["parent"] else "principale", _date(l["date"]), _date(l["date_valeur"]), l["libelle"],
               l["contrepartie"], l["iban"], l["reference"], l["montant"], l["solde"], l["id_banque"], l["source"]]
              for l in vue["lignes"]], (9, 10))
    _feuille(wb, "Liste de travail", "DD.MM.YYYY", TRAVAIL,
             [[l["numero"], _date(l["date"]), l["libelle"], l["montant"], l["montant"] if l["compte"] else None, l["partenaire"],
               (l["categorie"] or SANS_CATEGORIE) if l["compte"] else "", l["sous_categorie"], l["employe"], l["periode"],
               l["note"], l["etat"]] for l in vue["lignes"]], (4, 5))
    _feuille(wb, "Historique", "DD.MM.YYYY HH:MM", HISTORIQUE,
             [[h["le"].replace(tzinfo=None), h["numero"], travail.CHAMPS.get(h["champ"], h["champ"]), h["ancienne"], h["nouvelle"], h["etat"],
               AUTEURS.get(h["auteur"], h["auteur"]), h["motif"], h["demande"], h["resultat"], h["raison"]]
              for h in vue["historique"]])
    f = cible or chemin_sortie(compte, annee)
    f.parent.mkdir(parents=True, exist_ok=True)
    try:
        nuage.reessayer(lambda: wb.save(f))
    except PermissionError as e:
        raise FichierOuvert(f"Ferme {f.name} dans Excel, puis recommence.") from e
    return f
