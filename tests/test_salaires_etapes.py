"""Tests des cinq étapes de l'onglet Salaires : python -m unittest discover -s tests

Toutes les données sont fictives.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import openpyxl  # noqa: E402

import paie_fictive  # noqa: E402
from reconsigliere import config, salaires  # noqa: E402
from reconsigliere.salaires import copie, etapes, export_etapes, fiche, lecture_etapes, lectures  # noqa: E402


class AvecDossier(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ancienne = config.RACINE
        config.definir_racine(Path(self.tmp.name))

    def tearDown(self):
        config.definir_racine(self.ancienne)
        self.tmp.cleanup()

    def classeur(self, annee=2025, **cas):
        chemin = config.DOSSIER_SALAIRES / f"paie_{annee}.xlsx"
        paie_fictive.creer_classeur_paie(chemin, annee)
        return paie_fictive.ajouter_etapes(chemin, **cas)

    def points(self, lu):
        return " | ".join(a["point"] for a in lu["alertes"])


class TestLecture(AvecDossier):
    def ligne(self, lu, onglet, employe, code):
        return next(x for x in lu["lignes"][onglet][employe] if x["code"] == code)

    def test_lit_chaque_onglet_par_code_et_par_mois(self):
        lu = lecture_etapes.lire(self.classeur())
        self.assertEqual(lu["annee"], 2025)
        self.assertEqual([e["nom"] for e in lu["employes"]], paie_fictive.EMPLOYES)
        self.assertEqual(lu["employes"][0]["remarque"], "Année complète")
        net = self.ligne(lu, "DEFINITIVE", "Durand Alice", "NET")
        self.assertEqual(net["mois"], [9550.0] * 4 + [None] * 8)
        self.assertEqual(net["libelle"], "NET DÉFINITIF")
        self.assertEqual(self.ligne(lu, "ODOO", "Durand Alice", "5060")["mois"][0], -373.55)
        self.assertEqual(self.ligne(lu, "IS", "Durand Alice", "IS")["mois"][3], 273.4)
        self.assertEqual(self.ligne(lu, "BRUT", "Meier Bruno", "SAL1")["libelle"], "Salaire 1")
        self.assertEqual(lu["taux"][2]["mois"][0], 0.01509)
        self.assertEqual((lu["manquants"], lu["alertes"]), ([], []))

    def test_onglet_absent_les_autres_sont_lus(self):
        lu = lecture_etapes.lire(self.classeur(sans=("ODOO",)))
        self.assertEqual(lu["manquants"], ["ODOO"])
        self.assertTrue(lu["lignes"]["DEFINITIVE"]["Rossi Carla"])

    def test_montant_dans_un_emplacement_sans_nom(self):
        point = self.points(lecture_etapes.lire(self.classeur(libre_lpp=3000.0)))
        self.assertIn("LPP", point)
        self.assertIn("3'000.00", point)
        self.assertIn("sans nom", point)

    def test_total_general_different_de_la_somme(self):
        point = self.points(lecture_etapes.lire(self.classeur(ecart_total_lpp=50.0)))
        self.assertIn("LPP, ligne 7", point)
        self.assertIn("3'275.92", point)   # total écrit dans le classeur
        self.assertIn("3'225.92", point)   # somme des employés

    def test_cellule_en_erreur_signalee(self):
        point = self.points(lecture_etapes.lire(self.classeur(erreur=True)))
        self.assertIn("DEFINITIVE!G13", point)

    def test_controles_en_ecart_recopies(self):
        self.assertEqual(lecture_etapes.lire(self.classeur())["controles"],
                         [{"domaine": "BRUT", "controle": "Brut général = salaires", "ecart": -170.5}])

    def test_numero_avs_jamais_repris(self):
        self.assertNotIn("756.", json.dumps(lecture_etapes.lire(self.classeur()), ensure_ascii=False))

    def test_autre_classeur_refuse(self):
        chemin = Path(self.tmp.name) / "autre.xlsx"
        openpyxl.Workbook().save(chemin)
        with self.assertRaises(salaires.FormatInconnu):
            lecture_etapes.lire(chemin)


class TestLectures(AvecDossier):
    def enregistrer(self, chemin, jour):
        return lectures.enregistrer(2025, lecture_etapes.lire(chemin), chemin, datetime(2025, 12, jour, 10, 0))

    def test_relire_le_meme_fichier_n_ajoute_rien(self):
        chemin = self.classeur()
        self.assertTrue(self.enregistrer(chemin, 1).exists())
        self.assertIsNone(self.enregistrer(chemin, 2))
        self.assertEqual(lectures.derniere(2025)["le"], "2025-12-01T10:00:00")
        self.assertEqual(lectures.derniere(2025)["classeur"], chemin.name)

    def test_historique_montre_avant_et_apres(self):
        self.enregistrer(self.classeur(), 1)
        self.enregistrer(self.classeur(net={"Durand Alice": 12.0}), 2)
        self.assertEqual(lectures.historique(2025), [
            {"le": "2025-12-02T10:00:00", "onglet": "DEFINITIVE", "employe": "Durand Alice", "libelle": "NET DÉFINITIF",
             "mois": "janv", "avant": 9550.0, "apres": 9562.0}])

    def test_revenir_a_l_ancien_classeur_est_une_nouvelle_lecture(self):
        a = self.classeur()
        copie = Path(self.tmp.name) / "copie.xlsx"
        shutil.copy2(a, copie)
        self.enregistrer(a, 1)
        self.enregistrer(self.classeur(net={"Durand Alice": 12.0}), 2)
        shutil.copy2(copie, a)
        self.assertIsNotNone(self.enregistrer(a, 3))
        self.assertEqual(lectures.historique(2025)[0]["apres"], 9550.0)   # la plus récente d'abord

    def test_lecture_abimee_ignoree(self):
        self.enregistrer(self.classeur(), 1)
        (config.DOSSIER_LECTURES_SALAIRES / "2025" / "lecture_20251203-100000_x.json").write_text("{", encoding="utf-8")
        self.assertEqual(lectures.derniere(2025)["le"], "2025-12-01T10:00:00")

    def test_aucune_lecture(self):
        self.assertIsNone(lectures.derniere(2025))
        self.assertEqual(lectures.historique(2025), [])
        self.assertFalse(lectures.classeur_change(2025))

    def test_classeur_remplace_depuis_la_lecture(self):
        self.enregistrer(self.classeur(), 1)
        self.assertFalse(lectures.classeur_change(2025))
        self.classeur(net={"Durand Alice": 12.0})
        self.assertTrue(lectures.classeur_change(2025))


class TestLireDocuments(AvecDossier):
    def test_met_la_fiche_a_jour_et_garde_la_lecture(self):
        self.classeur()
        b = salaires.lire_documents(2025)
        self.assertEqual(b["ajoutes"], len(paie_fictive.VIREMENTS))
        self.assertEqual(b["virements_illisibles"], "")
        self.assertIsNotNone(lectures.derniere(2025))
        self.assertIsNotNone(fiche.lire(2025))

    def test_sans_onglet_banque_les_etapes_sont_lues(self):
        chemin = self.classeur()
        wb = openpyxl.load_workbook(chemin)
        del wb["Bank Transactions 2025"]
        wb.save(chemin)
        b = salaires.lire_documents(2025)
        self.assertIn("Bank Transactions", b["virements_illisibles"])
        self.assertIsNotNone(lectures.derniere(2025))

    def test_sans_classeur(self):
        with self.assertRaises(salaires.ClasseurAbsent):
            salaires.lire_documents(2025)


class AvecLecture(AvecDossier):
    def lire(self, **cas):
        self.classeur(**cas)
        salaires.lire_documents(2025)
        return self.reconcilier()

    def reconcilier(self):
        return etapes.reconcilier(2025, lectures.derniere(2025), salaires.fiches(2025))

    def ligne(self, r, employe):
        return next(x for x in r["lignes"] if x["employe"] == employe)


class TestReconciliation(AvecLecture):
    def test_a_payer_avec_la_cause(self):
        x = self.ligne(self.lire(), "Durand Alice")
        self.assertEqual((x["calcule"], x["odoo"], x["paye"]), (38200.0, 37799.4, 37799.4))
        self.assertEqual((x["ecart_calcul"], x["ecart_paiement"], x["resultat"]), (400.6, 0.0, 400.6))
        self.assertEqual(x["etat"], "à payer")
        self.assertEqual(x["mois"][0], {"calcule": 9550.0, "odoo": 9449.85, "paye": 9449.85})

    def test_a_recuperer(self):
        x = self.ligne(self.lire(net={"Meier Bruno": -50.0}), "Meier Bruno")
        self.assertEqual((x["resultat"], x["etat"]), (-50.0, "à récupérer"))

    def test_en_ordre_sous_cinq_centimes(self):
        r = self.lire(net={"Meier Bruno": 0.04, "Rossi Carla": 0.05})
        self.assertEqual(self.ligne(r, "Meier Bruno")["etat"], "en ordre")
        self.assertEqual(self.ligne(r, "Rossi Carla")["etat"], "à payer")

    def test_deux_ecarts_qui_se_compensent_ne_sont_pas_caches(self):
        r = self.lire(odoo={"Meier Bruno": 30.0})
        x = self.ligne(r, "Meier Bruno")
        self.assertEqual((x["ecart_calcul"], x["ecart_paiement"], x["etat"]), (-30.0, 30.0, "en ordre"))
        self.assertTrue(any(p["employe"] == "Meier Bruno" and "30.00" in p["point"] for p in r["points"]))

    def test_incomplet_sans_odoo(self):
        x = self.ligne(self.lire(sans=("ODOO",)), "Meier Bruno")
        self.assertEqual((x["odoo"], x["ecart_calcul"], x["resultat"]), (None, None, None))
        self.assertEqual((x["etat"], x["manque"]), ("incomplet", ["fiches Odoo"]))

    def test_incomplet_sans_calcul(self):
        self.assertEqual(self.ligne(self.lire(sans=("DEFINITIVE",)), "Meier Bruno")["manque"], ["calcul"])

    def test_classeur_rempli_de_zeros_est_incomplet(self):
        for facteur in (0, None):
            with self.subTest(facteur=facteur):
                r = self.lire(facteur=facteur)
                self.assertEqual({x["etat"] for x in r["lignes"]}, {"incomplet"})
                self.assertEqual(r["total"]["incomplets"], 3)

    def test_aucun_virement_de_l_annee_est_incomplet(self):
        chemin = self.classeur()
        wb = openpyxl.load_workbook(chemin)
        wb["Bank Transactions 2025"].delete_rows(2, 100)
        wb.save(chemin)
        salaires.lire_documents(2025)
        self.assertEqual(self.ligne(self.reconcilier(), "Durand Alice")["manque"], ["virements"])

    def test_employe_non_paye_alors_que_les_autres_le_sont(self):
        chemin = self.classeur()
        wb = openpyxl.load_workbook(chemin)
        ws = wb["Bank Transactions 2025"]
        for r in range(ws.max_row, 1, -1):
            if ws.cell(r, 2).value == "Rossi Carla":
                ws.delete_rows(r)
        wb.save(chemin)
        salaires.lire_documents(2025)
        x = self.ligne(self.reconcilier(), "Rossi Carla")
        self.assertEqual((x["paye"], x["resultat"], x["etat"]), (0.0, 19309.6, "à payer"))

    def test_une_correction_de_la_fiche_est_suivie(self):
        self.lire()
        f = fiche.lire(2025)
        v = next(v for v in f["virements"] if v["employe"] == "Meier Bruno" and v["montant"] == 4885.5)
        v["part_salaire"] = 4800.0
        fiche.ecrire(2025, f)
        x = self.ligne(self.reconcilier(), "Meier Bruno")
        self.assertEqual((x["paye"], x["resultat"]), (9685.5, 85.5))

    def test_frais_sans_pret(self):
        r = self.lire()
        x = next(x for x in r["frais"] if x["employe"] == "Durand Alice")
        self.assertEqual((x["du"], x["paye"], x["ecart"]), (99.0, 2380.56, -2281.56))

    def test_total_general_additionne_les_blocs(self):
        r = self.lire()
        self.assertEqual(r["total"]["salaires"], 400.6)
        self.assertEqual(r["total"]["general"],
                         round(400.6 + sum(x["ecart"] for x in r["frais"]) + sum(b["total"] for b in r["blocs"]), 2))

    def test_restes_de_l_annee_precedente_dans_un_bloc_a_part(self):
        fiche.ecrire(2024, {"du": [{"employe": "Rossi Carla", "net_du": 300.0}], "virements": [], "points": [], "auto": {}})
        r = self.lire()
        bloc = next(b for b in r["blocs"] if b["titre"] == "Salaires 2024 encore dus")
        ligne = next(x for x in bloc["lignes"] if x["employe"] == "Rossi Carla")
        self.assertEqual((ligne["du"], ligne["paye"], ligne["ecart"]), (300.0, 286.17, 13.83))
        self.assertEqual(self.ligne(r, "Rossi Carla")["resultat"], 0.0)

    def test_organismes_dus_et_paiements_non_lus(self):
        organismes = {o["organisme"]: o for o in self.lire()["organismes"]}
        self.assertEqual(organismes["Impôt à la source"]["du"], 1093.6)
        self.assertEqual(organismes["LPP"]["du"], 6451.84)
        # AVS/AI/APG, AC, PC familles et allocations familiales partent à la même caisse
        self.assertEqual(organismes["Caisse AVS (AVS, AC, PC familles, allocations familiales)"]["du"], 12051.76)
        self.assertEqual({o["etat"] for o in organismes.values()}, {"paiements pas encore lus"})

    def test_impot_source_du_absent_si_calcul_absent(self):
        self.assertEqual(self.lire(sans=("DEFINITIVE",))["organismes"], [])


class TestVues(AvecLecture):
    def vues(self):
        return {v["cle"]: v for v in etapes.vues(2025, lectures.derniere(2025), salaires.fiches(2025))}

    def test_les_cinq_etapes_dans_l_ordre(self):
        self.lire()
        self.assertEqual([v["titre"] for v in etapes.vues(2025, lectures.derniere(2025), salaires.fiches(2025))],
                         ["1. Employés", "4. Fiches Odoo", "5. Payé par la banque", "6. Calcul", "7. Réconciliation"])

    def test_un_numero_d_etape_change_sans_que_les_chiffres_changent(self):
        """Une page vérifiée quand « Calcul » portait le numéro 4 ne doit pas signaler de changement."""
        avant = salaires.contenus(2025)["calcul"]
        ancienne = {**avant, "vue": {**avant["vue"], "titre": "4. Calcul"}}
        self.assertEqual(copie.valeurs(ancienne), copie.valeurs(avant))

    def test_chaque_vue_a_des_lignes_de_la_largeur_de_ses_colonnes(self):
        self.lire()
        for v in self.vues().values():
            self.assertEqual(v["message"], "", v["titre"])
            self.assertTrue(v["lignes"], v["titre"])
            for x in v["lignes"]:
                self.assertEqual(len(x["valeurs"]), len(v["colonnes"]), v["titre"])
            for lignes in v["detail"].values():
                for x in lignes:
                    self.assertEqual(len(x), len(v["colonnes_detail"]), v["titre"])

    def test_employes_salaire_et_retenues_du_dernier_mois_travaille(self):
        self.lire()
        v = self.vues()["employes"]
        self.assertEqual(v["lignes"][0]["valeurs"], ["Durand Alice", 11000.0, 300.0, 273.4, "Année complète"])
        self.assertIn("AVS — salariée", [x[0] for x in v["detail"][""]])

    def test_detail_odoo_par_mois_avec_total(self):
        self.lire()
        net = next(x for x in self.vues()["odoo"]["detail"]["Durand Alice"] if x[0].startswith("Salaire NET"))
        self.assertEqual(net, ["Salaire NET selon la fiche", *[9449.85] * 4, *[None] * 8, 37799.4])

    def test_payes_par_employe_et_virements(self):
        self.lire()
        v = self.vues()["payes"]
        self.assertEqual(v["lignes"][0]["valeurs"], ["Durand Alice", 37799.4, 5000.0, 2380.56, 5000.0, 50179.96])
        self.assertEqual(len(v["detail"]["Meier Bruno"]), 3)

    def test_virement_de_bonus_compte_a_part_du_salaire(self):
        self.lire()
        meier = next(x for x in self.vues()["payes"]["lignes"] if x["valeurs"][0] == "Meier Bruno")
        self.assertEqual(meier["valeurs"][1:3], [9771.0, 1200.0])

    def test_sans_lecture_chaque_vue_dit_quoi_deposer(self):
        vues = etapes.vues(2026, None, {"n": None, "prec": None, "suiv": None, "prec2": None})
        for v in vues:
            self.assertEqual(v["lignes"], [])
            self.assertIn("08_salaires", v["message"])

    def test_onglet_absent_le_dit_dans_sa_vue(self):
        self.lire(sans=("ODOO",))
        self.assertIn("ODOO", self.vues()["odoo"]["message"])
        self.assertEqual(self.vues()["calcul"]["message"], "")


class TestExport(AvecLecture):
    def ecrire(self):
        self.r = self.lire(libre_lpp=3000.0)
        return export_etapes.ecrire(2025, lectures.derniere(2025), salaires.fiches(2025), lectures.historique(2025))

    def test_une_feuille_par_etape(self):
        chemin = self.ecrire()
        self.assertEqual(chemin.name, "Etapes_salaires_2025.xlsx")
        wb = openpyxl.load_workbook(chemin)
        self.assertEqual(wb.sheetnames, ["7 Réconciliation", "1 Employés", "4 Fiches Odoo", "5 Payé par la banque", "6 Calcul",
                                         "À vérifier", "Historique"])
        self.assertIn("sans nom", " ".join(str(c.value) for c in wb["À vérifier"]["B"]))

    def test_ecarts_en_formules(self):
        ws = openpyxl.load_workbook(self.ecrire())["7 Réconciliation"]
        ligne = next(r for r in ws.iter_rows() if r[0].value == "Durand Alice")
        n = ligne[0].row
        self.assertEqual([c.value for c in ligne[4:7]], [f"=ROUND(B{n}-C{n},2)", f"=ROUND(C{n}-D{n},2)", f"=ROUND(B{n}-D{n},2)"])

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice absent")
    def test_recalcul_libreoffice(self):
        chemin = self.ecrire()
        sortie = Path(self.tmp.name) / "recalcul"
        subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(sortie), str(chemin)],
                       check=True, capture_output=True, timeout=180)
        ws = openpyxl.load_workbook(sortie / chemin.name, data_only=True)["7 Réconciliation"]
        valeurs = {}
        for r in ws.iter_rows(values_only=True):
            valeurs.setdefault(r[0], r)   # le premier tableau, avant les blocs de frais
        self.assertEqual(valeurs["Durand Alice"][4:8], (400.6, 0, 400.6, "à payer"))
        self.assertAlmostEqual(valeurs["Total général"][1], self.r["total"]["general"], 2)

    def test_fichier_ouvert_dans_excel(self):
        self.lire()
        with mock.patch("openpyxl.Workbook.save", side_effect=PermissionError), mock.patch("time.sleep"):
            with self.assertRaises(salaires.FichierOuvert):
                export_etapes.ecrire(2025, lectures.derniere(2025), salaires.fiches(2025), [])


if __name__ == "__main__":
    unittest.main()
