"""Tests des tableaux réglables : colonnes à la souris, Ctrl + molette, quadrillage, tailles retenues. Ignorés sans écran."""

import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import tkinter as tk
    tk.Tk().destroy()
    from reconsigliere import onglet_etapes, tableaux
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

from reconsigliere import affichage, installation  # noqa: E402

COLONNES = [("Employé", "texte"), ("Total 2025", "chf"), ("Remarque", "texte")]


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestTableaux(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        reglages = mock.patch.object(installation, "_fichier_reglages", lambda: Path(tmp.name) / "reglages.json")
        reglages.start()
        self.addCleanup(reglages.stop)
        self.addCleanup(setattr, affichage, "_facteur", affichage._facteur)
        self.addCleanup(setattr, tableaux, "_zoom", 1.0)

    def ouvrir(self, colonnes=COLONNES):
        self.tk = tk.Tk()
        self.addCleanup(lambda fenetre=self.tk: fenetre.destroy())
        self.tk.geometry("1000x400")
        affichage.regler(self.tk)
        tableaux.installer(self.tk)
        t = onglet_etapes.tableau(self.tk, 10)
        onglet_etapes.colonnes(t, colonnes)
        for i in range(5):
            t.insert("", "end", values=[f"Employé numéro {i}", "10.00", ""])
        self.finir()
        return t

    def finir(self):
        for _ in range(3):
            self.tk.update()

    def largeurs(self, t):
        return [t.column(c, "width") for c in t["columns"]]

    def tirer(self, t, colonne, de):
        """Tire le bord droit d'une colonne avec la souris."""
        x = t.reglage.bords()[colonne]
        t.event_generate("<ButtonPress-1>", x=x, y=5)
        t.event_generate("<B1-Motion>", x=x + de, y=5)
        t.event_generate("<ButtonRelease-1>", x=x + de, y=5)
        self.finir()

    def test_seul_un_texte_long_prend_la_place_libre(self):
        t = self.ouvrir()
        self.assertEqual(self.largeurs(t)[0], affichage.px(205))
        self.assertGreater(self.largeurs(t)[2], affichage.px(330))
        t = self.ouvrir(COLONNES[:2])
        self.assertEqual(self.largeurs(t)[0], affichage.px(205))

    def test_tirer_un_bord_ne_change_que_sa_colonne(self):
        t = self.ouvrir()
        avant = self.largeurs(t)
        self.tirer(t, "0", -60)
        self.tirer(t, "1", 300)   # plus large que la fenêtre : le tableau défile
        apres = self.largeurs(t)
        for obtenu, attendu in zip(apres, [avant[0] - 60, avant[1] + 300, avant[2]]):
            self.assertAlmostEqual(obtenu, attendu, delta=1)
        self.assertLess(t.xview()[1], 1.0)
        self.assertEqual(t.selection(), ())

    def test_largeurs_retenues_a_la_prochaine_ouverture_et_l_annee_suivante(self):
        t = self.ouvrir()
        self.tirer(t, "0", 80)
        voulu = self.largeurs(t)
        t = self.ouvrir([(titre.replace("2025", "2026"), genre) for titre, genre in COLONNES])
        self.assertEqual(self.largeurs(t), voulu)

    def test_ctrl_molette_agrandit_texte_lignes_et_colonnes(self):
        t = self.ouvrir(COLONNES[:2])
        [premiere, *_] = t.get_children()
        avant, haut = self.largeurs(t), t.bbox(premiere)[3]
        for _ in range(4):
            t.event_generate("<Control-Button-4>")
        self.finir()
        for obtenu, attendu in zip(self.largeurs(t), avant):
            self.assertAlmostEqual(obtenu, attendu * 1.4, delta=2)
        self.assertGreater(t.bbox(premiere)[3], haut)
        t = self.ouvrir(COLONNES[:2])
        self.assertAlmostEqual(self.largeurs(t)[0], avant[0] * 1.4, delta=2)
        tableaux.agrandir(t, 0)
        self.finir()
        self.assertEqual(self.largeurs(t), avant)

    def test_molette_windows_et_pave_tactile(self):
        self.ouvrir()
        for _ in range(4):
            self.assertEqual(tableaux._molette(types.SimpleNamespace(delta=-30, widget=self.tk)), "break")
        self.assertEqual(tableaux._zoom, 0.9)
        for _ in range(40):
            tableaux._molette(types.SimpleNamespace(delta=120, widget=self.tk))
        self.assertEqual(tableaux._zoom, tableaux.GRAND)

    def test_quadrillage_sur_les_lignes_remplies(self):
        t = self.ouvrir()
        places = t.reglage._places()
        self.assertEqual(sum(p["width"] == 1 for p in places), 3)
        self.assertEqual(sum(p["height"] == 1 for p in places), 5)
        self.assertEqual(sum(bool(trait.winfo_manager()) for trait in t.reglage.traits), 8)
        t.delete(*t.get_children())
        self.finir()
        self.assertFalse(any(trait.winfo_manager() for trait in t.reglage.traits))

    def test_reglages_abimes_ignores(self):
        installation.ecrire_reglage(tableaux.REGLAGE, {"zoom": "grand", "largeurs": {"Employé | Total | Remarque": [1, "x"]}})
        self.assertEqual(self.largeurs(self.ouvrir())[0], affichage.px(205))
        installation.ecrire_reglage(tableaux.REGLAGE, "abîmé")
        self.assertEqual(self.largeurs(self.ouvrir())[0], affichage.px(205))


if __name__ == "__main__":
    unittest.main()
