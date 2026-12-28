"""Tests du calcul des salaires avec les taux vérifiés (données fictives)."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import assurances_fictives  # noqa: E402
from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import assurances, config, employes, impot_source, salaires, verification  # noqa: E402
from reconsigliere.salaires import bruts, calcul, fiche, lectures  # noqa: E402
from test_salaires_etapes import AvecDossier  # noqa: E402


class AvecCalcul(AvecDossier):
    def lire(self, **cas):
        self.classeur(**cas)
        salaires.lire_documents(2025)

    def ligne(self, code, employe="Durand Alice"):
        lu = calcul.appliquer(2025, lectures.derniere(2025))
        return next(x["mois"] for x in lu["valeurs"]["lignes"]["DEFINITIVE"][employe] if x["code"] == code)


class TestArrondi(unittest.TestCase):
    def test_cinq_centimes_les_plus_proches(self):
        for x, attendu in [(1.024, 1.0), (1.025, 1.05), (1.07, 1.05), (1.075, 1.1), (0.0, 0.0), (-1.03, -1.05)]:
            self.assertEqual(calcul.arrondir(x), attendu, x)


class TestAppliquer(AvecCalcul):
    def test_sans_toutes_les_assurances_le_calcul_du_classeur_reste(self):
        self.lire()
        assurances_fictives.verifier(2025, sauf=("laa",))
        self.assertTrue(calcul.appliquer(2025, lectures.derniere(2025))["calcul"]["fait"])   # remplie, pas encore vérifiée : elle passe
        assurances.chemin("laa", 2025).unlink()
        lu = calcul.appliquer(2025, lectures.derniere(2025))
        self.assertEqual(lu["calcul"]["a_completer"], ["Accidents (LAA)"])
        self.assertEqual(lu["valeurs"], lectures.derniere(2025)["valeurs"])

    def test_calcul_avec_les_taux_verifies(self):
        self.lire()
        assurances_fictives.verifier(2025)
        # brut 11'000, plafond 120'000 par an donc 10'000 par mois
        self.assertEqual(self.ligne("BRUT")[0], 11000.0)
        self.assertEqual(self.ligne("AVS SAL")[0], -583.0)      # 11'000 × (4.35 + 0.70 + 0.25) %
        self.assertEqual(self.ligne("AC SAL")[0], -110.0)       # 10'000 × 1.1 %
        self.assertEqual(self.ligne("AANP SAL")[0], -150.0)     # 10'000 × 1.5 %
        self.assertEqual(self.ligne("FCF SAL")[0], -6.6)
        self.assertEqual(self.ligne("LAAC SAL")[0], 0.0)
        self.assertEqual(self.ligne("LPP SAL")[0], -300.0)
        self.assertEqual(self.ligne("IS SAL")[0], -273.4)
        self.assertEqual(self.ligne("NET")[0], 9577.0)
        self.assertEqual(self.ligne("AF EMP")[0], 275.0)        # 11'000 × 2.5 %, employeur seulement
        self.assertEqual(self.ligne("LAA TOT")[0], 170.0)       # 150 employé + 20 employeur
        self.assertEqual(self.ligne("AVS TOT")[0], 1166.0)

    def test_taux_change_en_cours_d_annee(self):
        self.lire()
        assurances_fictives.verifier(2025, laa=[{"des": 1, "valeurs": {"AANP SAL": 1.5, "AAP EMP": 0.2, "PLAFOND": 120000.0}},
                                                {"des": 3, "valeurs": {"AANP SAL": 1.4, "AAP EMP": 0.2, "PLAFOND": 120000.0}}])
        self.assertEqual(self.ligne("AANP SAL")[:4], [-150.0, -150.0, -140.0, -140.0])

    def test_salaire_de_minime_importance(self):
        self.lire()
        valeurs = {**assurances_fictives.TAUX["avs"], "SEUIL": 12000.0}
        assurances_fictives.verifier(2025, avs=[{"des": 1, "valeurs": valeurs}])
        # Meier Bruno : 2 × 5'700 = 11'400 dans l'année, sous le seuil ; la LAA reste due
        for code in ("AVS SAL", "AC SAL", "FCF SAL", "AF EMP"):
            self.assertEqual(self.ligne(code, "Meier Bruno")[3], 0.0, code)
        self.assertEqual(self.ligne("AANP SAL", "Meier Bruno")[3], -85.5)

    def test_mois_sans_salaire_restent_vides(self):
        self.lire()
        assurances_fictives.verifier(2025)
        self.assertEqual(self.ligne("NET")[4:], [None] * 8)

    def test_employe_absent_de_la_page_lpp_est_signale(self):
        self.lire()
        assurances_fictives.verifier(2025, lpp=[{"des": 1, "valeurs": {"Durand Alice|SAL": 300.0, "Durand Alice|EMP": 300.0}}])
        points = [p["point"] for p in salaires.contenus(2025)["points"]["points"] if p["employe"] == "Meier Bruno"]
        self.assertTrue(any("absent de la page LPP" in p for p in points))

    def test_classeur_sans_brut_ni_contrat_garde_son_calcul(self):
        self.lire(sans=("BRUT",))
        assurances_fictives.verifier(2025)
        lu = calcul.appliquer(2025, lectures.derniere(2025))
        self.assertIn("BRUT", lu["calcul"]["raison"])
        self.assertEqual(lu["valeurs"], lectures.derniere(2025)["valeurs"])

    def test_aucun_impot_nulle_part_se_voit(self):
        self.lire(sans=("IS",))
        assurances_fictives.verifier(2025)
        self.assertEqual(self.ligne("NET")[0], 9850.4)
        self.assertIn("Aucun impôt à la source 2025", " ".join(p["point"] for p in salaires.contenus(2025)["points"]["points"]))

    def test_aucune_lecture(self):
        self.assertIsNone(calcul.appliquer(2025, None))


def verifier_salaires(annee=2025):
    """La ligne de chaque employé dans 1. Employés."""
    for employe, contenu in bruts.du_jour(annee).items():
        verification.verifier(bruts.page(employe, annee), contenu)


def verifier_impot(montants, annee=2025, cor=None):
    """`montants` : {employé: impôt de chaque mois}."""
    vide = [None] * 12
    impot_source.ecrire(annee, [{"nom": n, "PBI": vide, "PNR": vide, "IS": [x] * 12, "Barème": vide, "Cor": [cor] * 12, "annee": {}}
                                for n, x in montants.items()])
    verification.verifier(impot_source.page(annee), impot_source.contenu(annee))


class TestDepuisLesPages(AvecCalcul):
    """Le salaire vient de « 1. Employés » et l'impôt de « 3. Impôt à la source », vérifiés ou non."""

    def setUp(self):
        super().setUp()
        self.lire()
        assurances_fictives.verifier(2025)

    def pages(self):
        ajouter("Durand Alice", 2025, contrat("2025-01-01", 120000.0), enfants=[(300.0, "2025-01-01")], primes=[("2025-03", 1000.0)])

    def points(self, employe):
        return " ".join(p["point"] for p in salaires.contenus(2025)["points"]["points"] if p["employe"] == employe)

    def test_les_chiffres_passent_avant_la_verification(self):
        self.pages()
        self.assertEqual(self.ligne("BRUT")[0], 10300.0)
        self.assertEqual(self.ligne("IS SAL")[0], -273.4)   # aucun tableau dans 3. Impôt à la source : l'Excel de paie
        self.assertEqual(self.ligne("BRUT", "Meier Bruno")[3], 5700.0)   # sans contrat : l'Excel de paie, et un point à vérifier
        source = salaires.contenus(2025)["calcul"]["vue"]["source"]
        self.assertIn("aucun tableau 2025 dans 3. Impôt à la source", source)
        self.assertIn("2 employé(s) sans contrat", source)
        avant = self.ligne("NET")
        verifier_salaires()
        self.assertEqual(self.ligne("NET"), avant)   # la vérification change le signe, pas le chiffre

    def test_une_ligne_verrouillee_ne_bouge_pas(self):
        self.pages()
        verifier_salaires()
        cle = employes.cle("Durand Alice")
        verification.revoquer(employes.page(cle, 2025), "augmentation")
        employes.enregistrer(cle, 2025, {**employes.lignes_de(employes.lire(cle), 2025), "contrats": [contrat("2025-01-01", 240000.0)]})
        self.assertEqual(self.ligne("BRUT")[0], 10300.0)
        verification.revoquer(bruts.page(cle, 2025), "augmentation")
        self.assertEqual(self.ligne("BRUT")[0], 20300.0)

    def test_les_deux_pages(self):
        self.pages()
        verifier_salaires()
        verifier_impot({"Durand Alice (inactif)": 400.0, "Durand Alice": None})
        self.assertEqual(self.ligne("BRUT")[:3], [10300.0, 10300.0, 11300.0])
        self.assertEqual((self.ligne("AF SAL")[0], self.ligne("BASE")[2]), (300.0, 11000.0))
        self.assertEqual(self.ligne("IS SAL")[11], -400.0)
        self.assertEqual(self.ligne("AVS SAL")[0], -530.0)   # 10'000 × 5.3 %, sans les allocations
        self.assertIn("salaires de 1. Employés", salaires.contenus(2025)["calcul"]["vue"]["source"])
        self.assertIn("Le brut de l'année est 124'600.00 dans 1. Employés ; ton classeur de paie donne 44'000.00", self.points("Durand Alice"))
        self.assertIn("L'impôt à la source de l'année est 4'800.00", self.points("Durand Alice"))
        self.assertIn("pas dans 1. Employés", self.points("Meier Bruno"))

    def test_le_reglage_rend_le_calcul_au_classeur(self):
        avant = self.ligne("NET")
        self.pages()
        verifier_salaires()
        verifier_impot({"Durand Alice": 400.0})
        self.assertNotEqual(self.ligne("NET"), avant)
        with mock.patch.object(config, "SALAIRES_DEPUIS_LES_PAGES", False):
            self.assertEqual(self.ligne("NET"), avant)

    def test_employe_inconnu_du_classeur(self):
        self.pages()
        ajouter("Nouveau Paul", 2025, contrat("2025-01-01", 60000.0))
        verifier_salaires()
        verifier_impot({"Durand Alice": 400.0, "Autre Luc": 50.0}, cor=5.0)
        self.assertEqual(self.ligne("BRUT", "Nouveau Paul")[0], 5000.0)
        salaires.lire_documents(2025)
        self.assertIn("Nouveau Paul", [d["employe"] for d in fiche.lire(2025)["du"]])
        self.assertIn("aucun salaire dans 1. Employés", self.points("Autre Luc"))
        self.assertIn("« Cor »", self.points("Durand Alice"))


