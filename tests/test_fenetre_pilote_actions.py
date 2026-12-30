"""La télécommande dans les autres onglets : traitements, fichiers, journal, année comptable, règles apprises. Ignoré sans écran."""

import json
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

import openpyxl  # noqa: E402

import pdf_fictif  # noqa: E402
from reconsigliere import apprentissage, assurances, config, corrections, exercices, installation, societe, sorties, telecommande, verification  # noqa: E402
from reconsigliere.importation import catalogue  # noqa: E402
from test_exercices import import_normalise  # noqa: E402
from test_fenetre_pages import REGLE, transaction  # noqa: E402
from test_fenetre_pilote import Cas as CasPilote  # noqa: E402
from test_fenetre_retour import ECRAN  # noqa: E402
from test_importation_catalogue import BILAN, ecrire_pdf  # noqa: E402
from test_importation_pipeline import AMBIGUE  # noqa: E402
from test_societe import classeur_brevets  # noqa: E402


@unittest.skipUnless(ECRAN, "pas d'écran")
class Cas(CasPilote):
    def setUp(self):
        super().setUp()
        ouvrir = mock.patch.object(installation, "ouvrir")
        self.ouvert = ouvrir.start()
        self.addCleanup(ouvrir.stop)

    def lancer(self, quoi, **suite):
        return self.demander("lancer", quoi=quoi, mots="lance", **suite)

    def fini(self, ident):
        """Attend la fin d'un traitement qui tourne à côté."""
        fin = time.monotonic() + 30
        while self.reponse(ident).get("etat") == telecommande.COMMENCEE and time.monotonic() < fin:
            self.f.tk.update()
            time.sleep(0.02)
        return self.reponse(ident)

    def trace(self):
        return telecommande.lire_journal()[0]


class Lancer(Cas):
    def test_les_chiffres_de_salaires(self):
        r = self.lancer("lire_documents", annee=2025)
        self.assertEqual((r["etat"], r["montre"]["page"], r["montre"]["annee"]), ("faite", "salaires/calcul", 2025))
        self.assertIn("paie_2025.xlsx, lu le", r["message"])
        self.assertIn("paie_2025.xlsx", self.bande())
        self.assertNotIn("Annuler", self.boutons())
        r = self.lancer("fiche_fiduciaire", annee=2025)
        self.assertEqual((r["etat"], r["montre"]["page"]), ("faite", "salaires/fiduciaire"))
        r = self.lancer("exporter_etapes", annee=2025)
        self.assertEqual(r["etat"], "faite")
        self.assertTrue(self.ouvert.call_args.args[0].is_file())
        etapes = self.ouvert.call_args.args[0]
        r = self.lancer("sortir_paye", annee=2025)
        self.assertEqual((r["etat"], r["montre"]["page"]), ("faite", "salaires/paye"))
        self.assertTrue(self.ouvert.call_args.args[0].is_file())
        self.assertNotEqual(self.ouvert.call_args.args[0], etapes)

    def test_une_annee_sans_classeur_est_refusee_sans_petite_fenetre(self):
        r = self.lancer("lire_documents", annee=2023)
        self.assertEqual(r["etat"], "refusée")
        self.assertIn("Aucun classeur de paie 2023", r["message"])
        self.assertNotIn(str(config.RACINE), r["message"])   # le nom du dossier suffit

    def test_banques(self):
        r = self.lancer("exporter_banque", compte="ZKB-CHF", annee=2025)
        self.assertEqual((r["etat"], self.ouvert.call_args.args[0].suffix), ("faite", ".xlsx"))
        r = self.lancer("refaire_releve", compte="ZKB-CHF", annee=2025)
        self.assertEqual((r["etat"], r["montre"]["page"]), ("faite", "releve_bancaire"))

    def test_ce_qui_ne_se_lance_pas(self):
        for suite, texte in (({"quoi": "format"}, "ne se lance pas"), ({"quoi": "lire_documents"}, "il manque : annee"),
                             ({"quoi": "tableau_de_bord", "annee": 2025}, "n'utilise pas : annee")):
            r = self.demander("lancer", mots="x", **suite)
            self.assertEqual(r["etat"], "refusée")
            self.assertIn(texte, r["message"])

    def test_la_reconciliation_repond_quand_elle_est_finie(self):
        r = self.lancer("reconciliation")
        self.assertEqual(r["etat"], "refusée")
        self.assertIn("est vide", r["message"])
        (config.RACINE / "entrees/02_transactions_a_reconcilier/a.csv").write_text("x")

        def main(log):
            log("1/5 Lecture")
            time.sleep(0.2)
            sorties.ecrire_excel([transaction(1), transaction(2)], [])
        with mock.patch("reconsigliere.__main__.main", main):
            r = self.lancer("reconciliation")
            self.assertEqual(r["etat"], "commencée")
            self.assertIn("en cours", self.bande())
            r = self.fini(r["id"])
        self.assertEqual(r["etat"], "faite")
        self.assertTrue(r["message"].startswith("2 transaction(s)."), r)
        self.assertEqual((self.trace()["etat"], self.f.en_cours), ("faite", False))

    def test_une_reconciliation_qui_echoue_le_dit_a_claude(self):
        (config.RACINE / "entrees/02_transactions_a_reconcilier/a.csv").write_text("x")
        with mock.patch("reconsigliere.__main__.main", side_effect=PermissionError(13, "refusé", "banque.xlsx")), \
                mock.patch("reconsigliere.fenetre.messagebox") as boite:
            r = self.fini(self.lancer("reconciliation")["id"])
        self.assertEqual((r["etat"], boite.mock_calls), ("refusée", []))
        self.assertIn("banque.xlsx", r["message"])

    def test_import_une_page_pas_reconnue_attend_le_type_dicte_par_v(self):
        docs = config.RACINE / "entrees" / "07_documents"
        ecrire_pdf(docs / "comptes 2024.pdf", [BILAN])
        ecrire_pdf(docs / "divers.pdf", [AMBIGUE])
        with mock.patch("reconsigliere.importation.ia.cle_api", return_value=None):
            r = self.fini(self.lancer("import_documents")["id"])
            self.assertEqual((r["etat"], r["montre"]["page"]), ("faite", "documents/ensemble"))
            self.assertIn("1 document(s) importé(s)", r["message"])
            self.assertIn("Pages à classer : divers.pdf p.1 (« Madame, Monsieur", r["message"])
            self.assertIn("Type inconnu", self.lancer("import_documents", types={"divers.pdf p.1": "roman"})["message"])
            r = self.fini(self.lancer("import_documents", types={"divers.pdf p.1": "annexe"})["id"])
        self.assertNotIn("à classer", r["message"])
        self.assertEqual({i.source for i in catalogue.charger(config.RACINE)}, {"comptes 2024.pdf", "divers.pdf"})
        r = self.demander("ouvrir", quoi="document_source", document="divers.pdf")
        self.assertEqual((r["etat"], self.ouvert.call_args.args[0].name), ("faite", "divers.pdf"))


