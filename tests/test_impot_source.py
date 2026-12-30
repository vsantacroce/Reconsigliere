"""Tests de l'impôt à la source (données fictives). L'onglet est ignoré sans écran ; sous Linux : xvfb-run."""

import copy
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

try:
    import tkinter as tk
    tk.Tk().destroy()
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import chaine, config, employes, impot_source, installation, presence, verification  # noqa: E402
if ECRAN:
    from reconsigliere import bandeau_verification as bandeau  # noqa: E402

V = None
EMPLOYES = [
    {"nom": "Employé A", "PBI": [5000] * 12, "PNR": [V] * 10 + [1000.5, V], "IS": [400.10] * 12, "Barème": ["A0N"] * 12,
     "Cor": [V] * 12, "annee": {"PBI": 60000, "PNR": 1000.5, "IS": 4801.2, "Cor": 0}},
    {"nom": "Employé B", "PBI": [V] * 8 + [3000] * 3 + [0], "PNR": [V] * 12, "IS": [V] * 8 + [50, 50, 50, 0],
     "Barème": [V] * 8 + ["B1N"] * 3 + [V], "Cor": [V] * 12, "annee": {"PBI": 9000, "PNR": 0, "IS": 150, "Cor": 0}},
]


def employes_du_tableau():
    """Les contrats qui donnent exactement les salaires et la prime d'EMPLOYES en 2026."""
    ajouter("Employé A", 2026, contrat("2026-01-01"), primes=[("2026-11", 1000.5)])
    ajouter("Employe B", 2026, contrat("2026-09-01", 36000, fin="2026-11-30"))   # sans accent : c'est la même personne


