"""Tests des données de l'employé (personnes fictives)."""

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from employes_fictifs import ajouter, contrat, verifier  # noqa: E402
from pdf_fictif import ecrire_pdf  # noqa: E402
from reconsigliere import config, employes, installation, verification  # noqa: E402


class Dossier(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        self.tmp = Path(tmp.name)
        config.definir_racine(self.tmp / "travail")
        installation.creer_dossiers(config.RACINE)

    def contenu(self, cle, annee=2026):
        return employes.contenu(cle, employes.lire(cle), annee)

    def modifier(self, cle, annee, **sections):
        employes.enregistrer(cle, annee, {**employes.lignes_de(employes.lire(cle), annee), **sections})


class TestMontants(Dossier):
    def test_mois_incomplet_changement_de_taux_et_allocation(self):
        c = self.contenu(ajouter("Rossi Paul", 2026, contrat("2026-03-16", 96000, 80), contrat("2026-09-01", 96000), enfants=[(322.0, "2026-03-16")],
                                 primes=[("2026-11", 1000.0)], impot=[("2026-03-16", "2026-10-31")]))
        self.assertEqual(c["mois"]["salaire"], [None, None, 3303.25, *[6400.0] * 5, *[8000.0] * 4])
        self.assertEqual(c["mois"]["allocations"], [None, None, *[322.0] * 10])   # entière même un mois incomplet
        self.assertEqual(c["mois"]["primes"], [None] * 10 + [1000.0, None])
        self.assertEqual(c["mois"]["soumis"], [False] * 2 + [True] * 8 + [False] * 2)
        self.assertEqual(c["contrats"][0]["fin"], "2026-08-31")                   # fermé la veille du suivant

    def test_arrondi_a_cinq_centimes(self):
        self.assertEqual(self.contenu(ajouter("A", 2026, contrat("2026-01-01", 118000)))["mois"]["salaire"][0], 9833.35)

    def test_deux_contrats_dans_le_meme_mois(self):
        c = self.contenu(ajouter("A", 2026, contrat("2026-01-01", 36000), contrat("2026-12-15", 32400)))
        self.assertEqual(c["mois"]["salaire"][11], round(1354.85 + 1480.65, 2))

    def test_annee_bissextile(self):
        c = self.contenu(ajouter("A", 2028, contrat("2028-02-16", 34800), impot=[]), 2028)
        self.assertEqual(c["mois"]["salaire"][1], 1400.0)   # 14 jours sur 29


class TestCarres(Dossier):
    def carres(self, cle, annee=2026, jour=date(2026, 12, 24)):
        return "".join({"absent": "-", "complet": "V", "changement": "O", "à venir": "."}[x]
                       for x in employes.carres(self.contenu(cle, annee), annee, jour))

    def test_arrivee_modification_et_absence(self):
        cle = ajouter("A", 2026, contrat("2026-03-16", taux=80), contrat("2026-09-01"))
        self.assertEqual(self.carres(cle), "--OVVVVVOVVV")
        self.assertIn("80 % → 100 %", self.contenu(cle)["changements"]["9"])
        self.assertEqual(self.carres(cle, 2025), "-" * 12)

    def test_arrivee_le_premier_et_depart_le_dernier_jour_sont_verts(self):
        self.assertEqual(self.carres(ajouter("A", 2026, contrat("2026-02-01", fin="2026-06-30"))), "-VVVVV------")

    def test_depart_en_cours_de_mois_puis_retour(self):
        self.assertEqual(self.carres(ajouter("A", 2026, contrat("2026-01-01", fin="2026-05-05"), contrat("2026-10-01"))), "VVVVO----OVV")

    def test_mois_a_venir(self):
        self.assertEqual(self.carres(ajouter("A", 2026, contrat("2026-01-01")), jour=date(2026, 4, 10)), "VVVV" + "." * 8)


class TestAnnees(Dossier):
    def test_l_annee_suivante_reprend_ce_qui_est_valable(self):
        cle = ajouter("A", 2025, contrat("2025-02-01"), enfants=[(300.0, "2025-02-01")], primes=[("2025-12", 500.0)])
        c = self.contenu(cle, 2026)
        self.assertEqual((c["mois"]["salaire"][0], c["mois"]["allocations"][0], c["mois"]["primes"][11]), (5000.0, 300.0, None))
        self.assertFalse(verification.etat(employes.page(cle, 2026)).verifiee)

    def test_une_modification_plus_tard_ne_change_pas_l_annee_verifiee(self):
        cle = ajouter("A", 2025, contrat("2025-02-01"))
        copie = verification.etat(employes.page(cle, 2025)).evenement["contenu"]
        lignes = employes.lignes_de(employes.lire(cle), 2026)
        self.modifier(cle, 2026, contrats=[*lignes["contrats"], contrat("2026-07-01", 72000)],
                      impot=[{"debut": "2025-01-01", "fin": "2026-08-31", "raison": "permis C"}])
        self.assertEqual(self.contenu(cle, 2025), copie)
        self.assertEqual(self.contenu(cle, 2026)["mois"]["salaire"][6], 6000.0)

    def test_un_contrat_des_le_premier_janvier_ne_change_pas_l_annee_verifiee(self):
        cle = ajouter("A", 2025, contrat("2025-02-01"))
        self.modifier(cle, 2026, contrats=[contrat("2025-02-01"), contrat("2026-01-01", 72000)])
        self.assertEqual(employes.carres(self.contenu(cle, 2026), 2026)[0], employes.CHANGEMENT)

    def test_une_modification_qui_change_une_annee_verifiee_est_refusee(self):
        cle = ajouter("A", 2025, contrat("2025-02-01"))
        for annee in (2025, 2026):
            with self.assertRaisesRegex(verification.PageVerrouillee, "2025"):
                self.modifier(cle, annee, contrats=[contrat("2025-02-01", 99000)])
        self.assertEqual(self.contenu(cle, 2025)["mois"]["salaire"][1], 5000.0)
        self.assertEqual(verification.journal(employes.page(cle, 2025))[0][-1]["action"], "refus")

    def test_les_lignes_des_autres_annees_restent(self):
        cle = ajouter("A", 2025, contrat("2025-01-01", fin="2025-06-30"), verifie=False)
        self.modifier(cle, 2026, contrats=[contrat("2026-01-01")])
        self.assertEqual([c["debut"] for c in employes.lire(cle)["contrats"]], ["2025-01-01", "2026-01-01"])

    def test_verifiees(self):
        cle = ajouter("A", 2025, contrat("2025-02-01"))
        ajouter("B", 2025, contrat("2025-02-01"), verifie=False)
        self.assertEqual(list(employes.verifiees(2025)), [cle])
        self.assertEqual(set(employes.dus(2025)), {"a", "b"})


class TestSaisie(Dossier):
    def test_nom_sans_accent_ni_mention(self):
        self.assertEqual(employes.cle("Élodie  Martínez (inactif)"), employes.cle("elodie martinez"))
        ajouter("Élodie Martínez", 2026, contrat("2026-01-01"))
        with self.assertRaises(employes.SaisieInvalide):
            employes.creer("Elodie Martinez")

    def test_refus(self):
        cle = ajouter("A", 2026, contrat("2026-01-01"), verifie=False)
        for lignes, texte in (([contrat("2026-01-01", fin="2026-06-30"), contrat("2026-06-30")], "chevauche"),
                              ([contrat("2026-05-01", fin="2026-04-01")], "avant le début"),
                              ([contrat("2026-05-01"), contrat("2026-05-01")], "commencent"),
                              ([contrat("2027-01-01")], "ne concerne pas 2026")):
            with self.subTest(texte), self.assertRaisesRegex(employes.SaisieInvalide, texte):
                self.modifier(cle, 2026, contrats=lignes)

    def test_textes_des_cases(self):
        debut, fin, salaire, taux = employes.SECTIONS["contrats"].colonnes
        self.assertEqual(employes.depuis_texte("6.3.2026", debut, "x"), "2026-03-06")
        self.assertEqual(employes.depuis_texte("96'000.50", salaire, "x"), 96000.5)
        self.assertEqual(employes.depuis_texte("80 %", taux, "x"), 80.0)
        self.assertIsNone(employes.depuis_texte(" ", fin, "x"))
        for texte, c in (("31.02.2026", debut), ("", debut), ("abc", salaire), ("120", taux), ("0", taux),
                         ("13.2026", employes.SECTIONS["primes"].colonnes[0])):
            with self.subTest(texte), self.assertRaises(employes.SaisieInvalide):
                employes.depuis_texte(texte, c, "x")
        self.assertEqual(employes.en_texte(82.5, "taux"), "82.50")

    def test_fichier_abime_n_est_pas_remplace(self):
        cle = ajouter("A", 2026, contrat("2026-01-01"), verifie=False)
        employes.chemin(cle).write_text("{", encoding="utf-8")
        with self.assertRaises(employes.FormatInconnu):
            employes.enregistrer(cle, 2026, {s: [] for s in employes.SECTIONS})
        self.assertEqual(employes.chemin(cle).read_text(encoding="utf-8"), "{")

    def test_retirer_garde_le_fichier_et_refuse_si_verifie(self):
        cle = ajouter("A", 2026, contrat("2026-01-01"), verifie=False)
        self.assertTrue(employes.retirer(cle).exists())
        self.assertEqual(employes.liste(), [])
        cle = ajouter("A", 2026, contrat("2026-01-01"))
        with self.assertRaises(verification.PageVerrouillee):
            employes.retirer(cle)

    def test_pdf(self):
        source = self.tmp / "contrat.pdf"
        ecrire_pdf(source, [["Contrat"]])
        document = employes.garder_pdf(source)
        f, probleme = employes.pdf(document)
        self.assertEqual((f.read_bytes(), probleme), (source.read_bytes(), ""))
        f.write_bytes(b"%PDF autre")
        self.assertIn("modifié", employes.pdf(document)[1])

    def test_excel_et_comparaison(self):
        cle = ajouter("A", 2026, contrat("2026-01-01"), verifie=False)
        avant = employes.valeurs(self.contenu(cle))
        self.modifier(cle, 2026, contrats=[contrat("2026-01-01", 72000)])
        self.assertTrue(verification.differences(avant, employes.valeurs(self.contenu(cle))))
        verifier(cle, 2026)
        self.assertTrue(employes.exporter(verification.etat(employes.page(cle, 2026)).evenement).exists())


if __name__ == "__main__":
    unittest.main()
