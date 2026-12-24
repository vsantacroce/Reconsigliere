"""Tests de la taille du texte : même apparence à 100, 125, 150 et 200 % d'agrandissement. Les tests de fenêtre sont ignorés sans écran."""

import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tkinter as tk
    tk.Tk().destroy()
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

from reconsigliere import affichage, config, installation, presence  # noqa: E402
from test_mise_a_jour import charger_lanceur  # noqa: E402


def racine_a(dpi):
    return types.SimpleNamespace(tk=types.SimpleNamespace(call=lambda *_a: dpi / 72))


class TestEchelle(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, affichage, "_facteur", affichage._facteur)

    def test_largeurs_agrandies_comme_le_texte(self):
        for dpi, attendu in ((96, 100), (120, 125), (144, 150), (192, 200)):
            affichage.regler(racine_a(dpi))
            self.assertEqual(affichage.px(100), attendu)

    def test_petite_fenetre_bornee_a_l_ecran(self):
        affichage.regler(racine_a(192))
        ecran = types.SimpleNamespace(winfo_screenwidth=lambda: 1920, winfo_screenheight=lambda: 1080)
        self.assertEqual(affichage.taille(ecran, 940, 560), "1880x1000")

    def test_echelle_restee_a_100_sur_un_ecran_a_200(self):
        """Mesuré sur le PC de V le 24.12.2026 : 1,33 au lieu de 2,67 quand « Mise à jour… » s'ouvre avant le réglage."""
        with mock.patch.object(affichage, "dpi_ecran", return_value=192):
            self.assertFalse(affichage.echelle_juste(racine_a(96)))
            self.assertTrue(affichage.echelle_juste(racine_a(192)))
        with mock.patch.object(affichage, "dpi_ecran", return_value=None):   # pas Windows : rien à comparer
            self.assertTrue(affichage.echelle_juste(racine_a(96)))


class TestRelance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.lanceur = Path(tmp.name) / "demarrer.pyw"
        self.lanceur.write_text("")
        for p in (mock.patch.object(sys, "argv", [str(self.lanceur)]), mock.patch.dict(os.environ)):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop(affichage.DEJA_RELANCE, None)

    def test_une_seule_relance_sans_nouvelle_mise_a_jour(self):
        with mock.patch.object(affichage.subprocess, "Popen") as ouvrir:
            self.assertTrue(affichage.relancer())
            self.assertEqual(ouvrir.call_args.args[0], [sys.executable, str(self.lanceur)])
            env = ouvrir.call_args.kwargs["env"]
            self.assertTrue(env[affichage.SANS_MISE_A_JOUR])
            os.environ[affichage.DEJA_RELANCE] = env[affichage.DEJA_RELANCE]
            self.assertFalse(affichage.relancer())
            self.assertEqual(ouvrir.call_count, 1)

    def test_si_la_relance_echoue_la_fenetre_s_ouvre_quand_meme(self):
        with mock.patch.object(affichage.subprocess, "Popen", side_effect=OSError):
            self.assertFalse(affichage.relancer())


class TestLanceur(unittest.TestCase):
    def test_nettete_avant_la_premiere_fenetre(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ):
            lanceur = charger_lanceur(Path(tmp))
            ordre = []
            faux = types.ModuleType("tkinter")
            faux.Tk = lambda: ordre.append("fenêtre") or mock.MagicMock()
            faux.Label = mock.MagicMock()
            with mock.patch.dict(sys.modules, tkinter=faux), mock.patch.object(lanceur, "nettete", lambda: ordre.append("netteté")):
                lanceur.Ecran().afficher("Mise à jour…")
            self.assertEqual(ordre, ["netteté", "fenêtre"])


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestFenetre(unittest.TestCase):
    def ouvrir(self, dpi, afficher=True):
        from tkinter import font
        from reconsigliere import fenetre
        self.addCleanup(setattr, affichage, "_facteur", affichage._facteur)
        racine = tk.Tk()
        racine.tk.call("tk", "scaling", dpi / 72)
        for nom in ("TkDefaultFont", "TkTextFont", "TkHeadingFont"):
            font.nametofont(nom, root=racine).configure(size=-round(12 * dpi / 96))   # comme Windows : 9 points
        f = fenetre.Fenetre(racine)
        self.addCleanup(f._fermer)
        if afficher:
            racine.update()
        return f

    def setUp(self):
        from reconsigliere import fenetre
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(d / "Reconsigliere")
        installation.creer_dossiers(config.RACINE)
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: d / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=d), mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox")):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(config.RACINE)

    def test_onglets_titres_et_chemin_jamais_plus_petits_que_le_texte(self):
        from tkinter import font, ttk
        for dpi in (96, 120, 144, 192):
            f = self.ouvrir(dpi)
            style = ttk.Style(f.tk)
            normal = font.nametofont("TkDefaultFont", root=f.tk).metrics("linespace")
            for nom in ("Onglet.TRadiobutton", "Section.TLabelframe.Label", "Chemin.TLabel", "Titre.TLabel", "Explication.TLabel"):
                hauteur = font.Font(root=f.tk, font=style.lookup(nom, "font")).metrics("linespace")
                self.assertGreaterEqual(hauteur, normal, f"{nom} à {dpi} points par pouce")

    def test_colonnes_agrandies_comme_le_texte(self):
        """Largeurs lues avant l'affichage : ensuite, les colonnes s'étirent selon la place."""
        def largeurs(w):
            for x in w.winfo_children():
                if x.winfo_class() == "Treeview":
                    yield from ((str(x), x.heading(c, "text"), x.column(c, "width")) for c in x.cget("columns"))
                yield from largeurs(x)
        normales, doubles = (list(largeurs(self.ouvrir(dpi, afficher=False).tk)) for dpi in (96, 192))
        self.assertGreater(len(normales), 50)
        for (_t, titre, a), (_t2, _titre2, b) in zip(normales, doubles, strict=True):
            self.assertAlmostEqual(b / a, 2, delta=0.1, msg=titre)   # quelques points d'étirement possibles


if __name__ == "__main__":
    unittest.main()
