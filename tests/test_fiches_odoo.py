"""Tests des fiches de salaire Odoo, relevé Excel et PDF (données inventées)."""

import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
for d in ("src", "tests", "outils"):
    sys.path.insert(0, str(RACINE / d))
import isolement  # noqa: E402

import paie_fictive  # noqa: E402
import ranger_fiches_odoo  # noqa: E402
from employes_fictifs import ajouter, contrat  # noqa: E402
from fiches_odoo_fictives import deposer, deposer_releve, fiche_du_releve, lignes  # noqa: E402
from pdf_fictif import ecrire_pdf  # noqa: E402
from reconsigliere import config, installation, salaires, verification  # noqa: E402
from reconsigliere.salaires import fiches_odoo, lectures, paye  # noqa: E402


class TestLire(unittest.TestCase):
    def lire(self, **cas):
        return fiches_odoo.lire_texte("\r\n".join(lignes(**cas)))

    def test_francais_et_anglais(self):
        for anglais, titre in ((False, "février 2026"), (True, "February 2026")):
            f = self.lire(anglais=anglais, titre=titre, brut=12000.0, avs=-636.0)
            self.assertEqual((f["nom"], f["periode"]), ("Alice Durand", (2026, 2)))
            self.assertEqual([(x["code"], x["montant"]) for x in f["lignes"]],
                             [("1000", 12000.0), ("5000", 12000.0), ("5010", -636.0), ("6500", 11364.0)])

    def test_tous_les_mois(self):
        noms = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
        anglais = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        for liste in (noms, anglais):
            self.assertEqual([self.lire(titre=f"{m} 2026")["periode"] for m in liste], [(2026, m) for m in range(1, 13)])

    def test_titre_illisible(self):
        self.assertIsNone(self.lire(titre="")["periode"])

    def test_signe_moins_coupe_par_un_blanc_invisible(self):
        texte = "\n".join(lignes()).replace("CHF -265.00", "CHF -\u200b265.00")
        self.assertEqual(fiches_odoo.lire_texte(texte)["lignes"][2]["montant"], -265.0)

    def test_libelle_sur_deux_lignes(self):
        texte = "\n".join(lignes()).replace("5010 Cotisation AVS/AI/APG CHF", "5010 Cotisation\nAVS/AI/APG CHF")
        self.assertEqual(fiches_odoo.lire_texte(texte)["lignes"][2], {"code": "5010", "libelle": "Cotisation AVS/AI/APG", "montant": -265.0})

    def test_autre_document_refuse(self):
        with self.assertRaises(fiches_odoo.FormatInconnu):
            fiches_odoo.lire_texte("Facture 12\nTotal CHF 100.00")


