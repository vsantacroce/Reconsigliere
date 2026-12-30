"""Tests de la LPP mois par mois et de ses verrous (données fictives)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402,F401

from reconsigliere import assurances, chaine, config, installation, lpp, presence, verification  # noqa: E402

A, B = "Durand Alice", "Élodie Martin"
PAGE = assurances.page("lpp", 2026)


def valeurs(a, b=(50.0, 60.0)):
    return {**dict(zip(assurances.codes_lpp(A), a)), **dict(zip(assurances.codes_lpp(B), b))}


class TestDouzeMois(unittest.TestCase):
    def test_les_mois_pareils_donnent_le_montant_sans_difference(self):
        r = lpp.resumer([(100.0, 110.0)] * 12)
        self.assertEqual((r.sal, r.emp, r.differe, len(r.connus)), (100.0, 110.0, False, 12))

    def test_des_mois_differents_donnent_le_plus_recent(self):
        r = lpp.resumer([(100.0, 110.0)] * 3 + [(120.0, 130.0)] * 9)
        self.assertEqual((r.sal, r.emp, r.differe), (120.0, 130.0, True))

    def test_un_mois_vide_n_est_ni_zero_ni_une_difference(self):
        r = lpp.resumer([(100.0, 110.0)] * 6 + [(None, None)] * 5 + [(100.0, None)])
        self.assertEqual((r.sal, r.differe, lpp.periode(r.connus)), (100.0, False, "janvier à juin"))
        self.assertIsNone(lpp.resumer([(None, None)] * 12).sal)

    def test_poser_change_un_seul_mois(self):
        code = assurances.codes_lpp(A)[0]
        series = lpp.poser([{"des": 1, "textes": {code: "100"}}], 4, {code: "120"})
        self.assertEqual([(p["des"], p["textes"][code]) for p in series], [(1, "100"), (4, "120"), (5, "100")])
        self.assertEqual(lpp.poser(series, 4, {code: "100"}), [{"des": 1, "textes": {code: "100"}}])

    def test_les_series_coupees_autrement_sont_pareilles(self):
        x = {"a": "1"}
        self.assertTrue(lpp.pareilles([{"des": 1, "textes": x}], [{"des": 1, "textes": x}, {"des": 5, "textes": x}]))
        self.assertFalse(lpp.pareilles([], [{"des": 1, "textes": x}]))


class TestVerrous(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(Path(dossier.name).resolve() / "R")
        installation.creer_dossiers(config.RACINE)
        p = mock.patch.object(presence, "nom_pc", return_value="PC1")
        p.start()
        self.addCleanup(p.stop)
        self.enregistrer([(1, valeurs((100.0, 110.0)))])

    def enregistrer(self, series):
        assurances.enregistrer("lpp", 2026, [{"des": d, "valeurs": v} for d, v in series])

    def ecrire_dehors(self, v):
        f = assurances.chemin("lpp", 2026)
        contenu = json.loads(f.read_text(encoding="utf-8"))
        contenu["periodes"] = [{"des": 1, "valeurs": v}]
        f.write_text(json.dumps(contenu), encoding="utf-8")

    def statut(self, page=PAGE):
        return chaine.Chaine().etat_page(page).statut

    def test_un_mois_verrouille_ne_change_plus_les_autres_oui(self):
        lpp.verrouiller(2026, A, [3])
        avec = lambda m, x: [(1, valeurs((100.0, 110.0))), (m, valeurs((x, 110.0))), (m + 1, valeurs((100.0, 110.0)))]  # noqa: E731
        with self.assertRaises(verification.PageVerrouillee) as e:
            self.enregistrer(avec(3, 120.0))
        self.assertIn("Durand Alice, mars 2026 : ce mois est verrouillé", str(e.exception))
        self.enregistrer(avec(5, 120.0))
        verification.revoquer(lpp.page(A, 2026, 3))
        self.enregistrer(avec(3, 120.0))

    def test_un_employe_avec_un_mois_verrouille_ne_peut_pas_etre_retire(self):
        lpp.verrouiller(2026, A, [3])
        with self.assertRaises(verification.PageVerrouillee):
            self.enregistrer([(1, dict(zip(assurances.codes_lpp(B), (50.0, 60.0))))])

    def test_annuler_ne_touche_pas_un_mois_verrouille(self):
        avant = assurances.brutes(2026)
        self.enregistrer([(1, valeurs((120.0, 110.0)))])
        apres = assurances.brutes(2026)
        lpp.verrouiller(2026, A, [3])
        with self.assertRaises(verification.PageVerrouillee):
            assurances.remettre(2026, {"lpp": avant["lpp"]}, {"lpp": apres["lpp"]})

    def test_un_mois_vide_ne_se_verrouille_pas_et_rien_n_est_verrouille(self):
        self.enregistrer([(1, valeurs((100.0, 110.0))), (7, valeurs((None, None)))])
        with self.assertRaises(assurances.SaisieInvalide):
            lpp.verrouiller(2026, A, [6, 7])
        self.assertEqual(lpp.verrous(2026), {})

    def test_l_annee_est_verifiee_quand_chaque_mois_l_est(self):
        lpp.verrouiller(2026, A, list(range(1, 13)))
        self.assertEqual((self.statut(), lpp.avancement(2026)), (chaine.A_VERIFIER, (12, 24, False)))
        lpp.verrouiller(2026, B, list(range(1, 13)))
        self.assertEqual(self.statut(), chaine.VERIFIEE)
        verification.revoquer(lpp.page(B, 2026, 5))
        self.assertEqual(self.statut(), chaine.A_VERIFIER)

    def test_un_mois_change_dehors_est_a_revoir_et_la_copie_passe_plus_loin(self):
        lpp.verrouiller(2026, A, [3])
        self.ecrire_dehors(valeurs((999.0, 110.0)))
        self.assertEqual((self.statut(), self.statut(lpp.page(A, 2026, 3)), self.statut(lpp.page(A, 2026, 4))),
                         (chaine.A_REVOIR, chaine.A_REVOIR, chaine.VIDE))
        code, tenu = assurances.codes_lpp(A)[0], assurances.du_jour(2026)["lpp"]
        self.assertEqual([assurances.valeurs_du_mois(tenu, m)[code] for m in (2, 3, 4)], [999.0, 100.0, 999.0])

    def test_un_nouveau_pdf_ne_touche_pas_les_mois_verrouilles(self):
        import pdf_fictif
        lpp.verrouiller(2026, A, [3])
        assurances.garder_pdf("lpp", 2026, pdf_fictif.ecrire_pdf(config.RACINE / "t3.pdf", [["Facture"]]))
        self.assertEqual(self.statut(lpp.page(A, 2026, 3)), chaine.VERIFIEE)

    def test_ce_qui_manque_tient_en_peu_de_mots(self):
        self.enregistrer([(1, valeurs((100.0, 110.0))), (6, valeurs((None, 110.0))), (7, valeurs((None, None), (None, None)))])
        self.assertEqual(lpp.manquants(assurances.lire("lpp", 2026)), ["juillet à décembre", A])


if __name__ == "__main__":
    unittest.main()
