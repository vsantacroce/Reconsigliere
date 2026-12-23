"""Tests des cinq étapes de l'onglet Salaires : python -m unittest discover -s tests

Toutes les données sont fictives.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import openpyxl  # noqa: E402

import paie_fictive  # noqa: E402
from reconsigliere import config, salaires  # noqa: E402
from reconsigliere.salaires import lecture_etapes  # noqa: E402


class AvecDossier(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ancienne = config.RACINE
        config.definir_racine(Path(self.tmp.name))

    def tearDown(self):
        config.definir_racine(self.ancienne)
        self.tmp.cleanup()

    def classeur(self, annee=2025, **cas):
        chemin = config.DOSSIER_SALAIRES / f"paie_{annee}.xlsx"
        paie_fictive.creer_classeur_paie(chemin, annee)
        return paie_fictive.ajouter_etapes(chemin, **cas)

    def points(self, lu):
        return " | ".join(a["point"] for a in lu["alertes"])


class TestLecture(AvecDossier):
    def ligne(self, lu, onglet, employe, code):
        return next(x for x in lu["lignes"][onglet][employe] if x["code"] == code)

    def test_lit_chaque_onglet_par_code_et_par_mois(self):
        lu = lecture_etapes.lire(self.classeur())
        self.assertEqual(lu["annee"], 2025)
        self.assertEqual([e["nom"] for e in lu["employes"]], paie_fictive.EMPLOYES)
        self.assertEqual(lu["employes"][0]["remarque"], "Année complète")
        net = self.ligne(lu, "DEFINITIVE", "Durand Alice", "NET")
        self.assertEqual(net["mois"], [9550.0] * 4 + [None] * 8)
        self.assertEqual(net["libelle"], "NET DÉFINITIF")
        self.assertEqual(self.ligne(lu, "ODOO", "Durand Alice", "5060")["mois"][0], -373.55)
        self.assertEqual(self.ligne(lu, "IS", "Durand Alice", "IS")["mois"][3], 273.4)
        self.assertEqual(self.ligne(lu, "BRUT", "Meier Bruno", "SAL1")["libelle"], "Salaire 1")
        self.assertEqual(lu["taux"][2]["mois"][0], 0.01509)
        self.assertEqual((lu["manquants"], lu["alertes"]), ([], []))

    def test_onglet_absent_les_autres_sont_lus(self):
        lu = lecture_etapes.lire(self.classeur(sans=("ODOO",)))
        self.assertEqual(lu["manquants"], ["ODOO"])
        self.assertTrue(lu["lignes"]["DEFINITIVE"]["Rossi Carla"])

    def test_montant_dans_un_emplacement_sans_nom(self):
        point = self.points(lecture_etapes.lire(self.classeur(libre_lpp=3000.0)))
        self.assertIn("LPP", point)
        self.assertIn("3'000.00", point)
        self.assertIn("sans nom", point)

    def test_total_general_different_de_la_somme(self):
        point = self.points(lecture_etapes.lire(self.classeur(ecart_total_lpp=50.0)))
        self.assertIn("LPP, ligne 7", point)
        self.assertIn("3'275.92", point)   # total écrit dans le classeur
        self.assertIn("3'225.92", point)   # somme des employés

    def test_cellule_en_erreur_signalee(self):
        point = self.points(lecture_etapes.lire(self.classeur(erreur=True)))
        self.assertIn("DEFINITIVE!G13", point)

    def test_controles_en_ecart_recopies(self):
        self.assertEqual(lecture_etapes.lire(self.classeur())["controles"],
                         [{"domaine": "BRUT", "controle": "Brut général = salaires", "ecart": -170.5}])

    def test_numero_avs_jamais_repris(self):
        self.assertNotIn("756.", json.dumps(lecture_etapes.lire(self.classeur()), ensure_ascii=False))

    def test_autre_classeur_refuse(self):
        chemin = Path(self.tmp.name) / "autre.xlsx"
        openpyxl.Workbook().save(chemin)
        with self.assertRaises(salaires.FormatInconnu):
            lecture_etapes.lire(chemin)


if __name__ == "__main__":
    unittest.main()
