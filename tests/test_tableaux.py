"""Tests des tableaux réglables : colonnes à la souris, Ctrl + molette, quadrillage, tailles retenues. Ignorés sans écran."""

import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

try:
    import tkinter as tk
    tk.Tk().destroy()
    from reconsigliere import fenetre, onglet_etapes, tableaux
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
        affichage.regler(self.tk)
        self.tk.geometry(f"{affichage.px(1000)}x{affichage.px(400)}")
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
        self.assertAlmostEqual(self.largeurs(t)[0], affichage.px(205), delta=1)
        self.assertGreater(self.largeurs(t)[2], affichage.px(330))
        t = self.ouvrir(COLONNES[:2])
        self.assertAlmostEqual(self.largeurs(t)[0], affichage.px(205), delta=1)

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

    def test_total_toujours_visible_a_droite(self):
        mois = [("Employé", "texte"), *((f"mois {m}", "chf") for m in "abcdefghijkl"), ("Total", "chf")]
        t = self.ouvrir(mois)
        t.delete(*t.get_children())
        for i in range(60):
            t.insert("", "end", values=[f"Employé {i}", *["1.00"] * 12, f"{i}.00"], tags=("titre",))
        t.yview_moveto(0.5)
        self.finir()
        fixe = t.reglage.fixe
        self.assertEqual(fixe.winfo_x() + fixe.winfo_width(), t.winfo_width())
        y = t.bbox(t.identify_row(100))[1] + 3
        self.assertEqual(fixe.set(fixe.identify_row(y), "0"), t.set(t.identify_row(y), "13"))   # la même ligne en face
        fixe.event_generate("<ButtonPress-1>", x=5, y=y)
        self.assertEqual(t.selection(), (t.identify_row(y),))
        self.tk.geometry(f"{affichage.px(1900)}x400")
        self.finir()
        self.assertEqual(fixe.winfo_manager(), "")   # tout tient : rien à garder par-dessus

    def grille(self):
        self.ouvrir()
        for w in self.tk.winfo_children():
            w.destroy()
        page = fenetre.Fenetre._page_defilante(types.SimpleNamespace(tk=self.tk), self.tk, large=True)
        cadre = tk.Frame(page)
        cadre.pack(anchor="nw")
        reglage = tableaux.ReglageGrille(cadre)
        for r in range(3):
            for c, texte in enumerate(("Employé au nom long", *"abcdefghijkl", "Total")):
                tk.Label(cadre, text=texte if r == 0 or c == 0 else f"{r}0'000.00", width=1, font=tableaux.NORMAL).grid(row=r, column=c, sticky="nsew")
        reglage.lire(egales=range(1, 13))
        self.finir()
        return reglage

    def test_cases_colonnes_a_la_souris_et_total_visible(self):
        g = self.grille()
        larges = [w.winfo_width() for w in g.titres]
        self.assertEqual(len(set(larges[1:13])), 1)
        self.assertGreaterEqual(larges[0], g.titres[0].winfo_reqwidth())
        for x, attendu in ((larges[1] - 1, 1), (1, 0)):   # bord droit de la colonne, puis bord droit de celle d'avant
            w, avant = g.titres[1], g.titres[attendu].winfo_width()
            w.event_generate("<ButtonPress-1>", x=x, y=5, rootx=500, rooty=5)
            w.event_generate("<B1-Motion>", x=x, y=5, rootx=560, rooty=5)
            w.event_generate("<ButtonRelease-1>", x=x, y=5, rootx=560, rooty=5)
            self.finir()
            self.assertAlmostEqual(g.titres[attendu].winfo_width(), avant + 60, delta=1)
        self.assertEqual([w.winfo_width() for w in g.titres[2:]], larges[2:])
        voulu = [w.winfo_width() for w in g.titres]
        self.tk.geometry(f"{g.cadre.winfo_width() // 2}x400")
        self.finir()
        toile = g.toile
        self.assertLess(toile.xview()[1], 1.0)
        for vue in (0, 0.2):
            toile.xview_moveto(vue)
            self.finir()
            self.assertEqual(g.fixe.winfo_rootx() + g.fixe.winfo_width(), toile.winfo_rootx() + toile.winfo_width())
            self.assertEqual([w.cget("text") for w in g.fixe.winfo_children()], ["Total", "10'000.00", "20'000.00"])
        toile.xview_moveto(1)
        self.finir()
        self.assertEqual(g.fixe.winfo_manager(), "")
        self.assertEqual([w.winfo_width() for w in self.grille().titres], voulu)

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
        self.assertAlmostEqual(self.largeurs(self.ouvrir())[0], affichage.px(205), delta=1)
        installation.ecrire_reglage(tableaux.REGLAGE, "abîmé")
        self.assertAlmostEqual(self.largeurs(self.ouvrir())[0], affichage.px(205), delta=1)


if __name__ == "__main__":
    unittest.main()
