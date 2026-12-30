"""Page « 1. Employés » de Salaires, calculée depuis les contrats (personnes fictives). La partie fenêtre est ignorée sans écran."""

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
    from reconsigliere import bandeau_verification, fenetre, onglet_bruts, vue_chaine
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

import paie_fictive  # noqa: E402
from employes_fictifs import ajouter, contrat, verifier  # noqa: E402
from reconsigliere import chaine, config, employes, installation, presence, salaires, verification  # noqa: E402
from reconsigliere.salaires import bruts, copie  # noqa: E402


class Dossier(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dossier = Path(tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(self.dossier / "Reconsigliere")
        installation.creer_dossiers(config.RACINE)

    def lire_paie(self):
        f = config.DOSSIER_SALAIRES / "paie_2025.xlsx"
        paie_fictive.creer_classeur_paie(f)
        paie_fictive.ajouter_etapes(f)
        salaires.lire_documents(2025)


class TestBruts(Dossier):
    def test_salaires_allocations_et_primes_par_mois(self):
        ajouter("Rossi Paul", 2025, contrat("2025-02-01"), enfants=[(300, "2025-03-01")], primes=[("2025-12", 1000)])
        ajouter("Blanc Anna", 2025, contrat("2025-01-01", 120000))
        c = bruts.contenu(2025)
        self.assertEqual([x["nom"] for x in c["bruts"]["employes"]], ["Blanc Anna", "Rossi Paul"])
        t = bruts.totaux(c)
        self.assertEqual([t["salaire"][0], t["salaire"][1], t["allocations"][1], t["allocations"][2], t["primes"][11]], [10000, 15000, 0, 300, 1000])
        lignes = bruts.tableaux(c)[0]["lignes"]
        self.assertEqual([x[:2] for x in lignes[:4]], [["Blanc Anna", "Salaire brut"], ["Rossi Paul", "Salaire brut"],
                                                       ["Rossi Paul", "Allocations enfants"], ["Rossi Paul", "Primes"]])
        self.assertEqual([x[-1] for x in lignes[-3:]], [175000, 3000, 1000])

    def test_fichier_illisible_ne_bloque_que_cette_page(self):
        self.lire_paie()
        (config.DOSSIER_EMPLOYES / "abime.json").write_text("{", encoding="utf-8")
        lus = salaires.contenus(2025)
        self.assertIn("abime.json", lus["employes"]["bruts"]["erreur"])
        self.assertIsNone(copie.a_verifier(lus["employes"]))
        self.assertTrue(lus["paye"]["vue"]["lignes"])
        self.assertIn(2025, salaires.exercices_disponibles())

    def test_comparaison_avec_le_classeur(self):
        ajouter("Rossi Paul", 2025, contrat("2025-01-01"))
        ajouter("Blanc Anna", 2025, contrat("2025-01-01"))
        c = bruts.contenu(2025)
        compares, inconnus = bruts.comparer(c, {"ROSSI Paul": [5000.04] * 12, "Blanc Anna": [5000.0] * 11 + [4000.0], "Autre": [1.0] * 12})
        self.assertEqual(({e: x["ecart"] for e, x in compares.items()}, inconnus), ({"rossi-paul": False, "blanc-anna": True}, ["Autre"]))

    def test_annees_des_contrats_sans_classeur_de_paie(self):
        self.assertEqual(salaires.exercices_disponibles(), [])
        ajouter("Rossi Paul", 2025, contrat("2025-01-01"))
        self.assertEqual(salaires.exercices_disponibles()[0], 2025)

    def test_attend_les_pages_des_employes(self):
        cle = ajouter("Rossi Paul", 2025, contrat("2025-01-01"), verifie=False)
        self.assertEqual(chaine.Chaine().etat("salaires/employes", 2025).attend, ["Rossi Paul (Données de l'employé)"])
        verifier(cle, 2025)
        self.assertEqual(chaine.Chaine().etat("salaires/employes", 2025).statut, chaine.A_VERIFIER)
        verification.verifier(bruts.page(cle, 2025), bruts.du_jour(2025)[cle])
        self.assertEqual(chaine.Chaine().etat("salaires/employes", 2025).statut, chaine.VERIFIEE)
        verification.revoquer(employes.page(cle, 2025))
        self.assertEqual(chaine.Chaine().etat("salaires/employes", 2025).statut, chaine.A_REVOIR)

    def test_chaque_employe_se_verifie_seul(self):
        paul, anna = ajouter("Rossi Paul", 2025, contrat("2025-01-01")), ajouter("Blanc Anna", 2025, contrat("2025-01-01"), verifie=False)
        verification.verifier(bruts.page(paul, 2025), bruts.du_jour(2025)[paul])   # les contrats d'Anna n'empêchent pas Paul
        etats = chaine.Chaine()
        self.assertEqual([etats.etat_page(bruts.page(e, 2025)).statut for e in (paul, anna)], [chaine.VERIFIEE, chaine.ATTEND])
        self.assertNotEqual(etats.etat("salaires/employes", 2025).statut, chaine.VERIFIEE)
        verifier(anna, 2025)
        verification.verifier(bruts.page(anna, 2025), bruts.du_jour(2025)[anna])
        self.assertEqual(chaine.Chaine().etat("salaires/employes", 2025).statut, chaine.VERIFIEE)

    def test_une_ligne_verrouillee_garde_ses_chiffres(self):
        paul = ajouter("Rossi Paul", 2025, contrat("2025-01-01"))
        avant = bruts.contenu(2025)
        verification.verifier(bruts.page(paul, 2025), bruts.du_jour(2025)[paul])
        verification.revoquer(employes.page(paul, 2025))
        employes.enregistrer(paul, 2025, {**employes.lignes_de(employes.lire(paul), 2025), "contrats": [contrat("2025-01-01", 120000)]})
        self.assertEqual(bruts.contenu(2025), avant)
        self.assertEqual(chaine.Chaine().etat("salaires/employes", 2025).statut, chaine.A_REVOIR)

    def test_excel_des_etapes(self):
        import openpyxl
        self.lire_paie()
        ajouter("Durand Alice", 2025, contrat("2025-01-01"))
        ws = openpyxl.load_workbook(salaires.exporter_etapes(2025))["1 Employés"]
        self.assertEqual([c.value for c in ws[5]][:3], ["Durand Alice", "Salaire brut", 5000])
        self.assertIn("Données de l'employé", " ".join(str(c.value) for r in ws["A1:A3"] for c in r))


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestPage(Dossier):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.dossier / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.dossier), mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(bandeau_verification, "messagebox")):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(config.RACINE)

    def ouvrir(self):
        self.f = fenetre.Fenetre(tk.Tk())
        self.addCleanup(self.f._fermer)
        vue_chaine.montrer_page(self.f, "salaires/employes", 2025)
        self.f.tk.update()
        self.v = self.f.salaires.bruts
        return [(self.v.arbre.item(i, "values"), self.v.arbre.item(i, "tags")) for i in self.v.arbre.get_children()]

    def test_lignes_etat_et_total(self):
        ajouter("Rossi Paul", 2025, contrat("2025-02-01"), enfants=[(300, "2025-03-01")], verifie=False)
        ajouter("Blanc Anna", 2025, contrat("2025-01-01"))
        lignes = [v for v, _t in self.ouvrir()]
        self.assertEqual((*lignes[0][:3], lignes[0][14]), ("Blanc Anna", "Salaire brut", "5'000.00", "60'000.00"))
        self.assertIn("✔ vérifié", lignes[1][0].lower())
        self.assertEqual((*lignes[2][:4], lignes[2][14]), ("Rossi Paul", "Salaire brut", "", "5'000.00", "55'000.00"))
        self.assertEqual((lignes[3][0].strip(), lignes[3][1:5], lignes[3][14]), ("contrats : à vérifier", ("Allocations", "", "", "300.00"), "3'000.00"))
        self.assertEqual((*lignes[4][:2], lignes[4][14]), ("Total", "Salaire brut", "115'000.00"))
        self.assertIn("pas encore lu", self.v.lbl_comparaison.cget("text"))
        self.assertEqual(self.f.salaires.lbl_lecture.winfo_manager(), "")

    def test_classeur_different_en_orange(self):
        self.lire_paie()
        ajouter("Durand Alice", 2025, contrat("2025-01-01"))
        lignes = self.ouvrir()
        self.assertEqual((lignes[2][0][1], lignes[2][1]), ("Classeur de paie", (onglet_bruts.A_COMPARER,)))
        self.assertIn("Différent du classeur de paie (en orange) : Durand Alice", self.v.lbl_comparaison.cget("text"))
        self.assertIn("sans contrat : Meier Bruno", self.v.lbl_comparaison.cget("text"))

    def test_un_clic_ouvre_les_contrats_de_l_annee(self):
        ajouter("Rossi Paul", 2025, contrat("2025-02-01"))
        self.ouvrir()
        self.v.arbre.selection_set(self.v.arbre.get_children()[0])
        self.f.tk.update()
        self.assertEqual(self.f.onglets.select(), str(self.f.cadres["employes"].master))
        self.assertEqual((self.f.employes.employe, self.f.employes.annee), ("rossi-paul", 2025))

    # ------------------------------------------------ le cadenas de chaque ligne

    def cadenas(self, employe):
        """(texte, étiquette) de la case Validation d'un employé."""
        [i] = [i for i, e in self.v.cadenas.items() if e == employe]
        self.assertTrue(self.v.arbre.item(i, "image"))
        return self.v.arbre.item(i, "text").strip()

    def cliquer(self, employe, reponse="contrôlé"):
        [i] = [i for i, e in self.v.cadenas.items() if e == employe]
        self.v.arbre.see(i)   # petite fenêtre : la ligne peut être plus bas
        self.f.tk.update()
        x, y, large, haut = self.v.arbre.bbox(i, "#0")
        with mock.patch.object(bandeau_verification, "simpledialog") as d:
            d.askstring.return_value = reponse
            self.v.arbre.event_generate("<Button-1>", x=x + large // 2, y=y + haut // 2)
            self.f.tk.update()

    def test_un_clic_sur_le_cadenas_verrouille_la_ligne_puis_la_deverrouille(self):
        ajouter("Rossi Paul", 2025, contrat("2025-02-01"))
        ajouter("Blanc Anna", 2025, contrat("2025-01-01"))
        self.ouvrir()
        self.assertEqual(self.cadenas("rossi-paul"), "Vérifier…")
        self.cliquer("rossi-paul")
        self.assertEqual((self.cadenas("rossi-paul"), self.cadenas("blanc-anna")), ("✔ Vérifié", "Vérifier…"))
        self.assertIn("1 employé(s) vérifié(s) sur 2", self.v.badge.cget("text"))
        self.assertEqual(self.f.onglets.select(), str(self.f.cadres["salaires"].master))   # le cadenas n'ouvre pas les contrats
        self.cliquer("blanc-anna")
        self.assertEqual((self.v.badge.cget("text"), self.v.badge.cget("background")), ("✔ VÉRIFIÉ", bandeau_verification.VERT))
        self.cliquer("rossi-paul", None)   # déverrouiller ne pose aucune question
        self.assertEqual(self.cadenas("rossi-paul"), "Vérifier…")
        self.assertFalse(verification.etat(bruts.page("rossi-paul", 2025)).verifiee)

    def test_les_contrats_d_abord(self):
        ajouter("Rossi Paul", 2025, contrat("2025-02-01"), verifie=False)
        self.ouvrir()
        self.assertEqual(self.cadenas("rossi-paul"), "Contrats d'abord")
        self.cliquer("rossi-paul")
        self.assertFalse(verification.etat(bruts.page("rossi-paul", 2025)).verifiee)
        self.assertEqual(self.v.bandeau.lbl_raison.cget("text"), "Vérifie d'abord les pages d'avant.")
        self.assertEqual(chaine.a_verifier_avant(bruts.page("rossi-paul", 2025)), ["Rossi Paul (Données de l'employé)"])

    def test_contrat_change_apres_le_cadenas(self):
        paul = ajouter("Rossi Paul", 2025, contrat("2025-01-01"))
        verification.verifier(bruts.page(paul, 2025), bruts.du_jour(2025)[paul])
        verification.revoquer(employes.page(paul, 2025))
        employes.enregistrer(paul, 2025, {**employes.lignes_de(employes.lire(paul), 2025), "contrats": [contrat("2025-01-01", 120000)]})
        lignes = [v for v, _t in self.ouvrir()]
        self.assertEqual((self.cadenas(paul), lignes[0][2]), ("À revoir", "5'000.00"))
        self.v.employe = paul
        self.v._montrer_choisi()
        self.assertIn("Ses contrats ont changé", self.v.bandeau.lbl_alerte.cget("text"))

    def test_vide_dit_ou_saisir(self):
        self.lire_paie()
        self.assertEqual(self.ouvrir(), [])
        self.assertIn("Ajoute les contrats", self.v.lbl_message.cget("text"))


if __name__ == "__main__":
    unittest.main()
