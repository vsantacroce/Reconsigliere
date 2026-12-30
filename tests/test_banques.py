"""Tests des relevés de banque, de la liste de travail et de son historique. Toutes les données sont fictives."""

import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import releves_fictifs as rf  # noqa: E402

from reconsigliere import config, installation, verification  # noqa: E402
import json  # noqa: E402

import openpyxl  # noqa: E402

from reconsigliere.banques import copie, depot, journal, lecteurs, officiel, regles, reprise, travail  # noqa: E402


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

    def test_accents_abimes_par_excel(self):
        lignes = ["0,,2025-03-01,2025-03-01,a1,TRANSFER,COMPLETED,À Mécanique Fictive,,A,CHF,-4.75,-4.75,0.00,15.10,CHF Main,"]
        f = rf.revolut(self.recus / "rev.csv", lignes)
        f.write_text(f.read_bytes().decode("cp1252"), encoding="utf-8")
        self.assertEqual(lecteurs.lire(f)[0].lignes[0]["libelle"], "À Mécanique Fictive")

    def test_excel_simple(self):
        r = lecteurs.lire(rf.excel(self.recus / "BCV CHF 2025.xlsx", rf.BCV))[0]
        self.assertEqual(r.compte, "BCV-CHF")
        self.assertEqual([l["solde"] for l in r.lignes], [450.0, 400.0, 380.0])
        self.assertEqual(r.lignes[0]["contrepartie"], "Magasin Fictif")

    def test_excel_ligne_illisible_signalee(self):
        r = lecteurs.lire(rf.excel(self.recus / "BCV CHF.xlsx", [*rf.BCV, ("2025-01-02", "X", None, "abc", 500)]))[0]
        self.assertEqual(len(r.lignes), 3)
        self.assertIn("ligne 5", r.alertes[0])

    def test_excel_debit_credit_et_groupes(self):
        r = lecteurs.lire(rf.debit_credit(self.recus / "releve.xlsx"))[0]
        self.assertEqual((r.compte, r.devise, r.alertes), (None, "CHF", []))
        self.assertEqual([(l["montant"], l["solde"]) for l in r.lignes],
                         [(-26.0, 9974.0), (-1500.1, 8473.9), (5000.0, 13473.9), (-9000.0, 4473.9)])
        self.assertEqual([(d["contrepartie"], d["montant"]) for d in r.lignes[1]["details"]],
                         [("Loyer Exemple SA", -1474.0), ("", -26.1)])
        self.assertIn("Non affiché", r.lignes[1]["details"][1]["libelle"])
        self.assertEqual(len(r.lignes[3]["details"]), 2)

    def test_excel_deux_groupes_du_meme_nom_le_meme_jour(self):
        lignes = [("2025-03-02", "Debit salary (2)", 30, None, 40), ("2025-03-02", "Debit salary (2)", 30, None, 70)]
        g = [("2025-03-02", "Debit salary (2)", nom, m) for nom, m in (("A", 10), ("B", 20), ("C", 25), ("D", 5))]
        r = lecteurs.lire(rf.debit_credit(self.recus / "x.xlsx", lignes, g))[0]
        self.assertEqual([(l["solde"], [d["contrepartie"] for d in l["details"]]) for l in r.lignes],
                         [(70.0, ["C", "D"]), (40.0, ["A", "B"])])

    def test_excel_groupe_faux_ou_sans_total_signale(self):
        g = [(*x[:3], x[3] + 1) if x[2] == "Loyer Exemple SA" else x for x in rf.GROUPES]
        r = lecteurs.lire(rf.debit_credit(self.recus / "x.xlsx", None, [*g, ("2025-12-20", "Debit salary (3)", "Z", 1)]))[0]
        self.assertEqual(len(r.alertes), 2)
        self.assertIn("somme des détails", r.alertes[0])
        self.assertIn("20.12.2025", r.alertes[1])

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

    def test_csv_puis_excel_debit_credit_details_dans_un_autre_ordre(self):
        self.importer_zkb()
        f = config.DOSSIER_BANQUES / "ZKB-CHF" / "2025" / "officiel.csv"
        avant = f.read_bytes()
        b = officiel.importer(rf.debit_credit(self.recus / "x.xlsx"), "ZKB-CHF")[0]
        self.assertEqual((b["ajoutees"], b["connues"], b["completees"]), (0, 4, 0))
        self.assertEqual(f.read_bytes(), avant)

    def test_releve_plus_detaille_complete_sans_compter_deux_fois(self):
        officiel.importer(rf.debit_credit(self.recus / "x.xlsx"), "ZKB-CHF")
        avant = officiel.lire("ZKB-CHF", 2025)
        b = self.importer_zkb()[0]
        self.assertEqual((b["ajoutees"], b["connues"], b["completees"]), (0, 4, 4))
        v = officiel.lire("ZKB-CHF", 2025)
        fixe = lambda vue: [(l["numero"], l["date"], l["montant"], l["solde"]) for l in vue["lignes"]]
        self.assertEqual(fixe(v), fixe(avant))
        self.assertEqual((v["entrees"], v["sorties"]), (avant["entrees"], avant["sorties"]))
        par = {l["numero"]: l for l in v["lignes"]}
        self.assertEqual((par["4"]["id_banque"], par["3"]["contrepartie"]), ("Z900004", "CLIENT FICTIF SA"))
        self.assertEqual((par["4.1"]["contrepartie"], par["4.1"]["reference"]),
                         ("Bob Modele, Rue Fictive 2, 1000 Lausanne, CH", "Salaire decembre BM"))
        self.assertEqual(par["2.2"]["contrepartie"], "Transport Exemple SA")
        juste = officiel.dossier("ZKB-CHF", 2025) / "officiel.csv"
        contenu = juste.read_bytes()
        officiel.refaire("ZKB-CHF", 2025)
        self.assertEqual(juste.read_bytes(), contenu)

    def test_groupe_sans_details_les_recoit(self):
        officiel.importer(rf.debit_credit(self.recus / "x.xlsx", None, []), "ZKB-CHF")
        self.importer_zkb()
        self.assertEqual([l["numero"] for l in officiel.lire("ZKB-CHF", 2025)["lignes"]],
                         ["1", "2", "2.1", "2.2", "3", "4", "4.1", "4.2"])

    def test_devise_du_fichier_differente_du_compte(self):
        with self.assertRaises(officiel.CompteInconnu):
            officiel.importer(rf.debit_credit(self.recus / "x.xlsx"), "ZKB-EUR")

    def test_page_verifiee_pas_completee(self):
        officiel.importer(rf.debit_credit(self.recus / "x.xlsx"), "ZKB-CHF")
        verification.verifier("banques/ZKB-CHF/2025", copie.relire("ZKB-CHF", 2025))
        with self.assertRaises(verification.PageVerrouillee):
            self.importer_zkb()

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


