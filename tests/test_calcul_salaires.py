"""Tests du calcul des salaires avec les taux vérifiés (données fictives)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import assurances_fictives  # noqa: E402
from reconsigliere import assurances, salaires, verification  # noqa: E402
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