class Dossier(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dossier = Path(self._tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        self.racine = self.dossier / "Reconsigliere"
        installation.creer_dossiers(self.racine)
        config.definir_racine(self.racine)

    def modifier(self, cellule, valeur):
        wb = openpyxl.load_workbook(impot_source.chemin(2026))
        wb["tableau"][cellule] = valeur
        wb.save(impot_source.chemin(2026))


class TestTableau(Dossier):
    def test_dossier_cree(self):
        self.assertTrue((self.racine / "entrees" / "10_impot_source").is_dir())

    def test_absent(self):
        self.assertEqual(impot_source.annees(), [])
        self.assertIsNone(impot_source.lire(2026))

    def test_relu_a_l_identique(self):
        impot_source.ecrire(2026, EMPLOYES)
        t = impot_source.lire(2026)
        self.assertEqual(impot_source.annees(), [2026])
        self.assertEqual(t["alertes"], [])
        for lu, attendu in zip(t["employes"], EMPLOYES, strict=True):
            for r in ("nom", *impot_source.RUBRIQUES):
                self.assertEqual(lu[r], attendu[r])

    def test_case_vide_differente_de_zero(self):
        impot_source.ecrire(2026, EMPLOYES)
        b = impot_source.lire(2026)["employes"][1]
        self.assertIsNone(b["PBI"][0])
        self.assertEqual(b["PBI"][11], 0)

    def test_total_par_mois(self):
        impot_source.ecrire(2026, EMPLOYES)
        t = impot_source.lire(2026)["total"]
        self.assertEqual((t["IS"][0], t["IS"][8], t["PNR"][10]), (400.10, 450.10, 1000.5))

    def test_total_annee_faux_signale(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.modifier("C4", 500.10)  # IS de janvier de l'employé A
        alertes = impot_source.lire(2026)["alertes"]
        self.assertEqual(len(alertes), 1)
        self.assertIn("4'801.20", alertes[0])
        self.assertIn("4'901.20", alertes[0])

    def test_texte_a_la_place_d_un_montant(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.modifier("D2", "cinq mille")
        with self.assertRaisesRegex(impot_source.FormatInconnu, "D2"):
            impot_source.lire(2026)

    def test_rubrique_en_double(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.modifier("B3", "PBI")
        with self.assertRaisesRegex(impot_source.FormatInconnu, "deux fois"):
            impot_source.lire(2026)

    def test_entete_change(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.modifier("C1", "avril")
        with self.assertRaises(impot_source.FormatInconnu):
            impot_source.lire(2026)

    def test_lignes(self):
        impot_source.ecrire(2026, EMPLOYES)
        lignes = impot_source.lignes(impot_source.lire(2026))
        self.assertEqual(len(lignes), 2 * 5 + 4)
        self.assertEqual([x["valeurs"][0] for x in lignes if x["valeurs"][0]], ["Employé A", "Employé B", "Total"])
        self.assertEqual(lignes[-2]["valeurs"][1:3] + lignes[-2]["valeurs"][-1:], ["IS", 400.10, 4951.2])


class TestPageVerifiee(Dossier):
    def setUp(self):
        super().setUp()
        impot_source.ecrire(2026, EMPLOYES)
        verification.verifier(impot_source.page(2026), impot_source.lire(2026), "comparé")

    def test_depot_refuse_et_note(self):
        avant = impot_source.chemin(2026).read_bytes()
        with self.assertRaises(verification.PageVerrouillee):
            impot_source.ecrire(2026, EMPLOYES[:1])
        self.assertEqual(impot_source.chemin(2026).read_bytes(), avant)
        self.assertEqual(verification.journal("impot_source/2026")[0][-1]["action"], "refus")
        impot_source.ecrire(2025, EMPLOYES)  # les autres années restent modifiables

    def test_annee_visible_sans_son_fichier(self):
        impot_source.chemin(2026).unlink()
        self.assertEqual(impot_source.annees(), [2026])

    def test_copie_rouverte_en_excel(self):
        evenement = verification.etat("impot_source/2026").evenement
        f = impot_source.exporter_copie(2026, evenement)
        self.assertEqual(f.parent, self.racine / "sorties" / "verifications")
        ws = openpyxl.load_workbook(f)["tableau"]
        self.assertEqual([c.value for c in ws[2]][:3], ["Employé A", "PBI", 5000])

    def test_difference_nommee(self):
        self.modifier("C4", 500.10)
        copie = verification.etat("impot_source/2026").evenement["contenu"]
        self.assertEqual(verification.differences(impot_source.valeurs(copie), impot_source.valeurs(impot_source.lire(2026))),
                         [("Employé A, IS, janv.", 400.10, 500.10)])


class TestVerrouParMois(Dossier):
    """Un mois verrouillé vaut pour tous les employés ; les autres mois restent modifiables."""

    def setUp(self):
        super().setUp()
        impot_source.ecrire(2026, EMPLOYES)
        self.fermer(range(1, 12))

    def fermer(self, les_mois):
        impot_source.verrouiller(2026, list(les_mois), impot_source.du_jour(2026))

    def avec(self, rubrique, mois, valeur, nom="Employé A"):
        """EMPLOYES, avec une seule case changée."""
        lignes = copy.deepcopy(EMPLOYES)
        e = next(e for e in lignes if e["nom"] == nom)
        e[rubrique][mois - 1] = valeur
        return [{**e, "annee": {}} for e in lignes]

    def etat(self):
        return chaine.Chaine().etat("impot_source", 2026).statut

    def test_decembre_reste_modifiable_pas_novembre(self):
        impot_source.ecrire(2026, self.avec("PBI", 12, 5500))
        self.assertEqual(impot_source.du_jour(2026)["employes"][0]["PBI"][10:], [5000, 5500])
        avant = impot_source.chemin(2026).read_bytes()
        for rubrique, valeur in (("PBI", 1), ("PNR", 1), ("IS", 1), ("Barème", "Z"), ("Cor", 1)):
            with self.subTest(rubrique), self.assertRaisesRegex(verification.PageVerrouillee, "novembre 2026"):
                impot_source.ecrire(2026, self.avec(rubrique, 11, valeur))
        with self.assertRaises(verification.PageVerrouillee):
            impot_source.ecrire(2026, EMPLOYES[:1])   # un employé retiré
        self.assertEqual(impot_source.chemin(2026).read_bytes(), avant)
        self.assertEqual(verification.journal("impot_source/mois_11/2026")[0][-1]["action"], "refus")

    def test_un_nouvel_employe_en_decembre_ne_touche_pas_les_mois_verrouilles(self):
        vide = [V] * 12
        nouveau = {"nom": "Employé C", "PBI": [V] * 11 + [4000], "PNR": vide, "IS": [V] * 11 + [10], "Barème": vide, "Cor": vide, "annee": {}}
        impot_source.ecrire(2026, [*EMPLOYES, nouveau])
        self.assertEqual((impot_source.avancement(2026, impot_source.valeurs(impot_source.lire(2026))), self.etat()), ((11, False), chaine.A_VERIFIER))

    def test_fichier_change_a_la_main_la_copie_reste(self):
        self.modifier("E2", 9999)
        lu = impot_source.du_jour(2026)
        self.assertEqual((lu["employes"][0]["PBI"][2], lu["employes"][0]["annee"]["PBI"], lu["total"]["PBI"][2]), (5000, 60000, 5000))
        self.assertEqual([chaine.Chaine().etat_page(impot_source.page_du_mois(2026, m)).statut for m in (2, 3, 12)],
                         [chaine.VERIFIEE, chaine.A_REVOIR, chaine.A_VERIFIER])
        self.assertEqual(self.etat(), chaine.A_REVOIR)

    def test_sans_son_fichier_les_mois_verrouilles_restent(self):
        impot_source.chemin(2026).unlink()
        self.assertEqual(impot_source.annees(), [2026])
        lu = impot_source.du_jour(2026)
        self.assertEqual([(e["nom"], e["PBI"][11]) for e in lu["employes"]], [("Employé A", None), ("Employé B", None)])
        self.assertEqual((lu["employes"][0]["annee"]["PBI"], self.etat()), (55000, chaine.A_REVOIR))

    def test_un_nom_devenu_inactif_est_la_meme_personne(self):
        lignes = [{**EMPLOYES[0], "nom": "Employé A (inactif)"}, EMPLOYES[1]]
        impot_source.ecrire(2026, lignes)
        self.assertEqual([e["nom"] for e in impot_source.du_jour(2026)["employes"]], ["Employé A (inactif)", "Employé B"])
        self.assertEqual(self.etat(), chaine.A_VERIFIER)

    def test_une_personne_sur_deux_lignes(self):
        deux = [EMPLOYES[0], {**EMPLOYES[1], "nom": "Employé A (inactif)"}]
        impot_source.ecrire(2025, deux)
        impot_source.verrouiller(2025, [9], impot_source.lire(2025))
        self.assertEqual(impot_source.du_jour(2025)["employes"], impot_source.lire(2025)["employes"])

    def test_douze_mois_font_l_annee_verifiee(self):
        self.assertEqual(self.etat(), chaine.A_VERIFIER)
        self.fermer([12])
        self.assertEqual(self.etat(), chaine.VERIFIEE)
        verification.revoquer(impot_source.page_du_mois(2026, 5))
        self.assertEqual(self.etat(), chaine.A_VERIFIER)

    def test_copie_modifiee_ailleurs(self):
        f = next((self.racine / "entrees" / "11_verifications" / "impot_source" / "mois_03" / "2026").glob("*.json"))
        f.write_text(f.read_text(encoding="utf-8").replace("400.1", "111.1"), encoding="utf-8")
        self.assertEqual((impot_source.du_jour(2026)["employes"][0]["IS"][2], self.etat()), (400.1, chaine.A_REVOIR))

    def test_rien_n_est_verrouille_si_le_tableau_vient_de_changer(self):
        vu = impot_source.contenu(2026)
        self.modifier("N2", 1)
        with self.assertRaises(impot_source.MoisChange):
            impot_source.verrouiller(2026, [12], vu)
        self.assertEqual(list(impot_source.verrous(2026)), list(range(1, 12)))

    def test_l_ancien_verrou_de_l_annee_passe_devant(self):
        verification.verifier("impot_source/2025", {"annee": 2025, "employes": [], "total": {}, "alertes": []})
        with self.assertRaises(verification.PageVerrouillee):
            impot_source.verrouiller(2025, [1], {"employes": []})

    def test_dernier_mois_fini(self):
        self.assertEqual([impot_source.dernier_mois_fini(a, date(2026, 12, 30)) for a in (2025, 2026, 2027)], [12, 11, 0])
        self.assertEqual(impot_source.dernier_mois_fini(2026, date(2026, 1, 5)), 0)


class TestControle(Dossier):
    def setUp(self):
        super().setUp()
        impot_source.ecrire(2026, EMPLOYES)

    def etats(self, employe=0, jour=date(2027, 1, 5)):
        c = impot_source.comparer(impot_source.contenu(2026))
        return "".join({"égal": "V", "écart": "R", "": "-"}[x] for x in impot_source.etats(c["controle"][employe], impot_source.dernier_mois(c, jour)))

    def test_tout_est_egal(self):
        employes_du_tableau()
        self.assertEqual((self.etats(0), self.etats(1)), ("V" * 12, "-" * 8 + "VVV-"))

    def test_les_totaux_divergent_a_partir_d_un_mois(self):
        employes_du_tableau()
        self.modifier("H2", 4000)   # juin
        self.assertEqual(self.etats(), "VVVVV" + "R" * 7)

    def test_un_mois_corrige_le_mois_suivant_ne_bloque_pas(self):
        employes_du_tableau()
        self.modifier("H2", 4000)
        self.modifier("I2", 6000)
        self.assertEqual(self.etats(), "VVVVVR" + "V" * 6)

    def test_une_prime_rangee_dans_le_salaire_est_un_ecart(self):
        employes_du_tableau()
        self.modifier("M2", 6000.5)
        self.modifier("M3", None)
        self.assertEqual(self.etats(), "V" * 10 + "RR")

    def test_seuls_les_mois_soumis_comptent(self):
        ajouter("Employé A", 2026, contrat("2026-01-01"), impot=[("2026-01-01", "2026-06-15")], primes=[("2026-11", 1000.5)])
        self.assertEqual(self.etats(), "V" * 6 + "R" * 6)

    def test_personne_sans_contrat_ou_absente_du_tableau(self):
        self.assertEqual(self.etats(), "R" * 12)
        ajouter("Employé C", 2026, contrat("2026-01-01"))
        ajouter("Employé D", 2026, contrat("2026-01-01"), impot=())
        c = impot_source.comparer(impot_source.contenu(2026))
        self.assertEqual([x["nom"] for x in c["controle"]], ["Employé A", "Employé B", "Employé C"])
        self.assertFalse(c["controle"][2]["dans_tableau"])
        self.assertEqual(self.etats(2), "R" * 12)

    def test_annee_en_cours_s_arrete_au_dernier_mois_du_tableau(self):
        employes_du_tableau()
        for lettre in "GHIJKLMN":   # mai à décembre
            for ligne in (2, 3, 7):
                self.modifier(f"{lettre}{ligne}", None)
        self.assertEqual(self.etats(jour=date(2026, 12, 24)), "VVVV" + "-" * 8)
        self.assertEqual(self.etats(jour=date(2027, 1, 5)), "VVVV" + "R" * 8)

    def test_copie_d_avant_la_comparaison(self):
        ancienne = impot_source.lire(2026)
        self.assertNotIn("Employé A, Primes selon le contrat, nov.", impot_source.valeurs(ancienne))


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestDetail(Dossier):
    """Ce que montre un clic sur un montant."""

    def setUp(self):
        super().setUp()
        employes_du_tableau()
        impot_source.ecrire(2026, EMPLOYES)
        self.c = impot_source.comparer(impot_source.contenu(2026))

    def valeurs(self, *demande):
        return {x["valeurs"][0]: x["valeurs"][1:] for x in impot_source.detail(self.c, *demande)["lignes"]}

    def test_un_mois(self):
        self.assertEqual(impot_source.detail(self.c, "employe-a", 10)["titre"], "Employé A, novembre 2026")
        self.assertEqual(self.valeurs("employe-a", 10), {
            "Salaire et allocations": [5000, 5000], "Prestation spéciale (bonus)": [1000.5, 1000.5], "Total": [6000.5, 6000.5],
            "Barème": ["A0N", None], "Impôt": [400.1, None], "Corrections": [0, None]})

    def test_l_annee(self):
        self.assertEqual(impot_source.detail(self.c, "employe-a", None)["titre"], "Employé A, année 2026")
        v = self.valeurs("employe-a", None)
        self.assertEqual((v["Total"], v["Impôt"], v["Barème"]), ([61000.5, 61000.5], [4801.2, None], ["A0N", None]))

    def test_deux_lignes_de_la_meme_personne(self):
        """Le tableau peut avoir une deuxième ligne, d'un ancien contrat : les montants s'ajoutent, les deux barèmes sont montrés."""
        impot_source.ecrire(2026, [*EMPLOYES, {**EMPLOYES[0], "nom": "Employé A (inactif)", "Barème": ["B1N"] * 12}])
        self.c = impot_source.comparer(impot_source.contenu(2026))
        cle = next(x["employe"] for x in self.c["controle"] if x["nom"].startswith("Employé A"))
        v = self.valeurs(cle, 0)
        self.assertEqual((v["Impôt"][0], v["Barème"][0]), (800.2, "A0N, B1N"))

    def test_sans_contrat_la_colonne_est_vide(self):
        impot_source.ecrire(2026, [{**EMPLOYES[0], "nom": "Sans Contrat"}])
        self.c = impot_source.comparer(impot_source.contenu(2026))
        self.assertEqual(self.valeurs("sans-contrat", 0)["Total"], [5000, None])

    def test_total_de_tous(self):
        d = impot_source.detail(self.c, "", 10)
        self.assertEqual(d["titre"], "Total, novembre 2026")
        self.assertEqual([x["valeurs"] for x in d["lignes"]], [["Employé A", 6000.5, 400.1], ["Employé B", 3000, 50], ["Total", 9000.5, 450.1]])

    def test_total_sans_les_employes_absents_ce_mois(self):
        self.assertEqual([x["valeurs"][0] for x in impot_source.detail(self.c, "", 0)["lignes"]], ["Employé A", "Total"])

    def test_total_quand_les_contrats_sont_illisibles(self):
        """La page montre alors le tableau sans comparaison : le total garde ses employés."""
        self.c["controle"] = []
        self.assertEqual([x["valeurs"] for x in impot_source.detail(self.c, "", 10)["lignes"]],
                         [["Employé A", 6000.5, 400.1], ["Employé B", 3000, 50], ["Total", 9000.5, 450.1]])


class TestOnglet(Dossier):
    def setUp(self):
        super().setUp()
        from reconsigliere import fenetre
        self.ouvrir = mock.Mock()
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.dossier / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.dossier),
                  mock.patch.object(installation, "ouvrir", self.ouvrir),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(bandeau, "messagebox", mock.Mock()),
                  mock.patch.object(fenetre, "messagebox", mock.Mock())):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(self.racine)
        self.f = fenetre.Fenetre(tk.Tk())
        self.addCleanup(self.f._fermer)
        self.o = self.f.impot_source

    def test_cases_et_detail(self):
        self._preparer()
        self.modifier("H2", 4000)
        self.o.actualiser()
        self.assertEqual([self.couleur("employe-a", m) for m in (5, 6, 12)], ["#8fb4f0", bandeau.ROUGE, bandeau.ROUGE])
        self.assertNotIn("disabled", self.o.bandeau.btn_action.state())
        self.assertEqual(chaine.a_verifier_avant("impot_source/2026"), [])
        self.o.ouvrir_detail("employe-a")
        self.assertIn("à partir de juin", self.o.lbl_difference.cget("text"))
        juin = self.o.arbre_detail.item(self.o.arbre_detail.get_children()[6], "values")
        self.assertEqual(juin, ("juin", "5'000.00", "4'000.00", "30'000.00", "29'000.00", "-1'000.00"))
        self.o.btn_employe.invoke()
        self.assertEqual((self.f.employes.employe, self.f.employes.annee), ("employe-a", 2026))
        self.assertEqual(self.f.onglets.select(), str(self.f.cadres["employes"].master))
        self.modifier("H2", 5000)
        self.o.actualiser()
        self.assertIn("égaux chaque mois", self.o.lbl_difference.cget("text"))   # le détail reste ouvert et suit
        self.assertNotIn("disabled", self.o.bandeau.btn_action.state())

    def test_une_page_source_se_verrouille_sans_attendre_les_employes(self):
        self._preparer()
        verification.revoquer(employes.page("employe-b", 2026))
        self.modifier("H2", 4000)                                       # un écart avec le contrat reste rouge, sans bloquer
        self.o.actualiser()
        self.assertEqual(self.o.bandeau.lbl_raison.cget("text"), "")
        self._verifier()
        self.assertIn("✔ VÉRIFIÉ", self.o.bandeau.badge.cget("text"))
        self.assertEqual(self.couleur("employe-a", 12), bandeau.ROUGE)

    def test_un_contrat_change_ne_touche_pas_l_impot_verrouille(self):
        self._preparer()
        self._verifier()
        verification.revoquer(employes.page("employe-a", 2026))
        employes.enregistrer("employe-a", 2026, {**employes.lignes_de(employes.lire("employe-a"), 2026), "contrats": [contrat("2026-01-01", 72000)]})
        self.o.actualiser()
        self.assertEqual((self.o.bandeau.badge.cget("background"), self.o.bandeau.lbl_alerte.cget("text")), (bandeau.VERT, ""))
        self.assertEqual(self.couleur("employe-a", 1), bandeau.ROUGE)   # la comparaison, elle, suit le contrat du jour

    def test_le_verrou_tient_les_cinq_lignes_de_chaque_mois(self):
        """Salaire, bonus, impôt, barème et corrections : modifiés dans le fichier après le verrou, ni la page ni le calcul ne bougent."""
        self._preparer()
        self._verifier()
        page, calcul = [self.o.arbre.item(i, "values") for i in self.o.arbre.get_children()], impot_source.du_jour(2026)
        for colonne in "CDEFGHIJKLMN":
            for ligne, valeur in enumerate((9999, 888, 777, "Z9Z", 66), start=2):
                self.modifier(f"{colonne}{ligne}", valeur)
        self.assertNotEqual(impot_source.lire(2026)["employes"][0]["Cor"], calcul["employes"][0]["Cor"])
        self.o.actualiser()
        self.assertEqual([self.o.arbre.item(i, "values") for i in self.o.arbre.get_children()], page)
        self.assertEqual(impot_source.du_jour(2026), calcul)
        self.assertIn("60 valeur(s)", self.o.bandeau.lbl_alerte.cget("text"))   # 5 lignes sur 12 mois, toutes signalées
        with self.assertRaises(verification.PageVerrouillee):
            impot_source.ecrire(2026, EMPLOYES)

    def test_copie_qui_garde_encore_les_contrats(self):
        """Une page vérifiée de la version 0.21.0 à la 0.28.4 reste verte."""
        self._preparer()
        verification.verifier("impot_source/2026", impot_source.comparer(impot_source.contenu(2026)))
        self.o.actualiser()
        self.assertEqual((self.o.bandeau.badge.cget("background"), self.o.bandeau.lbl_alerte.cget("text")), (bandeau.VERT, ""))

    def test_vert_seulement_quand_les_deux_pages_sont_verifiees(self):
        self._preparer()
        self.assertNotIn(bandeau.VERT, {self.couleur("employe-b", m) for m in range(1, 13)})   # l'employé seul ne suffit pas
        self._verifier()
        self.assertEqual({self.couleur("employe-b", m) for m in (9, 10, 11)}, {bandeau.VERT})
        verification.revoquer(employes.page("employe-b", 2026))
        self.o.actualiser()
        self.assertNotIn(bandeau.VERT, {self.couleur("employe-b", m) for m in range(1, 13)})
        self.assertEqual(self.couleur("employe-a", 1), bandeau.VERT)
        self.o.ouvrir_detail("employe-b")
        self.assertIn("Rien n'est vert", self.o.lbl_difference.cget("text"))

    def test_une_copie_verifiee_modifiee_n_est_plus_verte(self):
        self._preparer()
        self._verifier()
        self.assertEqual(self.couleur("employe-a", 1), bandeau.VERT)
        f = next((self.racine / "entrees" / "11_verifications" / "employes" / "employe-a" / "2026").glob("*.json"))
        f.write_text(f.read_text(encoding="utf-8").replace("60000.0", "60001.0"), encoding="utf-8")
        self.o.actualiser()
        self.assertNotEqual(self.couleur("employe-a", 1), bandeau.VERT)

    def test_total_apres_decembre_et_nom_qui_ouvre_les_contrats(self):
        self._preparer()
        textes = [w.cget("text") for w in self.o.grille.grid_slaves(column=14) if w.winfo_class() == "Label"]
        self.assertEqual(textes[::-1], ["Total", "61'000.50", "4'801.20", "", "9'000.00", "150.00", "", "70'000.50", "4'951.20"])   # salaire et impôt
        self.assertEqual((self.ligne(3)[:3], self.ligne(3)[-1]), (["Impôt", "400.10", "400.10"], "4'801.20"))
        self.assertEqual(self.ligne(11)[-4:], ["450.10", "450.10", "400.10", "4'951.20"])
        self.o.noms["employe-b"].invoke()
        self.assertEqual(self.f.employes.employe, "employe-b")

    def ligne(self, r):
        return [w.cget("text") for w in self.o.grille.grid_slaves(row=r)[::-1] if w.winfo_class() == "Label"]

    def test_chaque_case_a_son_quadrillage(self):
        self._preparer()
        places = {(int(i["row"]) + k, int(i["column"]) + c) for w in self.o.grille.winfo_children() for i in [w.grid_info()]
                  for k in range(i["rowspan"]) for c in range(i["columnspan"])}
        lignes, colonnes = max(r for r, _c in places) + 1, 15
        self.assertEqual(places, {(r, c) for r in range(lignes) for c in range(colonnes)})   # pas de trou dans le tableau

    def couleur(self, employe, mois):
        return self.o.cases[employe, mois].cget("background")

    def test_vide(self):
        self.o.actualiser()
        self.assertIn("Aucun tableau", self.o.lbl_message.cget("text"))

    def test_tableau_affiche(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.o.actualiser()
        lignes = [self.o.arbre.item(i, "values") for i in self.o.arbre.get_children()]
        self.assertEqual(self.o.choix.get(), "2026")
        self.assertEqual(lignes[0][:4], ("Employé A", "PBI", "5'000.00", "5'000.00"))
        self.assertEqual((lignes[0][14], lignes[3][2]), ("60'000.00", "A0N"))
        self.assertEqual((lignes[5][2], lignes[5][13]), ("", "0.00"))
        self.assertIn("4'951.20", self.o.lbl_message.cget("text"))

    def test_fichier_abime(self):
        impot_source.chemin(2026).write_text("abîmé", encoding="utf-8")
        self.o.actualiser()
        self.assertIn("Lecture impossible", self.o.lbl_message.cget("text"))

    def test_ouvrir(self):
        impot_source.ecrire(2026, EMPLOYES)
        self.o.actualiser()
        self.o._ouvrir_tableau()
        self.ouvrir.assert_called_once_with(impot_source.chemin(2026))

    # -------------------------------------------------------- badge

    def _verifier(self, commentaire="comparé au décompte"):
        with mock.patch.object(bandeau.simpledialog, "askstring", return_value=commentaire):
            self.o.bandeau._agir()

    def _preparer(self):
        impot_source.ecrire(2026, EMPLOYES)
        employes_du_tableau()
        self.o.actualiser()

    def _case(self, ligne, colonne):
        return self.o.arbre.item(self.o.arbre.get_children()[ligne], "values")[colonne]

    def test_verifier_puis_revoquer(self):
        self._preparer()
        self.assertIn("À VÉRIFIER", self.o.bandeau.badge.cget("text"))
        self._verifier()
        self.assertIn("VÉRIFIÉ le", self.o.bandeau.badge.cget("text"))
        self.assertIn("comparé au décompte", self.o.bandeau.lbl_detail.cget("text"))
        self.assertIn("Déverrouiller", self.o.bandeau.btn_action.cget("text"))
        with mock.patch.object(bandeau, "simpledialog") as question:
            self.o.bandeau._agir()
        self.assertEqual(question.mock_calls + bandeau.messagebox.mock_calls, [])   # un clic, aucune question
        self.assertIn("À VÉRIFIER", self.o.bandeau.badge.cget("text"))

    def test_annuler_ne_verifie_pas_mais_commentaire_vide_oui(self):
        self._preparer()
        self._verifier(None)
        self.assertFalse(verification.etat("impot_source/2026").verifiee)
        self._verifier("")
        self.assertTrue(verification.etat("impot_source/2026").verifiee)

    def test_tableau_change_juste_avant_le_clic(self):
        self._preparer()
        self.modifier("C2", 9999)
        self._verifier()
        self.assertFalse(verification.etat("impot_source/2026").verifiee)
        self.assertEqual(self._case(0, 2), "9'999.00")  # la page montre maintenant le nouveau chiffre
        bandeau.messagebox.showwarning.assert_called_once()

    def test_page_verifiee_garde_ses_chiffres(self):
        self._preparer()
        self._verifier()
        self.modifier("C2", 9999)
        self.o.actualiser()
        self.assertEqual(self._case(0, 2), "5'000.00")
        self.assertIn("1 valeur", self.o.bandeau.lbl_alerte.cget("text"))
        impot_source.chemin(2026).unlink()
        self.o.actualiser()
        self.assertEqual(self._case(0, 2), "5'000.00")
        self.assertIn("n'est plus là", self.o.bandeau.lbl_alerte.cget("text"))

    def test_copie_retouchee_n_est_pas_presentee_comme_verifiee(self):
        self._preparer()
        self._verifier()
        f = next((self.racine / "entrees" / "11_verifications" / "impot_source" / "2026").glob("*.json"))
        f.write_text(f.read_text(encoding="utf-8").replace("400.1", "111.1"), encoding="utf-8")
        self.o.actualiser()
        self.assertNotIn("VÉRIFIÉ le", self.o.bandeau.badge.cget("text"))
        self.assertEqual(self._case(2, 3), "400.10")

    def test_totaux_faux_demandent_confirmation(self):
        self._preparer()
        self.modifier("C4", 500.10)
        self.o.actualiser()
        bandeau.messagebox.askyesno.return_value = False
        self._verifier()
        self.assertFalse(verification.etat("impot_source/2026").verifiee)

    def test_journal(self):
        self._preparer()
        self._verifier()
        verification._noter("impot_source/2026", verification.REVOCATION, "décembre corrigé")   # un motif d'avant la version 0.28.3
        self.modifier("C4", 999.9)
        self.o.actualiser()
        self._verifier("deuxième contrôle")
        j = self.o.bandeau._journal()
        self.addCleanup(j.fenetre.destroy)
        lignes = [j.arbre.item(i, "values") for i in j.arbre.get_children()]
        self.assertEqual([x[1] for x in lignes], ["Vérifiée", "Déverrouillée", "Vérifiée"])
        self.assertEqual(lignes[1][3], "décembre corrigé")
        self.assertEqual([j.changements.item(i, "values") for i in j.changements.get_children()],
                         [("Employé A, IS, janv.", "400.10", "999.90")])
        j._ouvrir_copie()
        self.assertEqual(self.ouvrir.call_args[0][0].parent.name, "verifications")

    # -------------------------------------------------------- un cadenas par mois

    def _jour(self, *jour):
        p = mock.patch.object(impot_source, "date", mock.Mock(wraps=date, today=lambda: date(*jour)))
        p.start()
        self.addCleanup(p.stop)

    def clic(self, mois):
        self.o.cadenas[mois].event_generate("<Button-1>")
        self.f.tk.update()

    def test_verrouiller_jusqu_a_novembre_laisse_decembre_ouvert(self):
        self._jour(2026, 12, 30)
        self._preparer()
        self.assertEqual((self.o.btn_mois.cget("text"), self.o.choix_mois.get(), self.o.bandeau.btn_action.winfo_manager()), ("Verrouiller jusqu'à", "novembre", ""))
        self.o.btn_mois.invoke()
        self.assertEqual(list(impot_source.verrous(2026)), list(range(1, 12)))
        self.assertEqual((self.o.bandeau.badge.cget("text"), self.o.btn_mois.winfo_manager()), ("À VÉRIFIER : 11 mois sur 12", ""))
        self.assertEqual([self.couleur("employe-a", m) for m in (1, 11, 12)], [bandeau.VERT, bandeau.VERT, "#8fb4f0"])
        self.assertEqual(bandeau.messagebox.mock_calls, [])

    def test_choisir_octobre(self):
        self._jour(2026, 12, 30)
        self._preparer()
        self.o.choix_mois.set("octobre")
        self.o.choix_mois.event_generate("<<ComboboxSelected>>")
        self.assertEqual(impot_source.verrous(2026), {})                # choisir ne verrouille pas
        self.o.actualiser()
        self.assertEqual(self.o.choix_mois.get(), "octobre")            # la page se réaffiche : le choix reste
        self.o.btn_mois.invoke()
        self.assertEqual(list(impot_source.verrous(2026)), list(range(1, 11)))
        self.assertEqual((self.o.choix_mois.get(), self.o.choix_mois.cget("values")), ("novembre", ("novembre",)))

    def test_un_clic_ferme_et_un_clic_ouvre(self):
        self._preparer()
        self.f.montrer_onglet("salaires")
        self.f.salaires.v_page.set("impot_source")
        self.f.salaires._montrer()
        self.f.tk.update()
        self.clic(3)
        self.assertEqual(list(impot_source.verrous(2026)), [3])
        self.assertNotEqual(self.couleur("employe-a", 3), bandeau.VERT)   # les totaux partent de janvier, qui est ouvert
        self.clic(3)
        self.assertEqual(impot_source.verrous(2026), {})
        self.assertEqual(self.o.bandeau.badge.cget("text"), "À VÉRIFIER")

    def test_douze_mois_puis_journal(self):
        self._jour(2027, 1, 5)
        self._preparer()
        self.o.btn_mois.invoke()
        self.assertEqual((self.o.bandeau.badge.cget("text"), self.o.bandeau.badge.cget("background")), ("✔ VÉRIFIÉ", bandeau.VERT))
        with mock.patch.object(bandeau, "JournalSimple") as journal:
            self.o.bandeau.btn_journal.invoke()
        self.assertEqual({x[1] for x in journal.call_args[0][2]}, {f"Vérifiée, {m}" for m in impot_source.MOIS_ENTIERS})

    def test_l_ancien_verrou_garde_son_bouton_et_pas_de_cadenas(self):
        self._preparer()
        self._verifier()
        self.assertEqual((self.o.cadenas, self.o.btn_mois.winfo_manager(), self.o.bandeau.btn_action.winfo_manager()), ({}, "", "pack"))
        self.o.bandeau._agir()
        self.assertEqual((len(self.o.cadenas), self.o.bandeau.btn_action.winfo_manager()), (12, ""))

    def test_fichier_illisible_les_mois_verrouilles_restent_et_la_page_le_dit(self):
        self._preparer()
        self.o._verrouiller([1])
        impot_source.chemin(2026).write_text("abîmé", encoding="utf-8")
        self.o.actualiser()
        self.assertIn("Lecture impossible", self.o.lbl_message.cget("text"))
        self.assertEqual((self._case(0, 2), self._case(0, 3)), ("5'000.00", ""))

    def test_sans_annee_pas_de_badge(self):
        self.o.actualiser()
        self.assertEqual(self.o.bandeau.cadre.winfo_manager(), "")


if __name__ == "__main__":
    unittest.main()
