"""Tests du contrôle entre les contrats et la fiche du canton (données fictives)."""

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from employes_fictifs import ajouter, contrat  # noqa: E402
from reconsigliere import chaine, config, controle_canton, copies, employes, impot_source, installation, verification  # noqa: E402

V = None
FINI = date(2027, 1, 5)


def ligne(nom, salaires, bonus=None):
    """Un employé de la fiche du canton. `bonus` : {mois : montant}."""
    return {"nom": nom, "PBI": salaires, "PNR": [(bonus or {}).get(m) for m in range(1, 13)], **{r: [V] * 12 for r in ("IS", "Barème", "Cor")}, "annee": {}}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        racine = Path(tmp.name).resolve() / "Reconsigliere"
        installation.creer_dossiers(racine)
        config.definir_racine(racine)

    def canton(self, *lignes):
        impot_source.ecrire(2026, list(lignes))

    def controle(self, jour=FINI):
        return controle_canton.contenu(2026, jour)

    def cases(self, i=0, jour=FINI):
        x = self.controle(jour)["employes"][i]
        return [x[c] for c in ("salaire", "bonus", "debut", "fin")]


class TestControle(Base):
    def test_tout_est_egal(self):
        self.canton(ligne("Employé A", [5000] * 12, {11: 1000}))
        ajouter("Employe A", 2026, contrat("2025-01-01"), primes=[("2026-11", 1000)])
        self.assertEqual(self.cases(), ["égal"] * 4)
        self.assertEqual((self.controle()["employes"][0]["details"], controle_canton.ecarts(self.controle())), ([], []))

    def test_salaire_different_avec_ses_mois(self):
        self.canton(ligne("Employé A", [5000] * 5 + [4000] * 2 + [5000] * 5))
        ajouter("Employé A", 2026, contrat("2025-01-01"))
        self.assertEqual(self.cases(), ["différent", "", "égal", "égal"])
        self.assertEqual(self.controle()["employes"][0]["details"],
                         [["juin", "Salaire", 5000.0, 4000.0, -1000.0], ["juil.", "Salaire", 5000.0, 4000.0, -1000.0]])
        self.assertEqual(controle_canton.ecarts(self.controle()), ["l'écart entre l'impôt à la source et le contrat (Employé A, salaire)"])

    def test_un_mois_corrige_ensuite_est_egal_mais_se_lit_dans_le_detail(self):
        self.canton(ligne("Employé A", [5000] * 5 + [4000, 6000] + [5000] * 5))
        ajouter("Employé A", 2026, contrat("2025-01-01"))
        self.assertEqual(self.cases()[0], "égal")
        self.assertEqual([d[0] for d in self.controle()["employes"][0]["details"]], ["juin", "juil."])

    def test_bonus_du_canton_sans_prime_notee_et_l_inverse(self):
        self.canton(ligne("Employé A", [5000] * 12, {6: 5000}), ligne("Employé B", [5000] * 12))
        ajouter("Employé A", 2026, contrat("2025-01-01"))
        ajouter("Employé B", 2026, contrat("2025-01-01"), primes=[("2026-11", 700)])
        self.assertEqual((self.cases(0)[1], self.cases(1)[1]), ("différent", "différent"))
        self.assertEqual([x["details"] for x in self.controle()["employes"]],
                         [[["juin", "Bonus", 0.0, 5000.0, 5000.0]], [["nov.", "Bonus", 700.0, 0.0, -700.0]]])

    def test_debut_et_fin_en_mois(self):
        self.canton(ligne("Employé A", [V] * 2 + [5000] * 6 + [V] * 4))
        ajouter("Employé A", 2026, contrat("2026-03-01", fin="2026-06-30"))
        self.assertEqual(self.cases()[2:], ["égal", "différent"])
        self.assertIn(["", "Fin", "juin", "août", None], self.controle()["employes"][0]["details"])

    def test_zero_apres_un_depart_ne_change_pas_la_fin(self):
        self.canton(ligne("Employé A", [5000] * 6 + [0] * 6))
        ajouter("Employé A", 2026, contrat("2026-01-01", fin="2026-06-30"))
        self.assertEqual(self.cases(), ["égal", "", "égal", "égal"])

    def test_zero_au_milieu_reste_un_ecart_de_salaire(self):
        self.canton(ligne("Employé A", [5000] * 3 + [0, 0] + [5000] * 7))
        ajouter("Employé A", 2026, contrat("2026-01-01"))
        self.assertEqual(self.cases(), ["différent", "", "égal", "égal"])

    def test_un_bonus_apres_le_depart_ne_change_pas_la_fin(self):
        self.canton(ligne("Employé A", [5000] * 6 + [V] * 6, {8: 300}))
        ajouter("Employé A", 2026, contrat("2026-01-01", fin="2026-06-30"))
        self.assertEqual(self.cases(), ["égal", "différent", "égal", "égal"])

    def test_une_personne_d_un_seul_cote(self):
        self.canton(ligne("Employé A", [5000] * 12), ligne("Employé B", [5000] * 12), ligne("Employé E (inactif)", [V] * 12))
        ajouter("Employé B", 2026, contrat("2026-01-01"), impot=())
        ajouter("Employé C", 2026, contrat("2026-01-01"))
        ajouter("Employé D", 2026, contrat("2026-01-01"), impot=())
        ajouter("Employé E", 2026, contrat("2026-01-01"), impot=())
        self.assertEqual([(x["nom"], x["salaire"]) for x in self.controle()["employes"]],
                         [("Employé A", "pas de contrat"), ("Employé B", "pas soumis"), ("Employé C", "pas au canton")])
        self.assertEqual(self.cases(2), ["pas au canton", "", "", ""])
        self.assertEqual(len(controle_canton.ecarts(self.controle())), 3)

    def test_annee_en_cours_s_arrete_au_dernier_mois_du_canton(self):
        self.canton(ligne("Employé A", [5000] * 4 + [V] * 8))
        ajouter("Employé A", 2026, contrat("2025-01-01"))
        ajouter("Employé B", 2026, contrat("2026-09-01"))   # commence après : rien à comparer
        self.assertEqual(len(self.controle(date(2026, 5, 2))["employes"]), 1)
        self.assertEqual(self.cases(0, date(2026, 5, 2)), ["égal", "", "égal", "égal"])

    def test_sans_tableau(self):
        ajouter("Employé A", 2026, contrat("2025-01-01"))
        self.assertIsNone(self.controle())
        self.assertEqual(chaine._ecarts_controle(2026), [])

    def test_fichier_illisible(self):
        impot_source.chemin(2026).write_bytes(b"abime")
        self.assertEqual(chaine._ecarts_controle(2026), [])   # la page de l'impôt le dit déjà

    def test_les_copies_verifiees_sont_comparees(self):
        self.canton(ligne("Employé A", [5000] * 12))
        ajouter("Employé A", 2026, contrat("2025-01-01"))
        verification.verifier(impot_source.page(2026), impot_source.contenu(2026))
        impot_source._enregistrer(impot_source._classeur([ligne("Employé A", [1] * 12)]), impot_source.chemin(2026))
        self.assertEqual(self.cases()[0], "égal")


