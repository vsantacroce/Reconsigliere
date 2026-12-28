"""Un clic sur un montant d'Impôt à la source ouvre son détail à côté. Ignoré sans écran ; sous Linux : xvfb-run python -m unittest …"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_fenetre_retour as retour  # noqa: E402
from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import config, impot_source, verification  # noqa: E402


def textes(cadre) -> list[str]:
    trouves = []
    for w in cadre.winfo_children():
        if w.winfo_class() in ("Label", "Button"):
            trouves.append(str(w.cget("text")))
        trouves += textes(w)
    return trouves


@unittest.skipUnless(retour.ECRAN, "pas d'écran")
class TestDetailAuClic(retour.Gestes):
    def setUp(self):
        super().setUp()
        ajouter("Martin Zoé", 2026, contrat("2025-01-01", 72000.0), primes=(("2026-11", 3000.0),), verifie=False)
        mois = [None] * 12
        impot_source.ecrire(2026, [
            {"nom": "Martin Zoé", "PBI": [6000.0] * 12, "PNR": [*mois[:10], 3000.0, None], "IS": [*[600.0] * 10, 1080.0, 600.0],
             "Barème": ["A0"] * 12, "Cor": mois, "annee": {}},
            {"nom": "Rossi Paul", "PBI": [5000.0] * 12, "PNR": mois, "IS": [500.0] * 12, "Barème": ["B1"] * 12, "Cor": mois, "annee": {}}])
        self.f.montrer_onglet("salaires", 2026)
        self.etape("impot_source")
        self.p = self.f.impot_source
        self.p.actualiser()
        self.attendre()

    def case(self, texte, colonne):
        return next(w for w in self.p.grille.grid_slaves(column=colonne) if w.winfo_class() == "Label" and w.cget("text") == texte)

    def appuyer(self, w):
        """Le bouton de la souris enfoncé puis relâché sur une case, comme V le fait."""
        w.event_generate("<ButtonPress-1>", x=3, y=3)
        w.event_generate("<ButtonRelease-1>", x=3, y=3)
        self.attendre()

    def ouvert(self):
        cadre = self.p.detail_chiffre.cadre
        return textes(cadre) if cadre is not None else None

    def lien(self, texte):
        pile = [self.p.detail_chiffre.cadre]
        while pile:
            w = pile.pop()
            if w.winfo_class() == "Button" and w.cget("text") == texte:
                return w
            pile += w.winfo_children()
        return None

    def test_salaire_et_impot_du_mois(self):
        for montant in ("9'000.00", "1'080.00"):
            self.appuyer(self.case(montant, 12))
            vus = self.ouvert()
            self.assertIn("Martin Zoé, novembre 2026", vus)
            for t in ("6'000.00", "3'000.00", "9'000.00", "A0", "1'080.00", "Contrat"):
                self.assertIn(t, vus)

    def test_total_d_un_mois_par_employe(self):
        self.appuyer(self.case("14'000.00", 12))
        self.assertIn("Total, novembre 2026", self.ouvert())
        self.assertIn("Rossi Paul", self.ouvert())

    def test_total_de_l_annee(self):
        self.appuyer(self.case("75'000.00", 14))
        self.assertIn("Martin Zoé, année 2026", self.ouvert())

    def test_colonne_total_gardee_visible(self):
        """Fenêtre étroite : le total affiché est une copie posée au bord, elle répond comme l'original."""
        self.f.tk.geometry("700x700")
        self.attendre()
        copie = next(w for w in self.p.reglage.fixe.winfo_children() if w.cget("text") == "75'000.00")
        self.assertTrue(copie.winfo_ismapped())
        self.p._afficher()   # la page relue avec les mêmes montants garde ses copies
        self.attendre()
        copie = next(w for w in self.p.reglage.fixe.winfo_children() if w.cget("text") == "75'000.00")
        self.appuyer(copie)
        self.assertIn("Martin Zoé, année 2026", self.ouvert())

    def test_se_ferme(self):
        gestes = {"clic ailleurs": lambda: self.appuyer(self.p.lbl_message), "croix": lambda: self.lien("✕").invoke(),
                  "Échap": lambda: self.f.tk.event_generate("<Escape>"), "autre année": lambda: self.f.choix_annee.choisir(2025),
                  "autre vue": lambda: self.p.btn_vue.invoke()}
        for nom, geste in gestes.items():
            with self.subTest(nom):
                self.f.choix_annee.choisir(2026)
                self.p._montrer("controle")
                self.p._afficher()
                self.attendre()
                self.appuyer(self.case("9'000.00", 12))
                self.assertIsNotNone(self.ouvert())
                self.f.tk.focus_force()
                self.attendre()
                geste()
                self.attendre()
                self.assertIsNone(self.ouvert())

    def test_reste_ouvert_quand_on_clique_dedans(self):
        self.appuyer(self.case("9'000.00", 12))
        self.appuyer(self.p.detail_chiffre.cadre)
        self.assertIsNotNone(self.ouvert())

    def test_un_autre_chiffre_le_remplace_et_la_case_reprend_sa_couleur(self):
        a, b = self.case("9'000.00", 12), self.case("14'000.00", 12)
        fond = a.cget("background")
        self.appuyer(a)
        self.assertNotEqual(a.cget("background"), fond)
        self.appuyer(b)
        self.assertEqual(a.cget("background"), fond)
        self.assertIn("Total, novembre 2026", self.ouvert())

    def test_tient_dans_la_fenetre(self):
        for colonne in (2, 13):
            self.appuyer(self.case("6'000.00", colonne))
            c = self.p.detail_chiffre.cadre
            self.assertGreaterEqual(c.winfo_x(), 0)
            self.assertLessEqual(c.winfo_x() + c.winfo_width(), self.f.tk.winfo_width())
            self.assertLessEqual(c.winfo_y() + c.winfo_height(), self.f.tk.winfo_height())

    def test_lien_vers_les_contrats(self):
        self.appuyer(self.case("9'000.00", 12))
        self.lien("Ouvrir ses contrats").invoke()
        self.attendre()
        self.assertEqual(self.f.employes.employe, "martin-zoe")
        self.assertIsNone(self.ouvert())

    def test_case_vide_sans_detail(self):
        vide = next(w for w in self.p.grille.grid_slaves(column=14) if w.winfo_class() == "Label" and not w.cget("text"))
        self.appuyer(vide)
        self.assertIsNone(self.ouvert())

    @staticmethod
    def fichiers():
        """Les fichiers du dossier de travail, sans le signal « programme ouvert », qui s'écrit tout seul de temps en temps."""
        return sorted((f, f.stat().st_mtime_ns) for f in config.RACINE.rglob("*") if f.is_file() and f.parent.name != "presence")

    def test_page_verrouillee_montre_sa_copie_et_rien_n_est_ecrit(self):
        verification.verifier(impot_source.page(2026), impot_source.contenu(2026))
        impot_source.chemin(2026).unlink()
        self.p.actualiser()
        self.attendre()
        avant = self.fichiers()
        self.appuyer(self.case("9'000.00", 12))
        self.assertIn("1'080.00", self.ouvert())
        self.appuyer(self.case("14'000.00", 12))
        self.assertIn("Rossi Paul", self.ouvert())
        self.assertEqual(self.fichiers(), avant)


if __name__ == "__main__":
    unittest.main()
