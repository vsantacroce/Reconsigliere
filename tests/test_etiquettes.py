"""Tests des étiquettes des versements. Toutes les données sont fictives."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

from reconsigliere.banques import etiquettes  # noqa: E402


def l(date, montant=-5000, reference="", note="", sous="", libelle="Debit salary", periode="", **etats):
    return {"date": date, "montant": montant, "reference": reference, "note": note, "sous_categorie": sous, "libelle": libelle,
            "periode": periode, "etats": {"note": "validé", "periode": "validé", **etats}}


def textes(*lignes, personne=True):
    return [etiquettes.texte(e) for e, _raison in etiquettes.de(list(lignes), personne)]


class TestEtiquettes(unittest.TestCase):
    def test_mois_et_nature_ecrits_par_la_banque(self):
        for reference, attendu in (("Salary 2026 : Month : 01", "Salaire janvier"), ("Salary 2026 : Month : 02feb +RMB", "Salaire février + Remboursement"),
                                   ("Salary2026 - Month:01Jan26 (Missed in Jan so paid in March)", "Salaire janvier"),
                                   ("salary SEPTEMBER 25", "Salaire septembre"), ("Salary dec 25 + Lump-Sum Bonus", "Salaire décembre 2025 + Bonus"),
                                   ("reimbursement of office costs", "Remboursement"), ("salary Corrections for 2024", "Correction 2024"),
                                   ("Salary 2026 Correction Month : 02 feb CHILD ALLOCATIONS 2*322", "Correction février + Allocations"),
                                   ("Loan to an Employee", "Prêt")):
            self.assertEqual(textes(l("2026-09-30", reference=reference)), [attendu], reference)

    def test_dictees_dans_la_note_sans_perdre_le_reste(self):
        self.assertEqual(etiquettes.dans_la_note("", "Salaire juin + Bonus"), "Étiquettes : Salaire juin, Bonus")
        self.assertEqual(etiquettes.dans_la_note("Étiquettes : Bonus; Pièce [503]_a.b", "Prêt"), "Étiquettes : Prêt; Pièce [503]_a.b")
        self.assertEqual(etiquettes.dans_la_note("Étiquettes : Bonus; Vu", ""), "Vu")
        self.assertRaises(ValueError, etiquettes.dans_la_note, "", "a; b")

    def test_mois_lu_dans_la_piece_quand_la_banque_ne_le_dit_pas(self):
        self.assertEqual(textes(l("2025-03-06", note="Pièce [503]_[HR25]_[Salary-02FEB.2025_All", libelle="Expense Reimbursement"),
                                l("2025-02-05", note="Pièce [502]_[HR25]_[Salary-01.2025_x]"), l("2025-02-05", libelle="Expense Reimbursement")),
                         ["Salaire février", "Salaire janvier", "Remboursement"])

    def test_mois_deduit_de_la_date_avec_un_point_d_interrogation(self):
        resultat = etiquettes.de([l("2026-12-01"), l("2026-10-30"), l("2026-01-05"), l("2026-05-15")], True)
        self.assertEqual([etiquettes.texte(e) for e, _r in resultat],
                         ["Salaire novembre ?", "Salaire octobre ?", "Salaire décembre 2025 ?", "Salaire ? + À préciser"])
        self.assertIn("date", resultat[0][1])

    def test_un_montant_plus_haut_que_d_habitude_n_est_pas_un_bonus(self):
        self.assertEqual(textes(l("2026-09-25", -5000), l("2026-10-30", -6000), l("2026-12-01", -5000)),
                         ["Salaire septembre ?", "Salaire octobre ? + À préciser", "Salaire novembre ?"])
        self.assertEqual(textes(l("2026-09-25", -5000), l("2026-10-30", -6000), l("2026-12-01", -6000))[1], "Salaire octobre ?")   # augmentation

    def test_sans_nom_ou_centimes_a_preciser(self):
        self.assertEqual(textes(l("2026-12-01"), personne=False), ["Salaire novembre ? + À préciser"])
        self.assertEqual(textes(l("2026-12-04", -1360.86)), ["À préciser"])   # un salaire est arrondi aux 5 centimes

    def test_meme_mois_ecrit_deux_fois_la_piece_tranche(self):
        self.assertEqual(textes(l("2025-07-28", reference="salary july 25", note="Pièce [Salary-07July25]"),
                                l("2025-09-30", reference="salary july 25", note="Pièce [Salary-09Sept25]")), ["Salaire juillet", "Salaire septembre ?"])
        self.assertEqual(textes(l("2025-11-04", reference="Salary October 25", note="Pièce [Salary-11Nov25]")), ["Salaire octobre"])

    def test_ce_que_v_dicte_passe_avant(self):
        self.assertEqual(textes(l("2026-12-01", note="Autre texte. Étiquettes : Salaire novembre, Bonus. Suite")), ["Salaire novembre + Bonus"])
        self.assertEqual(textes(l("2026-12-01", note="Étiquettes : Bonus", **{})), ["Bonus"])
        proposee = l("2026-12-01", note="Étiquettes : Bonus")
        proposee["etats"]["note"] = "proposé"
        self.assertEqual(textes(proposee), ["Bonus ?"])
        self.assertEqual(textes(l("2026-12-01", periode="octobre 2026")), ["Salaire octobre"])
        self.assertEqual(textes(l("2026-06-26", sous="Prêt / Avance employé")), ["Prêt"])


if __name__ == "__main__":
    unittest.main()
