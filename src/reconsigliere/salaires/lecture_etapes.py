"""Lecteur des étapes du calcul dans le classeur de paie : employés, taux, bruts, LPP, impôt à la source, fiches Odoo, calcul.

Les lignes sont repérées par leur code (colonne B) et les mois par leur nom. Le classeur n'est jamais modifié.
"""

from __future__ import annotations

import re
from pathlib import Path

import openpyxl

from .. import config
from .lecture_paie import MOIS, FormatInconnu, _colonnes_mois, _employes, _onglet, _texte

ONGLETS = ["BRUT", "LPP", "IS", "ODOO", "DEFINITIVE", "FRAIS", "PAYé"]
TOLERANCE_TOTAL = config.SEUIL_EN_ORDRE
_BLOC = re.compile(r"^E\d+\s+—\s+(.+)$")

# Totaux généraux du classeur à comparer à la somme des employés : (onglet, début du libellé ou code) → codes additionnés
_TOTAUX = {
    ("LPP", "CHARGE LPP SAL"): {"LPP SAL"},
    ("LPP", "CHARGE LPP EMP"): {"LPP EMP"},
    ("IS", "CHARGE IS"): {"IS"},
    ("ODOO", "BRUT — tous"): {"5000"},
    ("ODOO", "NET — tous"): {"ODOO NET"},
    ("DEFINITIVE", "SALAIRE BRUT — tous"): {"BRUT"},
    ("DEFINITIVE", "NET DÉFINITIF — tous"): {"NET"},
    ("BRUT", "BRUT GÉNÉRAL — tous"): {"SAL1", "SAL2", "SAL3", "AF SAL", "BONUS"},
}


def _nombre(v) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return round(float(v), 6)


def _f(x: float) -> str:
    return f"{x:,.2f}".replace(",", "'")


def _libelle(texte: str, nom: str) -> str:
    """« Nom · Salaire brut » → « Salaire brut » ; « NET DÉFINITIF Nom » → « NET DÉFINITIF »."""
    return " ".join(texte.replace(nom, " ").strip(" ·").split()) or texte


def somme(mois: list) -> float:
    return sum(x for x in mois if x is not None)


def _lire_mois(ws, r: int, colonnes: dict, alertes: list) -> list:
    valeurs = []
    for m in MOIS:
        cellule = ws.cell(r, colonnes[m]) if m in colonnes else None
        v = cellule.value if cellule is not None else None
        if isinstance(v, str) and re.match(r"^#[A-Z/0?!]", v):
            alertes.append({"employe": "", "point": f"Cellule en erreur dans le classeur de paie : {ws.title}!"
                                                    f"{cellule.coordinate} contient {v}."})
        valeurs.append(_nombre(v))
    return valeurs


def _lignes(ws, noms: list[str], alertes: list) -> dict:
    """{employé: [{code, libelle, ligne, mois}]} d'un onglet en blocs « E1 — nom », ou d'un onglet avec le nom en colonne A (IS)."""
    colonnes = _colonnes_mois(ws)
    lignes: dict[str, list] = {}
    courant, libre_signale = None, None
    totaux = []
    for row in ws.iter_rows(min_row=1):
        r = row[0].row
        a, code = _texte(row[0].value), _texte(row[1].value) if len(row) > 1 else ""
        bloc = _BLOC.match(a)
        if bloc:
            courant = bloc.group(1).strip()
            continue
        cle = next((c for (o, c) in _TOTAUX if o == ws.title and (code == c or a.startswith(c))), None)
        if cle:
            totaux.append((r, a, _TOTAUX[(ws.title, cle)], _lire_mois(ws, r, colonnes, alertes)))
            continue
        nom = a if a in noms else courant
        if not code or code == "Code" or nom is None:
            continue
        mois = _lire_mois(ws, r, colonnes, alertes)
        if nom in noms:
            if any(v is not None for v in mois):
                lignes.setdefault(nom, []).append({"code": code, "libelle": _libelle(a, nom) if a != nom else code,
                                                   "ligne": r, "mois": mois})
        elif libre_signale != nom and any(mois):
            libre_signale = nom
            montant = next(v for v in mois if v)
            alertes.append({"employe": "", "point": (
                f"Onglet {ws.title}, ligne {r} : {_f(montant)} par mois dans un emplacement sans nom d'employé. "
                f"Ce montant fausse les totaux de l'onglet ; il n'est compté pour personne ici.")})
    for r, a, codes, mois in totaux:
        if all(v is None for v in mois):
            continue
        attendu = sum(somme(x["mois"]) for ls in lignes.values() for x in ls if x["code"] in codes)
        if abs(somme(mois) - attendu) >= TOLERANCE_TOTAL:
            alertes.append({"employe": "", "point": (
                f"Onglet {ws.title}, ligne {r} « {a} » : le classeur donne {_f(somme(mois))}, la somme des employés donne "
                f"{_f(attendu)}. Les étapes utilisent la somme des employés.")})
    return lignes