class TestSansClasseur(AvecCalcul):
    def test_le_calcul_n_a_pas_besoin_du_classeur(self):
        ajouter("Durand Alice", 2025, contrat("2025-01-01", 120000.0))
        assurances_fictives.verifier(2025)
        verifier_impot({"Durand Alice": 400.0})
        pages = salaires.contenus(2025)
        self.assertEqual(pages["calcul"]["vue"]["lignes"][0]["valeurs"][:2], ["Durand Alice", 120000.0])
        self.assertTrue(pages["historique"]["vide"])
        self.assertIn("Aucun classeur de paie 2025 lu", " ".join(p["point"] for p in pages["points"]["points"]))


class TestCeQuiManque(AvecCalcul):
    """Une page vide dit ce qui lui manque vraiment."""

    def message(self, cle, annee=2025):
        return salaires.contenus(annee)[cle]["vue"]["message"]

    def test_classeur_present_mais_pas_lu(self):
        self.classeur()
        for cle in ("odoo", "payes", "reconciliation"):
            self.assertIn("est dans le dossier, mais pas encore lu", self.message(cle), cle)
            self.assertNotIn("dépose-le", self.message(cle), cle)
        self.assertIn("« Lire les documents » montre", self.message("calcul"))

    def test_classeur_absent(self):
        self.assertIn("dépose-le dans entrees › 08_salaires", self.message("odoo"))

    def test_le_calcul_nomme_les_assurances_a_remplir(self):
        ajouter("Durand Alice", 2025, contrat("2025-01-01", 120000.0))
        assurances_fictives.verifier(2025, sauf=("laa",))
        assurances.chemin("laa", 2025).unlink()
        self.assertIn("À remplir dans 2. Assurances : Accidents (LAA)", self.message("calcul"))
        self.assertIn("n'est pas obligatoire", self.message("calcul"))
        self.assertNotIn("dépose-le", self.message("calcul"))

    def test_le_calcul_demande_les_contrats(self):
        assurances_fictives.verifier(2025)
        self.assertIn("Aucun salaire 2025 dans 1. Employés", self.message("calcul"))

    def test_odoo_quand_le_calcul_se_fait_sans_classeur(self):
        ajouter("Durand Alice", 2025, contrat("2025-01-01", 120000.0))
        assurances_fictives.verifier(2025)
        self.assertEqual(self.message("calcul"), "")
        self.assertIn("Aucun classeur de paie 2025", self.message("odoo"))
        self.classeur()
        self.assertIn("pas encore lu", self.message("odoo"))


