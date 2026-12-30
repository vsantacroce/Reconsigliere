"""Tests du badge « Vérifié » (données fictives) : copies figées, révocation, journal."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

from reconsigliere import config, verification  # noqa: E402

PAGE = "impot_source/2026"
CONTENU = {"employes": [{"nom": "Employé A", "IS": [1.5, None]}]}


class TestVerification(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(tmp.name)

    def fichiers(self, action="*"):
        return sorted((config.DOSSIER_VERIFICATIONS / PAGE).glob(f"*_{action}_*.json"))

    def test_page_jamais_verifiee(self):
        e = verification.etat(PAGE)
        self.assertFalse(e.verifiee or e.verrouillee)
        self.assertIsNone(e.evenement)
        verification.exiger_modifiable(PAGE, "dépôt")
        self.assertEqual(verification.journal(PAGE), ([], []))

    def test_verifier_garde_la_copie_et_le_commentaire(self):
        verification.verifier(PAGE, CONTENU, "  comparé au décompte ")
        e = verification.etat(PAGE)
        self.assertTrue(e.verifiee and e.verrouillee and e.intacte)
        self.assertEqual(e.evenement["contenu"], CONTENU)
        self.assertEqual(e.evenement["explication"], "comparé au décompte")

    def test_verifier_deux_fois_refuse(self):
        verification.verifier(PAGE, CONTENU)
        with self.assertRaises(verification.PageVerrouillee):
            verification.verifier(PAGE, CONTENU)

    def test_modification_refusee_et_notee(self):
        verification.verifier(PAGE, CONTENU)
        with self.assertRaisesRegex(verification.PageVerrouillee, "Déverrouille"):
            verification.exiger_modifiable(PAGE, "dépôt d'un nouveau tableau")
        evenements, _ = verification.journal(PAGE)
        self.assertEqual([x["action"] for x in evenements], ["verification", "refus"])
        self.assertEqual(evenements[1]["explication"], "dépôt d'un nouveau tableau")
        self.assertTrue(verification.etat(PAGE).verifiee)

    def test_revoquer_ne_demande_rien_et_garde_l_ancienne_copie(self):
        verification.verifier(PAGE, CONTENU)
        verification.revoquer(PAGE)
        self.assertFalse(verification.etat(PAGE).verrouillee)
        verification.exiger_modifiable(PAGE, "dépôt")
        verification.verifier(PAGE, {"employes": []})
        evenements, _ = verification.journal(PAGE)
        self.assertEqual([x["action"] for x in evenements], ["verification", "revocation", "verification"])
        self.assertEqual(evenements[0]["contenu"], CONTENU)
        self.assertEqual(evenements[1]["explication"], "")

    def test_un_ancien_motif_reste_lisible(self):
        """Avant la version 0.28.3, déverrouiller demandait un motif."""
        verification.verifier(PAGE, CONTENU)
        verification._noter(PAGE, verification.REVOCATION, "décembre corrigé")
        self.assertEqual(verification.journal(PAGE)[0][-1]["explication"], "décembre corrigé")
        self.assertFalse(verification.etat(PAGE).verifiee)

    def test_revoquer_une_page_non_verifiee(self):
        with self.assertRaises(ValueError):
            verification.revoquer(PAGE)
        self.assertEqual(self.fichiers(), [])

    def test_fichier_a_moitie_synchronise_verrouille(self):
        verification.verifier(PAGE, CONTENU)
        f = self.fichiers("verification")[0]
        f.write_text(f.read_text(encoding="utf-8")[:40], encoding="utf-8")
        e = verification.etat(PAGE)
        self.assertTrue(e.verrouillee)
        self.assertFalse(e.verifiee)
        self.assertEqual(e.illisibles, [f.name])
        with self.assertRaisesRegex(verification.PageVerrouillee, "OneDrive"):
            verification.verifier(PAGE, CONTENU)

    def test_copie_retouchee(self):
        verification.verifier(PAGE, CONTENU)
        f = self.fichiers("verification")[0]
        lu = json.loads(f.read_text(encoding="utf-8"))
        lu["contenu"]["employes"][0]["IS"][0] = 999
        f.write_text(json.dumps(lu), encoding="utf-8")
        e = verification.etat(PAGE)
        self.assertTrue(e.verrouillee)
        self.assertFalse(e.intacte)

    def test_pages_par_onglet(self):
        verification.verifier(PAGE, CONTENU)
        verification.verifier("impot_source/2025", CONTENU)
        verification.verifier("banques/ZKB-CHF/2025", CONTENU)
        self.assertEqual(verification.pages("impot_source"), ["impot_source/2025", "impot_source/2026"])

    def test_differences(self):
        avant, apres = {"A, janv.": 1.0, "A, févr.": None, "B, mars": 3}, {"A, janv.": 2.0, "A, févr.": None, "C, mai": 4}
        self.assertEqual(verification.differences(avant, apres),
                         [("A, janv.", 1.0, 2.0), ("B, mars", 3, None), ("C, mai", None, 4)])


if __name__ == "__main__":
    unittest.main()
