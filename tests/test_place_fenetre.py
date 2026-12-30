"""La fenêtre se rouvre où elle était. Ignoré sans écran pour ce qui ouvre une fenêtre."""

import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from reconsigliere import installation, place_fenetre  # noqa: E402
from test_fenetre_retour import ECRAN  # noqa: E402


class Lire(unittest.TestCase):
    def test_un_ecran_a_gauche_a_une_place_negative(self):
        self.assertEqual(place_fenetre.lire("1040x900+-1920+20"), (1040, 900, -1920, 20))

    def test_ce_qui_n_est_pas_une_place(self):
        for x in (None, 5, "", "1040x900", "1040x900+a+b"):
            self.assertIsNone(place_fenetre.lire(x), x)


@unittest.skipUnless(ECRAN, "pas d'écran")
class Rouvrir(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = mock.patch.object(installation, "_fichier_reglages", lambda: Path(tmp.name) / "reglages.json")
        p.start()
        self.addCleanup(p.stop)

    def ouvrir(self):
        racine = tk.Tk()
        self.addCleanup(racine.destroy)
        place = place_fenetre.Place(racine, "500x400")
        racine.update()
        return racine, place

    def garde(self):
        return installation.lire_reglages().get("fenetre")

    def test_la_premiere_fois_la_taille_normale(self):
        racine, _p = self.ouvrir()
        self.assertEqual((racine.winfo_width(), racine.winfo_height()), (500, 400))

    def test_la_meme_place_a_la_reouverture(self):
        racine, place = self.ouvrir()
        racine.geometry("610x420+70+50")
        racine.update()
        place.fermer()
        self.assertEqual(self.garde(), {"place": "610x420+70+50", "agrandie": False})
        racine, _p = self.ouvrir()
        self.assertEqual(racine.geometry(), "610x420+70+50")

    def test_agrandie_sur_un_autre_ecran(self):
        racine, place = self.ouvrir()
        with mock.patch.object(place_fenetre, "agrandie", return_value=True), mock.patch.object(racine, "winfo_rootx", return_value=-1920), \
                mock.patch.object(racine, "winfo_rooty", return_value=23):
            place.fermer()
        self.assertEqual(self.garde(), {"place": "500x400+-1920+23", "agrandie": True})
        with mock.patch.object(place_fenetre, "visible", return_value=True), mock.patch.object(place_fenetre, "agrandir") as agrandir:
            _racine, place = self.ouvrir()
        agrandir.assert_called_once()
        self.assertEqual(place.taille, (500, 400))   # la taille d'avant l'agrandissement n'est pas perdue

    def test_un_ecran_debranche_ou_un_reglage_abime(self):
        for lu in ({"place": "500x400+-5000+0", "agrandie": True}, {"place": 3}, "x", None):
            installation.ecrire_reglage("fenetre", lu)
            racine, _p = self.ouvrir()
            self.assertEqual((racine.winfo_width(), racine.winfo_x() >= 0), (500, True), lu)

    def test_reduite_garde_la_place_d_avant(self):
        racine, place = self.ouvrir()
        with mock.patch.object(racine, "state", return_value="iconic"):
            place.fermer()
        self.assertIsNone(self.garde())


if __name__ == "__main__":
    unittest.main()