def _liste_employes(wb) -> list[dict]:
    noms = _employes(wb)
    ws = wb["EMPLOYES"]
    entetes = {_texte(c.value): c.column - 1 for c in ws[6] if c.value}
    trouves = {}
    for r in ws.iter_rows(min_row=7, values_only=True):
        nom = _texte(r[1] if len(r) > 1 else None)
        if nom in noms and nom not in trouves:
            lire = lambda t: _texte(r[entetes[t]]) if t in entetes and entetes[t] < len(r) else ""  # noqa: E731,B023
            trouves[nom] = {"nom": nom, "actif": lire("Actif"), "remarque": lire("Notes")}
    return [trouves[n] for n in noms]


def _taux(ws, alertes: list) -> list[dict]:
    colonnes = _colonnes_mois(ws)
    taux = []
    for row in ws.iter_rows(min_row=1):
        code = _texte(row[1].value) if len(row) > 1 else ""
        if code and code != "Code":
            mois = _lire_mois(ws, row[0].row, colonnes, alertes)
            if any(v is not None for v in mois):
                taux.append({"code": code, "libelle": _texte(row[0].value), "mois": mois})
    return taux


def _controles(ws) -> list[dict]:
    """Contrôles de l'onglet CONTROLES dont le statut commence par « ÉCART »."""
    colonnes, trouves = {}, []
    for row in ws.iter_rows(values_only=True):
        textes = [_texte(v) for v in row]
        if textes and textes[0] == "#" and "Statut" in textes:
            colonnes = {t: i for i, t in enumerate(textes) if t}
        elif colonnes and textes[colonnes["Statut"]].upper().startswith("ÉCART"):
            trouves.append({"domaine": textes[colonnes.get("Domaine", 1)], "controle": textes[colonnes.get("Contrôle", 2)],
                            "ecart": _nombre(row[colonnes["Écart"]]) if "Écart" in colonnes else None})
    return trouves


def lire(chemin: Path) -> dict:
    """Lit les onglets des étapes. Un onglet absent est noté dans `manquants` ; EMPLOYES et ANNEE sont obligatoires."""
    try:
        wb = openpyxl.load_workbook(chemin, data_only=True)
    except Exception as e:  # noqa: BLE001
        raise FormatInconnu(f"{Path(chemin).name} illisible : {e}") from e
    try:
        annee = int(_onglet(wb, "ANNEE")["B1"].value)
    except (TypeError, ValueError) as e:
        raise FormatInconnu("exercice introuvable dans la cellule B1 de l'onglet ANNEE.") from e
    employes = _liste_employes(wb) if _onglet(wb, "EMPLOYES") else []
    noms = [e["nom"] for e in employes]
    alertes: list[dict] = []
    manquants = [o for o in ["TAUX", *ONGLETS] if o not in wb.sheetnames]
    lignes = {o: _lignes(wb[o], noms, alertes) for o in ONGLETS if o in wb.sheetnames}
    return {"annee": annee, "employes": employes, "lignes": lignes,
            "taux": _taux(wb["TAUX"], alertes) if "TAUX" in wb.sheetnames else [],
            "manquants": manquants, "alertes": alertes,
            "controles": _controles(wb["CONTROLES"]) if "CONTROLES" in wb.sheetnames else []}
