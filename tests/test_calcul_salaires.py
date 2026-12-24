"""Tests du calcul des salaires avec les taux vérifiés (données fictives)."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import assurances_fictives  # noqa: E402
from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import assurances, config, impot_source, salaires, verification  # noqa: E402
from reconsigliere.salaires import calcul, fiche, lectures  # noqa: E402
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
        lu = calcul.appliquer(2025, lectures.derniere(2025))
        self.assertEqual(lu["calcul"]["a_verifier"], ["Accidents (LAA)"])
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

    def test_classeur_sans_brut_garde_son_calcul(self):
        self.lire(sans=("BRUT",))
        assurances_fictives.verifier(2025)
        lu = calcul.appliquer(2025, lectures.derniere(2025))
        self.assertIn("BRUT", lu["calcul"]["raison"])
        self.assertEqual(lu["valeurs"], lectures.derniere(2025)["valeurs"])

    def test_aucune_lecture(self):
        self.assertIsNone(calcul.appliquer(2025, None))


def verifier_salaires(annee=2025):
    verification.verifier(f"salaires/employes/{annee}", salaires.contenus(annee)["employes"])


def verifier_impot(montants, annee=2025, cor=None):
    """`montants` : {employé: impôt de chaque mois}."""
    vide = [None] * 12
    impot_source.ecrire(annee, [{"nom": n, "PBI": vide, "PNR": vide, "IS": [x] * 12, "Barème": vide, "Cor": [cor] * 12, "annee": {}}
                                for n, x in montants.items()])
    verification.verifier(impot_source.page(annee), impot_source.contenu(annee))


class TestDepuisLesPages(AvecCalcul):
    """Le salaire vient de « 1. Employés » et l'impôt de « 3. Impôt à la source », les deux ensemble."""

    def setUp(self):
        super().setUp()
        self.lire()
        assurances_fictives.verifier(2025)

    def pages(self):
        ajouter("Durand Alice", 2025, contrat("2025-01-01", 120000.0), enfants=[(300.0, "2025-01-01")], primes=[("2025-03", 1000.0)])

    def points(self, employe):
        return " ".join(p["point"] for p in salaires.contenus(2025)["points"]["points"] if p["employe"] == employe)

    def test_une_seule_page_verifiee_ne_change_rien(self):
        avant = self.ligne("NET")
        self.pages()
        verifier_salaires()
        self.assertEqual(self.ligne("NET"), avant)
        self.assertIn("tant que ces pages 2025 ne sont pas vérifiées : 3. Impôt à la source", salaires.contenus(2025)["calcul"]["vue"]["source"])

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

    def test_revoquer_ou_regler_rend_le_calcul_au_classeur(self):
        avant = self.ligne("NET")
        self.pages()
        verifier_salaires()
        verifier_impot({"Durand Alice": 400.0})
        self.assertNotEqual(self.ligne("NET"), avant)
        with mock.patch.object(config, "SALAIRES_DEPUIS_LES_PAGES", False):
            self.assertEqual(self.ligne("NET"), avant)
        verification.revoquer(impot_source.page(2025), "erreur")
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
        self.assertIsNone(salaires.lecture_calculee(2025))
        verifier_salaires()
        verifier_impot({"Durand Alice": 400.0})
        pages = salaires.contenus(2025)
        self.assertEqual(pages["calcul"]["vue"]["lignes"][0]["valeurs"][:2], ["Durand Alice", 120000.0])
        self.assertTrue(pages["historique"]["vide"])
        self.assertIn("Aucun classeur de paie 2025 lu", " ".join(p["point"] for p in pages["points"]["points"]))


class TestDansLesEtapes(AvecCalcul):
    def test_la_reconciliation_part_des_nets_calcules(self):
        self.lire()
        avant = salaires.contenus(2025)
        self.assertIn("Assurances 2025 encore à vérifier", avant["calcul"]["vue"]["source"])
        assurances_fictives.verifier(2025)
        apres = salaires.contenus(2025)
        ligne = apres["reconciliation"]["r"]["lignes"][0]
        self.assertEqual((ligne["calcule"], ligne["resultat"]), (4 * 9577.0, round(4 * 9577.0 - ligne["paye"], 2)))
        self.assertIn("taux vérifiés", apres["calcul"]["vue"]["source"])
        points = " ".join(p["point"] for p in apres["points"]["points"])
        self.assertIn("38'308.00", points)   # avec les taux vérifiés
        self.assertIn("38'200.00", points)   # dans le classeur

    def test_revoquer_une_assurance_rend_le_calcul_au_classeur(self):
        self.lire()
        assurances_fictives.verifier(2025)
        verification.revoquer(assurances.page("ac", 2025), "erreur")
        self.assertEqual(salaires.contenus(2025)["reconciliation"]["r"]["lignes"][0]["calcule"], 38200.0)

    def test_la_fiche_reprend_le_net_calcule_a_la_lecture(self):
        self.lire()
        self.assertEqual(fiche.lire(2025)["du"][0]["net_du"], 38200.0)
        assurances_fictives.verifier(2025)
        salaires.lire_documents(2025)
        self.assertEqual(fiche.lire(2025)["du"][0]["net_du"], 38308.0)
        self.assertEqual(salaires.contenus(2025)["fiduciaire"]["resume"]["lignes"][0]["du"], 38308.0)


if __name__ == "__main__":
    unittest.main()