def ch(numero, champ, nouvelle, ancienne="", etat="validé", motif="demandé"):
    return {"numero": numero, "champ": champ, "ancienne": ancienne, "nouvelle": nouvelle, "etat": etat, "motif": motif}


class TestTravail(Base):
    def setUp(self):
        super().setUp()
        self.importer_zkb()

    def lot(self, *changements, auteur="V"):
        return journal.ecrire("ZKB-CHF", 2025, list(changements), auteur, "corrige")

    def vue(self):
        return travail.construire("ZKB-CHF", 2025)

    def ligne(self, numero):
        return next(l for l in self.vue()["lignes"] if l["numero"] == numero)

    def raisons(self):
        return [h["raison"] for h in self.vue()["historique"] if h["resultat"] == "refusé"]

    def test_valide_propose_a_completer(self):
        self.lot(ch("4.1", "partenaire", "Alice"), ch("4.1", "categorie", "Salaires"),
                 ch("4.2", "categorie", "Salaires", etat="proposé"))
        self.assertEqual([self.ligne(n)["etat"] for n in ("4", "4.1", "4.2", "3")], ["", "validé", "proposé", "à compléter"])
        self.assertEqual(self.ligne("4.1")["partenaire"], "Alice")
        self.assertIn("Bob Modele", self.ligne("4.2")["partenaire"])  # à défaut, le nom donné par la banque
        self.assertEqual(self.vue()["comptage"], {"validé": 1, "proposé": 1, "à compléter": 4})

    def test_liste_officielle_intacte_apres_correction(self):
        f = config.DOSSIER_BANQUES / "ZKB-CHF" / "2025" / "officiel.csv"
        avant = f.read_bytes()
        self.lot(ch("3", "partenaire", "Client"))
        self.vue()
        self.assertEqual(f.read_bytes(), avant)

    def test_changements_refuses_avec_raison_les_autres_passent(self):
        self.lot(ch("3", "montant", "1"), ch("99", "note", "x"), ch("3", "note", "x", ancienne="autre"),
                 ch("4", "categorie", "Salaires"), ch("3", "categorie", "Ventes", etat="sûr"), ch("3", "note", "gardée"))
        self.assertEqual(self.ligne("3")["note"], "gardée")
        self.assertEqual(len(self.raisons()), 5)
        for mot, raison in zip(("montant", "99", "autre", "4.1", "sûr"), self.raisons()):
            self.assertIn(mot, raison)

    def test_proposition_ne_remplace_pas_une_valeur_validee(self):
        self.lot(ch("3", "categorie", "Ventes"))
        self.lot(ch("3", "categorie", "Prêt", ancienne="Ventes", etat="proposé"), auteur="Claude")
        self.assertEqual(self.ligne("3")["categorie"], "Ventes")
        self.assertIn("validé", self.raisons()[0])

    def test_accepter_une_proposition(self):
        self.lot(ch("3", "categorie", "Ventes", etat="proposé"), auteur="Claude")
        self.lot(ch("3", "categorie", "Ventes", ancienne="Ventes"))
        self.assertEqual((self.ligne("3")["etat"], self.raisons()), ("validé", []))

    def test_lot_incomplet_relu_au_passage_suivant(self):
        f = self.lot(ch("3", "note", "x"))
        entier = f.read_text(encoding="utf-8")
        f.write_text(entier[:40], encoding="utf-8")
        v = self.vue()
        self.assertEqual((v["illisibles"], v["historique"]), ([f.name], []))
        f.write_text(entier, encoding="utf-8")
        self.assertEqual((self.vue()["illisibles"], self.ligne("3")["note"]), ([], "x"))

    def test_lot_mal_forme_n_arrete_pas_l_affichage(self):
        d = config.DOSSIER_BANQUES / "ZKB-CHF" / "2025" / "journal"
        d.mkdir(parents=True, exist_ok=True)
        (d / "a.json").write_text("[1]", encoding="utf-8")
        (d / "b.json").write_text(json.dumps({"le": "2026-01-01T10:00:00", "changements": [5, {"numero": 3}]}), encoding="utf-8")
        self.assertEqual(self.vue()["illisibles"], ["a.json"])
        self.assertEqual(len(self.raisons()), 2)

    def test_annuler(self):
        f = self.lot(ch("3", "categorie", "Ventes", etat="proposé"))
        self.lot(ch("3", "categorie", "Prêt", ancienne="Ventes"))
        h = self.vue()["historique"]
        self.assertEqual([x["annulable"] for x in h], [False, True])
        with self.assertRaises(travail.AnnulationImpossible):
            travail.annuler("ZKB-CHF", 2025, h[0]["lot"], h[0]["rang"])
        travail.annuler("ZKB-CHF", 2025, h[1]["lot"], h[1]["rang"])
        l = self.ligne("3")
        self.assertEqual((l["categorie"], l["etats"]["categorie"]), ("Ventes", "proposé"))
        self.assertEqual((len(self.vue()["historique"]), self.raisons()), (3, []))
        self.assertTrue(f.exists())

    def test_annuler_une_annulation(self):
        self.lot(ch("3", "categorie", "Ventes"))
        for attendu in ("", "Ventes"):
            h = self.vue()["historique"][-1]
            travail.annuler("ZKB-CHF", 2025, h["lot"], h["rang"])
            self.assertEqual(self.ligne("3")["categorie"], attendu)

    def test_annuler_deux_changements_de_suite(self):
        self.lot(ch("3", "categorie", "Ventes"))
        self.lot(ch("3", "categorie", "Prêt", ancienne="Ventes"))
        premier, second = self.vue()["historique"]
        travail.annuler("ZKB-CHF", 2025, second["lot"], second["rang"])
        h = self.vue()["historique"]
        self.assertEqual([x["annulable"] for x in h], [True, False, True])   # le premier de nouveau, ou l'annulation elle-même
        travail.annuler("ZKB-CHF", 2025, premier["lot"], premier["rang"])
        self.assertEqual((self.ligne("3")["categorie"], self.raisons()), ("", []))
        h = self.vue()["historique"]
        self.assertEqual([x["annulable"] for x in h], [False, False, False, True])   # plus rien avant : seule la dernière annulation
        travail.annuler("ZKB-CHF", 2025, h[-1]["lot"], h[-1]["rang"])
        self.assertEqual(self.ligne("3")["categorie"], "Ventes")

    def test_annuler_puis_corriger_ne_rend_pas_l_ancien_annulable(self):
        self.lot(ch("3", "categorie", "Ventes"))
        self.lot(ch("3", "categorie", "Prêt", ancienne="Ventes"))
        h = self.vue()["historique"][-1]
        travail.annuler("ZKB-CHF", 2025, h["lot"], h["rang"])
        self.lot(ch("3", "categorie", "Divers", ancienne="Ventes"))
        self.assertEqual([x["annulable"] for x in self.vue()["historique"]], [False, False, False, True])

    def test_totaux_par_categorie_sans_double_compte(self):
        self.lot(ch("4.1", "categorie", "Salaires"), ch("4.2", "categorie", "Salaires"), ch("3", "categorie", "Ventes"))
        self.assertEqual(self.vue()["categories"], {"": -1526.1, "Salaires": -9000.0, "Ventes": 5000.0})

    def test_groupe_faux_compte_au_total(self):
        officiel.importer(rf.zkb(self.recus / "f.csv", ["03.01.2026;Debit eBanking (2);;;Z9;;30.00;;03.01.2026;4443.90;;;",
                                                        ";A;CHF;10.00;;;;;;;;;", ";B;CHF;10.00;;;;;;;;;"]))
        journal.ecrire("ZKB-CHF", 2026, [ch("1", "categorie", "Divers")], "V", "")
        v = travail.construire("ZKB-CHF", 2026)
        self.assertEqual(v["categories"], {"Divers": -30.0})
        self.assertEqual(len(v["officiel"]["alertes"]), 1)

    def test_versements_aux_employes(self):
        """Reconnus au libellé de la banque, à la catégorie ou à l'employé donné ; jamais une entrée d'argent."""
        def l(numero, montant, libelle="Achat", parent="", categorie="", employe=""):
            return {"numero": numero, "parent": parent, "montant": montant, "libelle": libelle, "categorie": categorie, "employe": employe}
        lignes = [l("1", -100, "Debit salary"), l("2", -90, "Debit salary (2)"), l("2.1", -50, "Alice Exemple", "2"), l("2.2", -40, "Bob Modele", "2"),
                  l("3", -10, categorie="Salaires & RH"), l("4", -10, employe="Alice Exemple"),
                  l("5", 100, "Credit salary: BANQUE FICTIVE"), l("6", 10, categorie="Salaires & RH"), l("7", -10, categorie="Loyer & Locaux"),
                  l("8", -30, "10 PAIEMENTS"), l("8.1", -10, "Alice Exemple", "8", "Salaires & RH"), l("8.2", -20, "Loyer", "8", "Loyer & Locaux"),
                  l("9", None, "Debit salary"), l("11", -10, "Debit salary", categorie="Loyer & Locaux"),   # classée par V : son choix compte
                  l("10", -30, "Virement"), l("10.1", -30, "Alice Exemple", "10", "Salaires & RH")]
        self.assertEqual(travail.versements_employes(lignes), {"1", "2", "2.1", "2.2", "3", "4", "8.1", "10", "10.1"})

    def test_regles_unanimes_seulement(self):
        self.lot(ch("4.1", "categorie", "Salaires"), ch("4.1", "partenaire", "Alice"), ch("2.1", "categorie", "Port"))
        suite = ["05.02.2026;Debit x;;;Y2;;5.00;;05.02.2026;4463.90;;Transport Exemple SA;",
                 "04.02.2026;Debit x;;;Y1;;5.00;;04.02.2026;4468.90;;Alice Exemple, Rue Fictive 1, 1000 Lausanne, CH;"]
        self.importer_zkb(suite, "2026.csv")
        self.assertEqual(regles.proposer("ZKB-CHF", 2026), 3)
        a, t = travail.construire("ZKB-CHF", 2026)["lignes"]
        self.assertEqual((a["partenaire"], a["categorie"], a["etat"]), ("Alice", "Salaires", "proposé"))
        self.assertEqual(t["categorie"], "Port")
        self.assertEqual(regles.proposer("ZKB-CHF", 2026), 0)
        # une deuxième catégorie pour le même nom : plus d'unanimité
        self.lot(ch("4.1", "categorie", "Prêt", ancienne="Salaires"))
        journal.ecrire("ZKB-CHF", 2026, [ch("1", "categorie", "Salaires", ancienne="Salaires")], "V", "")
        self.importer_zkb(["06.02.2026;Debit x;;;Y3;;5.00;;06.02.2026;4458.90;;Alice Exemple, Rue Fictive 1, 1000 Lausanne, CH;"], "s.csv")
        regles.proposer("ZKB-CHF", 2026)
        self.assertEqual(travail.construire("ZKB-CHF", 2026)["lignes"][2]["categorie"], "")

    def test_valeur_annulee_pas_reproposee(self):
        self.lot(ch("4.1", "categorie", "Salaires"))
        self.importer_zkb(["04.02.2026;Debit x;;;Y1;;5.00;;04.02.2026;4468.90;;Alice Exemple, Rue Fictive 1, 1000 Lausanne, CH;"], "a.csv")
        regles.proposer("ZKB-CHF", 2026)
        h = travail.construire("ZKB-CHF", 2026)["historique"][0]
        travail.annuler("ZKB-CHF", 2026, h["lot"], h["rang"])
        self.assertEqual(regles.proposer("ZKB-CHF", 2026), 0)