class TestChaine(Base):
    def test_ce_qui_bloque(self):
        self.canton(ligne("Employé A", [4000] * 12))
        cle = ajouter("Employé A", 2026, contrat("2025-01-01"))
        page, ecart = controle_canton.page(2026), "l'écart entre l'impôt à la source et le contrat (Employé A, salaire)"
        self.assertEqual(chaine.a_verifier_avant(page), ["Salaires 3. Impôt à la source", ecart])
        verification.verifier(impot_source.page(2026), impot_source.contenu(2026))
        self.assertEqual(chaine.a_verifier_avant(page), [ecart])
        self.assertIn(ecart, chaine.a_verifier_avant("salaires/calcul/2026"))
        verification.revoquer(employes.page(cle, 2026))
        employes.enregistrer(cle, 2026, {**employes.lignes_de(employes.lire(cle), 2026), "contrats": [contrat("2025-01-01", 48000)]})
        self.assertEqual(chaine.a_verifier_avant(page), ["Données de l'employé"])
        avant_calcul = chaine.a_verifier_avant("salaires/calcul/2026")
        self.assertFalse([x for x in avant_calcul if "écart" in x or "Contrôle canton" in x], avant_calcul)   # sans attendre ce cadenas

    def test_verifiee_puis_a_revoir(self):
        self.canton(ligne("Employé A", [5000] * 12))
        cle = ajouter("Employé A", 2026, contrat("2025-01-01"))
        verification.verifier(impot_source.page(2026), impot_source.contenu(2026))
        verification.verifier(controle_canton.page(2026), controle_canton.contenu(2026))
        self.assertEqual(chaine.Chaine().etat("controle_canton", 2026).statut, chaine.VERIFIEE)
        verification.revoquer(employes.page(cle, 2026))
        self.assertEqual(chaine.Chaine().etat("controle_canton", 2026).statut, chaine.A_REVOIR)

    def test_place_dans_la_ligne_du_bas(self):
        self.assertEqual(chaine.etapes("controle_canton"), [["impot_source", "employes"], ["controle_canton"], ["salaires/calcul"]])
        self.assertIn("controle_canton", [c for etape in chaine.etapes("salaires/calcul") for c in etape])

    def test_les_montants_sont_dans_la_copie(self):
        self.canton(ligne("Employé A", [5000] * 12))
        ajouter("Employé A", 2026, contrat("2025-01-01"))
        lues = copies.valeurs(self.controle()["tableaux"])
        self.assertEqual((lues["Contrôle, Employé A, Salaire du contrat"], lues["Contrôle, Employé A, Salaire du canton"]), (60000.0, 60000.0))


if __name__ == "__main__":
    unittest.main()