class Ouvrir(Cas):
    def test_un_fichier_a_l_ecran(self):
        r = self.demander("ouvrir", quoi="classeur_paie", annee=2025)
        self.assertEqual((r["etat"], r["fichier"], self.ouvert.call_args.args[0].name), ("faite", "paie_2025.xlsx", "paie_2025.xlsx"))
        self.assertIn("Claude a ouvert paie_2025.xlsx", self.bande())
        self.assertEqual(telecommande.lire_journal(), [])   # rien n'est modifié

    def test_le_pdf_d_une_assurance(self):
        self.assertIn("PDF", self.demander("ouvrir", quoi="assurance", annee=2025, assurance="lpp")["message"])
        pdf_fictif.ecrire_pdf(self.d / "fichiers" / "facture.pdf", [["Facture fictive"]])
        verification.revoquer(assurances.page("lpp", 2025))
        self.demander("modifier_assurance", assurance="lpp", annee=2025, changements=[{"faire": "pdf", "fichier": "facture.pdf"}], mots="joins")
        r = self.demander("ouvrir", quoi="assurance", annee=2025, assurance="lpp")
        self.assertEqual((r["etat"], self.ouvert.call_count), ("faite", 1))

    def test_un_classeur_de_paie_pas_encore_lu_s_ouvre(self):
        with mock.patch("reconsigliere.salaires.lectures.derniere", return_value=None):
            self.assertEqual(self.demander("ouvrir", quoi="classeur_paie", annee=2025).get("fichier"), "paie_2025.xlsx")

    def test_chaque_fichier_a_son_nom_en_francais(self):
        from reconsigliere import pilote_actions
        self.assertEqual(set(pilote_actions.NOMS), set(pilote_actions.FICHIERS))

    def test_ce_qui_ne_s_ouvre_pas(self):
        for suite, texte in (({"quoi": "C:/Windows/cmd.exe"}, "ne s'ouvre pas"), ({"quoi": "rapport"}, "Le rapport de réconciliation n'existe pas encore."),
                             ({"quoi": "classeur_paie", "annee": 2023}, "Le classeur de paie 2023 n'existe pas encore."),
                             ({"quoi": "contrat", "annee": 2025, "employe": "Rossi Paul", "ligne": "1"}, "Aucun PDF pour ce contrat"),
                             ({"quoi": "contrat", "annee": 2025, "employe": "Rossi Paul", "ligne": "7"}, "de 1 à 1"),
                             ({"quoi": "document_source", "document": "../x.pdf"}, "n'est pas importé"),
                             ({"quoi": "listes_annee", "annee": 2024}, "pas encore construite")):
            r = self.demander("ouvrir", **suite)
            self.assertEqual(r["etat"], "refusée", suite)
            self.assertIn(texte, r["message"])
        self.ouvert.assert_not_called()

    def test_le_detail_d_un_chiffre(self):
        r = self.demander("montrer", page="impot_source", annee=2025, employe="Rossi Paul", mois=3)
        self.assertEqual((r["etat"], r["message"]), ("faite", ""))
        self.assertIsNotNone(self.s.impot_source.detail_chiffre.cadre)
        r = self.demander("montrer", page="employes", annee=2025, employe="Rossi Paul", mois=3)
        self.assertEqual(r["etat"], "refusée")


