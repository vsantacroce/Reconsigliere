"""Excel des étapes : une feuille par étape, plus « À vérifier » et « Historique »."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font

from .. import config, copies, nuage
from . import bruts, etapes, paye
from .fiche import FichierOuvert
from .reconciliation import _SOUS_TITRE, CHF, _entetes, _titre, _total

_FORMATS = {"chf": CHF, "date": "DD.MM.YYYY"}
_LARGEURS = {"chf": 15, "date": 12, "texte": 26}


def chemin_sortie(annee: int) -> Path:
    return config.DOSSIER_SORTIES_SALAIRES / f"Etapes_salaires_{annee}.xlsx"


def _ecrire_ligne(ws, r: int, valeurs: list, genres: list[str]) -> None:
    for c, (v, genre) in enumerate(zip(valeurs, genres), 1):
        cellule = ws.cell(r, c, None if v == "" else v)
        if genre in _FORMATS:
            cellule.number_format = _FORMATS[genre]


def _largeurs(ws, colonnes: list) -> None:
    for c, (_t, genre) in enumerate(colonnes, 1):
        colonne = ws.column_dimensions[ws.cell(1, c).column_letter]
        colonne.width = max(colonne.width if colonne.customWidth else 0, 34 if c == 1 else _LARGEURS[genre])


def _feuille_bruts(wb, contenu: dict, source: str) -> None:
    titre = etapes.TITRES["employes"]
    [t] = bruts.tableaux(contenu)
    ws = wb.create_sheet(titre.replace(".", ""))
    _titre(ws, titre, f"Source : Données de l'employé. {source}")
    _entetes(ws, 4, [c for c, _g in t["colonnes"]])
    for r, ligne in enumerate(t["lignes"], 5):
        _ecrire_ligne(ws, r, ligne, [g for _c, g in t["colonnes"]])
    _largeurs(ws, t["colonnes"])


def _feuille_vue(wb, vue: dict, source: str) -> None:
    titre = etapes.TITRES[vue["cle"]]   # une page vérifiée avant un changement d'ordre garde son ancien numéro dans sa copie
    ws = wb.create_sheet(titre.replace(".", ""))
    _titre(ws, titre, vue["message"] or f"Source : {vue['source']}. {source}")
    _entetes(ws, 4, [t for t, _g in vue["colonnes"]])
    genres = [g for _t, g in vue["colonnes"]]
    r = 5
    for x in vue["lignes"]:
        _ecrire_ligne(ws, r, x["valeurs"], genres)
        r += 1
    chiffres = [c for c, g in enumerate(genres, 1) if g == "chf"]
    _total(ws, r, 5, r - 1, chiffres, len(genres))
    r += 3
    genres = [g for _t, g in vue["colonnes_detail"]]
    for employe, lignes in vue["detail"].items():
        if not lignes:
            continue
        ws.cell(r, 1, employe).font = _SOUS_TITRE
        _entetes(ws, r + 1, [t for t, _g in vue["colonnes_detail"]])
        r += 2
        for ligne in lignes:
            _ecrire_ligne(ws, r, ligne, genres)
            r += 1
        r += 1
    _largeurs(ws, vue["colonnes"])
    _largeurs(ws, vue["colonnes_detail"])


def _bloc(ws, r: int, titre: str, lignes: list[dict]) -> tuple[int, int]:
    """Bloc dû / payé / écart. Rend la ligne suivante et la ligne du total."""
    ws.cell(r, 1, titre).font = _SOUS_TITRE
    _entetes(ws, r + 1, ["Employé", "Dû", "Payé", "Écart"])
    debut = r = r + 2
    for x in lignes:
        _ecrire_ligne(ws, r, [x["employe"], x["du"], x["paye"],
                              "" if x["ecart"] is None else f"=ROUND(B{r}-C{r},2)"], ["texte", "chf", "chf", "chf"])
        r += 1
    _total(ws, r, debut, r - 1, (2, 3, 4), 4)
    return r + 3, r


def _feuille_reconciliation(ws, vue: dict, r_: dict, source: str) -> None:
    annee, n = r_["annee"], len(vue["colonnes"])
    ws.title = etapes.TITRES["reconciliation"].replace(".", "")
    _titre(ws, f"Salaires {annee} : ce qui est à payer ou à récupérer", vue["message"] or (
        f"Écart de calcul = net calculé − net Odoo. Écart de paiement = net Odoo − payé. Résultat = net calculé − payé "
        f"(positif : à payer ; négatif : à récupérer). {source}"))
    _entetes(ws, 4, [t for t, _g in vue["colonnes"]])
    genres = [g for _t, g in vue["colonnes"]]
    r = 5
    for x, ligne in zip(r_["lignes"], vue["lignes"]):
        v = list(ligne["valeurs"])
        for c, (formule, cle) in enumerate([(f"=ROUND(B{r}-C{r},2)", "ecart_calcul"), (f"=ROUND(C{r}-D{r},2)", "ecart_paiement"),
                                            (f"=ROUND(B{r}-D{r},2)", "resultat")], 4):
            v[c] = "" if x[cle] is None else formule
        _ecrire_ligne(ws, r, v, genres)
        r += 1
    _total(ws, r, 5, r - 1, range(2, 8), n)
    totaux = [(f"Salaires {annee}", f"=G{r}")]
    r += 3
    for titre, lignes in [(f"Frais remboursés en {annee}", r_["frais"]), *[(b["titre"], b["lignes"]) for b in r_["blocs"]]]:
        if lignes:
            r, ligne_total = _bloc(ws, r, titre, lignes)
            totaux.append((titre, f"=D{ligne_total}"))
    ws.cell(r, 1, "Total à payer (positif) ou à récupérer (négatif)").font = _SOUS_TITRE
    debut = r = r + 1
    for titre, formule in totaux:
        _ecrire_ligne(ws, r, [titre, formule], ["texte", "chf"])
        r += 1
    _total(ws, r, debut, r - 1, (2,), 2, "Total général")
    if r_["total"]["incomplets"]:
        ws.cell(r + 1, 1, f"{r_['total']['incomplets']} employé(s) incomplet(s) ne sont pas dans ce total.").font = Font(
            color="9C5700")
        r += 1
    r += 3
    if r_["organismes"]:
        ws.cell(r, 1, f"Dû aux organismes pour {annee}").font = _SOUS_TITRE
        _entetes(ws, r + 1, ["Organisme", "Dû", "Payé"])
        for r, o in enumerate(r_["organismes"], r + 2):
            _ecrire_ligne(ws, r, [o["organisme"], o["du"], o["etat"]], ["texte", "chf", "texte"])
        r += 3
    for employe, lignes in vue["detail"].items():
        ws.cell(r, 1, f"{employe}, mois par mois").font = _SOUS_TITRE
        _entetes(ws, r + 1, [t for t, _g in vue["colonnes_detail"]])
        r += 2
        for ligne in lignes:
            _ecrire_ligne(ws, r, ligne, [g for _t, g in vue["colonnes_detail"]])
            r += 1
        r += 1
    _largeurs(ws, vue["colonnes"])
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["C"].width = 24


def chemin_paye(annee: int) -> Path:
    return config.DOSSIER_SORTIES_SALAIRES / f"Fiches_et_paye_{annee}.xlsx"


def ecrire_paye(annee: int, contenu: dict, verifiee: dict | None = None) -> Path:
    """Le document de « Fiches et payé » : ce qui a été payé, avec les explications. `contenu` : ce que montre la page."""
    vue, wb = copies.relever(contenu)["vue"], openpyxl.Workbook()
    wb.remove(wb.active)
    source = f"Source : {vue['source']}." + (f" Copie de la page vérifiée le {verifiee['le']:%d.%m.%Y à %H:%M}." if verifiee else " Page pas encore vérifiée.")
    par_mois = [[nom, *x] for nom, lignes in vue["detail"].items() for x in lignes]
    for titre, colonnes, lignes in ((f"Payé {annee}", vue["colonnes"], [x["valeurs"] for x in vue["lignes"]]),
                                    ("Par mois", [("Employé", "texte"), *vue["colonnes_detail"]], par_mois),
                                    ("Versements", paye.COLONNES_VERSEMENTS, paye.versements(vue))):
        ws, genres = wb.create_sheet(titre), [g for _t, g in colonnes]
        _titre(ws, f"{etapes.TITRES['paye']} {annee}" if titre.startswith("Payé") else titre, source)
        _entetes(ws, 4, [t for t, _g in colonnes])
        for r, x in enumerate(lignes, 5):
            _ecrire_ligne(ws, r, x, genres)
        _total(ws, 5 + len(lignes), 5, 4 + len(lignes), [c for c, g in enumerate(genres, 1) if g == "chf"], len(genres))
        _largeurs(ws, colonnes)
        ws.freeze_panes = "B5"
        for c, (t, _g) in enumerate(colonnes, 1):
            if t in ("Explication", "Imputation", "Libellé de la banque"):
                ws.column_dimensions[ws.cell(1, c).column_letter].width = 70
    return _enregistrer(wb, chemin_paye(annee))


def ecrire(annee: int, lecture: dict | None, fiches: dict, historique: list[dict], verifiees: dict[str, dict] | None = None) -> Path:
    """`verifiees` : {étape: vérification en cours}. Une page vérifiée est écrite d'après sa copie, comme à l'écran."""
    tenues = {cle: copies.relever(x["contenu"]) for cle, x in (verifiees or {}).items()}
    r_ = etapes.reconcilier(annee, lecture, fiches)
    vues = [tenues[v["cle"]]["vue"] if v["cle"] in tenues else v for v in etapes.vues(annee, lecture, fiches, r_)]
    points = tenues["points"]["points"] if "points" in tenues else r_["points"]
    historique = tenues["historique"]["changements"] if "historique" in tenues else historique
    lu = (f"Classeur {lecture['classeur']}, lu le {datetime.fromisoformat(lecture['le']):%d.%m.%Y à %H:%M}."
          if lecture and not lecture.get("sans_classeur") else "")

    def source(cle: str) -> str:
        return f"Copie de la page vérifiée le {verifiees[cle]['le']:%d.%m.%Y à %H:%M}." if cle in tenues else lu

    wb = openpyxl.Workbook()
    _feuille_reconciliation(wb.active, vues[-1], tenues["reconciliation"]["r"] if "reconciliation" in tenues else r_,
                            source("reconciliation"))
    salaires = tenues.get("employes") or bruts.contenu(annee)
    if "bruts" in salaires:   # sinon : une copie d'avant les contrats, gardée dans l'historique
        _feuille_bruts(wb, salaires, source("employes") if "employes" in tenues else "")
    for vue in vues[:-1]:
        _feuille_vue(wb, vue, source(vue["cle"]))

    ws = wb.create_sheet("À vérifier")
    _titre(ws, "Points à vérifier", source("points"))
    _entetes(ws, 4, ["Employé", "Point"], [30, 120])
    for i, p in enumerate(points, 5):
        ws.cell(i, 1, p["employe"] or None)
        ws.cell(i, 2, p["point"]).alignment = Alignment(wrap_text=True, vertical="top")

    ws = wb.create_sheet("Historique")
    _titre(ws, "Valeurs changées dans le classeur de paie entre deux lectures",
           "" if historique else "Aucun changement depuis la première lecture.")
    _entetes(ws, 4, ["Lu le", "Onglet", "Employé", "Rubrique", "Mois", "Avant", "Après"], [18, 14, 30, 40, 8, 14, 14])
    for i, x in enumerate(historique, 5):
        _ecrire_ligne(ws, i, [datetime.fromisoformat(x["le"]), x["onglet"], x["employe"], x["libelle"], x["mois"], x["avant"],
                              x["apres"]], ["date", *["texte"] * 4, "nombre", "nombre"])

    return _enregistrer(wb, chemin_sortie(annee))


def _enregistrer(wb, chemin: Path) -> Path:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    try:
        nuage.reessayer(lambda: wb.save(chemin))
    except PermissionError as e:
        raise FichierOuvert(f"Ferme {chemin.name} dans Excel, puis recommence.") from e
    return chemin
