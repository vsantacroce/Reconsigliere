"""L'état de chaque page dans la chaîne, ce qu'il faut vérifier avant elle, et la place des cases dans l'image (données fictives)."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import assurances_fictives  # noqa: E402
import paie_fictive  # noqa: E402
import releves_fictifs  # noqa: E402
from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import assurances, chaine, config, employes, exercices, impot_source, installation, resultats, salaires, verification  # noqa: E402
from reconsigliere.banques import copie as copie_banques, officiel, releve  # noqa: E402
from reconsigliere.contrats import CONTRATS  # noqa: E402
from reconsigliere.salaires import bruts, copie, fiche  # noqa: E402
from test_exercices import import_normalise  # noqa: E402

ETAPES = ("employes", "paye", "calcul", "reconciliation", "points", "historique", "fiduciaire")


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        self.recus = Path(tmp.name)
        config.definir_racine(Path(tmp.name) / "travail")
        installation.creer_dossiers(config.RACINE)

    def etat(self, cle, annee=2025):
        return chaine.Chaine().etat(cle, annee)

    def statuts(self, *cles, annee=2025):
        return [self.etat(c, annee).statut for c in cles]


class TestSalaires(Base):
    def lire(self, **cas):
        f = config.DOSSIER_SALAIRES / "paie_2025.xlsx"
        paie_fictive.creer_classeur_paie(f)
        paie_fictive.ajouter_etapes(f, **cas)
        salaires.lire_documents(2025)

    def verifier(self, *cles):
        if "employes" in cles:
            ajouter("Durand Alice", 2025, contrat("2025-01-01"))
        for cle in cles:
            if cle == "employes":
                verification.verifier(bruts.page("durand-alice", 2025), bruts.du_jour(2025)["durand-alice"])
            else:
                verification.verifier(copie.page(cle, 2025), salaires.contenus(2025)[cle])

    def test_dossier_vide(self):
        self.assertEqual(self.statuts("salaires/calcul", "salaires/assurances", "ext/paie", "plan", "annee"),
                         [chaine.VIDE, chaine.VIDE, chaine.HORS, chaine.VIDE, chaine.VIDE])
        self.assertEqual(self.etat("salaires/calcul", None).statut, chaine.VIDE)

    def test_du_document_au_bout_de_la_chaine(self):
        self.lire()
        self.assertEqual(self.statuts("salaires/paye", "salaires/calcul", "salaires/reconciliation"),
                         [chaine.A_VERIFIER, chaine.ATTEND, chaine.ATTEND])
        self.assertEqual(self.etat("salaires/reconciliation").attend,
                         ["Salaires 4. Fiches et payé", "Salaires 5. Calcul"])
        self.assertEqual(self.etat("salaires/calcul").attend, ["Salaires 2. Assurances"])
        assurances_fictives.verifier(2025, sauf=("laa",))
        self.assertEqual(self.etat("salaires/calcul").attend, ["Accidents (LAA) (Assurances)"])
        self.assertEqual(self.etat("salaires/assurances").detail, "6 page(s) vérifiée(s) sur 7")
        verification.verifier(assurances.page("laa", 2025), assurances.lire("laa", 2025))
        self.assertEqual(self.statuts("salaires/assurances", "ext/polices", "salaires/calcul", "ext/paie"),
                         [chaine.VERIFIEE, chaine.VERIFIEE, chaine.A_VERIFIER, chaine.HORS])
        self.verifier(*ETAPES)
        self.assertEqual(self.statuts(*(f"salaires/{e}" for e in ETAPES)), [chaine.VERIFIEE] * len(ETAPES))
        self.assertEqual(self.statuts("ext/paie", "ext/fiche"), [chaine.VERIFIEE] * 2)   # tout ce qui les lit est vérifié

    def tout_verifier(self):
        self.lire()
        assurances_fictives.verifier(2025)
        self.verifier(*ETAPES)

    def test_un_taux_revoque_se_voit_jusqu_au_bout(self):
        self.tout_verifier()
        verification.revoquer(assurances.page("ac", 2025))
        calcul, fin = self.etat("salaires/calcul"), self.etat("salaires/reconciliation")
        self.assertEqual((calcul.statut, fin.statut), (chaine.A_REVOIR, chaine.A_REVOIR))
        self.assertIn("Salaires 5. Calcul", " ".join(fin.attend))
        self.assertEqual(self.etat("salaires/paye").statut, chaine.VERIFIEE)

    def test_fichier_change_apres_la_verification(self):
        self.tout_verifier()
        wb = openpyxl.load_workbook(fiche.chemin_fiche(2025))
        wb["virements"].cell(4, [c.value for c in wb["virements"][1]].index("part_salaire") + 1, 1.0)
        wb.save(fiche.chemin_fiche(2025))
        self.assertEqual(self.etat("salaires/paye").detail, "ses chiffres ont changé depuis")
        self.assertIn("Salaires 4. Fiches et payé (ses chiffres ont changé depuis)", chaine.a_verifier_avant("salaires/reconciliation/2025"))

    def test_fichier_illisible(self):
        self.lire()
        fiche.chemin_fiche(2025).write_bytes(b"abime")
        e = self.etat("salaires/paye")
        self.assertEqual(e.statut, chaine.A_REVOIR)
        self.assertIn("lecture impossible", e.detail)


class TestAutres(Base):
    def test_banques_un_compte_manquant(self):
        self.assertEqual(self.etat("banques").statut, chaine.VIDE)
        officiel.importer(releves_fictifs.zkb(self.recus / "zkb.csv"))
        officiel.importer(releves_fictifs.revolut(self.recus / "revolut.csv"))
        self.assertEqual(self.statuts("releve_bancaire", "banques"), [chaine.A_VERIFIER, chaine.ATTEND])
        comptes = [c for c, annees in copie_banques.comptes().items() if 2025 in annees]
        self.assertGreater(len(comptes), 1)
        for compte in comptes:
            releve.verrouiller(compte, 2025, 12, releve.mois(compte, 2025))
        self.assertEqual(self.etat("releve_bancaire").statut, chaine.VERIFIEE)
        for i, compte in enumerate(comptes):
            self.assertEqual(self.etat("banques").detail, f"{i} page(s) vérifiée(s) sur {len(comptes)}")
            verification.verifier(officiel.page(compte, 2025), copie_banques.relire(compte, 2025))
        self.assertEqual(self.statuts("releve_bancaire", "banques", "ext/releves", "ext/dictees"), [chaine.VERIFIEE] * 4)

    def test_impot_revoque(self):
        vide = [None] * 12
        impot_source.ecrire(2025, [{"nom": "Employé A", "PBI": [1] * 12, "PNR": vide, "IS": [1] * 12, "Barème": vide, "Cor": vide,
                                    "annee": {"PBI": 12, "PNR": 0, "IS": 12, "Cor": 0}}])
        self.assertEqual(self.etat("impot_source").statut, chaine.A_VERIFIER)          # une source n'attend aucune autre page
        self.assertEqual(chaine.Chaine().a_verifier_avant("impot_source", 2025), [])
        ajouter("Employé A", 2025, contrat("2025-01-01", 12))
        self.assertEqual(self.statuts("ext/contrats", "employes"), [chaine.VERIFIEE] * 2)
        verification.verifier("impot_source/2025", impot_source.contenu(2025))
        self.assertEqual(self.etat("impot_source").statut, chaine.VERIFIEE)
        verification.revoquer("impot_source/2025")
        self.assertEqual(self.etat("impot_source").statut, chaine.A_VERIFIER)

    def test_l_ecart_avec_le_contrat_bloque_le_calcul_pas_l_impot(self):
        vide, ecart = [None] * 12, "l'écart entre l'impôt à la source et le contrat (Employé A, salaire)"
        impot_source.ecrire(2025, [{"nom": "Employé A", "PBI": [1] * 12, "PNR": vide, "IS": [1] * 12, "Barème": vide, "Cor": vide, "annee": {}}])
        cle = ajouter("Employé A", 2025, contrat("2025-01-01", 24))
        verification.verifier("impot_source/2025", impot_source.contenu(2025))
        self.assertEqual(self.etat("impot_source").statut, chaine.VERIFIEE)
        self.assertIn(ecart, chaine.Chaine().a_verifier_avant("salaires/calcul", 2025))
        verification.revoquer(employes.page(cle, 2025))                                # le contrat corrigé ne touche pas le verrou de l'impôt
        employes.enregistrer(cle, 2025, {**employes.lignes_de(employes.lire(cle), 2025), "contrats": [contrat("2025-01-01", 12)]})
        self.assertEqual(self.etat("impot_source").statut, chaine.VERIFIEE)
        self.assertNotIn(ecart, chaine.Chaine().a_verifier_avant("salaires/calcul", 2025))

    def test_annee_validee_couvre_plan_et_partenaires(self):
        import_normalise(exercices.dossier_imports(2024) / "export.xlsx", 2024)
        exercices.construire(2024)
        self.assertEqual(self.etat("annee", 2024).attend, ["Plan comptable", "Partenaires"])
        exercices.valider(2024)
        self.assertEqual(self.statuts("annee", "plan", "partenaires", annee=2024), [chaine.VERIFIEE] * 3)
        self.assertEqual(self.etat("plan", 2025).statut, chaine.A_VERIFIER)

    def test_la_reconciliation_attend_les_annees_de_ses_transactions(self):
        import_normalise(exercices.dossier_imports(2024) / "export.xlsx", 2024)
        exercices.construire(2024)
        lu = {"tableaux": [{"titre": "Transactions", "colonnes": [["date", "date"]], "lignes": [["2024-03-01"]]}], "phrase": ""}
        with mock.patch.object(resultats, "lire", return_value=lu):
            self.assertEqual(chaine.a_verifier_avant("reconciliation"), ["Plan comptable 2024", "Partenaires 2024"])

    def test_page_vers_contrat(self):
        self.assertEqual(chaine.contrat_de("salaires/calcul/2025"), ("salaires/calcul", 2025))
        self.assertEqual(chaine.contrat_de("assurances/laa/2025"), ("salaires/assurances", 2025))
        self.assertEqual(chaine.contrat_de("banques/ZKB-CHF/2025"), ("banques", 2025))
        self.assertEqual(chaine.contrat_de("brevets"), ("brevets", None))
        with self.assertRaises(KeyError):
            chaine.contrat_de("inconnue/2025")


class TestImage(Base):
    def test_page_au_milieu(self):
        v = chaine.vue("salaires/calcul", 2025)
        colonnes = {c.cle: c.colonne for c in v.cases}
        self.assertEqual(colonnes["salaires/calcul"], 0)
        self.assertEqual((colonnes["salaires/assurances"], colonnes["ext/paie"], colonnes["ext/polices"]), (-1, -1, -2))
        self.assertEqual({c for c, n in colonnes.items() if n > 0}, {"salaires/reconciliation", "salaires/points", "salaires/fiduciaire"})
        self.assertIn(("salaires/assurances", "salaires/calcul"), v.liens)
        self.assertNotIn(("ext/paie", "salaires/reconciliation"), v.liens)   # il passerait sous la page du milieu

    def test_un_document_de_depart_dit_ce_qu_il_contient(self):
        cases = {c.cle: c for c in chaine.vue("salaires/paye", 2025).cases}
        self.assertEqual((cases["ext/fiches_odoo"].etat.statut, cases["ext/fiches_odoo"].note), (chaine.VIDE, ""))
        with mock.patch("reconsigliere.salaires.fiches_odoo.lire", return_value=({"Employé A": [[{"fichier": "2025/releve.xlsx"}] * 2] + [[]] * 11}, [])):
            cases = {c.cle: c for c in chaine.vue("salaires/paye", 2025).cases}
        self.assertEqual((cases["ext/fiches_odoo"].etat.statut, cases["ext/fiches_odoo"].note), (chaine.HORS, "2 fiches, releve.xlsx"))

    def test_aucune_case_sur_une_autre(self):
        for cle in (None, *CONTRATS):
            v = chaine.vue(cle, 2025) if cle else chaine.vue_complete(2025)
            self.assertEqual(len({(c.colonne, c.ligne) for c in v.cases}), len(v.cases), cle)
            self.assertGreaterEqual(min(c.ligne for c in v.cases), 0)

    def test_toute_la_chaine(self):
        v = chaine.vue_complete(2025)
        self.assertEqual({c.cle for c in v.cases}, set(CONTRATS))
        place = {c.cle: c.colonne for c in v.cases}
        self.assertTrue(all(place[s] < place[p] for s, p in v.liens))

    def test_annees(self):
        self.assertEqual(chaine.annees(), [])
        officiel.importer(releves_fictifs.zkb(self.recus / "zkb.csv"))
        self.assertEqual(chaine.annees(), [2025])


if __name__ == "__main__":
    unittest.main()
