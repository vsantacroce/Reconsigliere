"""Une preuve par lien des contrats : on change la source, et la page qui l'utilise doit changer.

C'est ce qui montre qu'aucune valeur n'est écrite en dur : si un taux passe à 5, tout ce qui en dépend bouge. Un lien ajouté dans
src/reconsigliere/contrats.py sans @preuve("source", "page", …) ici fait échouer « python outils/contrats.py --verifier ».
Données fictives.
"""

import csv
import sys
import tempfile
import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import assurances_fictives  # noqa: E402
import banques_fictives  # noqa: E402
import fiches_odoo_fictives  # noqa: E402
import paie_fictive  # noqa: E402
import releves_fictifs  # noqa: E402
from employes_fictifs import ajouter, contrat, verifier  # noqa: E402
from pdf_fictif import ecrire_pdf  # noqa: E402
from reconsigliere import (__main__, assurances, chaine, config, corrections, employes, exercices, impot_source, installation, resultats,  # noqa: E402
                           salaires, societe, verification)
from reconsigliere.banques import journal, officiel  # noqa: E402
from reconsigliere.importation import pipeline  # noqa: E402
from reconsigliere.salaires import bruts, fiche, lectures  # noqa: E402
from test_exercices import import_normalise  # noqa: E402
from test_societe import classeur_brevets  # noqa: E402


def preuve(source: str, *pages: str):
    """Les liens que ce test prouve. Lu par outils/contrats.py."""
    def marquer(f):
        f.preuve = (source, pages)
        return f
    return marquer


