"""Fiches et payé : chaque versement va au mois de la fiche qu'il règle, avec l'écart et son explication (données inventées)."""

import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

for d in ("src", "tests"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / d))
import isolement  # noqa: E402

import openpyxl  # noqa: E402

import banques_fictives  # noqa: E402
from fiches_odoo_fictives import deposer_releve, fiche_du_releve  # noqa: E402
from reconsigliere import config, installation, salaires  # noqa: E402
from reconsigliere.salaires import copie, paye  # noqa: E402


def une_fiche(numero, net, **postes):
    return {"fichier": "releve.xlsx", "nom": "Alice Durand", "numero": numero,
            "lignes": [{"code": "1000", "libelle": "Salaire mensuel", "montant": net - sum(postes.values())},
                       *({"code": c[1:], "libelle": c, "montant": v} for c, v in postes.items()), {"code": "6500", "libelle": "Net", "montant": net}]}


def annee(**mois):
    """annee(m1=[fiche], m3=[fiche, fiche])"""
    return [mois.get(f"m{m}", []) for m in range(1, 13)]


def verse(jour, montant, etiquette=None, sure=True, **suite):
    return {"date": datetime.fromisoformat(jour), "banque": "ZKB-CHF", "numero": "1", "montant": montant, "exercice": int(jour[:4]), "part_salaire": montant,
            "etiquettes": [(etiquette, sure)] if etiquette else [], **suite}


