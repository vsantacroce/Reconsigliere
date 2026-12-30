"""Tests de la fenêtre avec OneDrive. Ignorés sans écran ; sous Linux : xvfb-run python -m unittest tests.test_fenetre_onedrive"""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

try:
    import tkinter as tk
    tk.Tk().destroy()
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

from reconsigliere import config, installation, presence  # noqa: E402


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestFenetreOneDrive(unittest.TestCase):
    def setUp(self):
        from reconsigliere import fenetre
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        self.cible = self.tmp / "OneDrive - Exemple SA" / "Reconsigliere"
        self.cible.parent.mkdir()
        self.boite = mock.Mock()
        self.boite.askyesno.return_value = True
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.tmp / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.tmp),
                  mock.patch.object(installation, "ouvrir"),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox", self.boite),
                  mock.patch.dict(os.environ)):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("OneDriveCommercial", None)
        self.module = fenetre

    def ouvrir(self, jusqua):
        self.racine = tk.Tk()
        self.f = self.module.Fenetre(self.racine)
        fin = time.time() + 10
        while time.time() < fin and not jusqua():
            self.racine.update()
            time.sleep(0.02)
        self.assertTrue(jusqua())

    def test_premier_lancement_sans_question(self):
        self.ouvrir(lambda: self.f.dossier == self.cible)
        self.boite.askyesno.assert_not_called()
        self.assertEqual(installation.dossier_memorise(), self.cible)
        self.f._fermer()

    def test_passage_depuis_l_ancien_dossier(self):
        ancien = self.tmp / "Documents" / "Reconsigliere"
        installation.creer_dossiers(ancien)
        (ancien / "entrees/01_factures/a.pdf").write_text("a")
        installation.memoriser(ancien)
        self.ouvrir(lambda: self.f.dossier == self.cible)
        self.assertTrue((self.cible / "entrees/01_factures/a.pdf").exists())
        self.assertTrue((ancien / "entrees/01_factures/a.pdf").exists())
        self.assertFalse(self.f.en_cours)
        self.f._fermer()

    def test_refus_garde_l_ancien_dossier(self):
        ancien = self.tmp / "Documents" / "Reconsigliere"
        installation.creer_dossiers(ancien)
        installation.memoriser(ancien)
        self.boite.askyesno.return_value = False
        self.ouvrir(lambda: self.boite.askyesno.called)
        self.assertEqual(self.f.dossier, ancien)
        self.assertIsNone(installation.passage_propose(ancien))
        self.f._fermer()

    def test_fichier_illisible_reste_sur_l_ancien(self):
        from reconsigliere import nuage
        ancien = self.tmp / "Documents" / "Reconsigliere"
        installation.creer_dossiers(ancien)
        installation.memoriser(ancien)
        with mock.patch.object(nuage, "copier_manquants",
                               return_value=nuage.Bilan(echecs=[Path("entrees/a.xlsx")])):
            self.ouvrir(lambda: self.boite.showwarning.called)
        self.assertEqual(self.f.dossier, ancien)
        self.assertEqual(installation.dossier_memorise(), ancien)
        self.f._fermer()

    def test_avertit_puis_oublie_ce_pc_a_la_fermeture(self):
        installation.creer_dossiers(self.cible)
        presence.signaler(self.cible, "PC2")
        self.ouvrir(lambda: self.boite.showwarning.called)
        self.assertIn("PC2", self.boite.showwarning.call_args.args[1])
        self.assertEqual(presence.autres(self.cible, "PC2"), ["PC1"])
        self.f._verifier_presence()
        self.assertEqual(self.boite.showwarning.call_count, 1)
        self.f._fermer()
        self.assertEqual(presence.autres(self.cible, "PC2"), [])


if __name__ == "__main__":
    unittest.main()