class Societe(Cas):
    def test_journal(self):
        r = self.demander("ajouter_journal", date="15.03.2026", categorie="Brevet", evenement="Dépôt en Suisse", montant="1'200", mots="note-le")
        self.assertEqual((r["etat"], r["montre"]["page"]), ("faite", "brevets"))
        ligne = [c.value for c in list(openpyxl.load_workbook(societe.fichier_classeur())["Journal"])[-1]]
        self.assertEqual(ligne[1:], ["Brevet", "Dépôt en Suisse", None, 1200])
        self.assertIn("Dépôt en Suisse", self.bande())
        for suite, texte in (({"date": "hier"}, "pas une date"), ({"date": "15.03.2026", "categorie": "Rien"}, "Catégorie inconnue"),
                             ({"date": "15.03.2026", "montant": "beaucoup"}, "pas un montant")):
            self.assertIn(texte, self.demander("ajouter_journal", evenement="x", mots="x", **suite)["message"])

    def test_un_classeur_ouvert_dans_excel_est_dit_a_claude(self):
        with mock.patch.object(societe, "ajouter_au_journal", side_effect=PermissionError(13, "refusé", "societe.xlsx")):
            r = self.demander("ajouter_journal", date="15.03.2026", evenement="x", mots="x")
        self.assertEqual(r["etat"], "refusée")
        self.assertIn("« societe.xlsx » est ouvert dans un autre programme", r["message"])


