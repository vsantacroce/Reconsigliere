"""Tests du relevé bancaire verrouillé mois par mois. Toutes les données sont fictives."""

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import releves_fictifs as rf  # noqa: E402
from reconsigliere import chaine, config, installation, verification  # noqa: E402
from reconsigliere.banques import copie, officiel, releve, travail  # noqa: E402

COMPTE = "BCV-CHF"
# (date, libellé, débit, crédit, solde), du plus récent au plus ancien. Rien en mars.
LIGNES = [("2026-05-04", "Debit salary", 5, None, 60), ("2026-04-30", "Frais", 5, None, 65), ("2026-04-02", "Debit salary", 10, None, 70),
          ("2026-02-10", "Entrée", None, 30, 80), ("2026-01-15", "Loyer", 50, None, 50)]
JOUR = date(2026, 5, 20)


class Base(unittest.TestCase):
    def setUp(self):
        self.addCleanup(config.definir_racine, config.RACINE)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.recus = Path(tmp.name) / "recus"
        self.recus.mkdir()
        config.definir_racine(Path(tmp.name) / "travail")
        installation.creer_dossiers(config.RACINE)

    def ajouter(self, lignes=None, nom="a.xlsx", compte=COMPTE):
        return officiel.importer(rf.debit_credit(self.recus / nom, LIGNES if lignes is None else lignes, []), compte)

    def etats(self, annee=2026, jour=JOUR):
        return [m["etat"] for m in releve.mois(COMPTE, annee, jour)]

    def verrouiller(self, jusqua, annee=2026, jour=JOUR):
        releve.verrouiller(COMPTE, annee, jusqua, releve.mois(COMPTE, annee, jour), jour)


class TestMois(Base):
    def test_soldes_et_etats(self):
        self.ajouter()
        m = releve.mois(COMPTE, 2026, JOUR)
        self.assertEqual([(x["solde_debut"], x["entrees"], x["sorties"], x["solde_fin"], len(x["ecritures"])) for x in m[:5]],
                         [(100, 0, -50, 50, 1), (50, 30, 0, 80, 1), (80, 0, 0, 80, 0), (80, 0, -15, 65, 2), (65, 0, -5, 60, 1)])
        self.assertEqual(self.etats(), [releve.COMPLET] * 4 + [releve.EN_COURS] + [releve.A_VENIR] * 7)
        self.assertEqual(releve.dernier_complet(m), 4)

    def test_fin_non_prouvee_une_fois_le_mois_passe(self):
        self.ajouter()
        self.assertEqual(self.etats(jour=date(2026, 6, 2))[3:6], [releve.COMPLET, releve.NON_PROUVE, releve.EN_COURS])

    def test_decembre_prouve_par_l_annee_suivante(self):
        self.ajouter([("2026-01-05", "B", 10, None, 80), ("2025-12-30", "A", 10, None, 90)])
        self.assertEqual(self.etats(2025), [releve.COMPLET] * 12)

    def test_solde_different_d_une_annee_a_l_autre(self):
        self.ajouter([("2026-02-05", "B", 10, None, 70), ("2025-12-30", "A", 10, None, 90)])
        self.assertEqual(self.etats(2025)[11], releve.MANQUE)
        self.assertEqual(self.etats()[:2], [releve.MANQUE, releve.NON_PROUVE])

    def test_ecriture_manquante(self):
        self.ajouter([x for x in LIGNES if x[0] != "2026-02-10"])
        self.assertEqual(self.etats()[:4], [releve.COMPLET] * 3 + [releve.MANQUE])
        self.assertIn("02.04.2026", releve.mois(COMPTE, 2026, JOUR)[3]["alertes"][0])
        self.assertEqual(releve.dernier_complet(releve.mois(COMPTE, 2026, JOUR)), 3)

    def test_soldes_absents_rien_n_est_prouve(self):
        self.ajouter([(*x[:4], None) for x in LIGNES])
        self.assertNotIn(releve.COMPLET, self.etats())


class TestVerrou(Base):
    def test_verrouille_tous_les_mois_d_avant(self):
        self.ajouter()
        self.verrouiller(3)
        verts = [verification.etat(releve.page(COMPTE, 2026, m)).verifiee for m in range(1, 13)]
        self.assertEqual(verts, [True] * 3 + [False] * 9)
        self.verrouiller(4)
        self.assertEqual(len(verification.journal(releve.page(COMPTE, 2026, 1))[0]), 1)
        verification.revoquer(releve.page(COMPTE, 2026, 2))
        self.assertEqual([x["verrouille"] is not None for x in releve.mois(COMPTE, 2026, JOUR)[:4]], [True, False, True, True])

    def test_mois_en_cours_ou_faux_refuse_sans_rien_verrouiller(self):
        self.ajouter()
        with self.assertRaises(releve.VerrouImpossible):
            self.verrouiller(5)
        self.assertEqual(verification.pages(releve.ONGLET), [])
        self.verrouiller(5, jour=date(2026, 6, 2))   # le mois est passé : V juge

    def test_liste_modifiee_hors_du_programme_refuse(self):
        self.ajouter()
        f = officiel.dossier(COMPTE, 2026) / "officiel.csv"
        f.write_bytes(f.read_bytes().replace(b"Loyer", b"Autre"))
        with self.assertRaises(releve.VerrouImpossible):
            self.verrouiller(1)

    def test_seul_ce_qui_est_affiche_est_verrouille(self):
        self.ajouter(LIGNES[1:])
        vus = releve.mois(COMPTE, 2026, JOUR)
        self.ajouter()
        with self.assertRaises(releve.VerrouImpossible):
            releve.verrouiller(COMPTE, 2026, 4, [{**x, "sorties": 0} for x in vus], JOUR)


