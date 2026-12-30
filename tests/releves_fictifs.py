"""Relevés de banque inventés : aucune personne, aucun montant ni aucun compte réel."""

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

ENTETE_ZKB = ("Date;Booking text;Curr;Amount details;ZKB reference;Reference number;Debit CHF;Credit CHF;"
              "Value date;Balance CHF;Payment purpose;Details;")

# Du plus récent au plus ancien, comme la banque. Ouverture 10'000.00, clôture 4'473.90.
LIGNES_ZKB = [
    "24.12.2025;Debit salary (2);;;Z900004;;9000.00;;24.12.2025;4473.90;;;",
    ";Alice Exemple, Rue Fictive 1, 1000 Lausanne, CH;CHF;5000.00;;;;;;;Salaire decembre AE;;",
    ";Bob Modele, Rue Fictive 2, 1000 Lausanne, CH;CHF;4000.00;;;;;;;Salaire decembre BM;;",
    "10.12.2025;Credit originator: CLIENT FICTIF SA;;;Z900003;;;5000.00;10.12.2025;13473.90;Facture 77;CLIENT FICTIF SA;",
    "05.12.2025;Debit eBanking (2);;;Z900002;;1500.10;;05.12.2025;8473.90;;;",
    ";Transport Exemple SA;CHF;26.10;;;;;;;Colis;;",
    ";Loyer Exemple SA;CHF;1474.00;;;;;;;Loyer;;",
    "02.12.2025;Account maintenance;;;Z900001;;26.00;;02.12.2025;9974.00;;;",
]

ENTETE_REV = ("ID,To get,Date started (UTC),Date completed (UTC),ID,Type,State,Description,Reference,Payer,"
              "Payment currency,Amount,Total amount,Fee,Balance,Account,Beneficiary IBAN")

# Du plus ancien au plus récent. Deux comptes dans le même fichier.
LIGNES_REV = [
    "0,,2025-03-01,2025-03-01,aaa-1,CARD_PAYMENT,COMPLETED,Outils Fictifs,,Alice Exemple,CHF,-100.00,-100.00,0.00,900.00,CHF Main,",
    "1,,2025-03-02,2025-03-02,aaa-2,TRANSFER,COMPLETED,Virement a Bob,Avance,Alice Exemple,CHF,-200.00,-201.00,-1.00,699.00,CHF Main,CH0000000000000000001",
    "2,,2025-03-03,,aaa-3,CARD_PAYMENT,PENDING,Pas encore paye,,Alice Exemple,CHF,-5.00,-5.00,0.00,,CHF Main,",
    "3,,2025-03-04,2025-03-04,bbb-1,CARD_PAYMENT,COMPLETED,Logiciel Fictif,,Bob Modele,USD,-10.00,-10.00,0.00,90.00,USD Main,",
]


def zkb(chemin: Path, lignes=None, entete=ENTETE_ZKB) -> Path:
    chemin.write_text("\n".join([entete, *(LIGNES_ZKB if lignes is None else lignes)]) + "\n", encoding="utf-8-sig")
    return chemin


def revolut(chemin: Path, lignes=None, separateur=",", encodage="utf-8") -> Path:
    texte = "\n".join([ENTETE_REV, *(LIGNES_REV if lignes is None else lignes)]) + "\n"
    chemin.write_text(texte.replace(",", separateur), encoding=encodage)
    return chemin


def excel(chemin: Path, lignes, titre="Feuille") -> Path:
    """lignes : (date AAAA-MM-JJ, libellé, partenaire, montant, solde)."""
    wb = Workbook()
    ws = wb.active
    ws.title = titre
    ws.append(["Date", "Libellé", "Partenaire", "Montant", "Solde courant", "Relevé"])
    for date, libelle, partenaire, montant, solde in lignes:
        ws.append([datetime.fromisoformat(date), libelle, partenaire, montant, solde, "R1"])
    wb.save(chemin)
    return chemin


BCV = [("2025-07-01", "FRAIS PERIODIQUES", None, -20, 380),
       ("2025-04-02", "Achat", "Magasin Fictif", -50, 400),
       ("2025-04-02", "Achat", "Magasin Fictif", -50, 450)]


def annotee(chemin: Path, lignes) -> Path:
    """lignes : (date, banque, écriture, libellé, partenaire, montant, solde, catégorie, sous-catégorie, passé par, pièce)."""
    wb = Workbook()
    wb.active.title = "Résumé"
    ws = wb.create_sheet("All Transaction 2025")
    ws.append(["InvID", "Date", "Banque", "Écriture comptable", "Libellé", "Partenaire", "Montant", "Solde courant",
               "Statut", None, "Catégorie", "Sous-catégorie", "Passé par (ordre)", "Pièce jointe / Réf. doc"])
    for i, (date, *r) in enumerate(lignes, 1):
        banque, ecriture, libelle, partenaire, montant, solde, categorie, sous, par, piece = r
        ws.append([i, datetime.fromisoformat(date), banque, ecriture, libelle, partenaire, montant, solde,
                   "Comptabilisé", None, categorie, sous, par, piece])
    wb.save(chemin)
    return chemin


# Le relevé ZKB remis en Excel : débit et crédit séparés, détails des paiements groupés sur une autre feuille, noms coupés.
DEBIT_CREDIT = [("2025-12-24", "Debit salary (2)", 9000, None, 4473.9),
                ("2025-12-10", "Credit originator: CLIENT FICTIF SA", None, 5000, 13473.9),
                ("2025-12-05", "Debit eBanking (2)", 1500.1, None, 8473.9),
                ("2025-12-02", "Account maintenance", 26, None, 9974)]
GROUPES = [("2025-12-24", "Debit salary (2)", "Bob Modele, Rue Fict…", 4000),
           ("2025-12-24", "Debit salary (2)", "Alice Exemple, Rue Fict…", 5000),
           ("2025-12-05", "Debit eBanking (2)", "Loyer Exemple SA", 1474),
           ("2025-12-05", "Debit eBanking (2)", "Non affiché par la banque (montant déduit du total)", 26.1)]


def debit_credit(chemin: Path, lignes=None, groupes=None, devise="CHF") -> Path:
    """lignes : (date, libellé, débit, crédit, solde). groupes : (date, libellé du groupe, bénéficiaire, débit)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Transactions"
    ws.append(["Date", "Libellé", f"Débit {devise}", f"Crédit {devise}", f"Solde {devise}", "Date de valeur"])
    for date, *reste in DEBIT_CREDIT if lignes is None else lignes:
        ws.append([datetime.fromisoformat(date), *reste, datetime.fromisoformat(date)])
    ws = wb.create_sheet("Détail des groupes")
    ws.append(["Date", "Groupe", "Bénéficiaire (tel qu’affiché)", f"Débit {devise}"])
    for date, *reste in GROUPES if groupes is None else groupes:
        ws.append([datetime.fromisoformat(date), *reste])
    wb.save(chemin)
    return chemin
