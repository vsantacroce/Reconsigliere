"""Tests du dessin du cadenas."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

try:
    import tkinter as tk
    tk.Tk().destroy()
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestCadenas(unittest.TestCase):
    def test_ouvert_et_ferme_sont_deux_images_gardees(self):
        from reconsigliere import cadenas
        from reconsigliere.affichage import px
        racine = tk.Tk()
        self.addCleanup(racine.destroy)
        ferme, ouvert = cadenas.image(racine, True, "#667085"), cadenas.image(racine, False, "#667085")
        self.assertIs(ferme, cadenas.image(racine, True, "#667085"))
        self.assertIsNot(ferme, ouvert)
        self.assertEqual((ferme.width(), ferme.height()), (px(20), px(20)))
        self.assertNotEqual(cadenas.png(True, "#667085", 36), cadenas.png(False, "#667085", 36))

    def test_le_trou_et_le_tour_sont_transparents(self):
        from reconsigliere import cadenas
        for ferme in (True, False):
            self.assertFalse(cadenas._plein(12, 16, ferme))
            self.assertFalse(cadenas._plein(0.5, 0.5, ferme))
            self.assertTrue(cadenas._plein(6, 20, ferme))


if __name__ == "__main__":
    unittest.main()