class TestReprise(Base):
    LIGNES = [
        ("2025-12-24", "ZKB-CHF", "BNK4/2025/001 (Z900004)", "Salaires (2)", "Societe", -9000, 4473.9, "Salaires", None, None, None),
        ("2025-12-24", "ZKB-CHF", "BNK4/2025/001 (Z900004)", "Salaires (2)", "Alice", -5000, None, "Salaires", "Alice", "Société", "✅ Fiche 1"),
        ("2025-12-24", "ZKB-CHF", "BNK4/2025/001 (Z900004)", "Salaires (2)", "Bob", -4000, None, "Salaires", "Bob", None, None),
        ("2025-12-10", "ZKB-CHF", None, "Encaissement", "Client", 5000, 13473.9, "Ventes", None, None, None),
        ("2025-12-02", "ZKB-CHF", None, "Frais", None, -26, None, "❓ À identifier", None, None, None),
        ("2025-11-01", "ZKB-CHF", None, "Fantôme", "X", -1, None, "Divers", None, None, None),
        ("2025-04-02", "BCV-CHF", None, "Achat", "Un", -50, None, "A", None, None, None),
        ("2025-04-02", "BCV-CHF", None, "Achat", "Deux", -50, None, "B", None, None, None),
        ("2025-07-01", "REV-CHF", None, "Sans relevé", "X", -1, 5, "Divers", None, None, None),
    ]

    def setUp(self):
        super().setUp()
        self.importer_zkb()
        officiel.importer(rf.excel(self.recus / "BCV CHF.xlsx", rf.BCV))
        self.fichier = rf.annotee(self.recus / "liste.xlsx", self.LIGNES)

    def test_reconnue(self):
        self.assertTrue(reprise.est_liste_annotee(self.fichier))
        self.assertFalse(reprise.est_liste_annotee(self.recus / "BCV CHF.xlsx"))

    def test_reprise(self):
        b = reprise.reprendre(self.fichier)
        lignes = {l["numero"]: l for l in travail.construire("ZKB-CHF", 2025)["lignes"]}
        self.assertEqual([(lignes[n]["partenaire"], lignes[n]["categorie"], lignes[n]["etat"]) for n in ("4.1", "4.2", "3")],
                         [("Alice", "Salaires", "validé"), ("Bob", "Salaires", "validé"), ("Client", "Ventes", "validé")])
        self.assertEqual(lignes["4.1"]["sous_categorie"], "Alice")
        self.assertEqual(lignes["4.1"]["note"], "Passé par Société ; pièce Fiche 1")
        self.assertEqual((lignes["4"]["categorie"], lignes["1"]["etat"]), ("", "à compléter"))
        self.assertEqual(b["reprises"], {"ZKB-CHF 2025": 4})
        self.assertEqual(len(b["totaux_ignores"]), 1)
        self.assertEqual(len(b["sans_correspondance"]), 4)
        self.assertIn("Fantôme", b["sans_correspondance"][0])

    def test_deuxieme_reprise_sans_effet(self):
        reprise.reprendre(self.fichier)
        n = len(travail.construire("ZKB-CHF", 2025)["historique"])
        self.assertEqual(reprise.reprendre(self.fichier)["valeurs"], 0)
        self.assertEqual(len(travail.construire("ZKB-CHF", 2025)["historique"]), n)

    def test_lignes_jumelles_annotees_pareil(self):
        lignes = [("2025-04-02", "BCV-CHF", None, "Achat", "Un", -50, None, "A", None, None, None)] * 2
        reprise.reprendre(rf.annotee(self.recus / "l2.xlsx", lignes))
        self.assertEqual([l["categorie"] for l in travail.construire("BCV-CHF", 2025)["lignes"]], ["A", "A", ""])

    def test_lignes_jumelles_valeurs_communes_seulement(self):
        lignes = [("2025-04-02", "BCV-CHF", None, "Achat", "Un", -50, None, "A", None, None, p) for p in ("F1", "F2")]
        b = reprise.reprendre(rf.annotee(self.recus / "l3.xlsx", lignes))
        l = travail.construire("BCV-CHF", 2025)["lignes"]
        self.assertEqual([(x["partenaire"], x["categorie"], x["note"]) for x in l[:2]], [("Un", "A", "")] * 2)
        self.assertEqual((len(b["partielles"]), b["sans_correspondance"]), (2, []))
        self.assertIn("F2", b["partielles"][1])


