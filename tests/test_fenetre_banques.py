"""Tests de l'onglet Banques (données fictives). Ignorés sans écran ; sous Linux : xvfb-run python -m unittest …"""

import json
import sys
import tempfile
import unittest
from datetime import datetime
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

import releves_fictifs as rf  # noqa: E402
from reconsigliere import config, installation, presence, verification  # noqa: E402
from reconsigliere.banques import copie, journal, officiel, releve, travail  # noqa: E402


def ch(numero, champ, nouvelle, ancienne=""):
    return {"numero": numero, "champ": champ, "ancienne": ancienne, "nouvelle": nouvelle, "etat": "validé", "motif": "dicté"}


@unittest.skipUnless(ECRAN, "pas d'écran")
class Onglet(unittest.TestCase):
    POINTS_PAR_POUCE = None   # l'écran tel quel

    def setUp(self):
        from reconsigliere import bandeau_verification, fenetre, onglet_banques
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dossier = Path(self._tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        racine = self.dossier / "Reconsigliere"
        installation.creer_dossiers(racine)
        config.definir_racine(racine)
        self.boite, self.fichiers, self.ouvrir, self.question = mock.Mock(), mock.Mock(), mock.Mock(), mock.Mock()
        self.question.askstring.return_value = "contrôlé"
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.dossier / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.dossier),
                  mock.patch.object(installation, "ouvrir", self.ouvrir),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox", mock.Mock()),
                  mock.patch.object(onglet_banques, "messagebox", self.boite),
                  mock.patch.object(bandeau_verification, "messagebox", self.boite),
                  mock.patch.object(bandeau_verification, "simpledialog", self.question),
                  mock.patch.object(onglet_banques, "filedialog", self.fichiers)):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(racine)
        installation.ecrire_reglage("annee", 2025)   # l'année du haut
        self.tk = tk.Tk()
        echelle = self.tk.tk.call("tk", "scaling")
        if self.POINTS_PAR_POUCE:
            self.tk.tk.call("tk", "scaling", self.POINTS_PAR_POUCE / 72)
        self.f = fenetre.Fenetre(self.tk)
        self.addCleanup(self.f._fermer)
        self.addCleanup(self.tk.tk.call, "tk", "scaling", echelle)   # elle reste réglée pour les fenêtres suivantes
        self.o = self.f.banques

    def ajouter(self):
        self.fichiers.askopenfilenames.return_value = (
            str(rf.zkb(self.dossier / "zkb.csv")), str(rf.excel(self.dossier / "BCV CHF.xlsx", rf.BCV)))
        self.o._ajouter()

    def ouvrir_zkb(self):
        self.ajouter()
        self.o.choix_compte.set("ZKB-CHF")
        self.o._changer()

    def ouvrir_travail(self):
        """La page de l'année, une fois les douze mois du relevé verrouillés."""
        self.ouvrir_zkb()
        releve.verrouiller("ZKB-CHF", 2025, 12, releve.mois("ZKB-CHF", 2025))
        self.o.montrer_page("travail")
        self.o._verifier()

    def valeurs(self, arbre):
        return [arbre.item(i, "values") for i in arbre.get_children()]


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestTailles(Onglet):
    """L'écran du PC de V : Windows à 200 %, plein écran 2880 × 1800 moins la barre du titre et celle des tâches."""
    POINTS_PAR_POUCE = 192

    def taille_du_pc(self, largeur, hauteur):
        """Une taille de fenêtre du PC de V, en points d'écran, avec les tableaux à 130 %."""
        from reconsigliere import tableaux
        self.addCleanup(tableaux.agrandir, self.tk, 0)
        self.f.montrer_onglet("banques")
        self.o.arbre_mois.selection_set("12")   # un mois qui a des écritures
        tableaux.agrandir(self.tk, 3)
        self.tk.geometry(f"{largeur}x{hauteur}")
        for _ in range(5):
            self.tk.update()
        if (self.tk.winfo_width(), self.tk.winfo_height()) != (largeur, hauteur):
            self.skipTest("la fenêtre ne peut pas prendre cette taille ici")

    def entieres(self, arbre):
        """Les lignes que l'on voit en entier."""
        places = {i: arbre.bbox(i) for i in arbre.get_children()}
        return [i for i, b in places.items() if b and b[1] + b[3] <= arbre.winfo_height()]

    def assert_colonnes_entieres(self, arbre, nombre=None):
        colonnes = arbre["columns"][:nombre]
        self.assertLessEqual(sum(arbre.column(c, "width") for c in colonnes), arbre.winfo_width())

    def test_plein_ecran_les_douze_mois_se_voient_ensemble(self):
        self.ouvrir_zkb()
        self.taille_du_pc(2880, 1640)
        self.assertEqual(self.entieres(self.o.arbre_mois), [str(m) for m in range(1, 13)])
        self.assertTrue(self.entieres(self.o.arbre_ecritures))
        self.o.choix_compte.set("Tous les comptes")
        self.o.montrer_page("travail")
        self.o._changer()
        self.tk.update()
        self.assert_colonnes_entieres(self.o.arbre_comptes)

    def test_par_employe_tient_dans_les_deux_tailles(self):
        from tkinter import font, ttk
        from reconsigliere import tableaux
        self.ouvrir_zkb()
        self.o.montrer_page("travail")
        self.o.v_vue.set("employes")
        self.o._montrer_page()
        numero = self.o.arbre_versements.get_children()[0].split(" ", 1)[1]
        journal.ecrire("ZKB-CHF", 2025, [ch(numero, "note", "Étiquettes : Salaire septembre, Remboursement")], "V", "dictée")
        self.o._recharger()
        for taille in ((2880, 1640), (2106, 1500)):
            tableaux.agrandir(self.tk, 0)
            self.taille_du_pc(*taille)
            self.o.montrer_page("travail")
            self.o.v_vue.set("employes")
            self.o._montrer_page()
            self.tk.update()
            for arbre in (self.o.arbre_employes, self.o.arbre_versements):
                self.assertTrue(self.entieres(arbre), taille)
                self.assert_colonnes_entieres(arbre, 3)   # l'étiquette, la date et le montant se voient sans défiler
            police = font.nametofont(tableaux.NORMAL, root=self.tk)
            self.assertIn("Salaire septembre + Remboursement", [self.o.arbre_versements.set(i, "0") for i in self.o.arbre_versements.get_children()])
            for arbre, colonnes in ((self.o.arbre_versements, "01"), (self.o.arbre_employes, "2")):
                for i in arbre.get_children():
                    for c in colonnes:   # chaque texte se lit en entier, quelle que soit la police
                        self.assertLess(police.measure(arbre.set(i, c)), arbre.column(c, "width"), arbre.set(i, c))
            gras = font.Font(root=self.tk, font=ttk.Style(self.tk).lookup("Onglet.TRadiobutton", "font", ["selected"]))
            for bouton in self.o.barre.winfo_children():
                self.assertLess(gras.measure(bouton.cget("text")) + 10, bouton.winfo_width(), bouton.cget("text"))   # écrit en entier

    def test_sous_la_bande_de_claude_les_ecritures_gardent_des_lignes_entieres(self):
        self.ouvrir_zkb()
        self.taille_du_pc(2880, 1640)
        self.f.pilote.montrer_bande("Claude a affiché cette page.", [])
        self.tk.update()
        self.assertGreaterEqual(len(self.entieres(self.o.arbre_ecritures)), 5)
        self.o.arbre_ecritures.selection_set("3")
        self.tk.update()
        self.assertGreaterEqual(len(self.entieres(self.o.arbre_ecritures)), 5)
        self.f.pilote.cacher()
        self.o.arbre_ecritures.selection_set(())
        self.o._detailler("")
        self.tk.update()
        self.assertEqual(len(self.entieres(self.o.arbre_mois)), 12)   # sans la bande, les douze mois passent d'abord

    def test_filtres_entiers_au_dessus_de_la_liste(self):
        self.ouvrir_zkb()
        self.o.montrer_page("travail")
        for largeur in (2880, 2000):
            self.taille_du_pc(largeur, 1500)
            self.assertTrue(self.o.filtres.winfo_viewable())
            self.assertLessEqual(self.o.filtres.winfo_reqwidth(), self.o.filtres.winfo_width())
            self.assertLess(self.o.filtres.winfo_rooty(), self.o.arbre_travail.winfo_rooty())

    def test_petite_fenetre_la_liste_commence_a_janvier_et_rien_n_est_coupe(self):
        from tkinter import font
        from reconsigliere import tableaux
        self.ouvrir_zkb()
        self.taille_du_pc(2106, 1500)
        self.assertEqual(self.entieres(self.o.arbre_mois)[0], "1")
        self.assertTrue(self.entieres(self.o.arbre_ecritures))
        self.assert_colonnes_entieres(self.o.arbre_mois, 2)   # le mois et son état ; les totaux sont au-dessus des transactions
        self.assert_colonnes_entieres(self.o.arbre_ecritures)
        police = font.nametofont(tableaux.NORMAL, root=self.tk)
        for texte in ("En cours, jusqu'au 30.12", "Le relevé s'arrête au 30.12", "Il manque des écritures", "Verrouillé le 28.12.2026"):
            self.assertLess(police.measure(texte), self.o.arbre_mois.column("1", "width"), texte)
        self.o.choix_compte.set("Tous les comptes")
        self.o.montrer_page("travail")
        self.o._changer()
        self.tk.update()
        self.assert_colonnes_entieres(self.o.arbre_comptes, 2)   # « Verrouillé jusqu'à » se voit sans défiler


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestOngletBanques(Onglet):
    def test_vide(self):
        self.o.actualiser()
        self.assertIn("Ajouter un relevé", self.o.lbl_message.cget("text"))

    def test_tous_les_comptes(self):
        self.ajouter()
        lignes = self.valeurs(self.o.arbre_comptes)
        self.assertEqual([l[0] for l in lignes], ["BCV-CHF", "ZKB-CHF"])
        self.assertEqual(lignes[1][2:7], ("10'000.00", "5'000.00", "-10'526.10", "4'473.90", "juste"))
        self.o.arbre_comptes.selection_set("ZKB-CHF")
        self.tk.update()
        self.assertEqual(self.o.choix_compte.get(), "ZKB-CHF")

    def test_a_l_ouverture_toutes_les_transactions_puis_un_clic_mene_au_releve(self):
        self.ajouter()
        lignes = self.valeurs(self.o.arbre_toutes)
        self.assertEqual(lignes[0][:3], ("Décembre", "", "4 transactions"))
        self.assertEqual(lignes[1], ("24.12.2025", "ZKB-CHF", "Debit salary (2)", "", "-9'000.00", "4'473.90"))
        self.assertEqual(lignes[4][3:5], ("5'000.00", ""))          # une entrée
        self.assertEqual([l[1] for l in lignes if l[1]], ["ZKB-CHF"] * 4 + ["BCV-CHF"] * 3)   # la plus récente en haut
        self.o.arbre_toutes.selection_set("ZKB-CHF 3")
        self.tk.update()
        self.assertEqual((self.o.lieu(), self.o.mois_choisi), (("ZKB-CHF", 2025, "releve"), 12))
        self.assertEqual(self.o.arbre_ecritures.selection(), ("3",))
        self.assertEqual(self.o.lbl_mois.cget("text"), "Décembre 2025 : 4 transactions")

    def test_les_etapes_se_voient_des_l_ouverture(self):
        self.f.montrer_onglet("banques")
        self.ajouter()
        self.tk.update()
        o = self.o
        self.assertIsNone(o._compte())
        self.assertTrue(all(b.winfo_viewable() for b in o.boutons.values()))
        self.assertEqual((o.v_etape.get(), o.arbre_toutes.winfo_viewable(), o.arbre_comptes.winfo_viewable()), ("releve", 1, 0))
        self.assertTrue(o.boutons["historique"].instate(["disabled"]))
        for etape, arbre in (("employes", o.arbre_versements), ("travail", o.arbre_comptes), ("releve", o.arbre_toutes)):
            o.boutons[etape].invoke()
            self.tk.update()
            self.assertTrue(arbre.winfo_viewable() and arbre.get_children(), etape)
        o.boutons["employes"].invoke()
        lieu = o.lieu()
        o._choisir_compte("ZKB-CHF")
        o.montrer_page("historique")
        o._choisir_compte("Tous les comptes")   # l'historique vaut pour un seul compte
        self.assertEqual((o.v_etape.get(), o.lieu()), ("releve", (None, 2025, "")))
        o.aller(lieu)
        self.assertEqual((o.v_etape.get(), o.lieu()), ("employes", (None, 2025, "employes")))

    def test_une_carte_par_compte(self):
        self.ajouter()
        textes = lambda c: [w.cget("text") for w in self.o.cartes[c].winfo_children()]  # noqa: E731
        self.assertEqual(textes("Tous les comptes"), ["Tous les comptes", "2 comptes", "7 transactions"])
        self.assertEqual(textes("ZKB-CHF"), ["ZKB-CHF", "4'473.90 CHF", "4 transactions"])
        self.o._choisir_compte("ZKB-CHF")
        self.assertEqual(self.o.choix_compte.get(), "ZKB-CHF")
        fonds = {c: str(w.cget("background")) for c, w in self.o.cartes.items()}
        self.assertEqual([c for c, f in fonds.items() if f != "#ffffff"], ["ZKB-CHF"])

    def test_par_employe_a_son_bouton(self):
        self.ouvrir_zkb()
        self.o.v_etape.set("employes")
        self.o._changer_etape()
        self.assertEqual(self.o.lieu(), ("ZKB-CHF", 2025, "employes"))
        self.o.montrer_page("travail")
        self.assertEqual((self.o.v_etape.get(), self.o.lieu()[2]), ("travail", "travail"))

    def test_listes_et_totaux(self):
        self.ouvrir_zkb()
        self.assertEqual(len(self.o.arbre_mois.get_children()), 12)
        self.assertEqual(len(self.o.arbre_travail.get_children()), 8)
        self.assertIn("4'473.90", self.o.lbl_totaux.cget("text"))
        self.assertIn("juste", self.o.lbl_totaux.cget("text"))

    def test_correction_deposee_pendant_l_affichage(self):
        self.ouvrir_zkb()
        journal.ecrire("ZKB-CHF", 2025, [ch("3", "categorie", "Ventes")], "V", "c'est une vente")
        self.o._verifier()
        self.assertIn("Ventes", self.o.arbre_travail.item("3", "values"))
        self.assertIn("nouveau", self.o.arbre_travail.item("3", "tags"))
        self.assertEqual(len(self.o.arbre_historique.get_children()), 1)

    def test_filtre(self):
        self.ouvrir_zkb()
        self.o.v_recherche.set("transport")
        self.tk.update()
        self.assertEqual(self.o.arbre_travail.get_children(), ("2", "2.1"))

    def test_annuler(self):
        self.ouvrir_zkb()
        journal.ecrire("ZKB-CHF", 2025, [ch("3", "categorie", "Ventes")], "V", "")
        self.o._verifier()
        self.boite.askyesno.return_value = True
        self.o.arbre_historique.selection_set(self.o.arbre_historique.get_children()[0])
        self.o._annuler()
        self.assertEqual(travail.construire("ZKB-CHF", 2025)["categories"][""], -5526.1)
        self.assertEqual(len(self.o.arbre_historique.get_children()), 2)

    def test_liste_officielle_modifiee_a_refaire(self):
        self.ouvrir_zkb()
        f = officiel.dossier("ZKB-CHF", 2025) / "officiel.csv"
        f.write_bytes(f.read_bytes().replace(b"5000.00", b"5555.00"))
        self.o._verifier()
        self.assertTrue(self.o.btn_refaire.winfo_manager())
        self.o._refaire()
        self.assertFalse(self.o.btn_refaire.winfo_manager())

    # -------------------------------------------------------- relevé bancaire

    def test_verrouiller_jusqu_au_mois_propose_puis_un_seul_deverrouille(self):
        self.ouvrir_zkb()
        self.assertEqual(self.o.v_page.get(), "releve")
        self.assertFalse(self.o.bandeau.place.winfo_manager())
        self.assertEqual(self.o.btn_verrouiller.cget("text"), "Verrouiller jusqu'à novembre")   # décembre : rien ne prouve sa fin
        self.assertEqual(self.valeurs(self.o.arbre_mois)[11][1:3], ("Le relevé s'arrête au 24.12", "4"))
        self.o.btn_verrouiller.invoke()
        etats = [l[1] for l in self.valeurs(self.o.arbre_mois)]
        self.assertTrue(all(e.startswith("Verrouillé le") for e in etats[:11]))
        self.assertFalse(etats[11].startswith("Verrouillé"))
        self.boite.showwarning.assert_not_called()
        self.o.arbre_mois.selection_set("3")
        self.tk.update()
        self.assertTrue(self.o.btn_verrouiller.instate(["disabled"]))
        self.o.btn_ouvrir_mois.invoke()
        self.tk.update()
        self.assertEqual([i + 1 for i, l in enumerate(self.valeurs(self.o.arbre_mois)) if l[1] == "Complet"], [3])
        self.assertEqual(self.o.arbre_mois.selection(), ("3",))

    def test_decembre_se_verrouille_si_v_le_choisit(self):
        self.ouvrir_zkb()
        self.o.arbre_mois.selection_set("12")
        self.tk.update()
        self.assertEqual(len(self.o.arbre_ecritures.get_children()), 8)
        self.assertEqual(self.o.arbre_ecritures.item("4", "values")[1:], ("Debit salary (2)", "", "-9'000.00", "4'473.90"))
        self.o.btn_verrouiller.invoke()
        self.assertTrue(verification.etat(releve.page("ZKB-CHF", 2025, 12)).verifiee)
        self.o.choix_compte.set("Tous les comptes")
        self.o._changer()
        self.assertEqual([l[1] for l in self.valeurs(self.o.arbre_comptes)], ["", "décembre"])

    def test_ecriture_manquante_dit_laquelle(self):
        self.fichiers.askopenfilenames.return_value = (str(rf.zkb(self.dossier / "zkb.csv", [*rf.LIGNES_ZKB[:3], *rf.LIGNES_ZKB[4:]])),)
        self.o._ajouter()
        self.o.choix_compte.set("ZKB-CHF")
        self.o._changer()
        self.o.arbre_mois.selection_set("12")
        self.tk.update()
        self.assertTrue(self.o.btn_verrouiller.instate(["disabled"]))
        self.assertIn("il manque des écritures", self.o.lbl_empeche.cget("text"))
        self.assertIn("le solde attendu", self.o.lbl_alerte.cget("text"))

    def test_mois_ouverts_en_orange_dans_travail(self):
        self.ouvrir_zkb()
        self.assertIn("ouvert", self.o.arbre_travail.item("1", "tags"))
        self.ouvrir_travail()
        self.assertNotIn("ouvert", self.o.arbre_travail.item("1", "tags"))

    def test_versements_aux_employes_sur_fond_vert(self):
        """Le fond est vert, le texte garde la couleur de son état : le texte vert reste celui d'une page vérifiée."""
        from reconsigliere import bandeau_verification
        self.ouvrir_zkb()
        a = self.o.arbre_travail
        verts = [i for i in a.get_children() if "employe" in a.item(i, "tags")]
        salaires = [i for i in a.get_children() if str(a.item(i, "values")[2]).startswith("Debit salary")]
        self.assertEqual(verts, [salaires[0], f"{salaires[0]}.1", f"{salaires[0]}.2"])
        self.assertNotIn("ouvert", a.item(verts[0], "tags"))
        self.assertEqual(str(a.tag_configure("employe", "foreground")), "")
        self.assertNotEqual(str(a.tag_configure("employe", "background")), bandeau_verification.VERT)
        self.assertIn(travail.A_COMPLETER, a.item(verts[1], "tags"))

    def par_employe(self):
        self.o.montrer_page("travail")
        self.o.v_vue.set("employes")
        self.o._montrer_page()

    def test_par_employe_montre_tous_les_versements_de_la_personne_choisie(self):
        self.ouvrir_zkb()
        self.par_employe()
        o = self.o
        self.assertGreater(len(o.arbre_employes.get_children()), 1)
        attendu = travail.versements_employes(o.vue["lignes"])
        vus = []
        for nom in o.arbre_employes.get_children():
            o.arbre_employes.selection_set(nom)
            self.tk.update()
            self.assertEqual(len(o.arbre_versements.get_children()), int(o.arbre_employes.item(nom, "values")[1]))
            self.assertTrue(o.lbl_employe.cget("text").startswith(nom))
            vus += [i.split(" ", 1)[1] for i in o.arbre_versements.get_children()]
        self.assertEqual(sorted(vus), sorted(l["numero"] for l in o.vue["lignes"] if l["numero"] in attendu and l["compte"]))

    def test_par_employe_suit_une_correction_et_le_retour_a_la_souris(self):
        self.ouvrir_zkb()
        self.par_employe()
        lieu = self.o.lieu()
        numero = next(l["numero"] for l in self.o.vue["lignes"] if l["numero"] in travail.versements_employes(self.o.vue["lignes"]) and l["compte"])
        journal.ecrire("ZKB-CHF", 2025, [ch(numero, "employe", "Modele")], "V", "dictée")
        self.o._recharger()
        self.assertIn("Modele", self.o.arbre_employes.get_children())
        self.o.montrer_page("travail")   # la chaîne et la télécommande ouvrent toutes les écritures
        self.assertEqual(self.o.lieu()[2], "travail")
        self.o.aller(lieu)
        self.assertEqual(self.o.lieu(), lieu)

    def test_etiquette_a_gauche_puis_celle_que_v_dicte(self):
        self.ouvrir_zkb()
        self.par_employe()
        arbre = self.o.arbre_versements
        self.assertEqual(arbre.heading(arbre["columns"][0], "text"), "Étiquettes")
        numero = arbre.get_children()[0].split(" ", 1)[1]
        self.assertTrue(arbre.item(arbre.get_children()[0], "values")[0].startswith("Salaire"))
        journal.ecrire("ZKB-CHF", 2025, [ch(numero, "note", "Étiquettes : Bonus, Prêt")], "V", "dictée")
        self.o._recharger()
        self.assertEqual(arbre.item(f"ZKB-CHF {numero}", "values")[0], "Bonus + Prêt")

    def test_nom_de_l_employe_affiche_sans_etre_enregistre(self):
        self.ouvrir_zkb()
        a = self.o.arbre_travail
        verts = [i for i in a.get_children() if "employe" in a.item(i, "tags")]
        colonne = [a.heading(c, "text") for c in a["columns"]].index("Employé")
        self.assertTrue(a.item(verts[1], "values")[colonne])
        self.assertEqual({l["employe"] for l in self.o.vue["lignes"]}, {""})

    def test_libelle_corrige_dans_travail_seulement(self):
        self.ouvrir_zkb()
        journal.ecrire("ZKB-CHF", 2025, [ch("1", "libelle_corrige", "Frais du compte")], "V", "")
        self.o._verifier()
        self.assertEqual(self.o.arbre_travail.item("1", "values")[2], "Frais du compte")
        self.assertEqual(self.o.arbre_ecritures.exists("1") and self.o.arbre_ecritures.item("1", "values")[1] or "", "")
        self.o.arbre_mois.selection_set("12")
        self.tk.update()
        self.assertEqual(self.o.arbre_ecritures.item("1", "values")[1], "Account maintenance")

    # -------------------------------------------------------- badge

    def test_l_annee_attend_les_douze_mois(self):
        self.ouvrir_zkb()
        self.o.montrer_page("travail")
        self.assertTrue(self.o.bandeau.place.winfo_manager())
        self.assertTrue(self.o.bandeau.btn_action.instate(["disabled"]))
        self.ouvrir_travail()
        self.assertFalse(self.o.bandeau.btn_action.instate(["disabled"]))

    def test_page_verifiee_montre_sa_copie_et_les_refus(self):
        self.ouvrir_travail()
        self.o.bandeau._agir()
        self.assertIn("VÉRIFIÉ le", self.o.bandeau.badge.cget("text"))
        self.assertIn("verrouillée", self.o.lbl_message.cget("text"))
        d = officiel.dossier("ZKB-CHF", 2025) / "journal"
        d.mkdir(exist_ok=True)
        (d / "dicte.json").write_text(json.dumps({"le": datetime.now().astimezone().isoformat(), "auteur": "V", "demande": "",
                                                  "changements": [ch("3", "categorie", "Ventes")]}), encoding="utf-8")
        self.o._verifier()
        self.assertNotIn("Ventes", self.o.arbre_travail.item("3", "values"))
        self.assertIn("1 correction(s) refusée(s)", self.o.lbl_alerte.cget("text"))
        self.assertEqual(self.valeurs(self.o.arbre_historique)[0][7], "refusé")

    def test_points_a_verifier_demandent_confirmation(self):
        self.ouvrir_travail()
        self.boite.askyesno.return_value = False
        self.o.bandeau._agir()
        self.assertIn("à compléter", self.boite.askyesno.call_args[0][1])
        self.assertFalse(verification.etat("banques/ZKB-CHF/2025").verifiee)

    def test_correction_arrivee_pendant_la_question(self):
        """La liste se recharge derrière la boîte de dialogue : la page n'est pas certifiée avec des chiffres jamais contrôlés."""
        self.ouvrir_travail()

        def repondre(*_a, **_k):
            journal.ecrire("ZKB-CHF", 2025, [ch("3", "categorie", "Ventes")], "V", "")
            self.o._verifier()
            return "contrôlé"
        self.question.askstring.side_effect = repondre
        self.o.bandeau._agir()
        self.assertFalse(verification.etat("banques/ZKB-CHF/2025").verifiee)
        self.boite.showwarning.assert_called_once()

    def test_verifiee_sur_un_autre_pc(self):
        self.ouvrir_travail()
        verification.verifier("banques/ZKB-CHF/2025", copie.relire("ZKB-CHF", 2025))
        self.o._verifier()
        self.assertIn("VÉRIFIÉ le", self.o.bandeau.badge.cget("text"))
        self.o.choix_compte.set("Tous les comptes")
        self.o._changer()
        self.assertEqual([l[-1][:10] for l in self.valeurs(self.o.arbre_comptes)], ["à vérifier", "✔ vérifié "])

    def test_liste_disparue_apres_verification(self):
        self.ouvrir_travail()
        self.o.bandeau._agir()
        (officiel.dossier("ZKB-CHF", 2025) / "officiel.csv").unlink()
        self.o._verifier()
        self.assertEqual(len(self.o.arbre_travail.get_children()), 8)
        self.assertIn("n'est plus là", self.o.bandeau.lbl_alerte.cget("text"))

    def test_exporter(self):
        self.ouvrir_zkb()
        self.o._exporter()
        self.assertTrue((config.DOSSIER_SORTIES_BANQUES / "Banque_ZKB-CHF_2025.xlsx").exists())
        self.ouvrir.assert_called_once()


if __name__ == "__main__":
    unittest.main()
