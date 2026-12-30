"""Tests de l'onglet Salaires en étapes (données fictives). Ignorés sans écran ; sous Linux : xvfb-run python -m unittest …"""

import sys
import tempfile
import unittest
from datetime import datetime, timedelta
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

import openpyxl  # noqa: E402
import assurances_fictives  # noqa: E402
import fiches_odoo_fictives  # noqa: E402
import paie_fictive  # noqa: E402
from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import chaine, config, installation, onglet_fiches, presence, salaires, verification  # noqa: E402
from reconsigliere.salaires import bruts, copie, fiche  # noqa: E402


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
        horloge = mock.Mock(wraps=datetime)   # deux lectures dans la même seconde n'arrivent que dans un test
        horloge.now.side_effect = (datetime(2026, 1, 1) + timedelta(minutes=n) for n in range(1000)).__next__
        for p in (mock.patch.object(salaires, "datetime", horloge),
                  mock.patch.object(installation, "_fichier_reglages", lambda: tmp / "reglages.json"),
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
        self.assertEqual(list(self.o.etapes), ["paye", "calcul", "reconciliation"])
        for cle, vue in self.o.etapes.items():
            self.assertTrue(vue.arbre.get_children(), cle)
        ligne = self.valeurs(self.o.etapes["reconciliation"].arbre)[0]
        self.assertEqual(ligne, ("Durand Alice", "38'200.00", "37'799.40", "37'799.40", "400.60", "0.00", "400.60", "à payer", "À vérifier", "À vérifier"))
        self.boite.showerror.assert_not_called()

    def test_choisir_un_employe_montre_ses_mois(self):
        self.lire()
        vue = self.o.etapes["paye"]
        vue.arbre.selection_set(vue.arbre.get_children()[1])
        self.tk.update()
        self.assertIn("Meier Bruno", vue.lbl_detail.cget("text"))
        self.assertTrue(vue.page_detail.winfo_manager())
        self.assertEqual(vue.arbre.cget("displaycolumns"), ("0",))   # les noms restent à gauche, sans leurs totaux
        net = next(v for v in self.valeurs(vue.arbre_detail) if v[0].startswith("Salaire NET"))
        self.assertEqual((net[1], net[4], net[-1]), ("–", "4'885.50", "9'771.00"))

    def test_une_fiche_odoo_a_cote_de_ses_montants(self):
        fiches_odoo_fictives.deposer("Durand Alice", 2025, 1)
        fiches_odoo_fictives.deposer("Durand Alice", 2025, 1, "_2", brut=1000.0, avs=-53.0)
        self.lire()
        self.o.v_page.set("paye")
        self.o._montrer()
        vue = self.o.etapes["paye"]
        vue.montrer_detail("Durand Alice")
        self.assertEqual([b.instate(["!disabled"]) for b in vue.boutons], [True] + [False] * 11)
        vue.montrer_mois(0)
        self.tk.update()
        self.assertEqual(self.valeurs(vue.arbre_fiche)[-1], ("Salaire net", "4'735.00"))
        self.assertEqual(vue.apercu.chemin.name, "2025-01.pdf")
        self.assertFalse(vue.arbre_detail.master.winfo_manager())
        vue._autre()
        self.assertEqual((vue.apercu.chemin.name, self.valeurs(vue.arbre_fiche)[-1][1]), ("2025-01_2.pdf", "947.00"))
        vue.montrer_mois()
        self.assertTrue(vue.arbre_detail.master.winfo_manager())
        vue.montrer_detail("Meier Bruno")   # sans fiche : ses chiffres viennent de l'Excel de paie
        self.assertFalse(vue.barre_mois.winfo_manager())

    def test_l_annee_par_mois_et_par_poste(self):
        rubriques = fiches_odoo_fictives.fiche_du_releve
        fiches_odoo_fictives.deposer_releve(2025, [("Mars", "Alice Durand", 7, rubriques()), ("Mars", "Alice Durand", 8, rubriques(brut=1000.0))])
        self.lire()
        self.o.v_page.set("paye")
        self.o._montrer()
        vue = self.o.etapes["paye"]
        vue.montrer_detail("Durand Alice")
        self.assertEqual([vue.arbre_detail.heading(c, "text") for c in vue.arbre_detail["columns"]][3:6], ["mars n° 7", "mars n° 8", "avr"])
        net = next(v for v in self.valeurs(vue.arbre_detail) if v[0] == "Salaire net")
        self.assertEqual((net[3], net[4], net[5], net[-1]), ("4'735.00", "735.00", "–", "5'470.00"))
        self.assertIn(("Allocations enfants", "–", "–", "0", "0"), [v[:5] for v in self.valeurs(vue.arbre_detail)])   # un poste à 0 garde sa ligne
        self.assertFalse(vue.barre_mois.winfo_manager())
        self.assertFalse(self.o.section_annee.winfo_manager())
        self.tk.update()
        self.assertTrue(vue.page_liste.winfo_manager())   # les noms restent à gauche
        self.assertEqual(vue.arbre.item(vue.arbre.selection()[0], "values")[0], "Durand Alice")
        self.o.pages["paye"].winfo_toplevel().deiconify()
        vue.choisir_case("5010", "mars n° 8")
        self.tk.update()
        bleues = [w.cget("text") for w in vue.etiquettes if w.winfo_manager() and w.cget("background") == onglet_fiches.BLEU]
        if vue.arbre_detail.winfo_viewable():
            self.assertEqual(bleues, ["mars n° 8", "-265.00"])
            self.assertTrue(vue.arbre_detail.bbox("VERSE"))   # le total de la fiche se voit sans défiler
        vue.montrer_detail("Meier Bruno")
        self.assertTrue(any(x["libelle"].startswith("Salaire NET") for x in vue.postes))   # ses postes viennent de l'Excel de paie
        vue.montrer_liste()
        self.assertFalse(vue.page_detail.winfo_manager())

    def test_la_banque_en_haut_separee_de_la_fiche_et_le_detail_au_clic(self):
        self.lire()
        self.o.v_page.set("paye")
        self.o._montrer()
        vue = self.o.etapes["paye"]
        vue.montrer_detail("Durand Alice")
        self.assertEqual([v[0] for v in self.valeurs(vue.arbre_detail)][:4], ["Payé par la banque", "Date de la banque", "", "Fiche Odoo"])
        self.assertIn("banque", vue.arbre_detail.item(onglet_fiches.paye.BANQUE, "tags"))
        self.o.pages["paye"].winfo_toplevel().deiconify()
        self.tk.update()
        if not vue.arbre_detail.winfo_viewable():
            return
        couleurs = {w.cget("text"): w.cget("foreground") for w in vue.etiquettes if w.winfo_manager()}
        self.assertEqual(couleurs["0"], onglet_fiches.ECART_NUL)
        self.assertEqual([onglet_fiches._encre(x) for x in (0.0, 0.01, -5.0, None)], [onglet_fiches.ECART_NUL, onglet_fiches.ORANGE, onglet_fiches.ORANGE, ""])
        self.assertEqual((vue.total_ecart.cget("text"), vue.total_ecart.cget("foreground")), ("0", onglet_fiches.ECART_NUL))
        x, y, large, haut = vue.arbre_detail.bbox(onglet_fiches.VIDE, "1")
        vue.arbre_detail.event_generate("<ButtonPress-1>", x=x + large // 2, y=y + haut // 2)
        vue.arbre_detail.event_generate("<ButtonRelease-1>", x=x + large // 2, y=y + haut // 2)
        self.assertEqual((vue.choisie, vue.detail_case.cadre), (None, None))   # la ligne vide ne se clique pas
        x, y, large, haut = vue.arbre_detail.bbox(onglet_fiches.paye.BANQUE, "1")
        vue.arbre_detail.event_generate("<ButtonPress-1>", x=x + large // 2, y=y + haut // 2)
        vue.arbre_detail.event_generate("<ButtonRelease-1>", x=x + large // 2, y=y + haut // 2)
        self.assertEqual(vue.choisie, ("BANQUE", "janv"))
        self.assertIsNotNone(vue.detail_case.cadre)
        vue.montrer_detail("Meier Bruno")
        self.assertIsNone(vue.detail_case.cadre)   # elle montrerait les chiffres d'un autre

    def test_revenir_a_tous_les_employes(self):
        self.lire()
        vue = self.o.etapes["paye"]
        vue.arbre.selection_set(vue.arbre.get_children()[1])
        self.tk.update()
        vue.montrer_liste()
        self.tk.update()
        self.assertTrue(vue.page_liste.winfo_manager())
        self.assertEqual(vue.arbre.selection(), ())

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
        self.o._ouvrir_source("paye")
        self.assertEqual(self.ouvrir.call_args.args[0].name, "14_fiches_odoo")
        self.o._sortir_paye()
        self.assertEqual(self.ouvrir.call_args.args[0].name, "Fiches_et_paye_2025.xlsx")

    def test_l_excel_de_la_fiduciaire_reste(self):
        self.lire()
        self.o._generer()
        self.assertTrue((config.DOSSIER_SORTIES_SALAIRES / "Reconciliation_salaires_2025.xlsx").exists())
        self.assertEqual(self.valeurs(self.o.arbre)[-1][0], "Total")

    # ------------------------------------------------------------ badge « Vérifié »

    def montrer(self, cle):
        self.o.v_page.set(cle)
        self.o._montrer()

    def agir(self, cle, texte="contrôlé", oui=True):
        """Clique sur « Vérifier et verrouiller… » ou « Déverrouiller » de la page et répond aux questions."""
        from reconsigliere import bandeau_verification as b
        self.montrer(cle)
        with mock.patch.object(b.simpledialog, "askstring", return_value=texte), mock.patch.object(b, "messagebox") as boite:
            boite.askyesno.return_value = oui
            self.o.bandeau._agir()
        return boite

    def relire_avec(self, **cas):
        """Le classeur de paie change, puis « Lire les documents »."""
        paie_fictive.creer_classeur_paie(self.chemin, verse=cas.pop("verse", None))
        paie_fictive.ajouter_etapes(self.chemin, **cas)
        self.o._lire()

    def test_chaque_page_peut_etre_verifiee(self):
        self.lire()
        assurances_fictives.verifier(2025)
        ajouter("Durand Alice", 2025, contrat("2025-01-01"))
        self.o._afficher()
        verification.verifier(bruts.page("durand-alice", 2025), bruts.du_jour(2025)["durand-alice"])
        for cle in ("paye", "calcul", "reconciliation", "points", "historique", "fiduciaire"):
            self.agir(cle)
            self.assertIn("✔ VÉRIFIÉ", self.o.bandeau.badge.cget("text"), cle)
            self.assertEqual(self.o.bandeau.lbl_alerte.cget("text"), "", cle)
            f = copie.exporter(cle, 2025, verification.etat(copie.page(cle, 2025)).evenement)
            self.assertGreater(openpyxl.load_workbook(f).worksheets[0].max_row, 3)

    def test_la_reconciliation_attend_ses_sources(self):
        self.lire()
        assurances_fictives.verifier(2025)
        self.o._afficher()
        self.agir("paye")
        self.montrer("reconciliation")
        self.assertTrue(self.o.bandeau.btn_action.instate(["disabled"]))
        self.assertEqual(chaine.a_verifier_avant("salaires/reconciliation/2025"), ["Salaires 5. Calcul"])
        self.agir("calcul")
        self.montrer("reconciliation")
        self.assertTrue(self.o.bandeau.btn_action.instate(["!disabled"]))

    def test_le_calcul_attend_les_assurances(self):
        self.lire()
        assurances_fictives.verifier(2025, sauf=("laa",))
        self.o._afficher()
        self.montrer("calcul")
        self.assertTrue(self.o.bandeau.btn_action.instate(["disabled"]))
        self.assertEqual(chaine.a_verifier_avant("salaires/calcul/2025"), ["Accidents (LAA) (Assurances)"])
        self.assertIn("calcul de Reconsigliere", self.o.etapes["calcul"].lbl_message.cget("text"))

    def test_une_source_revoquee_se_voit_sur_la_reconciliation(self):
        self.lire()
        assurances_fictives.verifier(2025)
        self.o._afficher()
        for cle in ("paye", "calcul", "reconciliation"):
            self.agir(cle)
        self.agir("paye")
        self.montrer("reconciliation")
        self.assertIn("À REVOIR", self.o.bandeau.badge.cget("text"))   # plus vert : une source n'est plus vérifiée
        self.assertNotIn("✔", self.o.bandeau.badge.cget("text"))
        self.assertIn("ne sont plus vérifiées : Salaires 4. Fiches et payé", self.o.bandeau.lbl_alerte.cget("text"))

    def test_une_etape_verifiee_garde_ses_chiffres(self):
        self.lire()
        assurances_fictives.verifier(2025)
        self.o._afficher()
        self.agir("calcul")
        avant = self.valeurs(self.o.etapes["calcul"].arbre)
        reconciliation = self.valeurs(self.o.etapes["reconciliation"].arbre)
        self.relire_avec(facteur=1.1)
        self.montrer("calcul")
        self.assertEqual(self.valeurs(self.o.etapes["calcul"].arbre), avant)
        self.assertNotEqual(self.valeurs(self.o.etapes["reconciliation"].arbre), reconciliation)
        self.assertIn("Les documents ont changé depuis la vérification", self.o.bandeau.lbl_alerte.cget("text"))
        self.montrer("reconciliation")
        self.assertIn("Salaires 5. Calcul (ses chiffres ont changé depuis)", chaine.a_verifier_avant("salaires/reconciliation/2025"))
        self.o._exporter_etapes()
        ws = openpyxl.load_workbook(self.ouvrir.call_args.args[0])["5 Calcul"]
        self.assertIn("Copie de la page vérifiée", ws["A2"].value)
        self.assertEqual(ws["D5"].value, 38308.0)

    def test_les_virements_d_une_page_verifiee_ne_changent_pas(self):
        self.lire()
        self.agir("paye")
        self.o._lire()
        self.assertEqual([x["action"] for x in verification.journal(copie.page("paye", 2025))[0]], ["verification"])
        avant = fiche.chemin_fiche(2025).read_bytes()
        wb = openpyxl.load_workbook(self.chemin)
        ws = wb["Bank Transactions 2025"]
        ws.delete_rows(ws.max_row - 1)   # le dernier virement
        wb.save(self.chemin)
        self.o._lire()
        self.assertEqual(fiche.chemin_fiche(2025).read_bytes(), avant)
        self.assertIn("Déverrouille la page", self.o.lbl_lecture.cget("text"))
        self.assertEqual(verification.journal(copie.page("paye", 2025))[0][-1]["action"], "refus")

    def test_l_excel_fiduciaire_ne_contredit_pas_sa_page_verifiee(self):
        self.lire()
        assurances_fictives.verifier(2025)
        self.o._afficher()
        for cle in ("paye", "calcul", "fiduciaire"):
            self.agir(cle)
        self.o._generer()
        self.boite.showerror.assert_not_called()
        f = fiche.chemin_fiche(2025)
        wb = openpyxl.load_workbook(f)
        wb["du"]["B2"] = 1.0
        wb.save(f)
        self.o._generer()
        self.assertIn("Déverrouille la page", self.boite.showerror.call_args.args[1])

    def test_page_vide_ne_se_verifie_pas_et_annee_sans_fichier_reste(self):
        self.lire()
        self.agir("paye")
        self.o.choix.set("2026")
        self.o._afficher()
        self.montrer("paye")
        self.assertTrue(self.o.bandeau.btn_action.instate(["disabled"]))
        self.chemin.unlink()
        fiche.chemin_fiche(2025).unlink()
        for x in (config.DOSSIER_LECTURES_SALAIRES / "2025").iterdir():
            x.unlink()
        self.o.choix.set("2025")
        self.o.actualiser()
        self.assertEqual(self.o.choix.get(), "2025")
        self.assertTrue(self.o.etapes["paye"].arbre.get_children())
        self.assertIn("n'est plus là", self.o.bandeau.lbl_alerte.cget("text"))


if __name__ == "__main__":
    unittest.main()
