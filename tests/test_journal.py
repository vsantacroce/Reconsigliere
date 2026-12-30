"""Tests du journal du projet (docs/LogPose.md) : python -m unittest discover -s tests"""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

JOURNAL = Path(__file__).resolve().parents[1] / "docs" / "LogPose.md"


class TestJournal(unittest.TestCase):
    """Deux branches peuvent ajouter une entrée en même temps : aucun numéro ne doit servir deux fois."""

    def setUp(self):
        texte = JOURNAL.read_text(encoding="utf-8")
        self.lignes = re.findall(r"^\| LP-(\d{4}) \| [\d.]+ \| (.+) \|$", texte, re.M)
        self.blocs = re.findall(r"^## LP-(\d{4}) — (.+) · [\d.]+$", texte, re.M)

    def test_aucun_numero_en_double_et_le_plus_recent_en_haut(self):
        for numeros in ([n for n, _ in self.lignes], [n for n, _ in self.blocs]):
            self.assertTrue(numeros)
            self.assertEqual(numeros, sorted(set(numeros), reverse=True))

    def test_chaque_ligne_du_tableau_a_son_entree(self):
        publiques = [(n, titre) for n, titre in self.lignes if titre != "Journal privé"]
        self.assertEqual(publiques, self.blocs)


if __name__ == "__main__":
    unittest.main()