class TestExport(Base):
    def test_quatre_feuilles(self):
        self.importer_zkb()
        journal.ecrire("ZKB-CHF", 2025, [ch("4.1", "categorie", "Salaires"), ch("3", "note", "=1+1")], "V", "ma demande")
        f = copie.exporter("ZKB-CHF", 2025)
        self.assertEqual(f, config.DOSSIER_SORTIES_BANQUES / "Banque_ZKB-CHF_2025.xlsx")
        wb = openpyxl.load_workbook(f)
        self.assertEqual(wb.sheetnames, ["Totaux", "Relevé bancaire", "Travail", "Historique"])
        self.assertEqual(wb["Relevé bancaire"].max_row, 9)
        textes = [str(c.value) for r in wb["Totaux"].iter_rows() for c in r if c.value is not None]
        self.assertTrue(any(t.startswith("=SUMIFS(") for t in textes))
        self.assertIn("Salaires", textes)
        notes = [c for r in wb["Travail"].iter_rows() for c in r if c.value == "=1+1"]
        self.assertEqual(notes[0].data_type, "s")


class TestPageVerifiee(Base):
    PAGE = "banques/ZKB-CHF/2025"

    def setUp(self):
        super().setUp()
        self.importer_zkb()
        journal.ecrire("ZKB-CHF", 2025, [ch("3", "categorie", "Ventes")], "V", "c'est une vente")
        verification.verifier(self.PAGE, copie.relire("ZKB-CHF", 2025))

    def deposer(self, quand, valeur="Dons", ancienne="Ventes"):
        """Un lot écrit directement dans le dossier, comme le fait Claude quand V dicte une correction."""
        d = officiel.dossier("ZKB-CHF", 2025) / "journal"
        (d / f"dicte_{valeur}.json").write_text(json.dumps({"le": quand.isoformat(), "auteur": "V", "demande": "corrige", "changements": [
            ch("3", "categorie", valeur, ancienne)]}), encoding="utf-8")

    def categorie(self):
        return next(l["categorie"] for l in travail.construire("ZKB-CHF", 2025)["lignes"] if l["numero"] == "3")

    def test_copie_relue_a_l_identique(self):
        relue = verification.etat(self.PAGE).evenement["contenu"]
        self.assertEqual(verification.differences(copie.valeurs(relue), copie.valeurs(copie.relire("ZKB-CHF", 2025))), [])
        self.assertEqual(copie.vue(relue)["historique"][0]["le"].tzinfo is not None, True)

    def test_correction_dictee_refusee_meme_apres_revocation(self):
        self.deposer(datetime.now().astimezone())
        self.assertEqual(self.categorie(), "Ventes")
        verification.revoquer(self.PAGE)
        self.assertEqual(self.categorie(), "Ventes")
        h = travail.construire("ZKB-CHF", 2025)["historique"][-1]
        self.assertEqual((h["resultat"], h["raison"]), ("refusé", travail.PENDANT_VERIFICATION))
        self.deposer(datetime.now().astimezone(), "Loyers")
        self.assertEqual(self.categorie(), "Loyers")

    def test_correction_anterieure_arrivee_en_retard_ne_change_pas_la_copie(self):
        self.deposer(verification.etat(self.PAGE).evenement["le"] - timedelta(microseconds=1))
        self.assertEqual(self.categorie(), "Dons")   # la liste du jour change, et la page le signale
        affichee, le = copie.affichee("ZKB-CHF", 2025)
        self.assertIsNotNone(le)
        self.assertEqual(copie.valeurs(affichee)["N° 3, Catégorie"], "Ventes")

    def test_annulation_et_regles_refusees(self):
        h = travail.construire("ZKB-CHF", 2025)["historique"][0]
        with self.assertRaises(verification.PageVerrouillee):
            travail.annuler("ZKB-CHF", 2025, h["lot"], h["rang"])
        self.assertEqual(regles.proposer("ZKB-CHF", 2025), 0)
        self.assertEqual(self.categorie(), "Ventes")

    def test_releve_connu_accepte_nouveau_refuse(self):
        avant = (officiel.dossier("ZKB-CHF", 2025) / "officiel.csv").read_bytes()
        self.assertEqual(self.importer_zkb()[0]["ajoutees"], 0)
        messages = depot.ajouter([rf.excel(self.recus / "ZKB CHF.xlsx", [("2025-12-31", "Frais", None, -3.9, 4470)])], lambda _n: None)
        self.assertIn("ZKB-CHF 2025 : Cette page est vérifiée", messages[0])
        self.assertEqual((officiel.dossier("ZKB-CHF", 2025) / "officiel.csv").read_bytes(), avant)
        self.assertEqual(verification.journal(self.PAGE)[0][-1]["action"], "refus")

    def test_page_visible_sans_sa_liste(self):
        shutil.rmtree(officiel.dossier("ZKB-CHF", 2025))
        self.assertEqual(copie.comptes(), {"ZKB-CHF": [2025]})
        f = next((config.DOSSIER_VERIFICATIONS / self.PAGE).glob("*.json"))
        texte = f.read_text(encoding="utf-8")
        f.write_text(texte.replace("Ventes", "Dons"), encoding="utf-8")   # copie retouchée : plus rien de sûr à montrer
        self.assertEqual(copie.comptes(), {})
        f.write_text(texte, encoding="utf-8")
        verification.revoquer(self.PAGE)
        self.assertEqual(copie.comptes(), {})

    def test_excel_de_la_copie(self):
        evenement = verification.etat(self.PAGE).evenement
        f = copie.exporter_copie("ZKB-CHF", 2025, evenement)
        self.assertEqual(f.parent, config.DOSSIER_SORTIES_VERIFICATIONS)
        for chemin in (f, copie.exporter("ZKB-CHF", 2025)):
            self.assertIn("Copie de la page vérifiée le", openpyxl.load_workbook(chemin)["Totaux"]["A2"].value)


