"""Tests des taux d'assurances (données fictives)."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import openpyxl  # noqa: E402

from reconsigliere import assurances, config, verification  # noqa: E402

AC = {"AC SAL": 1.2, "AC EMP": 1.3, "PLAFOND": 120000.0}


class AvecDossier(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        self.tmp = Path(self._tmp.name)
        config.definir_racine(self.tmp / "Reconsigliere")

    def pdf(self, nom="notice.pdf", texte=b"a"):
        f = self.tmp / nom
        f.write_bytes(b"%PDF-1.4\n" + texte)
        return f


class TestNombre(unittest.TestCase):
    def test_ecritures_acceptees(self):
        for texte, attendu in [("4.35", 4.35), ("4,35 %", 4.35), ("0", 0.0), ("  ", None)]:
            self.assertEqual(assurances.nombre(texte, "%"), attendu, texte)
        self.assertEqual(assurances.nombre("148'200", "CHF"), 148200.0)

    def test_ecritures_refusees(self):
        for texte in ("abc", "-1", "4.3.5", "nan", "inf"):
            with self.assertRaises(assurances.SaisieInvalide):
                assurances.nombre(texte, "%")

    def test_un_pour_mille_recopie_tel_quel_est_refuse(self):
        with self.assertRaisesRegex(assurances.SaisieInvalide, "pour mille"):
            assurances.nombre("14.09", "%")


class TestEnregistrer(AvecDossier):
    def test_relire_ce_qui_est_enregistre(self):
        self.assertIsNone(assurances.lire("ac", 2025))
        assurances.enregistrer("ac", 2025, [{"des": 3, "valeurs": {**AC, "AC SAL": 1.5}}, {"des": 1, "valeurs": AC}])
        c = assurances.lire("ac", 2025)
        self.assertEqual([p["des"] for p in c["periodes"]], [1, 3])
        self.assertEqual(assurances.valeurs_du_mois(c, 2)["AC SAL"], 1.2)
        self.assertEqual(assurances.valeurs_du_mois(c, 3)["AC SAL"], 1.5)
        self.assertEqual(assurances.annees(), {2025})

    def test_series_impossibles(self):
        for mois in ([], [2], [1, 1]):
            with self.assertRaises(assurances.SaisieInvalide):
                assurances.enregistrer("ac", 2025, [{"des": m, "valeurs": AC} for m in mois])

    def test_case_vide_n_est_pas_zero(self):
        assurances.enregistrer("ac", 2025, [{"des": 1, "valeurs": {**AC, "AC EMP": None}}])
        c = assurances.lire("ac", 2025)
        self.assertEqual(assurances.manquants(c), ["AC, employeur"])
        self.assertIsNone(assurances.a_verifier(c))
        assurances.enregistrer("ac", 2025, [{"des": 1, "valeurs": {**AC, "AC EMP": 0.0}}])
        self.assertIsNotNone(assurances.a_verifier(assurances.lire("ac", 2025)))

    def test_lpp_sans_employe_n_est_pas_complete(self):
        assurances.enregistrer("lpp", 2025, [{"des": 1, "valeurs": {}}])
        self.assertEqual(assurances.manquants(assurances.lire("lpp", 2025)), ["tous les montants"])

    def test_page_verifiee_refuse_les_changements(self):
        assurances.enregistrer("ac", 2025, [{"des": 1, "valeurs": AC}])
        verification.verifier(assurances.page("ac", 2025), assurances.lire("ac", 2025))
        with self.assertRaises(verification.PageVerrouillee):
            assurances.enregistrer("ac", 2025, [{"des": 1, "valeurs": {**AC, "AC SAL": 9.0}}])
        with self.assertRaises(verification.PageVerrouillee):
            assurances.garder_pdf("ac", 2025, self.pdf())
        self.assertEqual(assurances.lire("ac", 2025)["periodes"][0]["valeurs"], AC)

    def test_seules_les_copies_verifiees_servent(self):
        assurances.enregistrer("ac", 2025, [{"des": 1, "valeurs": AC}])
        self.assertEqual(assurances.verifiees(2025), {})
        verification.verifier(assurances.page("ac", 2025), assurances.lire("ac", 2025))
        self.assertEqual(list(assurances.verifiees(2025)), ["ac"])
        verification.revoquer(assurances.page("ac", 2025), "erreur")
        self.assertEqual(assurances.verifiees(2025), {})

    def test_fichier_abime(self):
        f = assurances.chemin("ac", 2025)
        f.parent.mkdir(parents=True)
        f.write_text("{", encoding="utf-8")
        with self.assertRaises(assurances.FormatInconnu):
            assurances.lire("ac", 2025)


class TestPdf(AvecDossier):
    def test_le_pdf_est_garde_et_partage_avec_la_caisse_avs(self):
        autres = assurances.garder_pdf("avs", 2025, self.pdf())
        self.assertEqual(autres, ["Chômage (AC)", "PC Familles", "Allocations familiales"])
        (self.tmp / "notice.pdf").unlink()
        for cle in ("avs", "ac", "fcf", "af"):
            f, probleme = assurances.pdf(assurances.lire(cle, 2025))
            self.assertEqual((f.read_bytes(), probleme), (b"%PDF-1.4\na", ""), cle)
        self.assertIsNone(assurances.lire("laa", 2025))

    def test_changer_un_pdf_ne_touche_ni_les_autres_pages_ni_l_ancien_fichier(self):
        assurances.garder_pdf("avs", 2025, self.pdf())
        ancien, _ = assurances.pdf(assurances.lire("ac", 2025))
        self.assertEqual(assurances.garder_pdf("avs", 2025, self.pdf("autre.pdf", b"b")), [])
        self.assertEqual(assurances.lire("ac", 2025)["document"]["nom"], "notice.pdf")
        self.assertTrue(ancien.exists())

    def test_les_taux_survivent_au_pdf_et_inversement(self):
        assurances.enregistrer("ac", 2025, [{"des": 1, "valeurs": AC}])
        self.assertTrue(assurances.lire("ac", 2025)["alertes"])
        assurances.garder_pdf("ac", 2025, self.pdf())
        assurances.enregistrer("ac", 2025, [{"des": 1, "valeurs": {**AC, "AC SAL": 1.1}}])
        c = assurances.lire("ac", 2025)
        self.assertEqual((c["document"]["nom"], c["periodes"][0]["valeurs"]["AC SAL"], c["alertes"]), ("notice.pdf", 1.1, []))

    def test_autre_chose_qu_un_pdf_est_refuse(self):
        f = self.tmp / "faux.pdf"
        f.write_bytes(b"bonjour")
        with self.assertRaises(assurances.FormatInconnu):
            assurances.garder_pdf("laa", 2025, f)
        self.assertIsNone(assurances.lire("laa", 2025))

    def test_pdf_modifie_ou_retire(self):
        assurances.garder_pdf("laa", 2025, self.pdf())
        c = assurances.lire("laa", 2025)
        f, _ = assurances.pdf(c)
        f.write_bytes(b"%PDF autre")
        self.assertEqual(assurances.pdf(c)[0], None)
        self.assertIn("modifié", assurances.pdf(c)[1])
        f.unlink()
        self.assertIn("n'est plus", assurances.pdf(c)[1])


class TestProposer(unittest.TestCase):
    def lecture(self, taux=(), lpp=None):
        return {"valeurs": {"taux": [{"code": c, "libelle": c, "mois": m} for c, m in taux], "lignes": {"LPP": lpp or {}},
                            "employes": [{"nom": "Durand Alice"}, {"nom": "Meier Bruno"}]}}

    def test_taux_du_classeur_avec_changement_en_cours_d_annee(self):
        lu = self.lecture([("AANP SAL", [0.015] * 2 + [0.014] * 10), ("AAP EMP", [0.002] * 12), ("CAP", [10000.0] * 12)])
        self.assertEqual(assurances.proposer("laa", 2025, lu), [
            {"des": 1, "valeurs": {"AANP SAL": 1.5, "AAP EMP": 0.2, "PLAFOND": 120000.0}},
            {"des": 3, "valeurs": {"AANP SAL": 1.4, "AAP EMP": 0.2, "PLAFOND": 120000.0}}])

    def test_sans_classeur_les_cases_sont_vides(self):
        self.assertEqual(assurances.proposer("fcf", 2026, None), [{"des": 1, "valeurs": {"FCF SAL": None, "FCF EMP": None}}])
        self.assertEqual(assurances.proposer("lpp", 2026, None, ["Rossi Carla"]),
                         [{"des": 1, "valeurs": {"Rossi Carla|SAL": None, "Rossi Carla|EMP": None}}])

    def test_lpp_du_classeur_par_employe(self):
        lpp = {"Durand Alice": [{"code": "LPP SAL", "mois": [100.0] * 6 + [None] * 6}, {"code": "LPP EMP", "mois": [110.0] * 6 + [None] * 6}]}
        series = assurances.proposer("lpp", 2025, self.lecture(lpp=lpp))
        self.assertEqual([p["des"] for p in series], [1, 7])
        self.assertEqual(series[0]["valeurs"], {"Durand Alice|SAL": 100.0, "Durand Alice|EMP": 110.0, "Meier Bruno|SAL": 0.0, "Meier Bruno|EMP": 0.0})


class TestCopie(AvecDossier):
    def test_comparer_et_rouvrir_en_excel(self):
        assurances.enregistrer("ac", 2025, [{"des": 1, "valeurs": AC}])
        a = assurances.lire("ac", 2025)
        verification.verifier(assurances.page("ac", 2025), a)
        b = {**a, "periodes": [{"des": 1, "valeurs": {**AC, "AC SAL": 1.1}}]}
        self.assertEqual(verification.differences(assurances.valeurs(a), assurances.valeurs(b)), [("Dès janvier, AC, Employé, %", 1.2, 1.1)])
        f = assurances.exporter(verification.etat(assurances.page("ac", 2025)).evenement)
        self.assertEqual(openpyxl.load_workbook(f).worksheets[0]["B5"].value, 1.2)


if __name__ == "__main__":
    unittest.main()