class Dossier(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(Path(tmp.name) / "travail")
        installation.creer_dossiers(config.RACINE)

    def vue(self, cle="paye", annee=2025):
        return next(v for v in salaires.vues(annee) if v["cle"] == cle)

    def total(self, code, nom=None):
        """Le total de l'année d'un poste, comme à l'écran."""
        v = self.vue()
        _titres, lignes = paye.tableau(v, nom or v["lignes"][0]["valeurs"][0])
        return round(sum(x or 0 for x in next(y["mois"] for y in lignes if y["code"] == code)), 2)

    def points(self):
        return [p["point"] for p in fiches_odoo.lire(2025)[1]]


class TestAnnee(Dossier):
    def test_sans_classeur(self):
        deposer("Durand Alice", 2025, 1)
        deposer("Durand Alice", 2025, 3, brut=6000.0)
        v = self.vue()
        self.assertEqual([x["valeurs"] for x in v["lignes"]], [["Durand Alice", None, 10470.0, None, "", "2", ""]])
        self.assertEqual([c["net"] for c in v["cases"]["Durand Alice"]][:4], [4735.0, None, 5735.0, None])
        self.assertEqual((self.total("5000"), self.total("ODOO NET")), (11000.0, 10470.0))
        self.assertIn("Aucun virement 2025", v["message"])   # sans relevé de la banque, une fiche n'est pas dite impayée
        self.assertEqual(len(v["fiches"]["Durand Alice"][2]), 1)
        self.assertIn("Pas encore de calcul", self.vue("calcul")["message"])
        self.assertIn(2025, salaires.exercices_disponibles())

    def test_les_frais_ne_sont_pas_du_salaire(self):
        deposer("Durand Alice", 2025, 1, frais=40.0)
        self.assertEqual(self.total("ODOO NET"), 4735.0)
        self.assertEqual((self.total("6000"), self.total("VERSE"), self.vue()["cases"]["Durand Alice"][0]["net"]), (40.0, 4775.0, 4775.0))

    def test_deux_fiches_le_meme_mois(self):
        deposer("Durand Alice", 2025, 1)
        deposer("Durand Alice", 2025, 1, "_2", brut=1000.0, avs=-53.0)
        self.assertEqual(self.total("ODOO NET"), 5682.0)
        self.assertIn("2 fiches Odoo en janv : elles sont additionnées.", self.points())

    def test_ce_qui_ne_tombe_pas_juste_est_dit(self):
        deposer("Durand Alice", 2025, 1, net=1.0)
        deposer("Durand Alice", 2025, 2, nom="Bruno Meier")
        deposer("Durand Alice", 2025, 3, titre="avril 2025")
        ecrire_pdf(config.DOSSIER_FICHES_ODOO / "2025" / "Durand Alice" / "2025-04.pdf", [["Une lettre"]])
        ecrire_pdf(config.DOSSIER_FICHES_ODOO / "2025" / "Durand Alice" / "scan.pdf", [lignes()])
        for quoi in ("son net est 1.00", "au nom de Bruno Meier", "son titre dit 04.2025", "2025-04.pdf : illisible", "scan.pdf : son nom"):
            self.assertTrue(any(quoi in p for p in self.points()), quoi)

    def test_un_pdf_remplace_est_relu(self):
        deposer("Durand Alice", 2025, 1)
        self.vue()
        deposer("Durand Alice", 2025, 1, brut=10000.0)
        self.assertEqual(self.total("5000"), 10000.0)

    def test_le_classeur_ne_sert_plus_qu_a_comparer(self):
        f = config.DOSSIER_SALAIRES / "paie_2025.xlsx"
        paie_fictive.creer_classeur_paie(f)
        paie_fictive.ajouter_etapes(f)
        salaires.lire_documents(2025)
        avant = {x["valeurs"][0]: x["valeurs"] for x in self.vue()["lignes"]}
        garde = lectures.derniere(2025)
        deposer("Durand Alice", 2025, 1)
        apres = {x["valeurs"][0]: x["valeurs"] for x in self.vue()["lignes"]}
        self.assertEqual((apres["Durand Alice"][2], apres["Durand Alice"][-2]), (4735.0, "1"))
        self.assertEqual(apres["Meier Bruno"], avant["Meier Bruno"])
        self.assertEqual(apres["Meier Bruno"][-2], "Excel de paie")
        self.assertTrue(any("ton classeur de paie donne" in p["point"] for p in salaires.lecture_calculee(2025)["points_fiches"]))
        self.assertEqual(lectures.derniere(2025), garde)

    def test_exporter_sans_classeur(self):
        deposer("Durand Alice", 2025, 1)
        self.assertTrue(salaires.exporter_etapes(2025).exists())


class TestReleve(Dossier):
    def test_par_employe_et_par_mois(self):
        ajouter("Durand Alice Marie", 2025, contrat("2025-01-01"))
        deposer_releve(2025, [("Janvier", "Alice Durand", 1, fiche_du_releve(frais=40.0, arrieres=10.0)),
                              ("Février", "Alice Durand", 2, fiche_du_releve(impot=-100.0, correction=30.0)),
                              ("Août", "Bruno Meier", 3, fiche_du_releve(brut=1000.0, avs=-53.0))])
        v = self.vue()
        self.assertEqual([x["valeurs"] for x in v["lignes"]],
                         [["Durand Alice Marie", None, 9450.0, None, "", "2", ""], ["Bruno Meier", None, 947.0, None, "", "1", ""]])
        self.assertEqual(v["source"], "releve.xlsx")
        self.assertEqual(v["fiches"]["Bruno Meier"][7][0]["numero"], 3)
        self.assertEqual([c["net"] for c in v["cases"]["Durand Alice Marie"]][:2], [4785.0, 4665.0])
        self.assertEqual(self.points(), [])

    def test_les_memes_postes_pour_tous(self):
        deposer_releve(2025, [("Mars", "Alice Durand", 1, [("Bonus", "WT_1210", 10.0), ("Nouveau", "WT_1999", 5.0), *fiche_du_releve(net=1.0)]),
                              ("Avril", "Bruno Meier", 2, fiche_du_releve())])
        par_nom = fiches_odoo.lire(2025)[0]
        (mois, alice), (_m, bruno) = (fiches_odoo.par_poste(par_nom, n) for n in ("Alice Durand", "Bruno Meier"))
        self.assertEqual([x["libelle"] for x in alice], [x["libelle"] for x in bruno])
        self.assertEqual({x["code"] for x in bruno}, {*fiches_odoo.POSTES, "1999"})
        valeur = {x["code"]: x["mois"][2:4] for x in alice}
        self.assertEqual((valeur["1204"], valeur["5050"], valeur["1999"]), ([10.0, None], [0.0, None], [5.0, None]))
        self.assertEqual(mois[2], "mars")

    def test_deux_fiches_dont_une_sans_brut(self):
        deposer_releve(2025, [("Novembre", "Alice Durand", 1, fiche_du_releve()),
                              ("Novembre", "Alice Durand", 2, fiche_du_releve(brut=0.0, avs=0.0, correction=70.0))])
        self.assertEqual(self.total("ODOO NET"), 4805.0)
        self.assertEqual(self.points(), ["2 fiches Odoo en nov : elles sont additionnées."])

    def test_ce_qui_ne_tombe_pas_juste_est_dit(self):
        deposer_releve(2025, [("Mars", "Alice Durand", 7, fiche_du_releve(net=1.0)), ("Mars", "Bruno Meier", 8, fiche_du_releve()[:-1])])
        (config.DOSSIER_FICHES_ODOO / "2025" / "vide.xlsx").write_bytes(b"rien")
        points = " ".join(self.points())
        for quoi in ("n° 7 de mars : ses lignes font 4'735.00, son net est 1.00", "n° 8 de mars : elle n'a pas un brut et un net", "vide.xlsx : illisible"):
            self.assertIn(quoi, points)

    def test_une_fiche_dans_deux_releves_compte_une_fois(self):
        for nom in ("a.xlsx", "b.xlsx"):
            deposer_releve(2025, [("Mars", "Alice Durand", 7, fiche_du_releve())], nom)
        self.assertEqual(self.total("5000"), 5000.0)
        self.assertIn("elle est aussi dans a.xlsx", self.points()[0])

    def test_le_releve_passe_avant_les_pdf(self):
        deposer("Durand Alice", 2025, 1)
        deposer("Durand Alice", 2025, 2, brut=6000.0)
        deposer("Durand Alice", 2025, 3)
        deposer_releve(2025, [(m, "Alice Durand", i, fiche_du_releve()) for i, m in enumerate(("Janvier", "Février"), 1)])
        douze = self.vue()["fiches"]["Durand Alice"]
        self.assertEqual(douze[0][0]["pdf"], "2025/Durand Alice/2025-01.pdf")   # même net : le PDF reste montré
        self.assertNotIn("pdf", douze[1][0])
        self.assertEqual(self.total("5000"), 15000.0)
        self.assertEqual(self.points(), ["févr : le PDF 2025-02.pdf donne un net de 5'735.00, le relevé Odoo 4'735.00. Le relevé est utilisé."])


class TestRanger(Dossier):
    def setUp(self):
        super().setUp()
        ajouter("Durand Alice Marie", 2025, contrat("2025-01-01"))
        ajouter("Meier Bruno", 2025, contrat("2025-01-01"))
        self.lot = ecrire_pdf(config.RACINE / "lot.pdf", [lignes(), lignes(nom="Bruno, Meier", titre=""), lignes(nom="Inconnu Total")])

    def ranger(self, mois=None, ecrire=True):
        return ranger_fiches_odoo.ranger([self.lot], mois or {}, ecrire)

    def rangees(self):
        return sorted(f.relative_to(config.DOSSIER_FICHES_ODOO).as_posix() for f in config.DOSSIER_FICHES_ODOO.rglob("*.pdf"))

    def test_un_lot(self):
        etats = [x["etat"] for x in self.ranger()]
        self.assertEqual(etats[0], "rangée")
        self.assertIn("mois illisible", etats[1])
        self.assertIn("employé inconnu", etats[2])
        self.assertEqual(self.rangees(), ["2025/Durand Alice Marie/2025-03.pdf"])
        self.assertEqual(self.ranger({("lot.pdf", 2): (2025, 5)})[0]["etat"], "déjà rangée")
        self.assertEqual(self.rangees(), ["2025/Durand Alice Marie/2025-03.pdf", "2025/Meier Bruno/2025-05.pdf"])

    def test_montrer_ne_range_rien(self):
        self.assertEqual(self.ranger(ecrire=False)[0]["etat"], "à ranger")
        self.assertEqual(self.rangees(), [])

    def test_page_verifiee(self):
        verification.verifier("salaires/paye/2025", {"vide": False})
        self.assertIn("est vérifiée", self.ranger()[0]["etat"])
        self.assertEqual(self.rangees(), [])


if __name__ == "__main__":
    unittest.main()