class TestFiltre(Base):
    def numeros(self, etat="", recherche=""):
        return [l["numero"] for l in travail.filtrer(travail.construire("ZKB-CHF", 2025)["lignes"], etat, recherche)]

    def test_filtre_et_recherche(self):
        self.importer_zkb()
        journal.ecrire("ZKB-CHF", 2025, [ch("4.2", "categorie", "Salaires")], "V", "")
        self.assertEqual(self.numeros("validé"), ["4", "4.2"])       # le total reste visible au-dessus de son détail
        self.assertEqual(self.numeros("", "transport"), ["2", "2.1"])
        self.assertEqual(self.numeros("", "5'000"), ["3", "4", "4.1"])
        self.assertEqual(self.numeros("", "4.2"), ["4", "4.2"])
        self.assertEqual(self.numeros("à compléter", "alice"), ["4", "4.1"])
        self.assertEqual(len(self.numeros()), 8)


class TestDepot(Base):
    def test_releves_avant_la_liste_annotee_puis_regles(self):
        liste = rf.annotee(self.recus / "a.xlsx", TestReprise.LIGNES[:4])
        messages = depot.ajouter([liste, rf.zkb(self.recus / "zkb.csv")], lambda _nom: None)
        self.assertEqual(len(messages), 2)
        self.assertIn("4 lignes ajoutées", messages[0])
        self.assertIn("3 lignes reprises", messages[1])
        self.assertEqual(travail.construire("ZKB-CHF", 2025)["comptage"]["validé"], 3)

    def test_message_dit_ce_qui_est_complete(self):
        depot.ajouter([rf.debit_credit(self.recus / "x.xlsx")], lambda _n: "ZKB-CHF")
        self.assertIn("0 ligne ajoutée, 4 déjà connues. 4 lignes complétées (noms, références).",
                      depot.ajouter([rf.zkb(self.recus / "zkb.csv")], lambda _n: None)[0])

    def test_compte_demande(self):
        f = rf.excel(self.recus / "releve.xlsx", rf.BCV)
        self.assertIn("pas ajouté", depot.ajouter([f], lambda _nom: None)[0])
        self.assertIn("BCV-CHF 2025", depot.ajouter([f], lambda _nom: "bcv-chf")[0])

    def test_fichier_illisible_n_arrete_pas_les_autres(self):
        f = self.recus / "x.csv"
        f.write_text("a;b\n", encoding="utf-8")
        messages = depot.ajouter([f, rf.zkb(self.recus / "zkb.csv")], lambda _nom: None)
        self.assertIn("x.csv", messages[0])
        self.assertIn("ajoutées", messages[1])
