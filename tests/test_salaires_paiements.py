"""Fiches et payé : les virements viennent de Banques, vérifiés ou non (données fictives)."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import openpyxl  # noqa: E402

import banques_fictives  # noqa: E402
from reconsigliere import config, salaires, verification  # noqa: E402
from reconsigliere.banques import copie as banques  # noqa: E402
from reconsigliere.salaires import fiche  # noqa: E402
from test_salaires_etapes import AvecDossier  # noqa: E402


class AvecBanques(AvecDossier):
    def setUp(self):
        super().setUp()
        self.recus = config.RACINE / "recus"
        self.recus.mkdir(parents=True)
        self.classeur()
        salaires.lire_documents(2025)

    def payes(self):
        return salaires.contenus(2025)["paye"]["vue"]

    def montants(self):
        return {x["valeurs"][0]: x["valeurs"][1:] for x in self.payes()["lignes"]}

    def points(self):
        return [p["point"] for p in salaires.contenus(2025)["points"]["points"]]


class TestVirements(AvecBanques):
    def test_les_virements_passent_avant_la_verification_et_la_page_le_dit(self):
        avant = self.montants()["Durand Alice"][0]
        banques_fictives.deposer(self.recus, sauf=("BNK/2025/00002",), verifie=False)
        self.assertEqual(self.montants()["Durand Alice"][0], round(avant - 9449.85, 2))
        self.assertIn("Pas encore vérifié : ZKB-CHF", self.payes()["source"])

    def test_aucun_salaire_classe_dans_banques_le_classeur_reste(self):
        avant = self.montants()
        banques_fictives.deposer(self.recus, (("2025-01-20", "Boutique SA", 10.0, "Fournitures"),), verifie=False)
        self.assertEqual(self.montants(), avant)
        self.assertIn("aucun salaire n'est encore classé dans Banques 2025", self.payes()["source"])

    def test_banques_illisible_le_classeur_reste_et_la_page_le_dit(self):
        avant = self.montants()
        with mock.patch.object(banques, "du_jour", side_effect=OSError("abîmé")):
            self.assertEqual(self.montants(), avant)
            self.assertIn("Banques 2025 ne peut pas être lu (abîmé)", self.payes()["source"])

    def test_memes_virements_memes_montants(self):
        avant, points = self.montants(), self.points()
        banques_fictives.deposer(self.recus)
        self.assertEqual(self.montants(), avant)   # prêt, frais, bonus et années de la fiche sont gardés
        self.assertEqual(self.points(), points)
        self.assertIn("Banques 2025 (ZKB-CHF)", self.payes()["source"])

    def test_un_virement_absent_de_banques_n_est_plus_compte_et_se_voit(self):
        avant = self.montants()["Durand Alice"][0]
        banques_fictives.deposer(self.recus, sauf=("BNK/2025/00002",))
        self.assertEqual(self.montants()["Durand Alice"][0], round(avant - 9449.85, 2))
        self.assertTrue(any("9'449.85 du 05.02.2025 dans l'Excel de paie, mais pas" in p for p in self.points()))

    def test_paiement_a_un_employe_classe_ailleurs_dans_banques(self):
        """La fiche le connaît et la banque nomme l'employé : il reste compté. Payé à quelqu'un d'autre, il ne l'est plus et la ligne est donnée."""
        avant = self.montants()
        numeros = banques_fictives.deposer(self.recus, verifie=False, virements=[
            (d, "Boutique SA" if p == "BNK/2025/00005" else nom, m, "" if p in ("BNK/2025/00005", "BNK/2025/00007") else f"Salaire - {nom.split()[0]}")
            for d, nom, _t, m, _l, p in banques_fictives.paie_fictive.VIREMENTS], categorie=lambda sous: "Salaires & RH" if sous else "Charges 2024")
        self.assertEqual(len(numeros), len(banques_fictives.paie_fictive.VIREMENTS))
        banques_fictives.verifier()
        attendu = list(avant["Durand Alice"])
        attendu[0], attendu[2], attendu[5] = round(attendu[0] - 110.8, 2), round(attendu[2] - 110.8, 2), "7"
        self.assertEqual(self.montants(), {**avant, "Durand Alice": attendu})
        self.assertTrue(any("110.80 du 02.04.2025" in p and "« Charges 2024 »" in p for p in self.points()))

    def test_revoquer_change_le_signe_pas_les_montants(self):
        banques_fictives.deposer(self.recus, sauf=("BNK/2025/00002",))
        avant = self.montants()
        verification.revoquer("banques/ZKB-CHF/2025")
        self.assertEqual(self.montants(), avant)
        self.assertIn("Pas encore vérifié : ZKB-CHF", self.payes()["source"])

    def test_le_reglage_rend_tout_au_classeur(self):
        avant = self.payes()
        banques_fictives.deposer(self.recus, sauf=("BNK/2025/00002",))
        with mock.patch.object(config, "SALAIRES_DEPUIS_LES_PAGES", False):
            self.assertEqual(self.payes()["lignes"], avant["lignes"])

    def test_une_correction_de_la_fiche_reste(self):
        f = fiche.chemin_fiche(2025)
        wb = openpyxl.load_workbook(f)
        entete = [c.value for c in wb["virements"][1]]
        ligne = next(r for r in wb["virements"].iter_rows(min_row=2) if r[entete.index("piece")].value == "BNK/2025/00002")
        ligne[entete.index("part_salaire")].value = 9000.0
        wb.save(f)
        attendu = self.montants()
        numeros = banques_fictives.deposer(self.recus, verifie=False)
        banques_fictives.corriger([(n, "periode", "2025-01") for n in numeros[1:2]])
        banques_fictives.verifier()
        self.assertEqual(self.montants(), attendu)

    def test_relire_les_documents_ne_change_ni_la_fiche_ni_la_page(self):
        avant = fiche.lire(2025)
        banques_fictives.deposer(self.recus, sauf=("BNK/2025/00002",))
        page = self.payes()
        verification.verifier("salaires/paye/2025", salaires.contenus(2025)["paye"])
        salaires.lire_documents(2025)
        self.assertEqual((fiche.lire(2025), self.payes()), (avant, page))


class TestNouveauxVirements(AvecBanques):
    def seul(self, *virements, **corrections):
        """Un ou plusieurs virements que le classeur ne connaît pas, comme (date, nom, montant, sous-catégorie)."""
        numeros = banques_fictives.deposer(self.recus, virements, verifie=False)
        if corrections:
            banques_fictives.corriger([(numeros[0], c, v) for c, v in corrections.items()])
        banques_fictives.verifier()
        return [v for v in salaires.fiches(2025)["n"]["virements"]]

    def test_salaire(self):
        [v] = self.seul(("2025-12-24", "Meier Bruno", 100.0, "Salaire - Meier"))
        self.assertEqual((v["employe"], v["exercice"], v["part_salaire"]), ("Meier Bruno", 2025, 100.0))
        self.assertTrue(any("absent de l'Excel de paie. Compté pour 2025" in p for p in self.points()))

    def test_le_mois_concerne_donne_l_annee(self):
        [v] = self.seul(("2025-01-20", "Meier Bruno", 100.0, "Salaire - Meier"), periode="2024-12")
        self.assertEqual((v["exercice"], v["part_salaire"]), (2024, 100.0))

    def test_frais_pret_et_bonus(self):
        lus = self.seul(("2025-01-20", "Meier Bruno", 10.0, "Remboursement de frais - Meier"), ("2025-01-21", "Meier Bruno", 20.0, "Prêt - Meier"),
                        ("2025-01-22", "Meier Bruno", 30.0, "Bonus - Meier"))
        self.assertEqual([(v["part_salaire"], v["exercice"]) for v in lus], [(0.0, 2025), (0.0, 2025), (30.0, 2024)])
        self.assertEqual(self.montants()["Meier Bruno"], [60.0, 9771.0, 30.0, 30.0, -9771.0, "3", "Excel de paie", ""])

    def test_employe_nomme_dans_banques(self):
        [v] = self.seul(("2025-12-24", "SALAIRE", 100.0, ""), employe="Rossi Carla")
        self.assertEqual(v["employe"], "Rossi Carla")

    def test_employe_incertain_pas_compte(self):
        self.assertEqual(self.seul(("2025-12-24", "PAIEMENT", 100.0, "Salaire")), [])
        self.assertTrue(any("l'employé n'est pas certain" in p for p in self.points()))

    def test_deux_personnes_du_meme_nom(self):
        with mock.patch.object(fiche, "lire", side_effect=lambda a, lire=fiche.lire: self.avec_homonyme(lire(a))):
            [v] = self.seul(("2025-12-24", "Meier Anna, Rue Fictive 1", 100.0, "Salaire - Meier"), ("2025-12-25", "PAIEMENT", 50.0, "Salaire - Meier"))
            self.assertEqual(v["employe"], "Meier Anna")

    @staticmethod
    def avec_homonyme(f):
        return f and {**f, "du": [*f["du"], {"employe": "Meier Anna", "net_du": 0.0, "source": "", "remarque": ""}]}

    def test_deux_virements_egaux_le_meme_jour(self):
        lus = self.seul(("2025-05-27", "Meier Bruno", 4885.5, "Salaire - Meier"), ("2025-05-27", "Meier Bruno", 4885.5, "Salaire - Meier"))
        self.assertEqual(len(lus), 2)
        self.assertEqual(sum("absent de l'Excel de paie" in p for p in self.points()), 1)

    def test_monnaie_etrangere_sans_montant_en_francs(self):
        def en_euros(annee, lire=banques.du_jour):
            contenus, attend = lire(annee)
            return {c: {**x, "officiel": {**x["officiel"], "devise": "EUR"}} for c, x in contenus.items()}, attend
        with mock.patch.object(banques, "du_jour", en_euros):
            [v] = self.seul(("2025-06-26", "Durand Alice", 5300.0, "Prêt - Durand"), ("2025-12-24", "Durand Alice", 40.0, "Salaire - Durand"))
            self.assertEqual((v["montant"], v["part_salaire"]), (5000.0, 0.0))   # le montant en francs vient de la fiche
            self.assertTrue(any("son montant en CHF n'est pas connu" in p for p in self.points()))


if __name__ == "__main__":
    unittest.main()
