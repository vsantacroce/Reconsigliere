"""Tests des relevés de banque, de la liste de travail et de son historique. Toutes les données sont fictives."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import releves_fictifs as rf  # noqa: E402

from reconsigliere import config, installation  # noqa: E402
from reconsigliere.banques import lecteurs, officiel  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self._racine = config.RACINE
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(lambda: config.definir_racine(self._racine))
        self.racine = Path(tmp.name) / "travail"
        self.recus = Path(tmp.name) / "recus"
        self.recus.mkdir()
        config.definir_racine(self.racine)
        installation.creer_dossiers(self.racine)

    def importer_zkb(self, lignes=None, nom="zkb.csv"):
        return officiel.importer(rf.zkb(self.recus / nom, lignes))


class TestLecteurs(Base):
    def lire_zkb(self, lignes=None):
        return lecteurs.lire(rf.zkb(self.recus / "zkb.csv", lignes))[0]

    def test_zkb_paiement_groupe(self):
        r = self.lire_zkb()
        self.assertEqual(r.compte, "ZKB-CHF")
        self.assertEqual([l["date"] for l in r.lignes], ["2025-12-02", "2025-12-05", "2025-12-10", "2025-12-24"])
        groupe = r.lignes[3]
        self.assertEqual((groupe["montant"], groupe["solde"], groupe["id_banque"]), (-9000.0, 4473.9, "Z900004"))
        self.assertEqual([d["montant"] for d in groupe["details"]], [-5000.0, -4000.0])
        self.assertIn("Alice Exemple", groupe["details"][0]["contrepartie"])
        self.assertEqual(r.lignes[2]["montant"], 5000.0)
        self.assertEqual((r.reparations, r.alertes), ([], []))

    def test_montant_abime_retabli_si_la_somme_est_juste(self):
        r = self.lire_zkb([l.replace(";26.10;", ";26.oct;") for l in rf.LIGNES_ZKB])
        self.assertEqual(r.lignes[1]["details"][0]["montant"], -26.10)
        self.assertEqual(len(r.reparations), 1)
        self.assertIn("26.oct", r.reparations[0])
        self.assertEqual(r.alertes, [])

    def test_mois_puis_annee(self):
        self.assertEqual(lecteurs.montant_abime("août.70"), 8.70)
        self.assertEqual(lecteurs.montant_abime("04.févr"), 4.02)
        self.assertEqual(lecteurs.montant_abime("mai.26"), 5.26)
        self.assertIsNone(lecteurs.montant_abime("bonjour"))

    def test_montant_abime_signale_si_la_somme_est_fausse(self):
        r = self.lire_zkb([l.replace(";26.10;", ";26.nov;") for l in rf.LIGNES_ZKB])
        self.assertIsNone(r.lignes[1]["details"][0]["montant"])
        self.assertEqual(r.reparations, [])
        self.assertEqual(len(r.alertes), 1)
        self.assertIn("26.nov", r.alertes[0])

    def test_somme_des_details_fausse(self):
        r = self.lire_zkb([l.replace(";4000.00;", ";3000.00;") for l in rf.LIGNES_ZKB])
        self.assertEqual(len(r.alertes), 1)
        self.assertIn("24.12.2025", r.alertes[0])

    def test_revolut_plusieurs_comptes(self):
        chf, usd = lecteurs.lire(rf.revolut(self.recus / "rev.csv"))
        self.assertEqual((chf.compte, usd.compte), ("REV-CHF", "REV-USD"))
        self.assertEqual([l["montant"] for l in chf.lignes], [-100.0, -201.0])
        self.assertEqual(chf.lignes[1]["id_banque"], "aaa-2")
        self.assertEqual(chf.lignes[1]["iban"], "CH0000000000000000001")
        self.assertIn("Alice Exemple", chf.lignes[0]["reference"])
        self.assertEqual(chf.lignes[0]["contrepartie"], "Outils Fictifs")

    def test_revolut_enregistre_par_excel(self):
        lignes = ["0,,01.03.2025,01.03.2025,a1,CARD_PAYMENT,COMPLETED,Café,,A,CHF,-4.75,-4.75,0.00,15.10,CHF Main,",
                  "1,,02.03.2025,02.03.2025,a2,TOPUP,COMPLETED,Avance,,A,CHF,11.oct,11.oct,0.00,26.20,CHF Main,",
                  "2,,03.03.2025,03.03.2025,a3,CARD_PAYMENT,COMPLETED,Thé,,A,CHF,-20.94,-20.94,0.00,mai.26,CHF Main,"]
        r = lecteurs.lire(rf.revolut(self.recus / "rev.csv", lignes, ";", "cp1252"))[0]
        self.assertEqual([(l["montant"], l["solde"]) for l in r.lignes], [(-4.75, 15.1), (11.1, 26.2), (-20.94, 5.26)])
        self.assertEqual((len(r.reparations), r.alertes), (2, []))
        self.assertEqual(r.lignes[0]["libelle"], "Café")

    def test_excel_simple(self):
        r = lecteurs.lire(rf.excel(self.recus / "BCV CHF 2025.xlsx", rf.BCV))[0]
        self.assertEqual(r.compte, "BCV-CHF")
        self.assertEqual([l["solde"] for l in r.lignes], [450.0, 400.0, 380.0])
        self.assertEqual(r.lignes[0]["contrepartie"], "Magasin Fictif")

    def test_excel_ligne_illisible_signalee(self):
        r = lecteurs.lire(rf.excel(self.recus / "BCV CHF.xlsx", [*rf.BCV, ("2025-01-02", "X", None, "abc", 500)]))[0]
        self.assertEqual(len(r.lignes), 3)
        self.assertIn("ligne 5", r.alertes[0])

    def test_compte_absent_du_nom(self):
        self.assertIsNone(lecteurs.lire(rf.excel(self.recus / "releve.xlsx", rf.BCV))[0].compte)

    def test_format_inconnu(self):
        f = self.recus / "x.csv"
        f.write_text("a;b\n1;2\n", encoding="utf-8")
        with self.assertRaises(lecteurs.FormatInconnu):
            lecteurs.lire(f)


class TestOfficiel(Base):
    def test_import_et_totaux(self):
        bilan = self.importer_zkb()
        self.assertEqual([(b["compte"], b["annee"], b["ajoutees"], b["connues"]) for b in bilan], [("ZKB-CHF", 2025, 4, 0)])
        v = officiel.lire("ZKB-CHF", 2025)
        self.assertEqual([l["numero"] for l in v["lignes"]], ["1", "2", "2.1", "2.2", "3", "4", "4.1", "4.2"])
        self.assertEqual(v["lignes"][6]["parent"], "4")
        self.assertEqual((v["solde_initial"], v["entrees"], v["sorties"], v["solde_final"]), (10000.0, 5000.0, -10526.1, 4473.9))
        self.assertEqual((v["ruptures"], v["alertes"], v["intact"]), ([], [], True))
        copies = list((config.DOSSIER_BANQUES / "ZKB-CHF" / "2025" / "releves").iterdir())
        self.assertEqual(len(copies), 1)
        self.assertEqual(copies[0].read_bytes(), (self.recus / "zkb.csv").read_bytes())
        self.assertEqual(officiel.comptes(), {"ZKB-CHF": [2025]})

    def test_ajout_en_double_sans_effet(self):
        self.importer_zkb()
        avant = (config.DOSSIER_BANQUES / "ZKB-CHF" / "2025" / "officiel.csv").read_bytes()
        b = self.importer_zkb(nom="copie.csv")[0]
        self.assertEqual((b["ajoutees"], b["connues"]), (0, 4))
        self.assertEqual((config.DOSSIER_BANQUES / "ZKB-CHF" / "2025" / "officiel.csv").read_bytes(), avant)

    def test_meme_releve_en_csv_puis_en_excel(self):
        self.importer_zkb()
        b = officiel.importer(rf.excel(self.recus / "ZKB CHF.xlsx", [("2025-12-10", "Autre texte", None, 5000, 13473.9)]))[0]
        self.assertEqual((b["ajoutees"], b["connues"]), (0, 1))

    def test_releve_plus_recent_garde_les_numeros(self):
        self.importer_zkb(rf.LIGNES_ZKB[3:])
        self.importer_zkb(nom="suite.csv")
        v = officiel.lire("ZKB-CHF", 2025)
        self.assertEqual([l["numero"] for l in v["lignes"] if not l["parent"]], ["1", "2", "3", "4"])
        self.assertEqual(v["ruptures"], [])

    def test_releve_anterieur_ne_renumerote_pas(self):
        self.importer_zkb(rf.LIGNES_ZKB[:4])
        self.importer_zkb(rf.LIGNES_ZKB[4:], "avant.csv")
        v = officiel.lire("ZKB-CHF", 2025)
        self.assertEqual([l["numero"] for l in v["lignes"] if not l["parent"]], ["3", "4", "1", "2"])
        self.assertEqual((v["ruptures"], v["solde_initial"]), ([], 10000.0))

    def test_ligne_officielle_changee_rien_importe(self):
        self.importer_zkb(rf.LIGNES_ZKB[3:])
        dossier = config.DOSSIER_BANQUES / "ZKB-CHF" / "2025"
        avant = (dossier / "officiel.csv").read_bytes()
        change = [l.replace(";;5000.00;", ";;5001.00;") for l in rf.LIGNES_ZKB]
        with self.assertRaises(officiel.RelevesDifferents) as e:
            self.importer_zkb(change, "change.csv")
        self.assertIn("5'000.00", str(e.exception))
        self.assertIn("5'001.00", str(e.exception))
        self.assertEqual((dossier / "officiel.csv").read_bytes(), avant)
        self.assertEqual(len(list((dossier / "releves").iterdir())), 1)

    def test_ligne_disparue_rien_importe(self):
        self.importer_zkb()
        with self.assertRaises(officiel.RelevesDifferents):
            self.importer_zkb([*rf.LIGNES_ZKB[:3], *rf.LIGNES_ZKB[4:]], "trou.csv")

    def test_ligne_inseree_dans_une_liste_deja_juste_refusee(self):
        self.importer_zkb()
        with self.assertRaises(officiel.RelevesDifferents):
            officiel.importer(rf.excel(self.recus / "ZKB CHF.xlsx", [("2025-12-06", "Intrus", None, -1, 8472.9)]))

    def test_deux_paiements_identiques_restent_deux_lignes(self):
        f = rf.excel(self.recus / "BCV CHF.xlsx", rf.BCV)
        officiel.importer(f)
        b = officiel.importer(f)[0]
        self.assertEqual((b["ajoutees"], b["connues"]), (0, 3))
        self.assertEqual(len(officiel.lire("BCV-CHF", 2025)["lignes"]), 3)

    def test_deux_annees(self):
        lignes = [("2026-01-05", "B", None, -10, 80), ("2025-12-30", "A", None, -10, 90)]
        bilan = officiel.importer(rf.excel(self.recus / "BCV CHF.xlsx", lignes))
        self.assertEqual([b["annee"] for b in bilan], [2025, 2026])
        self.assertEqual(officiel.lire("BCV-CHF", 2026)["solde_initial"], 90.0)
        self.assertEqual(officiel.lire("BCV-CHF", 2026)["alertes"], [])

    def test_solde_different_de_l_annee_precedente(self):
        officiel.importer(rf.excel(self.recus / "BCV CHF 25.xlsx", [("2025-12-30", "A", None, -10, 90)]))
        officiel.importer(rf.excel(self.recus / "BCV CHF 26.xlsx", [("2026-01-05", "B", None, -10, 70)]))
        self.assertIn("2025", officiel.lire("BCV-CHF", 2026)["alertes"][0])

    def test_rupture_de_solde_importee_et_montree(self):
        lignes = [("2025-02-01", "B", None, -10, 70), ("2025-01-01", "A", None, -10, 90)]
        officiel.importer(rf.excel(self.recus / "BCV CHF.xlsx", lignes))
        ruptures = officiel.lire("BCV-CHF", 2025)["ruptures"]
        self.assertEqual([(r["numero"], r["attendu"], r["trouve"]) for r in ruptures], [("2", 80.0, 70.0)])

    def test_ordre_du_jour_retrouve_par_les_soldes(self):
        officiel.importer(rf.excel(self.recus / "BCV CHF a.xlsx", [("2025-05-01", "C", None, -10, 70)]))
        officiel.importer(rf.excel(self.recus / "BCV CHF b.xlsx", [("2025-05-01", "A", None, -10, 90), ("2025-05-01", "B", None, -10, 80)]))
        v = officiel.lire("BCV-CHF", 2025)
        self.assertEqual([l["libelle"] for l in v["lignes"]], ["A", "B", "C"])
        self.assertEqual(v["ruptures"], [])

    def test_fichier_officiel_modifie_puis_refait(self):
        self.importer_zkb(rf.LIGNES_ZKB[:4])
        self.importer_zkb(rf.LIGNES_ZKB[4:], "avant.csv")
        f = config.DOSSIER_BANQUES / "ZKB-CHF" / "2025" / "officiel.csv"
        juste = f.read_bytes()
        f.write_bytes(juste.replace(b"5000.00", b"5555.00"))
        self.assertFalse(officiel.lire("ZKB-CHF", 2025)["intact"])
        officiel.refaire("ZKB-CHF", 2025)
        self.assertEqual(f.read_bytes(), juste)
        self.assertTrue(officiel.lire("ZKB-CHF", 2025)["intact"])

    def test_import_refuse_sur_une_liste_modifiee(self):
        self.importer_zkb()
        f = config.DOSSIER_BANQUES / "ZKB-CHF" / "2025" / "officiel.csv"
        f.write_bytes(f.read_bytes().replace(b"5000.00", b"5555.00"))
        with self.assertRaises(officiel.ListeModifiee):
            self.importer_zkb()

    def test_compte_a_preciser(self):
        f = rf.excel(self.recus / "releve.xlsx", rf.BCV)
        with self.assertRaises(officiel.CompteInconnu):
            officiel.importer(f)
        self.assertEqual(officiel.importer(f, "BCV-CHF")[0]["ajoutees"], 3)
        with self.assertRaises(officiel.CompteInconnu):
            officiel.importer(f, "../dehors")
