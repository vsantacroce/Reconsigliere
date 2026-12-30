"""L'année choisie en haut : tous les onglets la suivent. Ignoré sans écran ; sous Linux : xvfb-run python -m unittest …"""

import unittest
from unittest import mock

import isolement  # noqa: F401
import test_fenetre_retour
from test_fenetre_retour import ECRAN, PRECEDENT, SUIVANT

from reconsigliere import annee_choisie, installation, verification

ANNUELS = ("banques", "documents", "employes", "salaires", "plan", "partenaires", "annee")


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestAnneeChoisie(test_fenetre_retour.Gestes):
    def setUp(self):
        super().setUp()
        self.a = self.f.choix_annee

    def en_haut(self, annee):
        self.clic(lambda: self.a.choisir(annee))

    def montree(self, cle):
        return getattr(self.f, cle).annee_montree()

    def bande(self):
        return self.a.lbl_bande.cget("text") if self.a.bande.winfo_manager() else ""

    def test_chaque_onglet_montre_l_annee_du_haut_meme_vide(self):
        for annee in (2025, 2026, 2031):
            self.en_haut(annee)
            for cle in ANNUELS:
                self.onglet(cle)
                self.assertEqual((cle, self.montree(cle), self.bande()), (cle, annee, ""))
        self.assertIn("2031", self.a.menu_annee.cget("text"))

    def test_l_onglet_ouvert_change_tout_de_suite(self):
        for cle in ANNUELS:
            self.en_haut(2026)
            self.onglet(cle)
            self.clic(self.a.btn_avant.invoke)
            self.assertEqual((cle, self.montree(cle)), (cle, 2025))
            self.clic(self.a.btn_apres.invoke)
            self.assertEqual((cle, self.montree(cle)), (cle, 2026))

    def test_une_autre_annee_dans_un_onglet_jusqu_au_prochain(self):
        menus = {"banques": self.f.banques.choix_annee, "documents": self.f.documents.cb_exercice, "employes": self.e.choix, "salaires": self.s.choix,
                 "plan": self.f.plan.cb_annee, "partenaires": self.f.partenaires.cb_annee, "annee": self.f.cb_exercice}
        for cle, menu in menus.items():
            self.onglet(cle)
            self.choisir(menu, "2025")
            self.assertEqual((cle, self.bande()), (cle, "Cet onglet montre 2025. Ton année est 2026."))
            self.onglet("reconciliation")
            self.assertEqual(self.bande(), "")
            self.onglet(cle)
            self.assertEqual((cle, self.montree(cle), self.bande()), (cle, 2026, ""))

    def test_revenir_a_l_annee_du_haut(self):
        self.onglet("employes")
        self.choisir(self.e.choix, "2025")
        self.clic(self.a.btn_revenir.invoke)
        self.assertEqual((self.e.annee, self.e.choix.get(), self.bande()), (2026, "2026", ""))

    def test_une_actualisation_garde_l_annee_regardee(self):
        self.onglet("documents")
        self.choisir(self.f.documents.cb_exercice, "2025")
        self.f._terminer_import([], [])
        self.assertEqual(self.montree("documents"), 2025)

    def test_annee_vide(self):
        self.en_haut(2031)
        b, d, i = self.f.banques, self.f.documents, self.f.impot_source
        self.onglet("banques")
        self.assertEqual(b.arbre_comptes.get_children(), ())
        self.assertEqual(b.lbl_message.cget("text"), "Rien pour 2031 ici. Années remplies : 2025.")
        self.choisir(b.choix_compte, "ZKB-CHF")
        self.assertEqual((b.vue, b.arbre_travail.get_children(), b.lbl_message.cget("text")), (None, (), "Rien pour 2031 ici. Années remplies : 2025."))
        self.choisir(b.choix_annee, "2025")
        self.assertTrue(b.arbre_travail.get_children())
        self.clic(self.a.btn_revenir.invoke)                 # rien de 2025 ne reste à l'écran
        self.assertEqual((b.arbre_travail.get_children(), b.arbre_mois.get_children(), b.lbl_totaux.cget("text")), ((), (), ""))
        self.onglet("documents")
        self.assertIn("Rien pour 2031 ici.", d.lbl_rien.cget("text"))
        self.onglet("salaires")
        self.etape("impot_source")
        self.assertIn("Rien pour 2031 ici. Années remplies : 2025, 2026.", i.lbl_message.cget("text"))
        self.assertEqual((i.tableau, i.arbre.get_children()), (None, ()))
        self.etape("calcul")
        self.assertIn("Rien pour 2031 ici.", self.s.lbl_lecture.cget("text"))
        self.assertEqual(self.s.etapes["calcul"].arbre.get_children(), ())
        self.onglet("annee")
        self.assertIn("Rien pour 2031 ici.", self.f.lbl_statut_exercice.cget("text"))
        self.assertTrue(self.f.btn_verrou.instate(["disabled"]))
        self.assertEqual([b.cget("text") for b in self.f.boutons_exercices if b.instate(["!disabled"])], ["Construire depuis les fichiers…"])

    def test_une_seule_annee_pour_les_pages_de_salaires(self):
        self.onglet("salaires")
        self.etape("impot_source")
        self.choisir(self.f.impot_source.choix, "2025")
        self.etape("calcul")
        self.assertEqual((self.s.choix.get(), self.s.annee_lue), ("2025", 2025))
        self.assertTrue(self.s.etapes["calcul"].arbre.get_children())

    def test_assurances(self):
        a = self.s.assurances
        self.onglet("salaires")
        self.etape("assurances")
        self.assertEqual([an for an, t in a.titres.items() if t.cget("background") == annee_choisie.BLEU], [2026])
        self.clic(a.boutons["avs", 2025].invoke)
        self.assertIn("montre 2025", self.bande())
        self.clic(self.a.btn_revenir.invoke)
        self.assertEqual((a.cle, a.annee, self.bande()), ("avs", 2026, ""))
        self.clic(a.fermer)
        self.en_haut(2031)
        self.assertEqual([an for an, t in a.titres.items() if t.cget("background") == annee_choisie.BLEU], [2031])

    def test_un_lien_garde_l_annee_regardee(self):
        self.onglet("salaires")
        self.etape("impot_source")
        self.choisir(self.f.impot_source.choix, "2025")
        self.clic(lambda: self.f.impot_source._ouvrir_employe("rossi-paul"))
        self.assertEqual((self.e.employe, self.e.annee), ("rossi-paul", 2025))
        self.assertIn("montre 2025", self.bande())

    def test_la_chaine_suit(self):
        self.onglet("salaires")
        self.clic(lambda: self.f.chaine.depuis("salaires"))
        self.en_haut(2025)
        self.assertEqual((self.f.chaine.annee_montree(), self.bande()), (2025, ""))
        self.choisir(self.f.chaine.choix, "2026")
        self.assertIn("La chaîne montre 2026", self.bande())
        self.clic(self.f.chaine.btn_retour.invoke)
        self.assertEqual((self.s._annee(), self.bande()), (2025, ""))

    def test_retenue_a_la_fermeture(self):
        self.en_haut(2025)
        self.assertEqual(annee_choisie.retenue(), 2025)
        installation.ecrire_reglage(annee_choisie.REGLAGE, "abîmé")
        with mock.patch.object(annee_choisie, "date") as d:
            d.today.return_value.year = 2029
            self.assertEqual(annee_choisie.retenue(), 2029)

    def test_le_menu_propose_les_annees_connues(self):
        self.a._remplir()
        annees = [self.a.liste.entrycget(i, "label") for i in range(self.a.liste.index("end") + 1)]
        self.assertTrue({"2025", "2026", "2027"} <= set(annees))
        self.clic(lambda: self.a.liste.invoke(annees.index("2025")))
        self.assertEqual((self.a.valeur, self.a.cochee.get()), (2025, 2025))
        self.saisir()
        self.question.askyesno.return_value = False
        self.clic(lambda: self.a.liste.invoke(annees.index("2026")))
        self.assertEqual((self.a.valeur, self.a.cochee.get()), (2025, 2025))   # refusé : la marque ne bouge pas

    def test_les_listes_ouvertes_sont_celles_de_l_onglet(self):
        from reconsigliere import exercices
        self.en_haut(2025)
        self.onglet("plan")
        with mock.patch.object(exercices, "lister", return_value=[2024, 2025]), mock.patch.object(exercices, "copier_vers") as copier, \
                mock.patch.object(self.f, "_ouvrir"):
            self.f._voir_referentiel(self.f.plan)
        self.assertEqual(copier.call_args.args[0], 2025)

    # ---------------------------------------------------------------- boutons latéraux

    def test_le_retour_remet_l_annee_du_haut(self):
        self.onglet("banques")
        self.en_haut(2025)
        self.onglet("employes")
        self.choisir(self.e.choix, "2026")
        self.lateral(PRECEDENT)
        self.lateral(PRECEDENT)
        self.assertEqual((self.a.valeur, self.f.banques._annee()), (2025, 2025))
        self.lateral(PRECEDENT)
        self.assertEqual((self.a.valeur, self.f.banques._annee(), annee_choisie.retenue()), (2026, 2026, 2026))
        for _ in range(3):
            self.lateral(SUIVANT)
        self.assertEqual((self.a.valeur, self.e.annee), (2025, 2026))
        self.assertIn("montre 2026", self.bande())

    # ---------------------------------------------------------------- rien n'est perdu

    def saisir(self):
        self.onglet("employes")
        if self.e.annee != 2025:
            self.choisir(self.e.choix, "2025")
        self.clic(lambda: self.e.ouvrir("rossi-paul"))
        self.e.vars["contrats", 0, "salaire"].set("99'000")

    def test_une_saisie_se_perd_seulement_si_v_le_veut(self):
        self.saisir()
        self.question.askyesno.return_value = False
        self.en_haut(2027)
        self.assertEqual((self.a.valeur, self.e.annee, self.e.vars["contrats", 0, "salaire"].get()), (2026, 2025, "99'000"))
        self.question.askyesno.return_value = True
        self.en_haut(2027)
        self.assertEqual((self.a.valeur, self.e.annee), (2027, 2027))

    def test_une_saisie_en_attente_garde_son_annee(self):
        self.saisir()
        self.onglet("banques")
        self.en_haut(2027)
        self.question.askyesno.assert_not_called()
        self.onglet("employes")
        self.assertEqual((self.e.annee, self.e.vars["contrats", 0, "salaire"].get()), (2025, "99'000"))
        self.assertEqual(self.bande(), "Cet onglet montre 2025. Ton année est 2027. Ta saisie de 2025 n'est pas enregistrée.")

    def test_une_saisie_d_assurance_en_attente_garde_son_annee(self):
        verification.revoquer("assurances/avs/2025")
        a = self.s.assurances
        self.onglet("salaires")
        self.etape("assurances")
        self.clic(a.boutons["avs", 2025].invoke)
        a.saisie[0]["textes"][next(iter(a.saisie[0]["textes"]))] = "9,99"
        saisie = a.saisie
        self.onglet("banques")
        self.onglet("salaires")
        self.assertEqual((a.annee, a.saisie, self.s._annee()), (2025, saisie, 2026))
        self.assertIn("Ta saisie de 2025", self.bande())


if __name__ == "__main__":
    unittest.main()
