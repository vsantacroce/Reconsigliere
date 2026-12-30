"""Tests des copies de pages (données fictives) : garder, comparer, rouvrir en Excel."""

import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

from reconsigliere import config, copies, verification  # noqa: E402

COLONNES = [("Compte", "texte"), ("Nom", "texte"), ("Montant", "chf"), ("Le", "date")]


def plan(*lignes, cle=1):
    return [copies.tableau("Plan", COLONNES, list(lignes), cle)]


class TestCopies(unittest.TestCase):
    def test_figer_puis_relever_rend_la_meme_chose(self):
        x = {"a": [(1, None, "x"), datetime(2025, 3, 1, 8, 30)], "b": {"c": 1.5}}
        fige = copies.figer(x)
        self.assertEqual(json.loads(json.dumps(fige)), fige)
        self.assertEqual(copies.relever(fige), {"a": [[1, None, "x"], datetime(2025, 3, 1, 8, 30)], "b": {"c": 1.5}})

    def test_differences_par_cellule(self):
        avant = plan(("1020", "Banque", 5.0, None), ("1000", "Caisse", 1.0, None))
        apres = plan(("1000", "Caisse", 1.0, None), ("1020", "Banque CHF", 5.0, None), ("1500", "", None, None))
        self.assertEqual(verification.differences(copies.valeurs(avant), copies.valeurs(apres)),
                         [("Plan, 1020, Nom", "Banque", "Banque CHF"), ("Plan, 1500", None, "présente")])

    def test_lignes_sans_nom_une_insertion_ne_decale_rien(self):
        a, b, c = [("6500", nom, 1.0, datetime(2025, 1, 2)) for nom in "abc"]
        ecarts = verification.differences(copies.valeurs(plan(a, c, cle=None)), copies.valeurs(plan(a, b, c, c, cle=None)))
        self.assertEqual(ecarts, [("Plan, 6500, c, 1.0, 02.01.2025", "présente", "présente 2 fois"),
                                  ("Plan, 6500, b, 1.0, 02.01.2025", None, "présente")])

    def test_lignes_de_meme_nom(self):
        self.assertIn("Plan, A (2), Montant", copies.valeurs(plan(("A", "", 1, None), ("A", "", 2, None))))

    def test_excel(self):
        self.addCleanup(config.definir_racine, config.RACINE)
        with tempfile.TemporaryDirectory() as tmp:
            config.definir_racine(tmp)
            t = plan(("1020", "=1+1", 5.0, datetime(2025, 3, 1)))
            f = copies.exporter("plan/2025", "Plan comptable 2025", t + t, {"le": datetime(2026, 1, 2, 3, 4, 5)})
            self.assertEqual(f.name, "plan_2025_verifie_20260102-030405.xlsx")
            wb = openpyxl.load_workbook(f)
            self.assertEqual(wb.sheetnames, ["Plan", "Plan (2)"])
            ws = wb["Plan"]
            self.assertEqual([c.value for c in ws[5]], ["1020", "=1+1", 5, datetime(2025, 3, 1)])
            self.assertEqual(ws["B5"].data_type, "s")


if __name__ == "__main__":
    unittest.main()
