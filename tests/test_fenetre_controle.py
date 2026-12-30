"""Tests de l'onglet « Contrôle canton » (données fictives). Ignorés sans écran ; sous Linux : xvfb-run python -m unittest …"""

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

from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import config, controle_canton, employes, impot_source, installation, presence, verification  # noqa: E402
from test_controle_canton import ligne  # noqa: E402


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestOnglet(unittest.TestCase):
    def setUp(self):
        from reconsigliere import bandeau_verification, fenetre
        self.b = bandeau_verification
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        racine = d / "Reconsigliere"
        installation.creer_dossiers(racine)
        config.definir_racine(racine)
        question = mock.Mock()
        question.askstring.return_value = ""
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: d / "reglages.json"), mock.patch.object(Path, "home", return_value=d),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"), mock.patch.object(bandeau_verification, "messagebox", mock.Mock()),
                  mock.patch.object(bandeau_verification, "simpledialog", question)):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(racine)
        installation.ecrire_reglage("annee", 2026)
        ajouter("Employé A", 2026, contrat("2025-01-01"))
        ajouter("Employé B", 2026, contrat("2025-01-01"), verifie=False)
        impot_source.ecrire(2026, [ligne("Employé A", [5000] * 12), ligne("Employé B", [5000] * 11 + [4000])])
        self.f = fenetre.Fenetre(tk.Tk())
        self.addCleanup(self.f._fermer)
        for _ in range(3):   # la fenêtre est déjà affichée quand V ouvre l'onglet
            self.f.tk.update()
        self.f.montrer_onglet("controle_canton")
        self.f.tk.update()
        self.o = self.f.controle_canton

    def textes(self, employe):
        return [(w.cget("text"), str(w.cget("foreground"))) for w in self.o.cases[employe][1:]]

    def detail(self):
        return [self.o.arbre.item(i, "values") for i in self.o.arbre.get_children()]

    def test_egal_bleu_puis_vert_quand_les_deux_pages_sont_verifiees(self):
        self.assertEqual(self.textes("employe-a")[0], ("égal", self.b.BLEU))
        verification.verifier(impot_source.page(2026), impot_source.contenu(2026))
        self.o.actualiser()
        self.assertEqual(self.textes("employe-a")[0], ("✔ égal", self.b.VERT))
        self.assertEqual(self.textes("employe-b")[0], ("différent", self.b.ROUGE))
        self.assertEqual(self.textes("employe-b")[2], ("égal", self.b.BLEU))   # sa page n'est pas vérifiée

    def test_le_detail_s_ouvre_sur_l_ecart_puis_au_clic(self):
        self.assertEqual((self.o.employe, self.detail()), ("employe-b", [("déc.", "Salaire", "5'000.00", "4'000.00", "-1'000.00")]))
        self.o.cases["employe-a"][1].event_generate("<Button-1>")
        self.f.tk.update()
        self.assertEqual((self.o.lieu(), self.detail()), ((2026, "employe-a"), []))

    def test_le_cadenas_attend_les_sources_et_l_absence_d_ecart(self):
        self.assertIn("disabled", self.o.bandeau.btn_action.state())
        verification.verifier(impot_source.page(2026), impot_source.contenu(2026))
        verification.verifier(employes.page("employe-b", 2026), employes.contenu("employe-b", employes.lire("employe-b"), 2026))
        self.o.actualiser()
        self.assertEqual(self.o.bandeau.lbl_raison.cget("text"), "Des données du canton ne sont pas celles des contrats.")
        verification.revoquer(impot_source.page(2026))
        impot_source.ecrire(2026, [ligne("Employé A", [5000] * 12), ligne("Employé B", [5000] * 12)])
        verification.verifier(impot_source.page(2026), impot_source.contenu(2026))
        self.o.actualiser()
        self.o.bandeau.btn_action.invoke()
        self.assertTrue(verification.etat(controle_canton.page(2026)).verifiee)
        self.assertEqual({t for e in ("employe-a", "employe-b") for t, _c in self.textes(e)}, {"✔ égal", ""})

    def test_annee_vide_et_retour(self):
        ici = self.o.lieu()
        self.f.choix_annee.choisir(2024)
        self.f.tk.update()
        self.assertEqual((self.o.annee_montree(), self.o.cases), (2024, {}))
        self.assertIn("Rien pour 2024", self.o.lbl_message.cget("text"))
        self.o.aller(ici)
        self.assertEqual((self.o.lieu(), len(self.o.cases)), (ici, 2))

    def test_fichier_illisible(self):
        impot_source.chemin(2026).write_bytes(b"abime")
        self.o.actualiser()
        self.assertIn("Lecture impossible", self.o.lbl_message.cget("text"))

    def test_ouvrir_les_deux_pages_comparees(self):
        self.o.btn_contrats.invoke()
        self.assertEqual((self.f.employes.employe, self.f.employes.annee), ("employe-b", 2026))
        self.o._ouvrir_impot()
        self.assertEqual(self.f.salaires.v_page.get(), "impot_source")

    def test_fenetre_etroite(self):
        """Aucun titre d'onglet coupé à la taille d'ouverture, et la dernière colonne garde ses couleurs."""
        from reconsigliere.affichage import px
        self.f.tk.geometry(f"{px(1040)}x{px(800)}")
        for _ in range(3):
            self.f.tk.update()
        if self.f.tk.winfo_width() < px(1040):
            self.skipTest("écran trop petit")
        self.assertEqual([b.cget("text") for b in self.f.barre_onglets.winfo_children() if b.winfo_width() < b.winfo_reqwidth()], [])
        self.assertFalse(self.o.reglage.fixe.winfo_ismapped())
        self.assertLessEqual(sum(self.o.arbre.column(c, "width") for c in self.o.arbre["columns"]), self.o.arbre.winfo_width())   # « Différence » entière
        self.assertLessEqual(self.o.grille.winfo_reqwidth(), self.o.gauche.winfo_width())                                         # « Fin » entière

    def _tailler(self, largeur):
        from reconsigliere.affichage import px
        self.f.tk.geometry(f"{px(largeur)}x{px(800)}")
        for _ in range(5):
            self.f.tk.update()
        if self.f.tk.winfo_width() != px(largeur):
            self.skipTest("écran trop petit")

    def _verifier_partage(self):
        """La liste et le détail se partagent toute la page, sans en sortir."""
        from reconsigliere.affichage import px
        o = self.o
        self.assertEqual(o.gauche.winfo_width() + px(12) + o.droite.winfo_width(), o.corps.winfo_width())
        self.assertGreater(o.gauche.winfo_width(), px(200))
        self.assertGreater(o.gauche.winfo_height(), px(100))
        self.assertLessEqual(o.droite.winfo_x() + o.droite.winfo_width(), o.corps.winfo_width())

    def test_la_liste_et_le_detail_ont_leur_place_a_la_premiere_ouverture(self):
        self._verifier_partage()

    def test_la_liste_et_le_detail_gardent_leur_place_quand_la_fenetre_retrecit(self):
        for largeur in (1500, 1053, 1300, 1053, 900):
            self._tailler(largeur)
            with self.subTest(largeur=largeur):
                self._verifier_partage()

    def test_les_textes_longs_prennent_deux_lignes(self):
        """Les quatre cases gardent la même largeur. Avec un nom long, les deux tableaux tiennent à la taille d'ouverture."""
        from reconsigliere.affichage import px
        impot_source.ecrire(2026, [ligne("Employé A", [5000] * 12), ligne("Employé au nom très long", [5000] * 12)])
        self.o.actualiser()
        self._tailler(1053)
        larges = [w.winfo_width() for w in self.o.cases["employe-a"][1:]]
        self.assertEqual(larges, [larges[0]] * 4)
        self.assertEqual([c[0].cget("text") for c in self.o.cases.values()], ["Employé A", "Employé au\nnom très long", "Employé B"])
        besoin = self.o.grille.winfo_reqwidth() + sum(self.o.arbre.column(c, "width") for c in self.o.arbre["columns"]) + px(12 + 2 * 18)
        self.assertLessEqual(besoin, self.o.corps.winfo_width())

    def test_tableaux_agrandis_a_130_pour_cent(self):
        """À la taille d'ouverture, « Fin » et « Différence » restent entières, avec un nom long et tous les mots possibles."""
        from reconsigliere import tableaux
        from reconsigliere.affichage import px
        long = "Alexandrine Montgomery"
        ajouter(long, 2026, contrat("2025-01-01"), verifie=False)
        impot_source.ecrire(2026, [ligne("Employé A", [5000] * 6 + [None] * 6), ligne(long, [5000] * 12), ligne("Employé C", [5000] * 12)])
        self.addCleanup(tableaux.agrandir, self.f.tk, 0)
        self.o.actualiser()
        # « différent » fait 65 points avec la police de Windows (mesuré sur le PC de V), 75 au plus ici : une police plus large reçoit la place en plus, pour cinq colonnes
        tableaux.agrandir(self.f.tk, 3)
        en_plus = max(0, tableaux._polices[tableaux.GRAS][0].measure("différent") / px(1000) * 1000 - 75)
        tableaux.agrandir(self.f.tk, 0)
        self._tailler(1053 + round(5 * en_plus))
        for geste in (lambda: tableaux.agrandir(self.f.tk, 3), self.o.actualiser):   # agrandir sous les yeux de V, puis rouvrir l'onglet agrandi
            geste()
            for _ in range(5):
                self.f.tk.update()
            with self.subTest():
                self._verifier_partage()
                o = self.o
                self.assertLessEqual(o.grille.winfo_reqwidth(), o.gauche.winfo_width())
                self.assertLessEqual(sum(o.arbre.column(c, "width") for c in o.arbre["columns"]), o.arbre.winfo_width())
        self.assertEqual(self.o.cases["employe-c"][1].cget("text"), "pas de\ncontrat")
        for cellules in self.o.cases.values():
            for w in cellules:   # aucun mot coupé
                self.assertLessEqual(max(map(tableaux._polices[tableaux.GRAS][0].measure, w.cget("text").split("\n"))), w.winfo_width())

    def test_place_entre_donnees_de_l_employe_et_salaires(self):
        cles = list(self.f.cadres)
        self.assertEqual(cles[cles.index("controle_canton") - 1:cles.index("controle_canton") + 2], ["employes", "controle_canton", "salaires"])


if __name__ == "__main__":
    unittest.main()
