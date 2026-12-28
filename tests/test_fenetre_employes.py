"""Tests de l'onglet Données de l'employé (personnes fictives). Ignorés sans écran ; sous Linux : xvfb-run python -m unittest …"""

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

from employes_fictifs import ajouter, contrat, verifier  # noqa: E402
from pdf_fictif import ecrire_pdf  # noqa: E402
from reconsigliere import config, employes, installation, presence, verification  # noqa: E402


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestOngletEmployes(unittest.TestCase):
    def setUp(self):
        from reconsigliere import bandeau_verification, fenetre, onglet_employes
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.tmp = Path(dossier.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        racine = self.tmp / "Reconsigliere"
        installation.creer_dossiers(racine)
        config.definir_racine(racine)
        self.boite, self.demande, self.fichiers, self.badge = mock.Mock(), mock.Mock(), mock.Mock(), mock.Mock()
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.tmp / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.tmp),
                  mock.patch.object(installation, "ouvrir", mock.Mock()),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox", mock.Mock()),
                  mock.patch.object(onglet_employes, "messagebox", self.boite),
                  mock.patch.object(onglet_employes, "simpledialog", self.demande),
                  mock.patch.object(onglet_employes, "filedialog", self.fichiers),
                  mock.patch.object(bandeau_verification, "messagebox", mock.Mock()),
                  mock.patch.object(bandeau_verification, "simpledialog", self.badge)):
            p.start()
            self.addCleanup(p.stop)
        self.badge.askstring.return_value = ""
        installation.memoriser(racine)
        installation.ecrire_reglage("annee", 2026)   # l'année du haut
        self.f = fenetre.Fenetre(tk.Tk())
        self.addCleanup(self.f._fermer)
        self.o = self.f.employes
        self.o.annee = 2026
        self.couleurs = {bandeau_verification.VERT: "vérifié", **{v: k for k, v in onglet_employes.COULEURS.items()}}

    def ecrire(self, s, i, **cases):
        for champ, texte in cases.items():
            self.o.vars[s, i, champ].set(texte)

    def etat(self, employe, mois):
        return self.couleurs[self.o.carres[employe, mois].cget("background")]

    def test_nouvel_employe_saisi_puis_verifie(self):
        self.demande.askstring.return_value = "Rossi Paul"
        self.o._nouvel_employe()
        self.ecrire("contrats", 0, debut="16.03.2026", salaire="96'000", taux="80")
        self.assertIn("disabled", self.o.bandeau.btn_action.state())
        self.assertIn("Enregistrer", self.o.bandeau.lbl_raison.cget("text"))
        self.assertTrue(self.o._enregistrer())
        self.assertEqual(self.o.arbre.item(self.o.arbre.get_children()[0], "values")[:5], ("Salaire brut", "", "", "3'303.25", "6'400.00"))
        self.assertIn("arrivée le 16.03.2026", self.o.lbl_changements.cget("text"))
        self.assertEqual((self.o.bandeau.lbl_raison.cget("text"), self.o.bandeau.btn_action.cget("text")), ("", "Vérifier et verrouiller…"))
        self.o.bandeau.btn_action.invoke()
        self.assertEqual(self.o.bandeau.btn_action.cget("text"), "Déverrouiller…")
        self.assertTrue(verification.etat(employes.page("rossi-paul", 2026)).verifiee)
        self.assertIn("disabled", self.o.entrees["contrats", 0, "salaire"].state())
        self.o.fermer()
        self.assertEqual([self.etat("rossi-paul", m) for m in (2, 3, 4)], [employes.ABSENT, employes.CHANGEMENT, "vérifié"])

    def test_pas_de_vert_avant_la_verification(self):
        cle = ajouter("Rossi Paul", 2025, contrat("2025-02-01"), verifie=False)
        self.o.annee = 2025
        self.o.actualiser()
        self.assertEqual(self.etat(cle, 3), employes.COMPLET)
        ouvert = str(self.o.verrous[cle].cget("image"))
        verifier(cle, 2025)
        self.o.actualiser()
        self.assertEqual(self.etat(cle, 3), "vérifié")
        self.assertNotEqual(str(self.o.verrous[cle].cget("image")), ouvert)   # le cadenas s'est fermé

    def test_plus_ajoute_une_modification_dans_l_annee(self):
        ajouter("Rossi Paul", 2025, contrat("2025-02-01", taux=80))
        self.o.actualiser()
        self.o.plus["rossi-paul"].invoke()
        self.assertEqual(self.o.saisie["contrats"][1]["taux"], "80")      # repris du contrat précédent
        self.ecrire("contrats", 1, debut="01.09.2026", taux="100")
        self.assertTrue(self.o._enregistrer())
        self.assertEqual(self.o.vars["contrats", 0, "fin"].get(), "31.08.2026")
        self.o.choix.set("2025")
        self.o._changer_annee()
        self.assertEqual(self.o.contenu["contrats"], [{**contrat("2025-02-01", taux=80.0)}])   # 2025 ne compte que 2025
        self.assertEqual(self.o._apres("contrats"), {1: "2026"})
        self.assertIn("VÉRIFIÉ", self.o.bandeau.badge.cget("text"))
        self.assertEqual(self.o.bandeau.lbl_alerte.cget("text"), "")

    def test_date_fausse_ne_perd_pas_la_saisie(self):
        ajouter("Rossi Paul", 2026, contrat("2026-01-01"), verifie=False)
        self.o.ouvrir("rossi-paul")
        self.ecrire("contrats", 0, debut="31.02.2026")
        self.assertFalse(self.o._enregistrer())
        self.assertIn("31.02.2026", self.boite.showerror.call_args.args[1])
        self.o.actualiser()
        self.assertEqual(self.o.vars["contrats", 0, "debut"].get(), "31.02.2026")

    def test_changer_d_annee_sans_enregistrer_demande_confirmation(self):
        ajouter("Rossi Paul", 2026, contrat("2026-01-01"), verifie=False)
        self.o.ouvrir("rossi-paul")
        self.ecrire("contrats", 0, salaire="70000")
        self.boite.askyesno.return_value = False
        self.o.choix.set("2027")
        self.o._changer_annee()
        self.assertEqual((self.o.annee, self.o.choix.get(), self.o.vars["contrats", 0, "salaire"].get()), (2026, "2026", "70000"))

    def test_pdf_attache_puis_enregistre(self):
        ajouter("Rossi Paul", 2026, contrat("2026-01-01"), verifie=False)
        source = self.tmp / "contrat.pdf"
        ecrire_pdf(source, [["Contrat"]])
        self.fichiers.askopenfilename.return_value = str(source)
        self.o.ouvrir("rossi-paul")
        self.o._choisir_contrat(0)
        self.assertTrue(self.o._enregistrer())
        self.assertEqual(employes.lire("rossi-paul")["contrats"][0]["document"]["nom"], "contrat.pdf")
        self.assertIsNotNone(self.o.chemin_pdf)

    def deux_contrats(self):
        ajouter("Rossi Paul", 2026, contrat("2026-01-01", 36000), contrat("2026-06-16", 72000), verifie=False)
        self.o.ouvrir("rossi-paul")

    def salaire(self, m):
        return self.o.textes_mois[m - 1][-1].cget("text")

    def test_menu_d_un_mois(self):
        self.deux_contrats()
        self.assertEqual((self.salaire(1), self.salaire(6), self.salaire(7)), ("3'000.00", "4'500.00", "6'000.00"))
        self.assertIn("Contrats 1 et 2", self.o.menus[5].get())
        self.o._choisir_mois(4, 1)
        self.assertEqual((self.salaire(3), self.salaire(4), self.salaire(5)), ("3'000.00", "6'000.00", "6'000.00"))
        self.assertIn("Contrat 2", self.o.menus[4].get())                    # mai suit avril
        self.assertIn("Avril : contrat 2", self.o.lbl_pdf.cget("text"))
        self.assertTrue(self.o._modifie())
        self.assertTrue(self.o._enregistrer())
        self.assertEqual(employes.lire("rossi-paul")["choix"], {"2026-04": "2026-06-16"})
        self.o._choisir_mois(4, 0)                                           # le contrat du mois d'avant : plus de choix
        self.assertEqual(self.o.saisie["choix"], {})
        self.o._choisir_mois(6, 0)
        self.assertEqual((self.salaire(6), self.salaire(7)), ("3'000.00", "3'000.00"))
        self.o._choisir_mois(6, 2)                                           # « Contrats 1 et 2, au jour près »
        self.assertEqual(self.salaire(6), "4'500.00")

    def test_le_contrat_du_mois_reste_montre_apres_enregistrer(self):
        self.deux_contrats()
        self.o._voir_mois(5)
        self.o._enregistrer()
        self.assertEqual((self.o.mois, self.o.contrat), (5, 0))
        self.assertIn("Mai : contrat 1", self.o.lbl_pdf.cget("text"))

    def test_les_douze_mois_tiennent_dans_la_fenetre(self):
        from reconsigliere.affichage import px
        self.deux_contrats()
        self.f.montrer_onglet("employes")
        self.f.tk.geometry(f"{px(1440)}x{px(800)}")
        self.f.tk.update()
        toile = self.o.grille_mois.master.master
        if self.f.tk.winfo_width() < px(1440) or self.f.tk.winfo_height() < px(800):
            self.skipTest("écran trop petit")
        self.assertLessEqual(self.o.grille_mois.winfo_reqwidth(), toile.winfo_width())
        self.assertLessEqual(self.o.grille_mois.winfo_reqheight(), toile.winfo_height())

    def test_le_total_de_l_annee_reste_visible(self):
        from reconsigliere.affichage import px
        self.deux_contrats()
        self.f.montrer_onglet("employes")
        self.f.tk.geometry(f"{px(1000)}x{px(560)}")
        self.f.tk.update()
        reglage = self.o.reglage_mois
        self.assertTrue(reglage.bas.winfo_ismapped())
        self.assertEqual([x.cget("text") for x in reglage.bas.winfo_children()], [x.cget("text") for x in self.o.totaux_mois])
        self.assertEqual(reglage.bas.winfo_children()[-1].cget("text"), "55'500.00")
        reglage.toile.yview_moveto(1)                                        # plus bas que le tableau : la vraie ligne est passée
        self.f.tk.update()
        self.assertFalse(reglage.bas.winfo_ismapped())

    def test_le_choix_suit_une_date_corrigee_et_disparait_avec_son_contrat(self):
        self.deux_contrats()
        self.o._choisir_mois(4, 1)
        self.ecrire("contrats", 1, debut="01.07.2026")
        self.assertIn("01.07.2026", self.o.menus[3].get())
        self.assertEqual(self.salaire(6), "3'000.00")                         # sous contrat du 1er au 15 juin seulement
        self.o._retirer("contrats", 0)
        self.assertEqual(self.o.saisie["choix"], {"4": 0})
        self.o._retirer("contrats", 0)
        self.assertEqual(self.o.saisie["choix"], {})

    def test_page_verifiee_bloque_les_menus(self):
        self.deux_contrats()
        self.o._choisir_mois(4, 1)
        self.o._enregistrer()
        self.o.bandeau.btn_action.invoke()
        self.assertTrue(all("disabled" in x.state() for x in self.o.menus))
        self.assertEqual((self.salaire(4), self.o._modifie()), ("6'000.00", False))

    def test_une_ligne_vide_est_ignoree(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01"), impot=[("2026-01-01", None)], verifie=False)
        avant = employes.lire(cle)
        self.o.ouvrir(cle, 2026)
        for s in employes.SECTIONS:   # « + » dans chaque liste, sans rien écrire
            self.o._ajouter(s)
        self.assertNotIn("vide", self.o.lbl_etat.cget("text"))
        self.assertTrue(self.o._enregistrer())
        self.boite.showerror.assert_not_called()
        self.assertEqual(employes.lire(cle), avant)
        self.assertEqual(len(self.o.saisie["impot"]), 1)

    def test_une_ligne_a_moitie_remplie_est_encore_refusee(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01"), verifie=False)
        self.o.ouvrir(cle, 2026)
        self.o._ajouter("impot")
        self.ecrire("impot", 1, raison="permis C")
        self.assertFalse(self.o._enregistrer())
        self.assertIn("Impôt à la source", self.boite.showerror.call_args.args[1])
        self.assertEqual(self.o.saisie["impot"][1]["raison"], "permis C")

    def test_le_choix_d_un_mois_tient_malgre_un_contrat_vide(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01", 36000), contrat("2026-06-01", 72000), verifie=False)
        self.o.ouvrir(cle, 2026)
        self.o._ajouter("contrats")
        self.o.saisie["contrats"].insert(0, self.o.saisie["contrats"].pop())   # la ligne vide avant les autres
        self.o.saisie["choix"] = {"9": 1}
        self.assertTrue(self.o._enregistrer())
        self.assertEqual(employes.lire(cle)["choix"], {"2026-09": "2026-01-01"})

    def test_ajouter_ou_retirer_une_ligne_ne_deplace_pas_la_page(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01"), impot=[("2026-01-01", None)], verifie=False)
        self.f.tk.geometry("1440x760")
        self.f.montrer_onglet("employes")
        self.o.ouvrir(cle, 2026)
        for _ in range(5):
            self.f.tk.update()
        toile = self.o.grille_mois.master.master
        toile.yview_moveto(1)
        haut = toile.canvasy(0)
        self.assertGreater(haut, 0)
        for s in ("impot", "etat_civil", "enfants", "primes"):
            for action in (lambda s=s: self.o._ajouter(s), lambda s=s: self.o._retirer(s, len(self.o.saisie[s]) - 1)):
                action()
                for _ in range(5):
                    self.f.tk.update()
                self.assertAlmostEqual(toile.canvasy(0), haut, delta=2)
        self.assertEqual([x["debut"] for x in self.o.saisie["impot"]], ["01.01.2026"])

    def test_une_date_de_l_annee_suivante(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01"), impot=[("2026-01-01", None)], verifie=False)
        self.o.ouvrir(cle, 2026)
        self.o._ajouter("impot")
        self.ecrire("impot", 1, debut="15.03.2027")
        self.assertTrue(self.o._enregistrer())
        self.boite.showerror.assert_not_called()
        dates = [("01.01.2026", "14.03.2027"), ("15.03.2027", "")]
        self.assertEqual([(x["debut"], x["fin"]) for x in self.o.saisie["impot"]], dates)
        verifier(cle, 2026)
        self.o.ouvrir(cle, 2026)   # verrouillée, la page montre les mêmes lignes
        self.assertEqual([(x["debut"], x["fin"]) for x in self.o.saisie["impot"]], dates)

    def test_une_ligne_finie_avant_l_annee_est_gardee_et_dite(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01"), verifie=False)
        self.o.ouvrir(cle, 2026)
        self.o._ajouter("primes")
        self.ecrire("primes", 0, mois="06.2024", montant="500")
        self.assertTrue(self.o._enregistrer())
        self.assertIn("avant 2026", self.o.lbl_etat.cget("text"))
        self.assertEqual(employes.lire(cle)["primes"][0]["mois"], "2024-06")

    def test_un_contrat_de_l_annee_suivante_ne_prend_pas_la_place(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01"), contrat("2027-01-01", 90000), verifie=False)
        self.o.ouvrir(cle, 2026)
        self.assertEqual((len(self.o.saisie["contrats"]), self.o.contrat), (2, 0))   # à droite, le PDF du contrat de 2026
        self.assertFalse(self.o._modifie())

    def test_la_molette_ne_change_aucun_menu(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01"), verifie=False)
        self.f.montrer_onglet("employes")
        self.o.ouvrir(cle, 2026)
        self.f.tk.update()
        for menu, valeur in ((self.o.entrees["etat_civil", 0, "etat"], "célibataire"), (self.o.choix, "2026")):
            for geste in ({"sequence": "<MouseWheel>", "delta": -120}, {"sequence": "<Button-5>"}, {"sequence": "<Button-4>"}):
                menu.event_generate(**geste)
            self.f.tk.update()
            self.assertEqual(menu.get(), valeur)
            self.assertEqual(str(menu.bind_class("TCombobox", "<MouseWheel>")), "")
        self.assertFalse(self.o._modifie())

    def _colonne_fin(self, m):
        return self.o.textes_mois[m - 1][5].cget("text")

    def test_une_fin_apres_l_annee_est_montree(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-12-01", taux=50.0, fin="2027-02-14"), verifie=False)
        employes.enregistrer(cle, 2027, {**employes.lignes_de(employes.lire(cle), 2027), "contrats": [
            contrat("2026-12-01", taux=50.0, fin="2027-02-14"), contrat("2027-02-15", fin="2027-08-31")]})
        self.o.ouvrir(cle, 2026)
        self.assertEqual((self._colonne_fin(11), self._colonne_fin(12)), ("", "14.02.2027"))
        verifier(cle, 2026)
        self.o.ouvrir(cle, 2026)   # la copie vérifiée ne garde pas cette fin : elle vient du fichier
        self.assertTrue(self.o.verrouillee)
        self.assertEqual((self._colonne_fin(12), self.o.vars["contrats", 0, "fin"].get()), ("14.02.2027", "14.02.2027"))
        self.assertTrue(self.o.bandeau.etat.intacte)

    def test_la_fin_du_31_decembre_et_sans_fin(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01", fin="2026-12-31"), verifie=False)
        self.o.ouvrir(cle, 2026)
        self.assertEqual(self._colonne_fin(12), "31.12.2026")
        self.ecrire("contrats", 0, fin="")
        self.assertEqual(self._colonne_fin(12), "sans fin")

    def test_liste_seulement_les_presents(self):
        ajouter("Rossi Paul", 2025, contrat("2025-01-01", fin="2025-12-31"), verifie=False)
        ajouter("Blanc Anne", 2026, contrat("2026-01-01"), verifie=False)
        self.o.actualiser()
        self.assertEqual(list(self.o.plus), ["blanc-anne"])
        self.demande.askstring.return_value = "Rossi Paul"                    # un ancien employé revient
        self.o._nouvel_employe()
        self.assertEqual((self.o.employe, self.o.annee, len(self.o.saisie["contrats"])), ("rossi-paul", 2026, 1))
        self.o._retirer("contrats", 0)
        self.assertEqual(len(employes.lire("rossi-paul")["contrats"]), 1)

    def test_retirer(self):
        ajouter("Rossi Paul", 2026, contrat("2026-01-01"), verifie=False)
        self.o.ouvrir("rossi-paul")
        self.o._retirer_employe()
        self.assertEqual((self.o.employe, employes.liste()), ("", []))

    def test_fichier_abime(self):
        cle = ajouter("Rossi Paul", 2026, contrat("2026-01-01"), verifie=False)
        self.o.ouvrir(cle)
        employes.chemin(cle).write_text("{", encoding="utf-8")
        self.o.actualiser()
        self.assertIn("illisible", self.o.lbl_etat.cget("text"))
        self.assertIn("disabled", self.o.btn_enregistrer.state())
        self.o.fermer()

    def test_chaine_ouvre_la_bonne_annee(self):
        from reconsigliere import vue_chaine
        ajouter("Rossi Paul", 2025, contrat("2025-02-01"))
        self.o.actualiser()
        vue_chaine.montrer_page(self.f, "employes", 2025)
        self.assertEqual(self.o.annee, 2025)
        self.assertEqual(vue_chaine.page_affichee(self.f, "employes"), ("employes", 2025))


if __name__ == "__main__":
    unittest.main()
