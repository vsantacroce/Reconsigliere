"""Réglages du projet. Modifie ce fichier pour adapter l'outil à tes fichiers."""

from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_CODE = RACINE


def definir_racine(racine) -> None:
    """Change le dossier de travail (celui qui contient entrees et sorties)."""
    global RACINE, DOSSIER_FACTURES, DOSSIER_TRANSACTIONS, DOSSIER_INFOS_BANCAIRES
    global DOSSIER_COMPTABILITE, DOSSIER_CORRECTIONS, FICHIER_CORRECTIONS
    global DOSSIER_SORTIES, DOSSIER_PDF_RENOMMES, DOSSIER_A_COMPTABILISER
    global DOSSIER_SALAIRES, DOSSIER_FICHES_SALAIRES, DOSSIER_LECTURES_SALAIRES, DOSSIER_SORTIES_SALAIRES
    global DOSSIER_BANQUES, DOSSIER_SORTIES_BANQUES, DOSSIER_IMPOT_SOURCE
    global DOSSIER_VERIFICATIONS, DOSSIER_SORTIES_VERIFICATIONS, DOSSIER_ASSURANCES, DOSSIER_EMPLOYES, DOSSIER_FICHES_ODOO, DOSSIER_NOTES
    RACINE = Path(racine).resolve()
    DOSSIER_FACTURES = RACINE / "entrees" / "01_factures"
    DOSSIER_TRANSACTIONS = RACINE / "entrees" / "02_transactions_a_reconcilier"
    DOSSIER_INFOS_BANCAIRES = RACINE / "entrees" / "03_infos_bancaires"
    DOSSIER_COMPTABILITE = RACINE / "entrees" / "04_comptabilite"
    DOSSIER_CORRECTIONS = RACINE / "entrees" / "05_mes_corrections"
    FICHIER_CORRECTIONS = DOSSIER_CORRECTIONS / "mes_corrections.xlsx"
    DOSSIER_SORTIES = RACINE / "sorties"
    DOSSIER_PDF_RENOMMES = DOSSIER_SORTIES / "pdf_renommes"
    DOSSIER_A_COMPTABILISER = DOSSIER_SORTIES / "a_comptabiliser"
    DOSSIER_SALAIRES = RACINE / "entrees" / "08_salaires"
    DOSSIER_FICHES_SALAIRES = DOSSIER_SALAIRES / "fiches"
    DOSSIER_LECTURES_SALAIRES = DOSSIER_SALAIRES / "lectures"
    DOSSIER_SORTIES_SALAIRES = DOSSIER_SORTIES / "salaires"
    DOSSIER_BANQUES = RACINE / "entrees" / "09_banques"
    DOSSIER_SORTIES_BANQUES = DOSSIER_SORTIES / "banques"
    DOSSIER_IMPOT_SOURCE = RACINE / "entrees" / "10_impot_source"
    DOSSIER_VERIFICATIONS = RACINE / "entrees" / "11_verifications"
    DOSSIER_ASSURANCES = RACINE / "entrees" / "12_assurances"
    DOSSIER_EMPLOYES = RACINE / "entrees" / "13_employes"
    DOSSIER_FICHES_ODOO = RACINE / "entrees" / "14_fiches_odoo"
    DOSSIER_NOTES = RACINE / "entrees" / "15_notes"
    DOSSIER_SORTIES_VERIFICATIONS = DOSSIER_SORTIES / "verifications"


definir_racine(RACINE)

DEVISE = "CHF"

# Types de pièces acceptés
EXTENSIONS_PIECES = {".pdf", ".png", ".jpg", ".jpeg"}

# Lecture du texte des images (optionnelle) : installe Tesseract OCR pour l'activer.
# Laisse vide pour le chercher automatiquement.
CHEMIN_TESSERACT = ""
LANGUES_OCR = "fra+deu+eng"

# Tolérances du rapprochement
TOLERANCE_MONTANT = 0.01      # écart de montant accepté
TOLERANCE_JOURS = 15          # écart de date accepté entre facture et paiement
TOLERANCE_JOURS_INFOS = 3     # écart de date accepté entre une transaction et le relevé détaillé
SEUIL_SUR = 60                # score à partir duquel le lien est considéré comme sûr
SEUIL_A_CONFIRMER = 40        # score à partir duquel le lien est proposé

