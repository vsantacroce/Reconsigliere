"""Les boutons latéraux de la souris : revenir à la page d'avant, puis avancer. Ignoré sans écran ; sous Linux : xvfb-run python -m unittest …"""

import sys
import tempfile
import time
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

import assurances_fictives  # noqa: E402
import paie_fictive  # noqa: E402
import releves_fictifs  # noqa: E402
from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import config, employes, impot_source, installation, navigation, onglets_societe, presence, salaires  # noqa: E402
from reconsigliere.banques import depot  # noqa: E402

PRECEDENT, SUIVANT = 8, 9   # sous Linux ; sous Windows : 4 et 5


class Gestes(unittest.TestCase):
    """Une fenêtre avec des données de 2025 et 2026, et les gestes de V. Sert aussi à test_fenetre_annee."""

    def setUp(self):
        from reconsigliere import bandeau_verification, fenetre, onglet_assurances, onglet_employes
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(d / "Reconsigliere")
        installation.creer_dossiers(config.RACINE)
        self.question = mock.Mock()
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: d / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=d), mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox"), mock.patch.object(bandeau_verification, "messagebox"),
                  mock.patch.object(onglet_employes, "messagebox", self.question),
                  mock.patch.object(onglet_assurances, "messagebox", self.question)):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(config.RACINE)
        installation.ecrire_reglage("annee", 2026)   # l'année du haut
        f = config.DOSSIER_SALAIRES / "paie_2025.xlsx"
        paie_fictive.creer_classeur_paie(f)
        paie_fictive.ajouter_etapes(f)
        salaires.lire_documents(2025)
        assurances_fictives.verifier(2025)
        ajouter("Rossi Paul", 2025, contrat("2025-01-01"), verifie=False)
        for annee in (2025, 2026):
            impot_source.ecrire(annee, [{"nom": "Rossi Paul", "PBI": [1] * 12, "PNR": [None] * 12, "IS": [1] * 12, "Barème": [None] * 12,
                                         "Cor": [None] * 12, "annee": {}}])
        ajouter("Blanc Anne", 2025, contrat("2025-01-01"), verifie=False)
        depot.ajouter([releves_fictifs.zkb(d / "zkb.csv")], None)
        self.f = fenetre.Fenetre(tk.Tk())
        self.addCleanup(self.f._fermer)
        self.s, self.e, self.n = self.f.salaires, self.f.employes, self.f.navigation
        self.clic()

    def attendre(self):
        """Laisse le programme noter où il est, comme entre deux gestes de V."""
        fin = time.monotonic() + 0.05
        while time.monotonic() < fin:
            self.f.tk.update()

    def clic(self, geste=lambda: None):
        """Un geste de V : la commande du bouton, puis le bouton de la souris relâché."""
        geste()
        self.f.tk.event_generate("<ButtonRelease>", button=1)
        self.attendre()

    def lateral(self, bouton):
        self.f.tk.event_generate("<ButtonRelease>", button=bouton)
        self.attendre()

    def onglet(self, cle):
        def geste():
            page = str(self.f.cadres[cle].master)
            next(b for b in self.f.barre_onglets.winfo_children() if str(b.cget("value")) == page).invoke()
        self.clic(geste)

    def etape(self, cle):
        def geste():
            self.s.v_page.set(cle)
            self.s._montrer()
        self.clic(geste)

    def choisir(self, choix, valeur):
        def geste():
            choix.set(valeur)
            choix.event_generate("<<ComboboxSelected>>")
        self.clic(geste)

    def ou(self):
        """L'endroit, sans l'année du haut."""
        return navigation.lieu(self.f)[1:]


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestRetour(Gestes):
    def aller_retour(self, *gestes):
        """Fait chaque geste, revient jusqu'au début, puis avance jusqu'à la fin : les mêmes endroits dans les deux sens."""
        lieux = [self.ou()]
        for geste in gestes:
            geste()
            self.assertNotEqual(self.ou(), lieux[-1])
            lieux.append(self.ou())
        for lieu in reversed(lieux[:-1]):
            self.lateral(PRECEDENT)
            self.assertEqual(self.ou(), lieu)
        for lieu in lieux[1:]:
            self.lateral(SUIVANT)
            self.assertEqual(self.ou(), lieu)

    def test_les_onglets(self):
        self.aller_retour(*(lambda c=cle: self.onglet(c) for cle, _t in onglets_societe.ONGLETS[1:]))

    def test_au_debut_et_a_la_fin_rien_ne_bouge(self):
        depart = self.ou()
        self.lateral(PRECEDENT)
        self.lateral(SUIVANT)
        self.assertEqual(self.ou(), depart)

    def test_les_pages_de_salaires_et_le_detail_d_un_employe(self):
        def detail():
            arbre = self.s.etapes["calcul"].arbre
            self.clic(lambda: arbre.selection_set(arbre.get_children()[0]))
        self.aller_retour(lambda: self.onglet("salaires"), lambda: self.choisir(self.s.choix, "2025"), lambda: self.etape("calcul"), detail, lambda: self.onglet("banques"),
                          lambda: self.onglet("salaires"), lambda: self.etape("employes"))

    def test_impot_a_la_source(self):
        i = self.f.impot_source
        self.aller_retour(lambda: self.onglet("salaires"), lambda: self.choisir(self.s.choix, "2025"), lambda: self.etape("impot_source"),
                          lambda: self.choisir(i.choix, "2026"),
                          lambda: self.clic(i.btn_vue.invoke), lambda: self.choisir(i.choix, "2025"), lambda: self.clic(i.btn_vue.invoke),
                          lambda: self.clic(lambda: i.ouvrir_detail("rossi-paul")), lambda: self.clic(i.btn_employe.invoke))

    def test_les_employes_et_les_annees(self):
        self.aller_retour(lambda: self.onglet("employes"), lambda: self.choisir(self.e.choix, "2025"), lambda: self.clic(lambda: self.e.ouvrir("rossi-paul")),
                          lambda: self.clic(self.e.btn_retour.invoke), lambda: self.clic(lambda: self.e.ouvrir("blanc-anne")))

    def test_les_assurances(self):
        a = self.s.assurances
        self.aller_retour(lambda: self.onglet("salaires"), lambda: self.etape("assurances"), lambda: self.clic(a.boutons["avs", 2025].invoke),
                          lambda: self.clic(a.fermer), lambda: self.clic(a.boutons["lpp", 2025].invoke), lambda: self.onglet("plan"))

    def test_les_banques(self):
        b = self.f.banques
        compte = lambda: self.clic(lambda: b.arbre_comptes.selection_set(b.arbre_comptes.get_children()[0]))  # noqa: E731

        def historique():
            b.v_page.set("historique")
            self.clic(b._montrer_page)
        self.aller_retour(lambda: self.onglet("banques"), lambda: self.choisir(b.choix_annee, "2025"), compte, historique, lambda: self.choisir(b.choix_compte, b.choix_compte.cget("values")[0]))

    def test_les_types_de_documents(self):
        d = self.f.documents
        self.aller_retour(lambda: self.onglet("documents"), lambda: self.clic(lambda: d.montrer_type("bilan")),
                          lambda: self.clic(lambda: d.montrer_type("grand_livre")))

    def test_voir_la_chaine(self):
        c = self.f.chaine
        self.aller_retour(lambda: self.onglet("salaires"), lambda: self.clic(lambda: c.depuis("salaires")),
                          lambda: self.clic(lambda: c.montrer("salaires/assurances")), lambda: self.clic(c.btn_toute.invoke),
                          lambda: self.onglet("banques"))
        self.lateral(PRECEDENT)
        self.assertEqual(self.f.v_onglet.get(), str(self.f.cadres["salaires"].master))   # l'onglet d'où l'on vient est surligné
        c.btn_retour.invoke()
        self.assertEqual(self.ou()[0], "salaires")

    def test_un_nouveau_choix_efface_ce_qui_etait_devant(self):
        for cle in ("banques", "salaires"):
            self.onglet(cle)
        self.lateral(PRECEDENT)
        self.onglet("plan")
        self.lateral(SUIVANT)
        self.assertEqual(self.ou()[0], "plan")
        self.lateral(PRECEDENT)
        self.assertEqual(self.ou()[0], "banques")

    # ---------------------------------------------------------------- rien n'est perdu

    def saisir(self):
        self.onglet("employes")
        self.choisir(self.e.choix, "2025")
        self.clic(lambda: self.e.ouvrir("rossi-paul"))
        self.e.vars["contrats", 0, "salaire"].set("99'000")

    def test_non_garde_la_saisie_de_l_employe(self):
        self.saisir()
        self.question.askyesno.return_value = False
        ici = self.ou()
        self.lateral(PRECEDENT)
        self.assertEqual((self.ou(), self.e.vars["contrats", 0, "salaire"].get()), (ici, "99'000"))
        self.question.askyesno.return_value = True
        self.lateral(PRECEDENT)
        self.assertEqual(self.ou(), ("employes", (2025, "")))
        self.assertEqual(self.question.askyesno.call_count, 2)   # une seule question par retour

    def test_un_autre_onglet_garde_la_saisie_sans_question(self):
        self.saisir()
        self.onglet("banques")
        self.lateral(PRECEDENT)
        self.assertEqual(self.e.vars["contrats", 0, "salaire"].get(), "99'000")
        self.lateral(SUIVANT)
        self.question.askyesno.assert_not_called()

    def test_refus_depuis_un_autre_onglet(self):
        """Une autre fiche est ouverte et pas enregistrée : après un refus, on reste où l'on était."""
        self.saisir()
        self.clic(lambda: setattr(self.e, "saisie", self.e.enregistre))
        self.onglet("salaires")
        self.e.ouvrir("blanc-anne", 2025)
        self.e.vars["contrats", 0, "salaire"].set("88'000")
        self.question.askyesno.return_value = False
        self.lateral(PRECEDENT)
        self.assertEqual((self.ou()[0], self.e.vars["contrats", 0, "salaire"].get()), ("salaires", "88'000"))

    def saisir_assurance(self):
        a = self.s.assurances
        self.onglet("salaires")
        self.etape("assurances")
        self.clic(a.boutons["avs", 2025].invoke)
        a.saisie[0]["textes"][next(iter(a.saisie[0]["textes"]))] = "9,99"
        return a

    def test_non_garde_la_saisie_d_une_assurance(self):
        from reconsigliere import verification
        verification.revoquer("assurances/avs/2025", "erreur")
        a = self.saisir_assurance()
        self.question.askyesno.return_value = False
        ici, saisie = self.ou(), a.saisie
        self.lateral(PRECEDENT)
        self.assertEqual((self.ou(), a.saisie), (ici, saisie))
        self.question.askyesno.return_value = True
        self.lateral(PRECEDENT)
        self.assertEqual(self.ou(), ("salaires", ("assurances", 2026, ())))

    # ---------------------------------------------------------------- la croix de la fenêtre

    def croix(self):
        self.f.tk.tk.call(self.f.tk.protocol("WM_DELETE_WINDOW"))

    def fermer(self, reponse):
        """Clique sur la croix et dit si le programme s'est fermé."""
        self.question.askyesno.return_value = reponse
        with mock.patch.object(self.f, "_fermer") as ferme:
            self.croix()
        return ferme.called

    def test_fermer_sans_saisie_ne_demande_rien(self):
        self.assertTrue(self.fermer(False))
        self.question.askyesno.assert_not_called()

    def test_fermer_montre_la_fiche_et_demande(self):
        self.saisir()
        self.onglet("banques")
        self.assertFalse(self.fermer(False))
        self.assertEqual((self.ou(), self.e.vars["contrats", 0, "salaire"].get()), (("employes", (2025, "rossi-paul")), "99'000"))
        self.assertIn("Fermer quand même Reconsigliere ?", self.question.askyesno.call_args.args[1])
        self.assertTrue(self.fermer(True))

    def test_fermer_montre_l_assurance_et_demande(self):
        from reconsigliere import verification
        verification.revoquer("assurances/avs/2025", "erreur")
        a = self.saisir_assurance()
        self.etape("calcul")
        self.onglet("banques")
        saisie = a.saisie
        self.assertFalse(self.fermer(False))
        self.assertEqual((self.ou(), a.saisie), (("salaires", ("assurances", 2026, ("avs", 2025))), saisie))
        self.assertTrue(self.fermer(True))

    def test_fermer_avec_une_petite_fenetre_remplie(self):
        from reconsigliere import fenetre
        petite = fenetre.Journal(self.f.tk, mock.Mock())
        self.assertTrue(self.fermer(False))
        petite.v_evenement.set("Dépôt du brevet")
        fenetre.messagebox.askyesno.return_value = False
        self.assertFalse(self.fermer(True))
        fenetre.messagebox.askyesno.return_value = True
        self.assertTrue(self.fermer(True))

    def test_un_employe_retire_est_saute(self):
        self.onglet("banques")
        self.onglet("employes")
        self.choisir(self.e.choix, "2025")
        self.clic(lambda: self.e.ouvrir("rossi-paul"))
        self.clic(self.e.fermer)
        employes.retirer("rossi-paul")
        self.lateral(PRECEDENT)
        self.assertEqual(self.ou()[0], "employes")
        self.assertEqual(self.e.employe, "")

    def test_une_petite_fenetre_ouverte_bloque_le_retour(self):
        self.onglet("banques")
        petite = tk.Toplevel(self.f.tk)
        self.f.tk.update()
        petite.event_generate("<ButtonRelease>", button=PRECEDENT)
        self.attendre()
        self.assertEqual(self.ou()[0], "banques")
        petite.grab_set()
        self.lateral(PRECEDENT)
        self.assertEqual(self.ou()[0], "banques")
        petite.destroy()
        self.lateral(PRECEDENT)
        self.assertEqual(self.ou()[0], "reconciliation")

    def test_boutons_selon_le_systeme(self):
        """Sous Windows les boutons latéraux sont 4 et 5 ; sous Linux 4 et 5 sont la molette."""
        self.assertEqual([navigation.sens(b, "win32") for b in (1, 4, 5, 8, 9)], [0, -1, 1, -1, 1])
        self.assertEqual([navigation.sens(b, "linux") for b in (1, 4, 5, 8, 9)], [0, 0, 0, -1, 1])

    def test_un_autre_dossier_de_travail_oublie_le_chemin(self):
        self.onglet("banques")
        self.f._utiliser(config.RACINE)
        self.lateral(PRECEDENT)
        self.assertEqual(self.ou()[0], "banques")


if __name__ == "__main__":
    unittest.main()
