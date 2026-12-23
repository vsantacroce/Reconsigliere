"""Tests de l'onglet Salaires en étapes (données fictives). Ignorés sans écran ; sous Linux : xvfb-run python -m unittest …"""

import sys
import tempfile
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

import paie_fictive  # noqa: E402
from reconsigliere import config, installation, presence  # noqa: E402


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestOngletSalaires(unittest.TestCase):
    def setUp(self):
        from reconsigliere import fenetre, onglet_salaires
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        tmp = Path(self._tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        racine = tmp / "Reconsigliere"
        installation.creer_dossiers(racine)
        config.definir_racine(racine)
        self.boite = mock.Mock()
        self.ouvrir = mock.Mock()
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: tmp / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=tmp),
                  mock.patch.object(installation, "ouvrir", self.ouvrir),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox", mock.Mock()),
                  mock.patch.object(onglet_salaires, "messagebox", self.boite)):
            p.start()
            self.addCleanup(p.stop)
        self.chemin = config.DOSSIER_SALAIRES / "paie.xlsx"
        installation.memoriser(racine)
        self.tk = tk.Tk()
        self.f = fenetre.Fenetre(self.tk)
        self.addCleanup(self.f._fermer)
        self.o = self.f.salaires

    def lire(self, **cas):
        paie_fictive.creer_classeur_paie(self.chemin)
        paie_fictive.ajouter_etapes(self.chemin, **cas)
        self.o.actualiser()
        self.o.choix.set("2025")
        self.o._lire()

    def valeurs(self, arbre):
        return [arbre.item(i, "values") for i in arbre.get_children()]

    def test_les_cinq_etapes_sont_remplies(self):
        self.lire()
        self.assertEqual(list(self.o.etapes), ["employes", "payes", "odoo", "calcul", "reconciliation"])
        for cle, vue in self.o.etapes.items():
            self.assertTrue(vue.arbre.get_children(), cle)
        ligne = self.valeurs(self.o.etapes["reconciliation"].arbre)[0]
        self.assertEqual(ligne, ("Durand Alice", "38'200.00", "37'799.40", "37'799.40", "400.60", "0.00", "400.60", "à payer"))
        self.boite.showerror.assert_not_called()

    def test_choisir_un_employe_montre_ses_mois(self):
        self.lire()
        vue = self.o.etapes["odoo"]
        vue.arbre.selection_set(vue.arbre.get_children()[1])
        self.tk.update()
        self.assertIn("Meier Bruno", vue.lbl_detail.cget("text"))
        self.assertTrue(vue.page_detail.winfo_manager())
        self.assertFalse(vue.page_liste.winfo_manager())
        net = next(v for v in self.valeurs(vue.arbre_detail) if v[0].startswith("Salaire NET"))
        self.assertEqual((net[1], net[4], net[13]), ("", "4'885.50", "9'771.00"))

    def test_revenir_a_tous_les_employes(self):
        self.lire()
        vue = self.o.etapes["odoo"]
        vue.arbre.selection_set(vue.arbre.get_children()[1])
        self.tk.update()
        vue.montrer_liste()
        self.tk.update()
        self.assertTrue(vue.page_liste.winfo_manager())
        self.assertEqual(vue.arbre.selection(), ())

    def test_taux_et_plafonds(self):
        self.lire()
        vue = self.o.etapes["employes"]
        vue.montrer_detail("")
        self.assertIn(("AVS — salariée", "4.35 %"), [v[:2] for v in self.valeurs(vue.arbre_detail)])

    def test_point_long_lisible_en_entier(self):
        self.lire(libre_lpp=3000.0)
        self.o.arbre_points.selection_set(self.o.arbre_points.get_children()[0])
        self.tk.update()
        self.assertIn("il n'est compté pour personne", self.o.lbl_point.cget("text"))

    def test_annee_sans_classeur_dit_quoi_faire(self):
        self.lire()
        self.o.choix.set("2026")
        self.o._afficher()
        vue = self.o.etapes["reconciliation"]
        self.assertEqual(vue.arbre.get_children(), ())
        self.assertIn("08_salaires", vue.lbl_message.cget("text"))

    def test_autres_montants_et_total(self):
        self.lire()
        rubriques = [v[0] for v in self.valeurs(self.o.arbre_autres)]
        self.assertIn("Frais remboursés en 2025", rubriques)
        self.assertIn("LPP", " ".join(rubriques))
        self.assertIn("Total", self.o.lbl_total.cget("text"))

    def test_classeur_modifie_depuis_la_lecture(self):
        self.lire()
        self.assertNotIn("modifié", self.o.lbl_lecture.cget("text"))
        paie_fictive.creer_classeur_paie(self.chemin)
        paie_fictive.ajouter_etapes(self.chemin, net={"Meier Bruno": 5.0})
        self.o._afficher()
        self.assertIn("modifié", self.o.lbl_lecture.cget("text"))

    def test_exporter_puis_ouvrir(self):
        self.lire()
        self.o._exporter_etapes()
        self.assertEqual(self.ouvrir.call_args.args[0].name, "Etapes_salaires_2025.xlsx")

    def test_ouvrir_le_document_source(self):
        self.lire()
        self.o._ouvrir_source("calcul")
        self.assertEqual(self.ouvrir.call_args.args[0], self.chemin)
        self.o._ouvrir_source("payes")
        self.assertEqual(self.ouvrir.call_args.args[0].name, "fiche_salaires_2025.xlsx")

    def test_l_excel_de_la_fiduciaire_reste(self):
        self.lire()
        self.o._generer()
        self.assertTrue((config.DOSSIER_SORTIES_SALAIRES / "Reconciliation_salaires_2025.xlsx").exists())
        self.assertEqual(self.valeurs(self.o.arbre)[-1][0], "Total")


if __name__ == "__main__":
    unittest.main()