class Annee(Cas):
    def setUp(self):
        super().setUp()
        classeur_brevets(societe.dossier_societe() / "brevets.xlsx")
        import_normalise(exercices.dossier_imports(2024) / "export_2024.xlsx", 2024)
        self.assertEqual(self.lancer("construire_annee", annee=2024)["etat"], "faite")

    def changer_annee(self, *changements, **suite):
        return self.demander("changer_annee_comptable", annee=2024, changements=list(changements), mots="corrige", **suite)

    def compte(self, code):
        return next((l["nom"] for l in exercices.lire(2024)["PlanComptable"] if str(l["code"]) == code), None)

    def modifier(self, avant, apres, element="1020"):
        return {"faire": "modification", "liste": "PlanComptable", "element": element, "champ": "nom", "avant": avant, "apres": apres}

    def test_modifier_ajouter_retirer(self):
        nom = self.compte("1020")
        r = self.changer_annee(self.modifier(nom, "Banque principale"),
                               {"faire": "ajout", "liste": "PlanComptable", "element": "1999", "valeurs": {"nom": "Essai"}}, date="15.03.2024")
        self.assertEqual((r["etat"], r["montre"]["page"], self.compte("1020"), self.compte("1999")), ("faite", "annee", "Banque principale", "Essai"))
        self.assertIn(f"Plan comptable 2024, 1020, nom : {nom} → Banque principale (et 1 autre)", self.bande())
        x = exercices.lire(2024)["Changements"][0]
        self.assertEqual((str(x["date"])[:10], x["motif"]), ("2024-03-15", "corrige"))
        self.assertEqual(self.changer_annee({"faire": "retrait", "liste": "PlanComptable", "element": "1999"})["etat"], "faite")
        self.assertIsNone(self.compte("1999"))

    def test_tout_ou_rien(self):
        nom, f = self.compte("1020"), exercices.fichier_referentiel(2024)
        avant = f.read_bytes()
        r = self.changer_annee(self.modifier(nom, "Autre"), {"faire": "retrait", "liste": "PlanComptable", "element": "9999999"})
        self.assertEqual((r["etat"], f.read_bytes() == avant), ("refusée", True))
        self.assertIn("la valeur est", self.changer_annee(self.modifier("faux", "Autre"))["message"])
        self.assertIn("Champ inconnu", self.changer_annee({**self.modifier(nom, "x"), "champ": "code"})["message"])
        self.assertIn("doit contenir seulement", self.changer_annee({"faire": "retrait", "liste": "PlanComptable", "element": "1020", "motif": "x"})["message"])
        self.assertEqual(f.read_bytes(), avant)

    def test_appliquer_une_suggestion_lue_dans_la_page(self):
        self.changer_annee({"faire": "retrait", "liste": "PlanComptable", "element": "1020"})
        self.demander("montrer", page="annee", annee=2024)
        s = next(x for x in self.demander("lire")["suggestions"] if x["element"] == "1020")
        r = self.changer_annee({"faire": "suggestion", "liste": s["liste"], "element": s["element"], "champ": s["champ"]})
        self.assertEqual(r["etat"], "faite")
        self.assertIsNotNone(self.compte("1020"))
        self.assertIn("ne proposent rien", self.changer_annee({"faire": "suggestion", "liste": "PlanComptable", "element": "1020", "champ": ""})["message"])

    def test_reconstruire_demande_d_effacer_les_changements(self):
        self.changer_annee(self.modifier(self.compte("1020"), "Autre"))
        r = self.lancer("construire_annee", annee=2024)
        self.assertEqual(r["etat"], "refusée")
        self.assertIn("1 changement(s)", r["message"])
        self.assertEqual(self.compte("1020"), "Autre")
        self.assertEqual(self.lancer("construire_annee", annee=2024, effacer_changements=True)["etat"], "faite")
        self.assertNotEqual(self.compte("1020"), "Autre")

    def test_le_cadenas_sur_ordre_de_v(self):
        r = self.demander("verrouiller", page="annee", annee=2024, mots="verrouille 2024")
        self.assertEqual(r["etat"], "refusée")
        self.assertIn("Vérifie d'abord", r["message"])
        with mock.patch("reconsigliere.chaine.a_verifier_avant", return_value=[]):
            r = self.demander("verrouiller", page="annee", annee=2024, mots="verrouille 2024")
            self.assertEqual(r["etat"], "faite")
            self.assertIn("Année comptable 2024 : verrouillé par Claude, sur ordre de V. 0 changement(s)", self.bande())
        self.assertIn("« verrouille 2024 »", exercices.lire_etat(2024)["historique"][-1]["motif"])
        self.assertTrue(exercices.est_valide(2024))
        self.assertIn("est validé", self.changer_annee(self.modifier(self.compte("1020"), "x"))["message"])
        self.demander("deverrouiller", page="annee", annee=2024, mots="ouvre 2024")
        self.assertTrue(exercices.est_valide(2024))
        self.boutons()["Déverrouiller"].invoke()
        self.assertFalse(exercices.est_valide(2024))


class Regles(Cas):
    def setUp(self):
        super().setUp()
        corrections.creer_modele_si_absent()
        lu = {"resume": {"corrections": 3}, "regles": [REGLE], "alertes": [], "corrections": [], "calcule_le": "24.12.2026"}
        p = mock.patch.object(apprentissage, "lire_sortie", return_value=lu)
        p.start()
        self.addCleanup(p.stop)

    def regle(self, faire, compte="6510"):
        return self.demander("changer_regle", faire=faire, partenaire="Migros", compte=compte, mots="x")

    def test_annuler_retablir(self):
        r = self.regle("annuler")
        self.assertEqual((r["etat"], r["montre"]["page"]), ("faite", "apprentissage"))
        self.assertIn("Règle Migros → 6510 : active → annulée au prochain lancement", self.bande())
        self.assertEqual(self.regle("retablir")["etat"], "faite")

    def test_refus(self):
        self.assertIn("Aucune règle", self.regle("annuler", "1")["message"])
        self.assertIn("« faire »", self.regle("effacer")["message"])
        self.assertIn("Aucune année construite", self.regle("reporter")["message"])
        verification.verifier(corrections.PAGE, apprentissage.contenu())
        r = self.regle("annuler")
        self.assertEqual(r["etat"], "refusée")
        self.assertIn("Déverrouille", r["message"])


if __name__ == "__main__":
    unittest.main()