class TestRanger(unittest.TestCase):
    def cases(self, versements, douze=None, **suite):
        return {c["titre"]: c for c in paye.cases(2026, versements, douze, **suite)}

    def test_le_net_exact_du_meme_mois(self):
        c = self.cases([verse("2026-01-29", 5000.0)], annee(m1=[une_fiche(1, 5000.0)]))["janv"]
        self.assertEqual((c["paye"], c["net"], c["ecart"], c["courts"], c["long"]), (5000.0, 5000.0, 0.0, ["Salaire"], "Salaire"))

    def test_un_montant_un_peu_different_reste_a_son_mois(self):
        """Le versement de mars égale la fiche de janvier, déjà payée ou non : il reste en mars."""
        c = self.cases([verse("2026-03-26", 5000.0)], annee(m1=[une_fiche(1, 5000.0)], m3=[une_fiche(3, 4990.0)]))
        self.assertEqual((c["mars"]["ecart"], c["mars"]["courts"]), (10.0, ["Payé en plus"]))
        self.assertEqual((c["janv"]["ecart"], c["janv"]["courts"]), (-5000.0, ["Pas payé"]))

    def test_paye_en_retard_va_au_mois_de_la_fiche(self):
        c = self.cases([verse("2026-09-25", 5100.0), verse("2026-09-25", 3600.0)], annee(m6=[une_fiche(1, 5100.0, c1130=3000.0)], m7=[une_fiche(2, 3600.0, c1204=500.0)]))
        self.assertEqual(c["juin"]["courts"], ["Prime", "En retard"])
        self.assertEqual(c["juil"]["courts"], ["Bonus", "En retard"])
        self.assertIn("payé en retard, le 25.09.2026", c["juin"]["long"])
        self.assertEqual(paye.jours(c["juin"]), "25.09")
        self.assertIsNone(c["sept"]["paye"])

    def test_deux_versements_pour_une_fiche(self):
        c = self.cases([verse("2026-02-24", 4600.0, "Salaire février"), verse("2026-03-09", 640.0, "Salaire février")], annee(m2=[une_fiche(1, 5240.0)]))["févr"]
        self.assertEqual((c["paye"], c["ecart"], c["long"], paye.jours(c)), (5240.0, 0.0, "Salaire, en 2 versements", "24.02 / 09.03"))

    def test_deux_fiches_le_meme_mois(self):
        c = self.cases([verse("2026-04-27", 6050.0), verse("2026-06-29", 5700.0)], annee(m6=[une_fiche(638, 5700.0), une_fiche(742, 6050.0)]))
        self.assertEqual((c["juin n° 638"]["paye"], c["juin n° 742"]["paye"]), (5700.0, 6050.0))
        self.assertEqual(c["juin n° 742"]["courts"], ["En avance"])

    def test_sans_fiche_et_pas_paye(self):
        c = self.cases([verse("2026-05-26", 100.0)], annee(m1=[une_fiche(1, 50.0)]))
        self.assertEqual((c["mai"]["courts"], c["mai"]["ecart"], c["janv"]["courts"]), (["Pas de fiche"], 100.0, ["Pas payé"]))

    def test_sans_releve_de_banque_rien_n_est_dit_impaye(self):
        c = self.cases([], annee(m1=[une_fiche(1, 50.0)]), lus=False)["janv"]
        self.assertEqual((c["paye"], c["ecart"], c["courts"]), (None, None, ["Salaire"]))

    def test_une_autre_annee_a_part(self):
        c = self.cases([verse("2026-01-10", 70.0, exercice=2025) | {"exercice": 2025}], annee(m1=[une_fiche(1, 50.0)]))
        self.assertEqual((c["Autre année"]["paye"], c["Autre année"]["ecart"], c["janv"]["paye"]), (70.0, None, 0.0))

    def test_les_frais_hors_de_l_excel_de_paie(self):
        """L'Excel de paie ne donne que le salaire : les frais versés avec ne sont pas un écart. Une fiche d'Odoo les contient."""
        v = verse("2026-01-29", 5040.0) | {"part_salaire": 5000.0}
        c = self.cases([v], None, nets=[5000.0])["janv"]
        self.assertEqual((c["hors"], c["ecart"], c["courts"]), (40.0, 0.0, ["Frais"]))
        c = self.cases([v], annee(m1=[une_fiche(1, 5040.0, c6000=40.0)]))["janv"]
        self.assertEqual((c["hors"], c["ecart"], c["long"]), (0.0, 0.0, "Salaire, notes de frais 40.00"))

    def test_l_etiquette_de_travail_est_comparee_a_la_fiche(self):
        fiches = annee(m1=[une_fiche(1, 5000.0, c1204=500.0)], m2=[une_fiche(2, 5000.0)], m3=[une_fiche(3, 5000.0, c1204=500.0)])
        c = self.cases([verse("2026-01-29", 5000.0, "Salaire janvier"), verse("2026-02-26", 5000.0, "Bonus"), verse("2026-03-27", 5000.0)
                        | {"etiquettes": [("Salaire mars", False), ("Bonus", True)]}], fiches)
        self.assertEqual([c[m]["etiquettes"] for m in ("janv", "févr", "mars")], [["Salaire"], ["Bonus"], ["Salaire ?", "Bonus"]])
        self.assertEqual(c["janv"]["desaccords"], ["bonus de 500.00 dans la fiche, pas dans l'étiquette"])
        self.assertEqual(c["févr"]["desaccords"], ["étiquette « Bonus », la fiche n'en a pas"])
        self.assertEqual((c["janv"]["courts"], c["mars"]["courts"], c["mars"]["desaccords"]), (["Bonus", "À comparer"], ["Bonus"], []))
        self.assertIn("Bonus de 500.00 dans la fiche, pas dans l'étiquette", [x["valeurs"][0] for x in paye.detail(c["janv"])])

    def test_peu_de_lignes_et_des_colonnes_etroites(self):
        case = lambda *t: {"etiquettes": list(t)}  # noqa: E731
        self.assertEqual([paye.etiquette_courte(case(*t)) for t in ((), ("Salaire ?",), ("Salaire", "Bonus"), ("Salaire ?", "À préciser"), ("Salaire", "Correction février", "Allocations"))],
                         ["", "Salaire ?", "2 étiquettes", "À préciser", "3 étiquettes"])
        self.assertEqual(paye.explication_courte({"courts": ["Bonus", "Frais", "À comparer"]}), ["Bonus, frais", "À comparer"])
        self.assertEqual(paye.explication_courte({"courts": ["Bonus", "Frais", "Arriérés", "À comparer"]}), ["3 raisons", "À comparer"])

    def test_un_autre_mois_que_l_etiquette_est_dit(self):
        c = self.cases([verse("2026-01-29", 4000.0, "Salaire mars"), verse("2026-02-26", 5000.0, "Salaire mars")], annee(m2=[une_fiche(2, 5000.0)]))
        self.assertEqual((c["févr"]["etiquettes"], c["févr"]["desaccords"]), (["Salaire mars"], ["étiquette « Salaire mars », fiche de février"]))

    def test_le_detail_d_une_case(self):
        c = self.cases([verse("2026-01-29", 5040.0, propose=True)], annee(m1=[une_fiche(7, 5000.0, c6000=40.0)]))["janv"]
        textes = [x["valeurs"][0] for x in paye.detail(c)]
        self.assertEqual((textes[0], textes[1], textes[-2:]), ("ZKB-CHF, n° 1, nom proposé", "Payé par la banque", ["Fiche Odoo n° 7", "Écart"]))


