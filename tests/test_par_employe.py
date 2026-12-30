"""Tests des versements réunis par employé. Toutes les données sont fictives."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

from reconsigliere.banques import par_employe  # noqa: E402


def l(numero, montant, contrepartie="", sous="", employe="", categorie="Salaires & RH", libelle="Debit salary", parent="", compte=True, date="2025-03-25"):
    return {"numero": numero, "parent": parent, "montant": montant, "libelle": libelle, "contrepartie": contrepartie, "categorie": categorie,
            "sous_categorie": sous, "employe": employe, "etats": {"employe": "validé" if employe else "", "note": "", "periode": ""}, "compte": compte, "date": date, "libelle_corrige": "", "note": "", "reference": "", "periode": ""}


def contenu(devise, *lignes):
    return {"officiel": {"devise": devise}, "lignes": list(lignes)}


class TestParEmploye(unittest.TestCase):
    def groupes(self, **comptes):
        return {g["nom"]: g for g in par_employe.grouper({c.replace("_", "-"): x for c, x in comptes.items()})}

    def test_une_personne_ecrite_de_plusieurs_facons(self):
        g = self.groupes(ZKB_CHF=contenu("CHF", l("1", -100, "Alice Exemplaire, Rue Fictive 1, 1000 Lausanne", "Salaire - Exemplaire"),
                                         l("2", -50, "ALICE EXEMPLAIRE, Rue Neuve 2", categorie=""),
                                         l("3", -25, "Alice Exemplairexx, Rue Neuve 2", categorie=""),
                                         l("4", -10, "Exempla, Alice", categorie="")),
                         BCV_CHF=contenu("CHF", l("1", -5, sous="Salaire - Exemplaire", libelle="Remboursement")))
        self.assertEqual(list(g), ["Exemplaire"])
        self.assertEqual((len(g["Exemplaire"]["lignes"]), g["Exemplaire"]["totaux"]), (5, {"CHF": 190.0}))
        self.assertEqual({x["banque"] for x in g["Exemplaire"]["lignes"]}, {"ZKB-CHF", "BCV-CHF"})

    def test_dans_le_doute_les_noms_restent_separes(self):
        g = self.groupes(ZKB_CHF=contenu("CHF", l("1", -1, sous="Salaire - Martin"), l("2", -2, "Bob Martinez, Rue Fictive", categorie=""),
                                         l("3", -3, "Martin Dupont, Rue Fictive", categorie=""), l("4", -4, sous="Salaire - Dupont")))
        self.assertEqual({n: x["totaux"]["CHF"] for n, x in g.items()}, {"Martin": 1, "Bob Martinez": 2, "Martin Dupont": 3, "Dupont": 4})

    def test_nom_inconnu_jusqu_a_la_virgule_et_adresses_differentes(self):
        g = self.groupes(ZKB_CHF=contenu("CHF", l("1", -1, "Carla Modele, Rue A 1", categorie=""), l("2", -2, "carla  modele, Rue B 2", categorie="")))
        self.assertEqual([(n, x["totaux"]) for n, x in g.items()], [("Carla Modele", {"CHF": 3})])

    def test_le_nom_de_la_banque_reste_entier_sans_l_adresse(self):
        g = self.groupes(ZKB_CHF=contenu("CHF", l("1", -1, "Modele, Carla Fictive, Rue A 1, 1000 Lausanne", categorie=""),
                                         l("2", -2, "Modele, Chemin B 2, 1000 Lausanne", categorie="")))
        self.assertEqual({n: x["totaux"]["CHF"] for n, x in g.items()}, {"Modele, Carla Fictive": 1, "Modele": 2})

    def test_chaque_versement_dit_d_ou_vient_son_nom(self):
        propose = {**l("4", -4, employe="Exemplaire", categorie=""), "etats": {"employe": "proposé", "note": "", "periode": ""}}
        c = contenu("CHF", l("1", -1, sous="Salaire - Exemplaire"), l("2", -2, "Alice Exemplaire, Rue A 1", categorie=""),
                    l("3", -3, "Alice Exemplairexx, Rue A 1", categorie=""), propose, l("5", -5, "Bob Fictif, Rue B", categorie=""),
                    l("6", -6, categorie=""))
        c["historique"] = [{"numero": "4", "champ": "employe", "resultat": "appliqué", "motif": "même montant qu'en avril"},
                           {"numero": "4", "champ": "employe", "resultat": "refusé", "motif": "autre"}]
        lignes = {x["numero"]: x for g in par_employe.grouper({"ZKB-CHF": c}) for x in g["lignes"]}
        self.assertEqual({n: x["origine"] for n, x in lignes.items()},
                         {"1": "donné", "2": "rapproché", "3": "rapproché", "4": "proposé", "5": "banque", "6": ""})
        self.assertEqual((lignes["4"]["raison"], lignes["1"]["raison"]), ("même montant qu'en avril", ""))

    def test_nom_ecrit_en_entier_par_la_banque_n_est_pas_rapproche(self):
        c = contenu("CHF", l("1", -1, employe="Bob Fictif"), l("2", -2, "BOB Fictif, Rue B 1", categorie=""))
        self.assertEqual([x["origine"] for g in par_employe.grouper({"ZKB-CHF": c}) for x in g["lignes"]], ["donné", "banque"])

    def test_un_pret_ne_passe_pas_pour_un_salaire(self):
        self.assertEqual([par_employe.nature(x) for x in (l("1", -1, sous="Salaire - Exemplaire"), l("2", -1, sous="Prêt / Avance"),
                                                          l("3", -1), l("4", -1, categorie=""))],
                         ["Salaire", "Prêt / Avance", "Salaires & RH", "à classer"])

    def test_sans_nom_a_la_fin_et_rien_ne_manque(self):
        lignes = [l("1", -1, categorie=""), l("2", -90, compte=False, libelle="Debit salary (2)", categorie=""),
                  l("2.1", -50, "Zoé Modele, Rue A", parent="2", categorie="", libelle="Zoé"), l("2.2", -40, parent="2", categorie="", libelle="?"),
                  l("3", -7, "Loyer Exemple SA", categorie="Loyer & Locaux")]
        g = self.groupes(ZKB_CHF=contenu("CHF", *lignes))
        self.assertEqual(list(g), ["Zoé Modele", par_employe.SANS_NOM])
        self.assertEqual(sum(x["totaux"]["CHF"] for x in g.values()), 91)

    def test_les_monnaies_ne_sont_jamais_additionnees(self):
        g = self.groupes(REV_EUR=contenu("EUR", l("1", -10, employe="Exemplaire")), ZKB_CHF=contenu("CHF", l("1", -20, employe="Exemplaire")))
        self.assertEqual(g["Exemplaire"]["totaux"], {"CHF": 20, "EUR": 10})


if __name__ == "__main__":
    unittest.main()
