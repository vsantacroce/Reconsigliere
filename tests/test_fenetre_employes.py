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
        self.assertTrue(self.o._enregistrer())
        self.assertEqual(self.o.arbre.item(self.o.arbre.get_children()[0], "values")[:5], ("Salaire brut", "", "", "3'303.25", "6'400.00"))
        self.assertIn("arrivée le 16.03.2026", self.o.lbl_changements.cget("text"))
        self.o.bandeau.btn_action.invoke()
        self.assertTrue(verification.etat(employes.page("rossi-paul", 2026)).verifiee)
        self.assertIn("disabled", self.o.entrees["contrats", 0, "salaire"].state())
        self.o.fermer()
        self.assertEqual([self.etat("rossi-paul", m) for m in (2, 3, 4)], [employes.ABSENT, employes.CHANGEMENT, "vérifié"])

    def test_pas_de_vert_avant_la_verification(self):
        cle = ajouter("Rossi Paul", 2025, contrat("2025-02-01"), verifie=False)
        self.o.annee = 2025
        self.o.actualiser()
        self.assertEqual(self.etat(cle, 3), employes.COMPLET)
        verifier(cle, 2025)
        self.o.actualiser()
        self.assertEqual(self.etat(cle, 3), "vérifié")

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
        self.assertEqual(len(self.o.saisie["contrats"]), 1)               # 2025 ne montre que 2025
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
