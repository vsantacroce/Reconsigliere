"""Tests de Salaires › Assurances (données fictives). Ignorés sans écran ; sous Linux : xvfb-run python -m unittest …"""

import sys
import tempfile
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

import assurances_fictives  # noqa: E402
import paie_fictive  # noqa: E402
import pdf_fictif  # noqa: E402
from reconsigliere import apercu_pdf, assurances, config, installation, lpp, presence, verification, vue_lpp  # noqa: E402

try:
    import pypdfium2  # noqa: F401
    LECTEUR = True
except ImportError:
    LECTEUR = False


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestOngletAssurances(unittest.TestCase):
    def setUp(self):
        from reconsigliere import bandeau_verification, fenetre, onglet_assurances, onglet_salaires
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.tmp = Path(dossier.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        racine = self.tmp / "Reconsigliere"
        installation.creer_dossiers(racine)
        config.definir_racine(racine)
        self.boite, self.demande, self.fichiers = mock.Mock(), mock.Mock(), mock.Mock()
        self.badge_boite, self.badge_demande, self.lpp_boite = mock.Mock(), mock.Mock(), mock.Mock()
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.tmp / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.tmp),
                  mock.patch.object(installation, "ouvrir", mock.Mock()),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox", mock.Mock()),
                  mock.patch.object(onglet_salaires, "messagebox", mock.Mock()),
                  mock.patch.object(onglet_assurances, "messagebox", self.boite),
                  mock.patch.object(vue_lpp, "messagebox", self.lpp_boite),
                  mock.patch.object(onglet_assurances, "simpledialog", self.demande),
                  mock.patch.object(onglet_assurances, "filedialog", self.fichiers),
                  mock.patch.object(bandeau_verification, "messagebox", self.badge_boite),
                  mock.patch.object(bandeau_verification, "simpledialog", self.badge_demande)):
            p.start()
            self.addCleanup(p.stop)
        self.badge_demande.askstring.return_value = ""
        installation.memoriser(racine)
        self.tk = tk.Tk()
        self.f = fenetre.Fenetre(self.tk)
        self.addCleanup(self.f._fermer)
        self.s = self.f.salaires
        self.o = self.s.assurances
        self.s.v_page.set("assurances")
        self.s._montrer()

    def remplir(self, cle="ac", annee=2025):
        self.o.ouvrir(cle, annee)
        for code, v in assurances_fictives.TAUX[cle].items():
            self.o.vars[code].set(str(v))

    def case(self, cle="ac", annee=2025):
        return self.o.boutons[(cle, annee)].cget("text")

    def test_le_tableau_croise_a_une_case_par_assurance_et_par_annee(self):
        assurances_fictives.verifier(2025, sauf=("laa",))
        self.o.actualiser([2024, 2025])
        self.assertEqual({c for c, a in self.o.boutons if a == 2025}, set(assurances.ASSURANCES))
        self.assertEqual((self.case("avs"), self.case("laa"), self.case("avs", 2024)), ("✔ Vérifié", "À vérifier", "À remplir"))
        self.assertEqual(self.o.boutons[("avs", 2025)].cget("background"), "#1f8a4c")
        self.assertEqual(self.s.bandeau.cadre.winfo_manager(), "")   # le badge des étapes n'a pas de sens ici

    def test_enregistrer_puis_verifier_rend_le_bouton_vert(self):
        self.remplir()
        self.assertIn("disabled", self.o.bandeau.btn_action.state())
        self.o._enregistrer()
        self.assertNotIn("disabled", self.o.bandeau.btn_action.state())
        self.badge_boite.askyesno.return_value = True    # aucun PDF : point signalé, V vérifie quand même
        self.o.bandeau.btn_action.invoke()
        self.assertTrue(verification.etat(assurances.page("ac", 2025)).verifiee)
        self.assertIn("disabled", self.o.entrees["AC SAL"].state())
        self.assertIn("disabled", self.o.btn_enregistrer.state())
        self.o.fermer()
        self.assertEqual(self.case(), "✔ Vérifié")

    def test_revoquer_rend_les_cases_modifiables(self):
        assurances_fictives.verifier(2025)
        self.o.ouvrir("ac", 2025)
        self.o.bandeau.btn_action.invoke()
        self.assertNotIn("disabled", self.o.entrees["AC SAL"].state())
        self.o.fermer()
        self.assertEqual(self.case(), "À vérifier")

    def test_une_case_vide_empeche_de_verifier(self):
        self.remplir()
        self.o.vars["AC EMP"].set("")
        self.o._enregistrer()
        self.assertIn("disabled", self.o.bandeau.btn_action.state())
        self.assertIn("AC, employeur", self.o.lbl_etat.cget("text"))
        self.assertIsNone(assurances.lire("ac", 2025)["periodes"][0]["valeurs"]["AC EMP"])

    def test_un_taux_modifie_mais_pas_enregistre_ne_peut_pas_etre_verifie(self):
        self.remplir()
        self.o._enregistrer()
        self.o.vars["AC SAL"].set("2")
        self.assertIn("disabled", self.o.bandeau.btn_action.state())
        self.o.bandeau._verifier()     # même si l'écran change pendant la question
        self.assertFalse(verification.etat(assurances.page("ac", 2025)).verifiee)
        self.assertEqual(self.o.vars["AC SAL"].get(), "2")

    def test_une_actualisation_ne_perd_pas_la_saisie(self):
        self.remplir()
        self.s._afficher()
        self.assertEqual(self.o.vars["AC SAL"].get(), "1.1")

    def test_quitter_sans_enregistrer_demande_confirmation(self):
        self.remplir()
        self.boite.askyesno.return_value = False
        self.o.fermer()
        self.assertEqual(self.o.cle, "ac")
        self.boite.askyesno.return_value = True
        self.o.fermer()
        self.assertEqual((self.o.cle, assurances.lire("ac", 2025)), ("", None))

    def test_un_taux_en_pour_mille_est_refuse_sans_perdre_la_saisie(self):
        self.remplir("laa")
        self.o.vars["AANP SAL"].set("14.09")
        self.assertFalse(self.o._enregistrer())
        self.assertIn("pour mille", self.boite.showerror.call_args.args[1])
        self.assertEqual(self.o.vars["AANP SAL"].get(), "14.09")

    def test_un_taux_change_en_cours_d_annee(self):
        self.remplir("laa")
        self.demande.askinteger.return_value = 3
        self.o._ajouter_serie()
        self.assertEqual(self.o.choix_serie.get(), "mars")
        self.o.vars["AANP SAL"].set("1.4")
        self.o._enregistrer()
        contenu = assurances.lire("laa", 2025)
        self.assertEqual([(p["des"], p["valeurs"]["AANP SAL"]) for p in contenu["periodes"]], [(1, 1.5), (3, 1.4)])
        self.o._retirer_serie()
        self.assertEqual(len(self.o.saisie), 1)
        self.assertIn("disabled", self.o.btn_retirer.state())   # la série de janvier reste

    def test_les_totaux_sont_recalcules(self):
        self.remplir("avs")
        self.assertEqual([e.cget("text") for e, _c in self.o.totaux[-3:]], ["5.30", "5.30", "10.60"])
        self.o.vars["AI SAL"].set("")
        self.assertEqual(self.o.totaux[-3][0].cget("text"), "")

    def test_la_premiere_ouverture_reprend_le_classeur_de_paie(self):
        chemin = config.DOSSIER_SALAIRES / "paie.xlsx"
        paie_fictive.creer_classeur_paie(chemin)
        paie_fictive.ajouter_etapes(chemin)
        self.s.actualiser()
        self.s.choix.set("2025")
        self.s._lire()
        self.o.ouvrir("lpp", 2025)
        self.assertIn("classeur de paie", self.o.lbl_etat.cget("text"))
        self.assertIsNone(assurances.lire("lpp", 2025))      # rien n'est enregistré sans V
        self.assertTrue(all(self.o.saisie[0]["textes"].values()))

    def test_ajouter_et_retirer_un_employe_lpp(self):
        self.o.ouvrir("lpp", 2025)
        self.demande.askstring.return_value = "Durand Alice"
        self.o._ajouter_employe()
        self.assertEqual(lpp.noms(self.o.saisie), ["Durand Alice"])
        self.o._retirer_employe("Durand Alice")
        self.assertEqual(lpp.noms(self.o.saisie), [])

    def textes(self):
        return [w.cget("text") for w in self.o.lpp.parent.winfo_children() if isinstance(w, tk.Label)]

    def ouvrir_lpp(self):
        a, b = assurances.codes_lpp("Durand Alice"), assurances.codes_lpp("Blanc Luc")
        fixe = dict.fromkeys(b, 50.0)
        assurances.enregistrer("lpp", 2025, [{"des": 1, "valeurs": {**dict.fromkeys(a, 100.0), **fixe}}, {"des": 3, "valeurs": {**dict.fromkeys(a, 120.0), **fixe}},
                                             {"des": 7, "valeurs": dict.fromkeys((*a, *b))}])
        self.o.ouvrir("lpp", 2025)

    def test_la_liste_lpp_montre_l_annee_et_le_mois_le_plus_recent_en_orange(self):
        self.ouvrir_lpp()
        self.assertEqual((self.o.lpp.lbl_annee.cget("text"), self.o.ligne_serie.winfo_manager()), ("2025", ""))
        fonds = {w.cget("text"): w.cget("background") for w in self.o.lpp.parent.winfo_children() if isinstance(w, tk.Label)}
        self.assertEqual((fonds["120.00"], fonds["50.00"]), (vue_lpp.FOND_ORANGE, self.o.lpp.fond))
        self.assertIn("janvier à juin", self.textes())
        self.o.ouvrir("ac", 2025)
        self.assertEqual(self.o.ligne_serie.winfo_manager(), "pack")

    def test_un_mois_se_modifie_se_recopie_et_se_verrouille(self):
        self.ouvrir_lpp()
        code = assurances.codes_lpp("Durand Alice")[0]
        self.o.lpp.ouvrir("Durand Alice")
        self.assertEqual(self.s.employe_montre(), "Durand Alice")
        self.o.lpp.vars[f"6|{code}"].set("130")
        self.assertEqual([lpp.du_mois(self.o.saisie, m)[code] for m in (5, 6, 7)], ["120", "130", ""])
        self.o.lpp._recopier(6)               # juillet à décembre sont vides : aucune question
        self.lpp_boite.askyesnocancel.assert_not_called()
        self.o.lpp._verrouiller([6])          # enregistre d'abord ce qui est à l'écran
        self.assertEqual(assurances.lire("lpp", 2025)["periodes"][-1]["valeurs"][code], 130.0)
        self.assertNotIn(f"6|{code}", self.o.lpp.entrees)
        self.assertIn(" Verrouillé", self.textes())
        self.assertIn("1 MOIS VERROUILLÉ SUR 24", self.o.bandeau.badge.cget("text").upper())
        for reponse, attendu in ((None, "130"), (False, "130"), (True, "120")):   # un montant déjà écrit : V décide ; un mois verrouillé : jamais
            self.lpp_boite.askyesnocancel.return_value = reponse
            self.o.lpp._recopier(5)
            self.assertEqual([lpp.du_mois(self.o.saisie, m)[code] for m in (6, 7)], ["130", attendu])
        self.o.lpp._deverrouiller(6)
        self.assertIn(f"6|{code}", self.o.lpp.entrees)

    def test_treize_employes_ou_douze_mois_et_leur_total_tiennent_dans_la_fenetre(self):
        from reconsigliere.affichage import px
        noms = [f"Employé Numéro {i}" for i in range(13)]
        assurances.enregistrer("lpp", 2025, [{"des": 1, "valeurs": {c: 1234.5 for n in noms for c in assurances.codes_lpp(n)}}])
        self.f.montrer_onglet("salaires")
        self.s.v_page.set("assurances")
        self.s._montrer()
        self.o.ouvrir("lpp", 2025)
        self.f.tk.geometry(f"{px(1440)}x{px(800)}")
        for nom in ("", noms[0]):
            self.o.lpp.ouvrir(nom)
            self.f.tk.update()
            if self.f.tk.winfo_width() < px(1440) or self.f.tk.winfo_height() < px(800):
                self.skipTest("écran trop petit")
            cases = self.o.lpp.parent
            self.assertLessEqual(cases.winfo_reqheight(), cases.master.master.winfo_height(), nom)
            self.assertLessEqual(cases.winfo_reqwidth(), cases.master.winfo_width(), nom)
        self.f.tk.geometry(f"{px(1100)}x{px(600)}")   # petite fenêtre : le total reste au bord du bas
        for nom, total in (("", "16'048.50"), (noms[0], "14'814.00")):
            self.o.lpp.ouvrir(nom)
            self.f.tk.update()
            self.f.tk.update()
            self.assertTrue(self.o.lpp.reglage.bas.winfo_ismapped(), nom)
            self.assertIn(total, [w.cget("text") for w in self.o.lpp.reglage.bas.winfo_children()])
        self.o.ouvrir("ac", 2025)
        self.f.tk.update()
        self.assertFalse(self.o.lpp.reglage.bas.winfo_ismapped())

    def test_un_seul_cadenas_a_la_fois(self):
        """Dans la liste : tous les employés. Chez un employé : ses mois."""
        self.ouvrir_lpp()
        self.assertIn("tous les employés", self.o.bandeau.btn_action.cget("text"))
        self.o.lpp.ouvrir("Durand Alice")
        self.assertEqual(self.o.bandeau.btn_action.winfo_manager(), "")
        self.o.ouvrir("ac", 2025)
        self.assertEqual((self.o.bandeau.btn_action.cget("text"), self.o.bandeau.btn_action.winfo_manager()), ("Vérifier et verrouiller…", "pack"))

    def test_de_la_liste_a_un_employe_la_saisie_reste(self):
        self.ouvrir_lpp()
        self.o.lpp.ouvrir("Durand Alice")
        code = assurances.codes_lpp("Durand Alice")[0]
        self.o.lpp.vars[f"2|{code}"].set("77")
        ici = self.o.lieu()
        self.assertTrue(self.o.laisser(("lpp", 2025)))
        self.o.aller(("lpp", 2025))
        self.assertEqual((self.o.lieu(), lpp.du_mois(self.o.saisie, 2)[code]), (("lpp", 2025), "77"))
        self.o.aller(ici)
        self.assertEqual(self.o.lieu(), ("lpp", 2025, "Durand Alice"))

    def test_tous_les_mois_verrouilles_rendent_la_case_verte(self):
        assurances.enregistrer("lpp", 2025, [{"des": 1, "valeurs": dict.fromkeys(assurances.codes_lpp("Durand Alice"), 100.0)}])
        lpp.verrouiller(2025, "Durand Alice", list(range(1, 13)))
        self.o.ouvrir("lpp", 2025)
        self.assertIn("VÉRIFIÉ", self.o.bandeau.badge.cget("text"))
        self.assertIn("disabled", self.o.bandeau.btn_action.state())
        self.o.fermer()
        self.assertEqual(self.case("lpp"), "✔ Vérifié")

    @unittest.skipUnless(LECTEUR, "pypdfium2 absent")
    def test_le_pdf_est_garde_et_affiche(self):
        source = pdf_fictif.ecrire_pdf(self.tmp / "notice.pdf", [["Notice"], ["Suite"]])
        self.fichiers.askopenfilename.return_value = str(source)
        self.remplir()
        self.o._choisir_pdf()
        source.unlink()
        self.assertEqual(self.o.apercu.lbl_page.cget("text"), "Page 1 sur 2")
        self.o.apercu.btn_apres.invoke()
        self.assertEqual(self.o.apercu.lbl_page.cget("text"), "Page 2 sur 2")
        self.assertIsNotNone(self.o.apercu.image)
        self.assertEqual(self.o.vars["AC SAL"].get(), "1.1")   # choisir un PDF ne perd pas la saisie
        self.assertIn("AVS / AI / APG", self.boite.showinfo.call_args.args[1])

    def test_le_choix_du_pdf_est_bloque_sur_une_page_verifiee(self):
        assurances_fictives.verifier(2025)
        self.o.ouvrir("ac", 2025)
        self.assertIn("disabled", self.o.btn_pdf.state())

    def test_un_pdf_efface_est_signale(self):
        assurances.garder_pdf("ac", 2025, pdf_fictif.ecrire_pdf(self.tmp / "notice.pdf", [["Notice"]]))
        for f in (config.DOSSIER_ASSURANCES / "documents").glob("*.pdf"):
            f.unlink()
        self.o.ouvrir("ac", 2025)
        self.assertIn("n'est plus dans le dossier", self.o.apercu.message)
        self.assertIn("disabled", self.o.btn_ouvrir_pdf.state())

    def test_sans_lecteur_de_pdf_la_page_reste_utilisable(self):
        assurances.garder_pdf("ac", 2025, pdf_fictif.ecrire_pdf(self.tmp / "notice.pdf", [["Notice"]]))
        with mock.patch.dict(sys.modules, {"pypdfium2": None}):
            self.remplir()
            texte = self.o.apercu.toile.itemcget(self.o.apercu.toile.find_all()[0], "text")
        self.assertIn("pas encore installé", texte)
        self.assertNotIn("disabled", self.o.btn_ouvrir_pdf.state())
        self.assertTrue(self.o._enregistrer())

    def test_un_fichier_illisible_n_est_pas_remplace(self):
        assurances_fictives.verifier(2025, sauf=("ac",))
        assurances.chemin("ac", 2025).write_text("{", encoding="utf-8")
        self.o.ouvrir("ac", 2025)
        self.assertIn("illisible", self.o.lbl_etat.cget("text"))
        self.assertIn("disabled", self.o.btn_enregistrer.state())


@unittest.skipUnless(LECTEUR, "pypdfium2 absent")
class TestDessin(unittest.TestCase):
    def test_la_page_est_dessinee_a_la_largeur_demandee(self):
        with tempfile.TemporaryDirectory() as d:
            ppm, pages = apercu_pdf.dessiner(pdf_fictif.ecrire_pdf(Path(d) / "a.pdf", [["Texte"], ["b"], ["c"]]), 0, 501)
        entete, dimensions, reste = ppm[:2], ppm.split(b" ")[1:3], ppm.split(b"\n", 1)[1]
        self.assertEqual((entete, pages), (b"P6", 3))
        largeur, hauteur = map(int, dimensions)
        self.assertAlmostEqual(largeur, 501, delta=1)
        self.assertEqual(len(reste), largeur * hauteur * 3)
        self.assertLess(min(reste), 128)          # le texte est noir, le fond blanc
        self.assertEqual(reste[:3], b"\xff\xff\xff")


if __name__ == "__main__":
    unittest.main()