class TestDansLesEtapes(AvecCalcul):
    def test_la_reconciliation_part_des_nets_calcules(self):
        self.lire()
        avant = salaires.contenus(2025)
        self.assertIn("Assurances 2025 encore à remplir", avant["calcul"]["vue"]["source"])
        assurances_fictives.verifier(2025)
        apres = salaires.contenus(2025)
        ligne = apres["reconciliation"]["r"]["lignes"][0]
        self.assertEqual((ligne["calcule"], ligne["resultat"]), (4 * 9577.0, round(4 * 9577.0 - ligne["paye"], 2)))
        self.assertIn("taux de 2. Assurances", apres["calcul"]["vue"]["source"])
        points = " ".join(p["point"] for p in apres["points"]["points"])
        self.assertIn("38'308.00", points)   # avec les taux de la page
        self.assertIn("38'200.00", points)   # dans le classeur

    def test_revoquer_une_assurance_garde_ses_taux(self):
        self.lire()
        assurances_fictives.verifier(2025)
        verification.revoquer(assurances.page("ac", 2025), "erreur")
        self.assertEqual(salaires.contenus(2025)["reconciliation"]["r"]["lignes"][0]["calcule"], 38308.0)

    def test_la_fiche_reprend_le_net_calcule_a_la_lecture(self):
        self.lire()
        self.assertEqual(fiche.lire(2025)["du"][0]["net_du"], 38200.0)
        assurances_fictives.verifier(2025)
        salaires.lire_documents(2025)
        self.assertEqual(fiche.lire(2025)["du"][0]["net_du"], 38308.0)
        self.assertEqual(salaires.contenus(2025)["fiduciaire"]["resume"]["lignes"][0]["du"], 38308.0)


if __name__ == "__main__":
    unittest.main()