class TestPage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(Path(tmp.name) / "travail")
        installation.creer_dossiers(config.RACINE)
        self.recus = Path(tmp.name)

    def vue(self):
        return salaires.contenus(2025)["paye"]["vue"]

    def test_le_nom_de_la_banque_suffit_et_le_total_est_celui_de_la_banque(self):
        """Des lignes « salary » pas encore classées comptent ; un nom inconnu reste montré à part."""
        deposer_releve(2025, [("Janvier", "Alice Durand", 1, fiche_du_releve())])
        banques_fictives.deposer(self.recus, (("2025-01-29", "Durand, Alice Marie", 4735.0, ""), ("2025-01-29", "", 100.0, "")), verifie=False,
                                 categorie=lambda _s: "Salaires & RH")
        lignes = {x["valeurs"][0]: x["valeurs"] for x in self.vue()["lignes"]}
        self.assertEqual(lignes["Alice Durand"][1:4], [4735.0, 4735.0, 0.0])
        self.assertEqual(lignes[paye.SANS_NOM][1], 100.0)

    def test_deux_personnes_au_meme_nom_de_famille(self):
        """« Durand » seul ne dit pas laquelle : le versement n'est donné à aucune des deux."""
        deposer_releve(2025, [("Janvier", "Alice Durand", 1, fiche_du_releve()), ("Janvier", "Zoé Durand", 2, fiche_du_releve())])
        banques_fictives.deposer(self.recus, (("2025-01-29", "Durand", 4735.0, "Salaire"),), verifie=False)
        self.assertEqual([x["valeurs"][1] for x in self.vue()["lignes"] if x["valeurs"][0] == paye.SANS_NOM], [4735.0])

    def test_sortir_le_document(self):
        deposer_releve(2025, [("Janvier", "Alice Durand", 1, fiche_du_releve())])
        banques_fictives.deposer(self.recus, (("2025-01-29", "Alice Durand", 4745.0, "Salaire - Durand"),), verifie=False)
        wb = openpyxl.load_workbook(salaires.exporter_paye(2025))
        self.assertEqual(wb.sheetnames, ["Payé 2025", "Par mois", "Versements"])
        ligne = [c.value for c in wb["Par mois"][5]]
        self.assertEqual((ligne[3], ligne[6], ligne[8], ligne[9]), (4745.0, 4735.0, 10.0, "Salaire, 10.00 payé en plus que la fiche"))
        self.assertIn("pas encore vérifiée", wb["Payé 2025"]["A2"].value)

    def test_une_etiquette_changee_dans_travail_change_la_page(self):
        deposer_releve(2025, [("Janvier", "Alice Durand", 1, fiche_du_releve())])
        [numero] = banques_fictives.deposer(self.recus, (("2025-01-29", "Alice Durand", 4735.0, "Salaire - Durand"),), verifie=False)
        case = lambda: next(x for x in self.vue()["cases"]["Alice Durand"] if x["mois"] == 1)  # noqa: E731
        self.assertEqual(case()["desaccords"], [])
        banques_fictives.corriger([(numero, "note", "Étiquettes : Salaire janvier, Bonus")])
        self.assertEqual((case()["etiquettes"], case()["desaccords"]), (["Salaire", "Bonus"], ["étiquette « Bonus », la fiche n'en a pas"]))

    def test_tout_ce_qui_est_montre_est_verifie(self):
        """Une fiche ou un versement qui change se voit dans la comparaison avec la copie vérifiée."""
        deposer_releve(2025, [("Janvier", "Alice Durand", 1, fiche_du_releve())])
        avant = copie.valeurs(salaires.contenus(2025)["paye"])
        deposer_releve(2025, [("Janvier", "Alice Durand", 1, fiche_du_releve(brut=5010.0, avs=-275.0))])   # même net
        self.assertNotEqual(copie.valeurs(salaires.contenus(2025)["paye"]), avant)


if __name__ == "__main__":
    unittest.main()
