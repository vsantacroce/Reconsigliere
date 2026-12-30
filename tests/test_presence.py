"""Tests de l'avertissement « ouvert sur un autre PC »."""

import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

from reconsigliere import presence  # noqa: E402

MIDI = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


class TestPresence(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.racine = Path(self._tmp.name)

    def test_l_autre_pc_est_vu_pas_le_sien(self):
        presence.signaler(self.racine, "PC1", MIDI)
        self.assertEqual(presence.autres(self.racine, "PC2", MIDI), ["PC1"])
        self.assertEqual(presence.autres(self.racine, "PC1", MIDI), [])

    def test_pc_arrete_brutalement_oublie_apres_15_minutes(self):
        presence.signaler(self.racine, "PC1", MIDI)
        self.assertEqual(presence.autres(self.racine, "PC2", MIDI + timedelta(minutes=14)), ["PC1"])
        self.assertEqual(presence.autres(self.racine, "PC2", MIDI + timedelta(minutes=16)), [])

    def test_fermeture(self):
        presence.signaler(self.racine, "PC1", MIDI)
        presence.retirer(self.racine, "PC1")
        presence.retirer(self.racine, "PC1")
        self.assertEqual(presence.autres(self.racine, "PC2", MIDI), [])

    def test_fichier_abime_ignore(self):
        (self.racine / "presence").mkdir()
        (self.racine / "presence" / "PC3.json").write_text("{", encoding="utf-8")
        (self.racine / "presence" / "PC4.json").write_text("[]", encoding="utf-8")
        self.assertEqual(presence.autres(self.racine, "PC2", MIDI), [])

    def test_dossier_injoignable_sans_erreur(self):
        fichier = self.racine / "fichier"
        fichier.write_text("", encoding="utf-8")
        presence.signaler(fichier, "PC1", MIDI)
        self.assertEqual(presence.autres(fichier, "PC1", MIDI), [])


if __name__ == "__main__":
    unittest.main()
