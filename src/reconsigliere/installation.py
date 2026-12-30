"""Dossier de travail : création des dossiers, mémorisation du choix, ouverture dans l'explorateur."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import nuage

NOM_PAR_DEFAUT = "Reconsigliere"

# (chemin relatif, titre court affiché dans la fenêtre, contenu du LISEZMOI)
DOSSIERS = [
    ("entrees/01_factures", "Factures et reçus",
     "Dépose ici toutes tes factures, reçus et notes de frais, en vrac.\n"
     "Formats acceptés : PDF, PNG, JPG. Les sous-dossiers sont lus aussi.\n\n"
     "Les images et les scans ne sont lus automatiquement que si Tesseract OCR est installé.\n"
     "Sans lui, ils sont quand même renommés, mais il faut les lier à la main dans mes_corrections.xlsx.\n"),
    ("entrees/02_transactions_a_reconcilier", "Transactions bancaires",
     "Dépose ici les Excel (.xlsx, .xls) ou CSV des transactions bancaires à réconcilier.\n"
     "Colonnes attendues : date, montant (ou débit/crédit), libellé. IBAN, référence et partenaire sont optionnels.\n"),
    ("entrees/03_infos_bancaires", "Relevés détaillés",
     "Dépose ici les relevés et les Excel qui détaillent les transactions (libellé complet, IBAN, référence, partenaire).\n"
     "Ils sont rapprochés des transactions par date et montant pour les enrichir.\n"),
    ("entrees/04_comptabilite", "Comptabilité",
     "Dépose ici la liste Excel des pièces de ta comptabilité (colonnes : fichier, partenaire, date, montant, statut).\n"
     "Mets les PDF déjà comptabilisés dans le sous-dossier pdf.\n"),
    ("entrees/04_comptabilite/pdf", None,
     "Mets ici les PDF déjà présents dans ta comptabilité.\n"),
    ("entrees/05_mes_corrections", "Mes corrections",
     "Le fichier mes_corrections.xlsx est créé au premier lancement. Tu le modifies pour corriger l'outil :\n\n"
     "- Feuille partenaires : un mot du libellé bancaire et le nom de partenaire à utiliser.\n"
     "- Feuille transactions : pour un id de transaction, le partenaire, le PDF à lier, une explication ou un statut forcé.\n\n"
     "Tes corrections passent toujours avant le rapprochement automatique.\n"),
    ("entrees/06_societe", "Société (brevets, projets, revenus)",
     "Dépose ici ton classeur des brevets (liste des brevets et onglets de coûts, tel que tu le tiens déjà).\n"
     "Reconsigliere reconnaît les colonnes ID, Title/Titre, Patent number, Filing date, Approved date, Abandon date,\n"
     "Patent owner, puis pour les coûts : Brevet, Classification (Capitalisable/Charge), Montant HT CHF, Date facture.\n\n"
     "Le classeur societe.xlsx est créé au premier lancement : tiens-y les onglets Projets, Revenus et Journal.\n"
     "L'onglet Société de la fenêtre et la page sorties/societe.html montrent l'état de la société.\n"),
    ("entrees/06_societe/imports", None,
     "Fichiers normalisés par exercice, un sous-dossier par année (imports/2024, imports/2025…).\n"
     "Chaque classeur peut contenir les onglets PlanComptable (code, nom, type) et GrandLivre\n"
     "(date, compte, libelle_compte, piece, partenaire, libelle, debit, credit).\n"
     "« Construire depuis les fichiers » et « Suggestions depuis les fichiers » les lisent.\n\n"
     "Le dossier exercices, à côté, contient les référentiels versionnés : ne le modifie pas à la main.\n"),
    ("entrees/07_documents", "Documents à importer",
     "Dépose ici les documents comptables à transformer en tableaux : bilan, compte de résultat,\n"
     "grand livre, plan comptable, annexe, en PDF, photo ou Excel. Un même PDF peut tout contenir.\n"
     "Le bouton « Importer les documents » les classe page par page et écrit un classeur par document\n"
     "dans entrees/06_societe/imports/AAAA (AAAA = exercice) et une page lisible dans sorties/imports.\n"),
    ("entrees/08_salaires", "Salaires (classeurs de paie)",
     "Dépose ici ton classeur de paie de l'exercice (forme du classeur 2025 : onglets EMPLOYES, ANNEE, PAYé,\n"
     "Bank Transactions AAAA). L'exercice est lu dans la cellule B1 de l'onglet ANNEE.\n"
     "L'onglet Salaires de la fenêtre le lit et écrit une fiche par exercice dans le sous-dossier fiches,\n"
     "puis l'Excel de réconciliation dans sorties/salaires.\n"),
    ("entrees/08_salaires/fiches", None,
     "Une fiche par exercice (fiche_salaires_AAAA.xlsx) : le net dû par employé et chaque virement avec\n"
     "son exercice et sa part de salaire. Tu peux corriger les colonnes exercice, part_salaire, imputation, net_du\n"
     "et remplir preuve : tes corrections sont gardées quand le classeur de paie est relu.\n"
     "Onglet points : tes propres points à vérifier, repris dans l'Excel de réconciliation.\n"),
    ("entrees/09_banques", None,
     "Ne dépose rien ici à la main : utilise « Ajouter un relevé » dans l'onglet Banques.\n"
     "Un dossier par compte puis par année : releves (copie des fichiers de la banque), officiel.csv (liste officielle,\n"
     "à ne pas ouvrir dans Excel puis enregistrer : cela abîme les montants), journal (corrections, une par fichier).\n"
     "L'Excel à utiliser est celui de sorties/banques.\n"),
    ("entrees/10_impot_source", None,
     "Un tableau par année (impot_source_AAAA.xlsx) : par employé et par mois, PBI, PNR, IS, barème et Cor.\n"
     "Envoie à Claude l'image du tableau de l'année : les chiffres sont déposés ici, puis l'onglet Impôt à la source les montre.\n"),
    ("entrees/11_verifications", None,
     "Ne modifie rien ici à la main : c'est l'historique des pages vérifiées.\n"
     "Un dossier par page. Chaque fichier est une vérification (avec la copie complète de la page), une révocation ou un refus.\n"
     "Tout se fait dans la fenêtre, avec « Vérifier et verrouiller », « Déverrouiller » et « Journal de la page ».\n"),
    ("entrees/12_assurances", None,
     "Ne modifie rien ici à la main : utilise Salaires, puis Assurances, dans la fenêtre.\n"
     "Un dossier par année, avec les taux de chaque assurance. Les PDF des caisses sont dans le sous-dossier documents.\n"),
    ("entrees/13_employes", None,
     "Ne modifie rien ici à la main : utilise l'onglet Données de l'employé.\n"
     "Un fichier par employé, avec ses contrats, l'impôt à la source, sa famille et ses primes. Les PDF sont dans le sous-dossier documents.\n"),
    ("entrees/15_notes", None,
     "Ne modifie rien ici à la main : utilise le bouton Notes de la fenêtre.\n"
     "Un fichier par note, avec ses textes d'avant. Une note effacée garde son fichier.\n"),
    ("entrees/14_fiches_odoo", None,
     "Les fiches de salaire sorties d'Odoo : un dossier par année. Salaires, 4. Fiches et payé lit les montants ici.\n"
     "- Le relevé Excel de toutes les fiches, avec un onglet par mois, directement dans le dossier de l'année.\n"
     "- Ou les PDF : un dossier par employé, et une fiche par fichier. Le nom du fichier est le mois de la fiche\n"
     "  (2026-03.pdf ; une deuxième fiche du même mois : 2026-03_2.pdf).\n"
     "Pour un mois présent dans les deux, le relevé Excel compte.\n"),
    ("sorties", "Résultats",
     "Recréé à chaque lancement : reconciliation.xlsx, reconciliation.html, pdf_renommes et a_comptabiliser.\n"
     "societe.html est recréé par le bouton « Tableau de bord » de l'onglet Société.\n"),
]

EXTENSIONS_UTILES = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".xlsx", ".xlsm", ".xls", ".csv"}


# ---------------------------------------------------------------- dossier de travail

def resoudre(choix: Path) -> Path:
    """Le dossier choisi par l'utilisateur devient le dossier de travail s'il en est déjà un
    (il contient entrees) ou s'il s'appelle Reconsigliere. Sinon on crée Reconsigliere dedans."""
    choix = Path(choix).expanduser().resolve()
    if (choix / "entrees").is_dir() or choix.name.lower() == NOM_PAR_DEFAUT.lower():
        return choix
    return choix / NOM_PAR_DEFAUT


def est_installe(racine: Path) -> bool:
    return all((Path(racine) / rel).is_dir() for rel, _, _ in DOSSIERS)


def creer_dossiers(racine: Path) -> list[Path]:
    """Crée les dossiers manquants et leur LISEZMOI. Ne touche jamais aux fichiers existants."""
    crees = []
    for rel, _, texte in DOSSIERS:
        dossier = Path(racine) / rel
        if not dossier.exists():
            crees.append(dossier)
        dossier.mkdir(parents=True, exist_ok=True)
        lisezmoi = dossier / "LISEZMOI.md"
        if not lisezmoi.exists():
            lisezmoi.write_text(f"# {dossier.name}\n\n{texte}", encoding="utf-8")
    return crees


def compter_fichiers(dossier: Path) -> int:
    if not dossier.exists():
        return 0
    return sum(1 for p in dossier.rglob("*")
               if p.is_file() and p.suffix.lower() in EXTENSIONS_UTILES and not p.name.startswith("~$"))


# ---------------------------------------------------------------- mémorisation

def _fichier_reglages() -> Path:
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / NOM_PAR_DEFAUT / "reglages.json"


def lire_reglages() -> dict:
    try:
        donnees = json.loads(_fichier_reglages().read_text(encoding="utf-8"))
        return donnees if isinstance(donnees, dict) else {}
    except (OSError, ValueError):
        return {}


def ecrire_reglage(cle: str, valeur) -> None:
    """Change un réglage sans effacer les autres (dossier, clé API, modèle IA…)."""
    donnees = lire_reglages()
    donnees[cle] = valeur
    fichier = _fichier_reglages()
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")


def dossier_memorise() -> Path | None:
    chemin = Path(lire_reglages().get("dossier_travail", "") or "")
    return chemin if str(chemin) not in ("", ".") else None


def memoriser(racine: Path) -> None:
    ecrire_reglage("dossier_travail", str(racine))


def dossier_propose() -> Path:
    """Reconsigliere dans le OneDrive de l'entreprise s'il est sur ce PC, sinon dans Documents."""
    onedrive = nuage.dossier_onedrive()
    if onedrive:
        return onedrive / NOM_PAR_DEFAUT
    documents = Path.home() / "Documents"
    return (documents if documents.is_dir() else Path.home()) / NOM_PAR_DEFAUT


def passage_propose(actuel: Path) -> Path | None:
    """Le dossier OneDrive à proposer à la place du dossier actuel, ou None (déjà dessus, pas de OneDrive, refusé)."""
    onedrive = nuage.dossier_onedrive()
    if onedrive is None or nuage.est_dans(actuel, onedrive) or lire_reglages().get("onedrive_refuse"):
        return None
    return onedrive / NOM_PAR_DEFAUT


def refuser_passage() -> None:
    ecrire_reglage("onedrive_refuse", True)


# ---------------------------------------------------------------- ouverture

def ouvrir(chemin: Path) -> None:
    """Ouvre un dossier dans l'explorateur ou un fichier avec son programme habituel."""
    chemin = str(chemin)
    if sys.platform.startswith("win"):
        os.startfile(chemin)  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", chemin])
    else:
        subprocess.Popen(["xdg-open", chemin], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
