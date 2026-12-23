"""Tests de l'impôt à la source (données fictives). L'onglet est ignoré sans écran ; sous Linux : xvfb-run."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import tkinter as tk
    tk.Tk().destroy()
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

from reconsigliere import config, impot_source, installation, presence  # noqa: E402

V = None
EMPLOYES = [
    {"nom": "Employé A", "PBI": [5000] * 12, "PNR": [V] * 10 + [1000.5, V], "IS": [400.10] * 12, "Barème": ["A0N"] * 12,
     "Cor": [V] * 12, "annee": {"PBI": 60000, "PNR": 1000.5, "IS": 4801.2, "Cor": 0}},
    {"nom": "Employé B", "PBI": [V] * 8 + [3000] * 3 + [0], "PNR": [V] * 12, "IS": [V] * 8 + [50, 50, 50, 0],
     "Barème": [V] * 8 + ["B1N"] * 3 + [V], "Cor": [V] * 12, "annee": {"PBI": 9000, "PNR": 0, "IS": 150, "Cor": 0}},
]


class Dossier(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dossier = Path(self._tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        self.racine = self.dossier / "Reconsigliere"
        installation.creer_dossiers(self.racine)
        config.definir_racine(self.racine)

    def modifier(self, cellule, valeur):
        wb = openpyxl.load_workbook(impot_source.chemin(2026))
        wb["tableau"][cellule] = valeur
        wb.save(impot_source.chemin(2026))


class TestTableau(Dossier):
    def test_dossier_cree(self):
        self.assertTrue((self.racine / "entrees" / "10_impot_source").is_dir())

    def test_absent(self):
        self.assertEqual(impot_source.annees(), [])
        self.assertIsNone(impot_source.lire(2026))

    def test_relu_a_l_identique(self):
        impot_source.ecrire(2026, EMPLOYES)
        t = impot_source.lire(2026)
        self.assertEqual(impot_source.annees(), [2026])
        self.assertEqual(t["alertes"], [])
        for lu, attendu in zip(t["employes"], EMPLOYES, strict=True):
            for r in ("nom", *impot_source.RUBRIQUES):
                self.assertEqual(lu[r], attendu[r])

    def test_case_vide_differente_de_zero(self):
        impot_source.ecrire(2026, EMPLOYES)
        b = impot_source.lire(2026)["employes"][1]
        self.assertIsNone(b["PBI"][0])
        self.assertEqual(b["PBI"][11], 0)

    def test_total_par_mois(self):
        impot_source.ecrire(2026, EMPLOYES)
        t = impot_source.lire(2026)["total"]
        self.assertEqual((t["IS"][0], t["IS"][8], t["PNR"][10]), (400.10, 450.10, 1000.5))

    def test_total_annee_faux_signale(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.modifier("C4", 500.10)  # IS de janvier de l'employé A
        alertes = impot_source.lire(2026)["alertes"]
        self.assertEqual(len(alertes), 1)
        self.assertIn("4'801.20", alertes[0])
        self.assertIn("4'901.20", alertes[0])

    def test_texte_a_la_place_d_un_montant(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.modifier("D2", "cinq mille")
        with self.assertRaisesRegex(impot_source.FormatInconnu, "D2"):
            impot_source.lire(2026)

    def test_rubrique_en_double(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.modifier("B3", "PBI")
        with self.assertRaisesRegex(impot_source.FormatInconnu, "deux fois"):
            impot_source.lire(2026)

    def test_entete_change(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.modifier("C1", "avril")
        with self.assertRaises(impot_source.FormatInconnu):
            impot_source.lire(2026)

    def test_lignes(self):
        impot_source.ecrire(2026, EMPLOYES)
        lignes = impot_source.lignes(impot_source.lire(2026))
        self.assertEqual(len(lignes), 2 * 5 + 4)
        self.assertEqual([x["valeurs"][0] for x in lignes if x["valeurs"][0]], ["Employé A", "Employé B", "Total"])
        self.assertEqual(lignes[-2]["valeurs"][1:3] + lignes[-2]["valeurs"][-1:], ["IS", 400.10, 4951.2])


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestOnglet(Dossier):
    def setUp(self):
        super().setUp()
        from reconsigliere import fenetre
        self.ouvrir = mock.Mock()
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.dossier / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.dossier),
                  mock.patch.object(installation, "ouvrir", self.ouvrir),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox", mock.Mock())):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(self.racine)
        self.f = fenetre.Fenetre(tk.Tk())
        self.addCleanup(self.f._fermer)
        self.o = self.f.impot_source

    def test_vide(self):
        self.o.actualiser()
        self.assertIn("Aucun tableau", self.o.lbl_message.cget("text"))

    def test_tableau_affiche(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.o.actualiser()
        lignes = [self.o.arbre.item(i, "values") for i in self.o.arbre.get_children()]
        self.assertEqual(self.o.choix.get(), "2026")
        self.assertEqual(lignes[0][:3], ("Employé A", "PBI", "5'000.00"))
        self.assertEqual(lignes[3][2], "A0N")
        self.assertEqual((lignes[5][2], lignes[5][13]), ("", "0.00"))
        self.assertIn("4'951.20", self.o.lbl_message.cget("text"))

    def test_fichier_abime(self):
        impot_source.chemin(2026).write_text("abîmé", encoding="utf-8")
        self.o.actualiser()
        self.assertIn("Lecture impossible", self.o.lbl_message.cget("text"))

    def test_ouvrir(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.o.actualiser()
        self.o._ouvrir_tableau()
        self.ouvrir.assert_called_once_with(impot_source.chemin(2026))


if __name__ == "__main__":
    unittest.main()