class TestNouveauReleve(Base):
    def test_la_suite_s_ajoute(self):
        self.ajouter()
        self.verrouiller(4)
        self.ajouter([("2026-06-01", "Suite", 10, None, 50), *LIGNES], "b.xlsx")
        m = releve.mois(COMPTE, 2026, date(2026, 6, 20))
        self.assertEqual([x["etat"] for x in m[3:6]], [releve.COMPLET, releve.COMPLET, releve.EN_COURS])
        self.assertTrue(all(x["verrouille"] and not x["a_revoir"] for x in m[:4]))

    def test_ecriture_en_plus_dans_un_mois_verrouille(self):
        self.ajouter(LIGNES[1:])
        self.verrouiller(3)
        verification.verifier(releve.page(COMPTE, 2026, 4), releve.contenu(releve.mois(COMPTE, 2026, JOUR)[3]))
        avant = (officiel.dossier(COMPTE, 2026) / "officiel.csv").read_bytes()
        with self.assertRaises(officiel.RelevesDifferents) as e:
            self.ajouter([("2026-04-30", "Oubliée", 1, None, 64)], "b.xlsx")
        self.assertIn("Avril 2026 est verrouillé", str(e.exception))
        self.assertIn("Oubliée", str(e.exception))
        self.assertEqual((officiel.dossier(COMPTE, 2026) / "officiel.csv").read_bytes(), avant)

    def test_noms_ajoutes_au_travail_pas_au_mois_verrouille(self):
        self.ajouter()
        self.verrouiller(4)
        self.ajouter([(*x[:1], x[1].replace("salary", "salary: Alice Exemple"), *x[2:]) for x in LIGNES], "b.xlsx")
        m = releve.mois(COMPTE, 2026, JOUR)
        self.assertEqual((m[3]["ecritures"][0]["libelle"], m[3]["a_revoir"]), ("Debit salary", False))
        self.assertEqual(m[4]["ecritures"][0]["libelle"], "Debit salary: Alice Exemple")
        self.assertIn("Debit salary: Alice Exemple", [l["libelle"] for l in travail.construire(COMPTE, 2026)["lignes"] if l["date"] == "2026-04-02"])


class TestChaine(Base):
    def test_le_travail_attend_les_douze_mois_de_son_compte(self):
        self.ajouter([("2026-01-05", "B", 10, None, 80), *[("2025-12-30", "A", 10, None, 90)]])
        nom = officiel.page(COMPTE, 2025)
        self.assertEqual(chaine.Chaine().etat_page(nom).statut, chaine.ATTEND)
        self.verrouiller(11, 2025)
        self.assertEqual(chaine.a_verifier_avant(nom), ["Banques : Relevé bancaire BCV-CHF, décembre"])
        officiel.importer(rf.zkb(self.recus / "zkb.csv"))   # un autre compte ne compte pas
        self.verrouiller(12, 2025)
        self.assertEqual(chaine.a_verifier_avant(nom), [])
        verification.verifier(nom, copie.relire(COMPTE, 2025))
        self.assertEqual(chaine.Chaine().etat_page(nom).statut, chaine.VERIFIEE)
        verification.revoquer(releve.page(COMPTE, 2025, 3))
        self.assertEqual(chaine.Chaine().etat_page(nom).statut, chaine.A_REVOIR)

    def test_liste_disparue(self):
        self.ajouter()
        self.verrouiller(1)
        (officiel.dossier(COMPTE, 2026) / "officiel.csv").unlink()
        self.assertEqual(chaine.Chaine().etat("releve_bancaire", 2026).statut, chaine.A_REVOIR)
        self.assertEqual(releve.mois(COMPTE, 2026, JOUR)[0]["solde_fin"], 50)


class TestLibelleCorrige(Base):
    def test_le_libelle_de_la_banque_reste(self):
        from reconsigliere.banques import journal
        self.ajouter()
        journal.ecrire(COMPTE, 2026, [{"numero": "1", "champ": "libelle_corrige", "ancienne": "", "nouvelle": "Loyer du bureau", "etat": "validé",
                                       "motif": "dicté"}], "V", "")
        l = travail.construire(COMPTE, 2026)["lignes"][0]
        self.assertEqual((l["libelle"], l["libelle_corrige"]), ("Loyer", "Loyer du bureau"))
        self.assertEqual(releve.mois(COMPTE, 2026, JOUR)[0]["ecritures"][0]["libelle"], "Loyer")


if __name__ == "__main__":
    unittest.main()
