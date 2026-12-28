"""Tests du badge « Vérifié » dans les onglets Documents, Brevets, Projets, Revenus, Plan comptable, Partenaires, Année comptable,
Réconciliation et Apprentissage (données fictives). Ignorés sans écran ; sous Linux : xvfb-run python -m unittest …"""

import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tkinter as tk
    tk.Tk().destroy()
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

from reconsigliere import (__main__, apprentissage, config, corrections, exercices, installation, presence, rapprochement, resultats,  # noqa: E402
                           societe, sorties, verification)
from test_exercices import import_normalise  # noqa: E402
from test_societe import classeur_brevets  # noqa: E402

REGLE = {"partenaire": "Migros", "compte": "6510", "condition": "", "etat": apprentissage.ACTIVE, "fiabilite": "3 sur 3", "corrections": 3,
         "compte_reference": "6500", "explication": "trois corrections"}


def transaction(n, statut=rapprochement.STATUT_A_COMPTABILISER):
    return {"id": f"T{n}", "date": date(2025, 1, n), "montant": -10.0 * n, "libelle": "=achat", "partenaire_trouve": "Fournisseur A",
            "origine_partenaire": "", "statut": statut, "pdf": None, "score": 0, "raisons": "", "explication": "", "source": "releve.csv"}


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestPages(unittest.TestCase):
    def setUp(self):
        from reconsigliere import bandeau_verification, fenetre, onglet_apprentissage
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        self.racine = d / "Reconsigliere"
        installation.creer_dossiers(self.racine)
        config.definir_racine(self.racine)
        self.boite, self.question = mock.Mock(), mock.Mock()
        self.question.askstring.return_value = "contrôlé"
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: d / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=d), mock.patch.object(installation, "ouvrir"),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  *(mock.patch.object(m, "messagebox", self.boite) for m in (fenetre, bandeau_verification, onglet_apprentissage)),
                  *(mock.patch.object(m, "simpledialog", self.question) for m in (fenetre, bandeau_verification))):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(lambda: [os.chmod(p, 0o644) for p in self.racine.rglob("*") if p.is_file()])
        installation.memoriser(self.racine)
        installation.ecrire_reglage("annee", 2024)   # l'année du haut

    def ouvrir(self):
        from reconsigliere import fenetre
        self.f = fenetre.Fenetre(tk.Tk())
        self.addCleanup(self.f._fermer)
        self.f.tk.update()
        return self.f

    def lignes(self, arbre):
        return [arbre.item(i, "values") for i in arbre.get_children()]

    def verifier(self, bandeau, page):
        bandeau._agir()
        self.assertIn("✔ VÉRIFIÉ", bandeau.badge.cget("text"), self.boite.mock_calls)
        e = verification.etat(page)
        self.assertTrue(e.verifiee)
        f = bandeau.p.exporter(e.evenement)
        self.assertGreater(openpyxl.load_workbook(f).worksheets[0].max_row, 4)
        self.assertEqual(bandeau.lbl_alerte.cget("text"), "")

    def alerte(self, bandeau, texte):
        self.assertIn("À REVOIR", bandeau.badge.cget("text"))   # ses chiffres sont gardés, mais elle n'est plus verte
        self.assertIn(texte, bandeau.lbl_alerte.cget("text"))

    # ------------------------------------------------------------ société

    def test_projets_et_revenus(self):
        f = societe.creer_modele_si_absent()

        def ecrire(onglet, *valeurs):
            wb = openpyxl.load_workbook(f)
            ws = wb[onglet]
            for c, v in enumerate(valeurs, 1):
                ws.cell(2, c, v)
            wb.save(f)
        ecrire("Projets", "Filtre X", "oui")
        ecrire("Revenus", "Licence A", "Client SA")
        self.ouvrir()
        for onglet, page, feuille in ((self.f.projets, "projets", "Projets"), (self.f.revenus, "revenus", "Revenus")):
            onglet.actualiser()
            avant = self.lignes(onglet.arbre)
            self.assertEqual(len(avant), 1)
            self.verifier(onglet.bandeau, page)
            ecrire(feuille, "Autre", "non")
            onglet.actualiser()
            self.assertEqual(self.lignes(onglet.arbre), avant)
            self.alerte(onglet.bandeau, "Le fichier d'origine a changé")
            onglet.bandeau._agir()   # révoquer
            self.assertEqual(self.lignes(onglet.arbre)[0][0], "Autre")

    def test_page_sans_ligne_ne_se_verifie_pas(self):
        self.ouvrir().projets.actualiser()
        self.assertTrue(self.f.projets.bandeau.btn_action.instate(["disabled"]))

    def test_brevets(self):
        f = classeur_brevets(societe.dossier_societe() / "brevets.xlsx")
        self.ouvrir()._actualiser_societe()
        avant, tuiles = self.lignes(self.f.arbre), {c: t.cget("text") for c, t in self.f.tuiles.items()}
        self.assertTrue(avant)
        self.verifier(self.f.bandeau_brevets, "brevets")
        (f or societe.dossier_societe() / "brevets.xlsx").unlink()
        self.f._actualiser_societe()
        self.assertEqual(self.lignes(self.f.arbre), avant)
        self.assertEqual({c: t.cget("text") for c, t in self.f.tuiles.items()}, tuiles)
        self.alerte(self.f.bandeau_brevets, "")
        self.assertNotEqual(self.f.bandeau_brevets.lbl_alerte.cget("text"), "")

    # ------------------------------------------------------------ référentiel de l'année

    def annee(self):
        classeur_brevets(societe.dossier_societe() / "brevets.xlsx")
        import_normalise(exercices.dossier_imports(2024) / "export_2024.xlsx", 2024)
        exercices.construire(2024)
        return self.ouvrir()

    def test_plan_et_partenaires_verifies_refusent_les_modifications(self):
        self.annee()
        for onglet, page, liste, cle in ((self.f.plan, "plan", "PlanComptable", "1020"),
                                         (self.f.partenaires, "partenaires", "Partenaires", "Telco SA")):
            onglet.actualiser()
            self.verifier(onglet.bandeau, f"{page}/2024")
            with self.assertRaisesRegex(exercices.ExerciceVerrouille, "Déverrouille"):
                exercices.demander_changement(2024, "retrait", liste, cle, motif="essai")
            self.assertEqual(verification.journal(f"{page}/2024")[0][-1]["action"], "refus")
            self.assertEqual(exercices.lire(2024)["Changements"], [])
        with self.assertRaises(exercices.ExerciceVerrouille):
            exercices.construire(2024)
        exercices.demander_changement(2024, "ajout", "Projets", "P1", motif="une autre liste reste libre")

    def test_reconstruire_une_annee_verifiee_le_dit(self):
        self.annee().plan.actualiser()
        self.verifier(self.f.plan.bandeau, "plan/2024")
        self.question.askinteger.return_value = 2024
        self.f._construire_exercice()
        self.assertIn("Plan comptable 2024", self.boite.showwarning.call_args.args[1])

    def test_annee_comptable_montre_le_meme_badge(self):
        self.annee()._actualiser_exercices()
        self.assertEqual(self.f.badge_exercice.cget("text"), "À VÉRIFIER")
        self.f._montrer_verrou(None)
        self.assertTrue(self.f.btn_verrou.instate(["disabled"]))
        self.assertEqual(self.f.lbl_verrou.cget("text"), "Cette année n'est pas encore construite.")
        images = self.f.btn_verrou.cget("image")
        self.assertEqual(str(images[1]), "disabled")                    # sinon Windows pointille le cadenas du bouton gris
        self.assertNotEqual(str(images[0]), str(images[2]))
        self.f._montrer_verrou(self.f._annee())
        self.assertEqual(self.f.lbl_verrou.cget("text"), "")
        self.f.plan.actualiser()
        self.f.partenaires.actualiser()
        self.f.btn_verrou.invoke()                                      # une année attend les pages dont elle est faite
        self.assertFalse(exercices.est_valide(2024))
        self.assertIn("Vérifie d'abord : Plan comptable, Partenaires, Brevets", self.boite.showwarning.call_args.args[1])
        self.f._actualiser_societe()
        for bandeau, page in ((self.f.plan.bandeau, "plan/2024"), (self.f.partenaires.bandeau, "partenaires/2024"),
                              (self.f.bandeau_brevets, "brevets")):
            self.verifier(bandeau, page)
        self.f.btn_verrou.invoke()
        self.assertTrue(exercices.est_valide(2024))
        self.assertIn("✔ VÉRIFIÉ", self.f.badge_exercice.cget("text"))   # l'année vérifiée reste à l'écran
        self.question.reset_mock()
        self.boite.reset_mock()
        self.f.btn_verrou.invoke()                                      # rouvrir : un clic, aucune question
        self.assertEqual(self.question.mock_calls + self.boite.mock_calls, [])
        self.assertEqual(self.f.badge_exercice.cget("text"), "À VÉRIFIER")
        etat = exercices.lire_etat(2024)                                # une réouverture d'avant la version 0.28.3, avec son motif
        etat["historique"].append({"le": "2026-12-01T10:00:00", "action": "rouvert", "motif": "erreur trouvée"})
        exercices._ecrire_etat(2024, etat)
        j = self.f._journal_exercice()
        self.assertEqual([x[1:] for x in self.lignes(j.arbre)][:3],
                         [("Rouvert", "erreur trouvée"), ("Rouvert", ""), ("Validé et verrouillé", "")])
        self.f.btn_verrou.invoke()
        os.chmod(exercices.fichier_referentiel(2024), 0o644)
        exercices.fichier_referentiel(2024).write_bytes(b"x" * 10)
        self.f._montrer_verrou(2024)
        self.assertIn("MODIFIÉE", self.f.badge_exercice.cget("text"))

    # ------------------------------------------------------------ réconciliation et apprentissage

    def test_reconciliation_verifiee_ne_se_relance_pas(self):
        sorties.ecrire_excel([transaction(1), transaction(2)], [])
        (self.racine / "entrees/02_transactions_a_reconcilier/a.csv").write_text("x")
        f = self.ouvrir()
        self.assertTrue(f.lbl_resume.cget("text").startswith("2 transaction(s)."))
        self.verifier(f.bandeau_reco, "reconciliation")
        f._lancer()
        self.assertFalse(f.en_cours)
        self.assertIn("Déverrouille", self.boite.showwarning.call_args.args[1])
        with self.assertRaises(verification.PageVerrouillee):
            __main__.main(log=lambda _t: None)
        sorties.ecrire_excel([transaction(1)], [])
        f._actualiser_resultats()
        self.assertTrue(f.lbl_resume.cget("text").startswith("2 transaction(s)."))
        self.alerte(f.bandeau_reco, "a changé")

    def test_resultat_sans_transaction(self):
        sorties.ecrire_excel([], [])
        self.assertEqual(resultats.lire()["phrase"][:18], "0 transaction(s). ")

    def test_apprentissage(self):
        corrections.creer_modele_si_absent()
        donnees = {"resume": {"calcule_le": "24.12.2026", "corrections": 3}, "regles": [REGLE],
                   "alertes": [{"niveau": apprentissage.ATTENTION, "partenaire": "Migros", "message": "à voir"}], "corrections": []}
        relu = {**donnees, "resume": {"corrections": 3}, "calcule_le": "24.12.2026"}
        with mock.patch.object(apprentissage, "lire_sortie", return_value=relu):
            a = self.ouvrir().apprentissage
            a.actualiser()
            self.verifier(a.bandeau, "apprentissage")
            self.assertIn("à voir", self.boite.askyesno.call_args.args[1])
            a.arbre_regles.selection_set(a.arbre_regles.get_children()[0])
            a._annuler()
            self.assertIn("Déverrouille", self.boite.showwarning.call_args.args[1])
        with mock.patch.object(apprentissage, "lire_sortie", return_value={**relu, "regles": []}):
            a.actualiser()
            self.assertEqual(len(a.arbre_regles.get_children()), 1)
            self.alerte(a.bandeau, "Ce que le programme a appris a changé")
            a.bandeau._agir()
            self.assertEqual(len(a.arbre_regles.get_children()), 0)

    # ------------------------------------------------------------ documents

    def test_documents(self):
        from reconsigliere.importation import catalogue, pipeline
        from test_importation_catalogue import BILAN, GL1_EQ, GL2_EQ, GL_2023, PLAN, PNL, ecrire_pdf
        docs = self.racine / "entrees" / "07_documents"
        options = {"cle": None, "ocr": lambda c, n: "", "log": lambda *_: None}
        ecrire_pdf(docs / "comptes 2024.pdf", [BILAN, PNL, GL1_EQ, GL2_EQ])
        ecrire_pdf(docs / "plan.pdf", [["Plan comptable exercice 2024"] + PLAN[1:]])
        pipeline.importer_dossier(self.racine, **options)
        d = self.ouvrir().documents
        d.actualiser()
        self.assertFalse(d.bandeau.cadre.winfo_manager())
        self.assertIn("Choisis un exercice", d.bandeau.lbl_absent.cget("text"))
        d.v_exercice.set("2024")
        d.afficher()
        for i, type_ in enumerate([catalogue.ENSEMBLE, "plan_comptable", "bilan", "compte_resultat", "grand_livre"]):
            d.carnet.select(i)
            self.f.tk.update()
            self.verifier(d.bandeau, f"documents/{type_}/2024")
        d.carnet.select(5)   # annexe : rien d'importé
        self.f.tk.update()
        self.assertTrue(d.bandeau.btn_action.instate(["disabled"]))

        def arbre(table, parent=""):
            return [(table.item(i, "text"), table.item(i, "values"), arbre(table, i)) for i in table.get_children(parent)]
        avant = {t: arbre(p["table"]) for t, p in d.pages_types.items()}
        ecrire_pdf(docs / "autre plan.pdf", [["Plan comptable exercice 2024"] + PLAN[1:] + ["1000 Caisse bis Actifs circulants"]])
        ecrire_pdf(docs / "gl 2023.pdf", [GL_2023])
        refuses = []
        importes = pipeline.importer_dossier(self.racine, refuses=refuses, **options)
        self.assertEqual([r["exercice"] for r in importes], [2023])   # une autre année reste libre
        self.assertEqual(len(refuses), 1)
        self.assertIn("Documents 2024, Plan comptable", refuses[0])
        self.f._terminer_import(importes, refuses)
        self.assertIn("1 refusé", d.lbl_etat.cget("text"))

        for imp in catalogue.charger(self.racine):
            if imp.exercice == 2024:
                imp.classeur.unlink()
        d.v_exercice.set("2024")
        d.actualiser()
        self.assertEqual(d.v_exercice.get(), "2024")
        self.assertEqual({t: arbre(p["table"]) for t, p in d.pages_types.items()}, avant)
        d.carnet.select(3)
        self.f.tk.update()
        self.alerte(d.bandeau, "n'est plus là")
        d._ouvrir_type(d.pages_types["compte_resultat"], "source")   # le document a disparu : rien ne casse


if __name__ == "__main__":
    unittest.main()