# Tolérances des contrôles, en CHF. Tout le programme les lit ici.
CENTIME = 0.005               # moins d'un demi-centime : deux montants sont égaux
SEUIL_EN_ORDRE = 0.05         # salaires : en dessous, un écart est « en ordre » (voir docs/decisions.md, D32)
ARRONDI_SALAIRES = 0.05       # salaires : chaque cotisation et chaque salaire dû est arrondi aux 5 centimes, comme dans le classeur de paie
JOURS_PAR_SEMAINE = 5         # vacances : jours de travail d'une semaine à 100 %, pour passer des semaines du contrat aux jours du mois
TOLERANCE_EQUILIBRE = 0.01    # documents : écart accepté entre débit et crédit, ou entre actif et passif

# Salaires : vrai, les virements viennent de Banques, les salaires de « 1. Employés » et l'impôt de « 3. Impôt à la source », dès que ces
# pages sont vérifiées. Faux : tout revient au classeur de paie, comme avant la version 0.24.0.
SALAIRES_DEPUIS_LES_PAGES = True
CATEGORIE_SALAIRES = "salaire"   # Banques : début de la catégorie des paiements aux employés (« Salaires & RH »), en minuscules, sans accents
SALAIRE_DU_MOIS_PRECEDENT_JUSQU_AU = 10   # Banques : un salaire payé jusqu'au 10 est celui du mois d'avant…
SALAIRE_DU_MOIS_DEPUIS_LE = 20            # … et à partir du 20, celui du mois. Entre les deux, le mois reste à préciser
ECART_SALAIRE_HABITUEL = 0.05    # Banques : plus de 5 % au-dessus des salaires voisins, l'étiquette dit « À préciser »
LIBELLE_SALAIRE = "debit salary"  # Banques : début du libellé que la ZKB donne à un salaire envoyé, seul ou groupé

# Apprentissage : nombre de corrections identiques de compte pour un partenaire avant que le programme
# applique seul ce compte aux transactions suivantes (voir docs/apprentissage.md).
SEUIL_REGLE = 3

# Télécommande : les demandes de Claude, déposées dans le dossier « telecommande » (voir docs/modules/telecommande.md).
TELECOMMANDE_LECTURE = 1           # secondes entre deux regards sur les demandes
TELECOMMANDE_VALABLE = 120         # secondes : une demande plus vieille n'est pas commencée
TELECOMMANDE_ORDRE = 24             # heures : un ordre de verrouiller plus ancien doit être redonné par V
TELECOMMANDE_ATTENTE = 600         # secondes : ensuite, une demande qui attend V est abandonnée

# Noms de colonnes reconnus dans les Excel (en minuscules, sans accents).
# Ajoute ici les noms utilisés par ta banque ou ta comptabilité.
ALIAS_COLONNES = {
    "date": ["date", "date valeur", "date de valeur", "date comptable", "date operation",
             "date transaction", "booking date", "value date", "datum"],
    "montant": ["montant", "amount", "betrag", "montant chf", "montant total"],
    "debit": ["debit", "débit", "sortie", "retrait", "lastschrift"],
    "credit": ["credit", "crédit", "entree", "versement", "gutschrift"],
    "libelle": ["libelle", "libellé", "description", "texte", "communication", "details",
                "motif", "texte de reservation", "buchungstext", "avis"],
    "iban": ["iban", "compte", "iban contrepartie", "compte contrepartie"],
    "reference": ["reference", "référence", "ref", "numero", "no facture", "numero facture",
                  "reference qr", "invoice"],
    "partenaire": ["partenaire", "fournisseur", "client", "beneficiaire", "bénéficiaire",
                   "donneur d'ordre", "contrepartie", "nom", "tiers"],
    "fichier": ["fichier", "nom fichier", "nom du fichier", "piece", "pièce", "document", "pdf"],
    "statut": ["statut", "etat", "état", "status"],
}