class Preuves(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        self.recus = Path(tmp.name) / "recus"
        self.recus.mkdir()
        config.definir_racine(Path(tmp.name) / "travail")
        installation.creer_dossiers(config.RACINE)
        self.source, self.pages = getattr(self, self._testMethodName).preuve

    def contenu(self, page):
        lu = exercices.lire(self.annee) if page == "annee" else chaine.pages_du_jour(page, self.annee)
        self.assertTrue(lu and all(lu.values()) or page == "annee", f"{page} est vide : la preuve ne prouve rien")
        return lu

    @contextmanager
    def change(self):
        """Tout ce qui est fait dans ce bloc ne touche que la source ; chaque page annoncée doit changer."""
        avant = {p: self.contenu(p) for p in self.pages}
        yield
        for p in self.pages:
            self.assertFalse(self.contenu(p) == avant[p], f"{self.source} a changé, {p} n'a pas suivi")


class TestSalaires(Preuves):
    annee = 2025

    def setUp(self):
        super().setUp()
        heures = (datetime(2026, 1, 1) + timedelta(minutes=n) for n in range(100))   # deux lectures ne tombent jamais la même seconde
        horloge = mock.patch.object(salaires, "datetime", mock.Mock(now=lambda: next(heures)))
        horloge.start()
        self.addCleanup(horloge.stop)

    def paie(self, verse=None, **cas):
        f = config.DOSSIER_SALAIRES / "paie_2025.xlsx"
        paie_fictive.creer_classeur_paie(f, verse=verse)
        paie_fictive.ajouter_etapes(f, **cas)
        return f

    def cellule(self, f, onglet, trouver, colonne, valeur):
        """Change une cellule de la première ligne dont une case vaut `trouver`."""
        wb = openpyxl.load_workbook(f)
        ligne = next(r for r in wb[onglet].iter_rows() if any(c.value == trouver for c in r))
        ligne[colonne].value = valeur
        wb.save(f)

    def fiche(self, feuille, colonne, valeur, ligne=2):
        f = fiche.chemin_fiche(2025)
        wb = openpyxl.load_workbook(f)
        entete = [c.value for c in wb[feuille][1]]
        wb[feuille].cell(ligne, entete.index(colonne) + 1, valeur)
        wb.save(f)

    @preuve("ext/paie", "salaires/odoo", "salaires/calcul", "salaires/reconciliation", "salaires/points",
            "salaires/historique", "salaires/fiduciaire")
    def test_classeur_de_paie(self):
        self.paie(facteur=1.05)          # l'historique ne montre que des changements : il en faut un premier
        salaires.lire_documents(2025)
        self.paie()
        salaires.lire_documents(2025)
        with self.change():
            f = self.paie(facteur=1.1)
            self.cellule(f, "ANNEE", "Durand Alice", 49, 1234.0)
            salaires.lire_documents(2025)

    @preuve("ext/fiches_odoo", "salaires/odoo")
    def test_les_fiches_odoo(self):
        fiches_odoo_fictives.deposer("Durand Alice", 2025, 1)
        with self.change():
            fiches_odoo_fictives.deposer("Durand Alice", 2025, 2)
        with self.change():
            fiches_odoo_fictives.deposer_releve(2025, [("Mars", "Alice Durand", 1, fiches_odoo_fictives.fiche_du_releve())])

    @preuve("ext/paie", "salaires/payes")
    def test_virement_du_classeur_de_paie(self):
        self.paie()
        salaires.lire_documents(2025)
        with self.change():
            self.cellule(self.paie(), "Bank Transactions 2025", "BNK/2025/00010", 3, 4000.0)
            salaires.lire_documents(2025)

    @preuve("ext/paie", "salaires/calcul")
    def test_les_bruts_entrent_dans_le_calcul_fait_avec_les_taux_verifies(self):
        self.paie()
        assurances_fictives.verifier(2025)
        salaires.lire_documents(2025)
        with self.change():
            self.paie(facteur=1.1)
            salaires.lire_documents(2025)

    @preuve("ext/paie", "salaires/assurances")
    def test_taux_proposes_par_le_classeur(self):
        def reprendre():
            assurances_fictives.verifier(2025, sauf=tuple(assurances.ASSURANCES))
            series = assurances.proposer("avs", 2025, lectures.derniere(2025))
            series[0]["valeurs"] = {c: 1.0 if v is None else v for c, v in series[0]["valeurs"].items()}
            assurances.enregistrer("avs", 2025, series)
        f = self.paie()
        salaires.lire_documents(2025)
        reprendre()
        with self.change():
            wb = openpyxl.load_workbook(f)
            for ligne in wb["TAUX"].iter_rows(min_row=6):
                if ligne[1].value == "AVS SAL":
                    for c in ligne[4:16]:
                        c.value = 0.05
            wb.save(f)
            salaires.lire_documents(2025)
            reprendre()

    @preuve("ext/polices", "salaires/assurances")
    def test_taux_lu_sur_la_police(self):
        assurances_fictives.verifier(2025, sauf=tuple(assurances.ASSURANCES))
        with self.change():
            assurances.enregistrer("laa", 2025, [{"des": 1, "valeurs": {**assurances_fictives.TAUX["laa"], "AANP SAL": 5.0}}])

    @preuve("salaires/assurances", "salaires/calcul")
    def test_un_taux_a_5_est_repris(self):
        self.taux_a_5()

    @preuve("salaires/calcul", "salaires/reconciliation", "salaires/points", "salaires/fiduciaire")
    def test_le_calcul_va_dans_la_reconciliation_et_l_excel_fiduciaire(self):
        self.taux_a_5()

    def taux_a_5(self):
        self.paie()
        assurances_fictives.verifier(2025)
        salaires.lire_documents(2025)
        with self.change():
            verification.revoquer(assurances.page("laa", 2025))
            taux = {**assurances_fictives.TAUX["laa"], "AANP SAL": 5.0}
            self.reverifier("laa", taux)
            salaires.lire_documents(2025)

    def reverifier(self, cle, taux):
        assurances.enregistrer(cle, 2025, [{"des": 1, "valeurs": taux}])
        verification.verifier(assurances.page(cle, 2025), assurances.lire(cle, 2025))

    def pages_du_calcul(self, salaire=60000.0, impot=400):
        """Ce que V vérifierait avant le calcul : l'employé, 1. Employés et 3. Impôt à la source."""
        vide = [None] * 12
        cle = ajouter("Durand Alice", 2025, contrat("2025-01-01", salaire))
        verification.verifier(bruts.page(cle, 2025), bruts.du_jour(2025)[cle])
        impot_source.ecrire(2025, [{"nom": "Durand Alice", "PBI": vide, "PNR": vide, "IS": [impot] * 12, "Barème": vide, "Cor": vide, "annee": {}}])
        verification.verifier("impot_source/2025", impot_source.contenu(2025))
        return cle

    @preuve("salaires/employes", "salaires/calcul")
    def test_les_salaires_des_contrats_entrent_dans_le_calcul(self):
        self.paie()
        assurances_fictives.verifier(2025)
        salaires.lire_documents(2025)
        cle = self.pages_du_calcul()
        with self.change():
            for page in (bruts.page(cle, 2025), employes.page(cle, 2025)):
                verification.revoquer(page)
            employes.enregistrer(cle, 2025, {**employes.lignes_de(employes.lire(cle), 2025), "contrats": [contrat("2025-01-01", 72000)]})
            verifier(cle, 2025)
            verification.verifier(bruts.page(cle, 2025), bruts.du_jour(2025)[cle])

    @preuve("impot_source", "salaires/calcul")
    def test_l_impot_entre_dans_le_calcul(self):
        self.paie()
        assurances_fictives.verifier(2025)
        salaires.lire_documents(2025)
        self.pages_du_calcul()
        with self.change():
            verification.revoquer("impot_source/2025")
            vide = [None] * 12
            impot_source.ecrire(2025, [{"nom": "Durand Alice", "PBI": vide, "PNR": vide, "IS": [500] * 12, "Barème": vide, "Cor": vide, "annee": {}}])
            verification.verifier("impot_source/2025", impot_source.contenu(2025))

    @preuve("banques", "salaires/payes")
    def test_les_virements_de_la_banque(self):
        self.paie()
        salaires.lire_documents(2025)
        with self.change():
            banques_fictives.deposer(self.recus, sauf=("BNK/2025/00010",))

    @preuve("salaires/odoo", "salaires/reconciliation", "salaires/points")
    def test_net_odoo(self):
        self.paie()
        salaires.lire_documents(2025)
        with self.change():
            self.paie(odoo={"Meier Bruno": 77.0})
            salaires.lire_documents(2025)

    @preuve("ext/fiche", "salaires/payes", "salaires/reconciliation", "salaires/points", "salaires/fiduciaire")
    def test_correction_d_un_virement(self):
        self.payes_changent()

    @preuve("salaires/payes", "salaires/reconciliation", "salaires/points", "salaires/fiduciaire")
    def test_paye_par_employe(self):
        self.payes_changent()

    def payes_changent(self):
        self.paie()
        salaires.lire_documents(2025)
        with self.change():
            self.fiche("virements", "part_salaire", 1.0, ligne=4)


class TestBanquesEtImpot(Preuves):
    annee = 2025

    @preuve("ext/releves", "releve_bancaire")
    def test_releve(self):
        self.releve_change()

    @preuve("releve_bancaire", "banques")
    def test_releve_dans_le_travail(self):
        self.releve_change()

    def releve_change(self):
        lignes = releves_fictifs.LIGNES_ZKB
        officiel.importer(releves_fictifs.zkb(self.recus / "a.csv", lignes[1:]))
        with self.change():
            officiel.importer(releves_fictifs.zkb(self.recus / "b.csv", lignes))

    @preuve("ext/dictees", "banques")
    def test_correction_dictee(self):
        officiel.importer(releves_fictifs.zkb(self.recus / "a.csv"))
        with self.change():
            journal.ecrire("ZKB-CHF", 2025, [{"numero": "4.1", "champ": "partenaire", "ancienne": "", "nouvelle": "Alice",
                                              "etat": "validé", "motif": "demandé"}], "V", "corrige")

    @preuve("ext/impot", "impot_source")
    def test_tableau_de_l_impot(self):
        def tableau(impot):
            vide = [None] * 12
            impot_source.ecrire(2025, [{"nom": "Employé A", "PBI": [5000] * 12, "PNR": vide, "IS": [impot] * 12, "Barème": ["A0N"] * 12,
                                        "Cor": vide, "annee": {"PBI": 60000, "PNR": 0, "IS": impot * 12, "Cor": 0}}])
        tableau(400)
        with self.change():
            tableau(500)

    @preuve("ext/contrats", "employes")
    def test_contrat_de_travail(self):
        cle = ajouter("Employé A", 2025, contrat("2025-01-01"), verifie=False)
        with self.change():
            employes.enregistrer(cle, 2025, {**employes.lignes_de(employes.lire(cle), 2025), "contrats": [contrat("2025-01-01", 72000)]})

    @preuve("ext/contrats", "employes")
    def test_choix_du_contrat_d_un_mois(self):
        cle = ajouter("Employé A", 2025, contrat("2025-01-01"), contrat("2025-07-01", 72000), verifie=False)
        with self.change():
            employes.enregistrer(cle, 2025, {**employes.lignes_de(employes.lire(cle), 2025), "choix": {"3": "2025-07-01"}})

    @preuve("employes", "salaires/employes")
    def test_bruts_des_contrats(self):
        cle = ajouter("Employé A", 2025, contrat("2025-01-01"), verifie=False)
        with self.change():
            employes.enregistrer(cle, 2025, {**employes.lignes_de(employes.lire(cle), 2025), "contrats": [contrat("2025-01-01", 72000)]})

    @preuve("employes", "controle_canton")
    def test_le_contrat_change_le_controle(self):
        impot_source.ecrire(2025, [self.declare(5000)])
        cle = ajouter("Employé A", 2025, contrat("2025-01-01"), verifie=False)
        with self.change():
            employes.enregistrer(cle, 2025, {**employes.lignes_de(employes.lire(cle), 2025), "contrats": [contrat("2025-01-01", 72000)]})

    @preuve("impot_source", "controle_canton")
    def test_le_canton_change_le_controle(self):
        impot_source.ecrire(2025, [self.declare(5000)])
        ajouter("Employé A", 2025, contrat("2025-01-01"))
        with self.change():
            impot_source.ecrire(2025, [self.declare(6000)])

    @preuve("controle_canton", "salaires/calcul")
    def test_un_ecart_bloque_le_calcul(self):
        """Aucun montant ne passe : c'est la vérification du calcul qui change."""
        ajouter("Employé A", 2025, contrat("2025-01-01"))
        impot_source.ecrire(2025, [self.declare(5000)])
        self.assertFalse([x for x in chaine.a_verifier_avant("salaires/calcul/2025") if "écart" in x])
        impot_source.ecrire(2025, [self.declare(6000)])
        self.assertEqual(len([x for x in chaine.a_verifier_avant("salaires/calcul/2025") if "écart" in x]), 1)

    @staticmethod
    def declare(salaire):
        return {"nom": "Employé A", "PBI": [salaire] * 12, **{r: [None] * 12 for r in ("PNR", "IS", "Barème", "Cor")}, "annee": {}}

    @preuve("employes", "impot_source")
    def test_salaire_du_contrat(self):
        """Le contrat est comparé, sans entrer dans les chiffres de la page : c'est la comparaison qui change."""
        impot_source.ecrire(2025, [{"nom": "Employé A", "PBI": [5000] * 12, **{r: [None] * 12 for r in ("PNR", "IS", "Barème", "Cor")}, "annee": {}}])
        cle = ajouter("Employé A", 2025, contrat("2025-01-01"))
        avant = self.contenu("impot_source")
        etats = lambda: set(impot_source.etats(impot_source.comparer(impot_source.contenu(2025))["controle"][0], 12))
        self.assertEqual(etats(), {impot_source.EGAL})
        verification.revoquer(employes.page(cle, 2025))
        employes.enregistrer(cle, 2025, {**employes.lignes_de(employes.lire(cle), 2025), "contrats": [contrat("2025-01-01", 72000)]})
        verifier(cle, 2025)
        self.assertEqual(etats(), {impot_source.ECART})
        self.assertEqual(self.contenu("impot_source"), avant)


class TestDocuments(Preuves):
    annee = 2024
    PAGES = {"plan": ["Plan comptable exercice 2024", "Code Nom Type", "1000 Caisse Actifs circulants", "{} Banque Banque et espèces",
                      "2000 Créanciers Payable"],
             "bilan": ["Bilan au 31.12.2024", "Actifs", "Actifs circulants", "1020 Banque {} 10'000.00", "Total des actifs {} 10'000.00",
                       "Passifs", "Capital-actions 100'000.00", "Total des passifs {} 10'000.00"],
             "pnl": ["Compte de résultat 2024", "Produits", "3200 Ventes {}", "Charges", "6000 Loyer -12'000.00",
                     "Résultat de l'exercice 38'000.00"],
             "gl": ["Grand livre du 01.01.2024 au 31.12.2024", "Date Compte Pièce Libellé Débit Crédit Solde", "1020 Banque",
                    "05.01.2024 BILL/2024/01/0001 Fournisseur SA Loyer 0.00 {0} -{0}", "6000 Loyers",
                    "05.01.2024 BILL/2024/01/0001 Fournisseur SA Loyer {0} 0.00 {0}"],
             "annexe": ["Annexe aux comptes annuels 2024", "1. Principes comptables",
                        "Les présents comptes ont été établis selon le droit suisse (art. 957 ss CO), version {}."],
             "autre": ["Madame, Monsieur, nous vous remercions de votre confiance.",
                       "Veuillez trouver ci-joint les documents demandés pour votre dossier numéro {}."]}

    def importer(self, *valeurs):
        ecrire_pdf(config.RACINE / "entrees" / "07_documents" / "comptes 2024.pdf",
                   [[x.format(v) for x in page] for page, v in zip(self.PAGES.values(), valeurs)])
        pipeline.importer_dossier(config.RACINE, cle=None, ocr=lambda c, n: "", log=lambda *_: None)

    @preuve("ext/documents", "documents/plan_comptable", "documents/bilan", "documents/compte_resultat", "documents/grand_livre",
            "documents/annexe", "documents/autre")
    def test_document_importe(self):
        self.importer("1020", "12'500.00", "50'000.00", "1'200.00", "A", "1")
        with self.change():
            self.importer("1021", "12'600.00", "51'000.00", "1'300.00", "B", "2")

    @preuve("ext/documents", "documents/ensemble")
    def test_nouveau_document(self):
        self.importer("1020", "12'500.00", "50'000.00", "1'200.00", "A", "1")
        with self.change():
            ecrire_pdf(config.RACINE / "entrees" / "07_documents" / "plan.pdf", [[x.format("1030") for x in self.PAGES["plan"]]])
            pipeline.importer_dossier(config.RACINE, cle=None, ocr=lambda c, n: "", log=lambda *_: None)


class TestSociete(Preuves):
    annee = 2024

    def setUp(self):
        super().setUp()
        self.f_import = exercices.dossier_imports(2024) / "export.xlsx"

    def construire(self):
        exercices.construire(2024)

    def importe(self, onglet, colonne, ancienne, nouvelle):
        """Change une valeur d'un document importé, puis reconstruit l'année."""
        wb = openpyxl.load_workbook(self.f_import)
        for ligne in wb[onglet].iter_rows(min_row=2):
            if ligne[colonne].value == ancienne:
                ligne[colonne].value = nouvelle
        wb.save(self.f_import)
        self.construire()

    @preuve("documents/plan_comptable", "plan", "partenaires")
    def test_plan_du_document(self):
        import_normalise(self.f_import, 2024)
        self.construire()
        with self.change():
            self.importe("PlanComptable", 1, "Téléphone et internet", "Télécommunications")

    @preuve("documents/grand_livre", "plan", "partenaires")
    def test_grand_livre_du_document(self):
        import_normalise(self.f_import, 2024)
        self.construire()
        with self.change():
            self.importe("GrandLivre", 1, "6510", "6511")

    def demandes(self):
        import_normalise(self.f_import, 2024)
        self.construire()
        with self.change():
            exercices.demander_changement(2024, "modification", "PlanComptable", "6510", {"nom": "Télécom"}, "essai")
            exercices.demander_changement(2024, "modification", "Partenaires", "Telco SA", {"compte": "6570"}, "essai")

    @preuve("ext/demandes", "plan", "partenaires")
    def test_demande_de_modification(self):
        self.demandes()

    @preuve("plan", "annee")
    def test_plan_dans_l_annee(self):
        self.liste_de_l_annee("PlanComptable", "6510", {"nom": "Télécom"})

    @preuve("partenaires", "annee")
    def test_partenaires_dans_l_annee(self):
        self.liste_de_l_annee("Partenaires", "Telco SA", {"compte": "6570"})

    def liste_de_l_annee(self, liste, cle, valeurs):
        import_normalise(self.f_import, 2024)
        self.construire()
        avant = exercices.lire(2024)[liste]
        with self.change():
            exercices.demander_changement(2024, "modification", liste, cle, valeurs, "essai")
        self.assertNotEqual(exercices.lire(2024)[liste], avant)

    def brevets(self):
        f = societe.dossier_societe() / "brevets.xlsx"
        classeur_brevets(f)
        self.construire()
        avant = exercices.lire(2024)["Brevets"]
        with self.change():
            wb = openpyxl.load_workbook(f)
            wb["IP"]["B2"] = "Filtre renommé"
            wb["IP"]["C2"] = "WO2020/000009A1"
            wb.save(f)
            self.construire()
        self.assertNotEqual(exercices.lire(2024)["Brevets"], avant)

    @preuve("ext/brevets", "brevets")
    def test_classeur_des_brevets(self):
        self.brevets()

    @preuve("brevets", "annee")
    def test_brevets_dans_l_annee(self):
        self.brevets()

    def ajouter(self, feuille, ligne, liste):
        f = societe.creer_modele_si_absent()

        def remplir(texte):
            wb = openpyxl.load_workbook(f)
            wb[feuille].append([texte, *ligne])
            wb.save(f)
            self.construire()
        remplir("Premier")
        avant = exercices.lire(2024)[liste]
        with self.change():
            remplir("Second")
        self.assertNotEqual(exercices.lire(2024)[liste], avant)

    PROJET = ["oui", "FAM01", None, None, "En cours", 5000, None]
    REVENU = ["Client", "Licence", "C1", None, "31.12.2025", 2000, "3400", "Actif", None]

    @preuve("ext/societe", "projets")
    def test_projets(self):
        self.ajouter("Projets", self.PROJET, "Projets")

    @preuve("projets", "annee")
    def test_projets_dans_l_annee(self):
        self.ajouter("Projets", self.PROJET, "Projets")

    @preuve("ext/societe", "revenus")
    def test_revenus(self):
        self.ajouter("Revenus", self.REVENU, "Revenus")

    @preuve("revenus", "annee")
    def test_revenus_dans_l_annee(self):
        self.ajouter("Revenus", self.REVENU, "Revenus")


class TestReconciliation(Preuves):
    annee = 2024
    ACHAT = ("15.03.2024", -80.0, "Telco SA")

    def setUp(self):
        super().setUp()
        import_normalise(exercices.dossier_imports(2024) / "export.xlsx", 2024)
        exercices.construire(2024)

    def releve(self, *lignes, dossier=None):
        with open((dossier or config.DOSSIER_TRANSACTIONS) / "releve.csv", "w", newline="", encoding="utf-8") as f:
            csv.writer(f, delimiter=";").writerows([["Date", "Montant", "Libellé"], *lignes])

    def lancer(self):
        __main__.main(log=lambda *_: None)

    def corriger(self, compte):
        """Trois corrections identiques : assez pour une règle apprise."""
        wb = openpyxl.load_workbook(config.FICHIER_CORRECTIONS)
        ws = wb["transactions"]
        entete = [c.value for c in ws[1]]
        ws.delete_rows(2, ws.max_row)
        tableau = resultats.lire()["tableaux"][0]
        colonnes = [t for t, _g in tableau["colonnes"]]
        for l in tableau["lignes"][:config.SEUIL_REGLE]:
            valeurs = {"id_transaction": l[colonnes.index("id_transaction")], "partenaire": "Telco SA", "compte": compte}
            ws.append([valeurs.get(c, "") for c in entete])
        wb.save(config.FICHIER_CORRECTIONS)

    def trois_achats(self, compte="6570"):
        self.releve(*[(f"15.0{m}.2024", -80.0 - m, "Telco SA") for m in range(1, 5)])
        self.lancer()
        self.corriger(compte)
        self.lancer()

    @preuve("ext/transactions", "reconciliation")
    def test_transactions(self):
        self.releve(self.ACHAT)
        self.lancer()
        with self.change():
            self.releve(self.ACHAT, ("16.03.2024", -12.0, "Autre"))
            self.lancer()

    @preuve("ext/factures", "reconciliation")
    def test_factures(self):
        self.releve(self.ACHAT)
        self.lancer()
        with self.change():
            ecrire_pdf(config.DOSSIER_FACTURES / "facture.pdf", [["Telco SA", "Facture du 15.03.2024", "Total CHF 80.00"]])
            self.lancer()

    @preuve("ext/comptabilisees", "reconciliation")
    def test_pieces_deja_comptabilisees(self):
        self.releve(self.ACHAT)
        self.lancer()
        with self.change():
            self.releve(self.ACHAT, dossier=config.DOSSIER_COMPTABILITE)
            self.lancer()

    @preuve("ext/corrections", "reconciliation", "apprentissage")
    def test_mes_corrections(self):
        self.trois_achats()
        with self.change():
            self.corriger("6510")
            self.lancer()

    @preuve("ext/corrections", "reconciliation", "apprentissage")
    def test_regle_annulee(self):
        self.trois_achats()
        with self.change():
            corrections.annuler_regle("Telco SA", "6570")
            self.lancer()

    @preuve("reconciliation", "apprentissage")
    def test_les_transactions_font_les_regles(self):
        self.trois_achats()
        with self.change():
            self.releve(*[(f"15.0{m}.2024", -80.0 - m, "Telco SA") for m in range(1, 3)])
            self.lancer()

    @preuve("plan", "reconciliation")
    def test_nom_du_compte(self):
        self.trois_achats()
        with self.change():
            exercices.demander_changement(2024, "modification", "PlanComptable", "6570", {"nom": "Matériel"}, "essai")
            self.lancer()

    @preuve("plan", "apprentissage")
    def test_compte_absent_du_plan(self):
        self.trois_achats()
        with self.change():
            exercices.demander_changement(2024, "retrait", "PlanComptable", "6570", motif="essai")
            self.lancer()

    @preuve("partenaires", "reconciliation", "apprentissage")
    def test_compte_habituel(self):
        self.trois_achats(compte="3200")
        corrections.annuler_regle("Telco SA", "3200")   # sans règle apprise, la quatrième transaction suit le référentiel
        self.lancer()
        with self.change():
            exercices.demander_changement(2024, "modification", "Partenaires", "Telco SA", {"compte": "6570"}, "essai")
            self.lancer()


if __name__ == "__main__":
    unittest.main()
