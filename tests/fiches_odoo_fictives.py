"""Fiches de salaire Odoo inventées, avec la forme des vraies : en français ou en anglais, avec ou sans titre lisible."""

from pathlib import Path

import openpyxl
from pdf_fictif import ecrire_pdf
from reconsigliere import config


def _f(x: float, anglais: bool) -> str:
    texte = f"{x:,.2f}"
    return texte if anglais else texte.replace(",", "'")


def lignes(nom="Alice Durand", titre="mars 2025", brut=5000.0, avs=-265.0, frais=0.0, anglais=False, net=None, impot=0.0) -> list[str]:
    f = lambda x: _f(x, anglais)  # noqa: E731
    mots = (("Salary Slip", "Name: ", "Monthly Salary", "Gross Salary", "AHV/IV/EO contribution", "Source-Tax", "Net Salary") if anglais else
            ("Fiche de paie", "Nom : ", "Salaire mensuel", "Salaire Brut", "Cotisation AVS/AI/APG", "Impôt à la source", "Salaire net"))
    return [*([f"{mots[0]} - {nom} - {titre}"] if titre else []), f"{mots[1]}{nom}", "1015 Lausanne", "Code Nom Montant Taux Total",
            f"1000 {mots[2]} CHF {f(brut)} CHF {f(brut)}", f"5000 {mots[3]} CHF {f(brut)}",
            f"5010 {mots[4]} CHF {f(brut)} 5.3 % CHF {f(avs)}", *([f"5060 {mots[5]} CHF {f(impot)}"] if impot else []),
            *([f"6000 Reimbursement/Note de frais (not salary) CHF {f(frais)}"] if frais else []),
            f"6500 {mots[6]} CHF {f(brut + avs + impot + frais if net is None else net)}", "Page 1 / 1"]


def fiche_du_releve(brut=5000.0, avs=-265.0, impot=0.0, correction=0.0, frais=0.0, arrieres=0.0, net=None) -> list[tuple]:
    """Les rubriques d'une fiche dans le relevé Excel, avec une base et une part de l'employeur, qui ne font pas le net."""
    return [("Salaire mensuel", "WT_1000", brut), ("Base AVS", "AVSBASE", brut), ("Salaire brut", "GROSS_SALARY", brut),
            ("Cotisation AVS/AI/APG", "AVS", avs), ("Cotisation employeur AVS/AI/APG", "AVS.COMP", -avs), ("Impôt à la source", "IS", impot),
            ("Correction manuelle", "IS_MANUAL_CORR", correction), ("Remboursement", "EXPENSES", frais),
            ("Arriérés nets 2024", "EXP6000", arrieres),
            ("Net payé", "NET", brut + avs + impot + correction + frais + arrieres if net is None else net)]


def deposer_releve(annee: int, fiches: list[tuple], nom_fichier="releve.xlsx") -> Path:
    """`fiches` : [(onglet, employé, numéro, rubriques)]."""
    w = openpyxl.Workbook()
    w.active.title = "Récap"
    for onglet, employe, numero, rubriques in fiches:
        if onglet not in w.sheetnames:
            w.create_sheet(onglet).append(["Employé", "Fiche n°", "Ligne", "Code Odoo", "Quantité", "Taux (%)", "Montant (CHF)", "Total (CHF)"])
        for libelle, code, total in rubriques:
            w[onglet].append([employe, numero, libelle, code, 1, 100, total, total])
    f = config.DOSSIER_FICHES_ODOO / str(annee) / nom_fichier
    f.parent.mkdir(parents=True, exist_ok=True)
    w.save(f)
    return f


def deposer(employe: str, annee: int, mois: int, suite: str = "", **cas) -> Path:
    f = config.DOSSIER_FICHES_ODOO / str(annee) / employe / f"{annee}-{mois:02d}{suite}.pdf"
    f.parent.mkdir(parents=True, exist_ok=True)
    cas.setdefault("titre", "")
    cas.setdefault("nom", employe)
    return ecrire_pdf(f, [lignes(**cas)])
