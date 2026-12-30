"""Fiches de salaire Odoo inventées, avec la forme des vraies : en français ou en anglais, avec ou sans titre lisible."""

from pathlib import Path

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


def deposer(employe: str, annee: int, mois: int, suite: str = "", **cas) -> Path:
    f = config.DOSSIER_FICHES_ODOO / str(annee) / employe / f"{annee}-{mois:02d}{suite}.pdf"
    f.parent.mkdir(parents=True, exist_ok=True)
    cas.setdefault("titre", "")
    cas.setdefault("nom", employe)
    return ecrire_pdf(f, [lignes(**cas)])
