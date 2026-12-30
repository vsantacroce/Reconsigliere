"""La télécommande, sans fenêtre : ce qui est accepté, refusé, répondu et noté. python -m unittest discover -s tests"""

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

from reconsigliere import config, telecommande  # noqa: E402

MAINTENANT = datetime(2026, 12, 30, 14, 5).astimezone()


class Cas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(Path(tmp.name).resolve())
        telecommande.preparer()
        self.d = config.RACINE / "telecommande"

    def deposer(self, ident="d-0001", il_y_a=0, **suite):
        demande = {"id": ident, "pc": "PC1", "le": (MAINTENANT - timedelta(seconds=il_y_a)).isoformat(), "action": "lire", **suite}
        (self.d / "demandes" / f"{ident}.json").write_text(json.dumps(demande), encoding="utf-8")
        return demande

    def a_faire(self):
        return [x["id"] for x in telecommande.a_faire("PC1", MAINTENANT)]

    def reponse(self, ident="d-0001"):
        f = self.d / "reponses" / f"{ident}.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


class Demandes(Cas):
    def test_dans_l_ordre_et_pour_ce_pc_seulement(self):
        self.deposer("d-0001", 5)
        self.deposer("d-0002", 20)
        self.deposer("d-0003", 1, pc="PC2")
        self.assertEqual(self.a_faire(), ["d-0002", "d-0001"])
        self.assertIsNone(self.reponse("d-0003"))
        self.assertTrue((self.d / "demandes" / "d-0003.json").exists())

    def test_une_demande_trop_vieille_ou_dans_le_futur_est_refusee(self):
        self.deposer("d-0001", 121)
        self.deposer("d-0002", -121)
        self.deposer("d-0003", 119)
        self.assertEqual(self.a_faire(), ["d-0003"])
        self.assertEqual([self.reponse(i)["etat"] for i in ("d-0001", "d-0002")], ["refusée", "refusée"])

    def test_jamais_faite_deux_fois(self):
        self.deposer()
        telecommande.repondre("d-0001", "PC1", telecommande.FAITE)
        self.assertFalse((self.d / "demandes" / "d-0001.json").exists())
        self.deposer()   # OneDrive remet le fichier
        self.assertEqual((self.a_faire(), self.reponse()["etat"]), ([], "faite"))

    def test_un_fichier_a_moitie_copie_attend(self):
        f = self.d / "demandes" / "d-0001.json"
        f.write_text('{"id": "d-0', encoding="utf-8")
        self.assertEqual((self.a_faire(), self.reponse()), ([], None))
        self.deposer()
        self.assertEqual(self.a_faire(), ["d-0001"])

    def test_tout_ce_qui_n_est_pas_prevu_est_refuse_en_entier(self):
        cas = [{"action": "effacer"}, {"commande": "dir"}, {"action": "montrer"}, {"action": "montrer", "page": 3}, {"action": "montrer", "page": "x"},
               {"action": "montrer", "page": "ext/paie"}, {"action": "montrer", "page": "employes", "annee": "2026"},
               {"action": "montrer", "page": "employes", "annee": True}, {"action": "modifier_employe", "employe": "A", "annee": 2026, "changements": []},
               {"action": "verrouiller", "page": "employes"}, {"action": "verrouiller", "page": "employes", "mots": " "}]
        for i, suite in enumerate(cas):
            with self.subTest(suite):
                self.deposer(f"d-{i:04}", **suite)
                self.assertEqual(self.a_faire(), [])
                self.assertEqual(self.reponse(f"d-{i:04}")["etat"], "refusée")
                self.assertTrue(self.reponse(f"d-{i:04}")["message"])

    def test_un_numero_qui_n_est_pas_celui_du_fichier_est_refuse(self):
        self.deposer("d-0001")
        (self.d / "demandes" / "d-0001.json").rename(self.d / "demandes" / "d-0002.json")
        self.assertEqual((self.a_faire(), self.reponse("d-0002")["etat"], self.reponse("d-0001")), ([], "refusée", None))


class Interruption(Cas):
    def test_une_demande_commencee_n_est_pas_refaite_et_laisse_une_trace(self):
        self.deposer(action="nouvel_employe", nom="Rossi Paul", annee=2026, mots="ajoute Paul")
        telecommande.repondre("d-0001", "PC1", telecommande.COMMENCEE)
        self.deposer("d-0002", action="nouvel_employe", nom="Blanc Anne", annee=2026, mots="ajoute Anne")
        telecommande.repondre("d-0002", "PC2", telecommande.COMMENCEE)   # un autre PC s'en occupe
        telecommande.fermer_les_interrompues("PC1", MAINTENANT)
        self.assertEqual([self.reponse(i)["etat"] for i in ("d-0001", "d-0002")], ["interrompue", "commencée"])
        self.assertEqual([(x["id"], x["etat"]) for x in telecommande.lire_journal()], [("d-0001", "interrompue")])
        self.assertEqual(self.a_faire(), [])

    def test_les_vieilles_reponses_sont_retirees(self):
        telecommande.repondre("d-0001", "PC1", telecommande.FAITE)
        telecommande.fermer_les_interrompues("PC1", datetime.now().astimezone() + timedelta(days=2))
        self.assertIsNone(self.reponse())


class Trace(Cas):
    def test_les_mots_de_v_la_valeur_d_avant_et_la_nouvelle(self):
        d = self.deposer(action="modifier_employe", employe="Rossi Paul", annee=2026, changements=[{}], mots="mets 75'000")
        telecommande.noter(d, "PC1", telecommande.FAITE, changements=[{"quoi": "contrat 1, salaire", "avant": "72000", "apres": "75000"}],
                           donnees={"employe": "rossi-paul", "avant": {"a": 1}, "apres": {"a": 2}})
        x, = telecommande.lire_journal()
        self.assertEqual((x["demande"]["mots"], x["changements"][0]["avant"], x["changements"][0]["apres"]), ("mets 75'000", "72000", "75000"))
        self.assertEqual(telecommande.annulable("d-0001"), {"employe": "rossi-paul", "avant": {"a": 1}, "apres": {"a": 2}})

    def test_ce_qui_est_annule_ne_s_annule_pas_deux_fois(self):
        donnees = {"employe": "rossi-paul", "avant": {}, "apres": {}}
        telecommande.noter(self.deposer(), "PC1", telecommande.FAITE, donnees=donnees)
        telecommande.noter(self.deposer("d-0002"), "PC1", telecommande.REFUSEE)
        telecommande.noter(self.deposer("d-0003"), "PC1", telecommande.REFUSEE, annule="d-0001")
        self.assertEqual(telecommande.annulable("d-0001"), donnees)
        self.assertIsNone(telecommande.annulable("d-0002"))
        telecommande.noter(self.deposer("d-0004"), "PC1", telecommande.FAITE, annule="d-0001")
        self.assertIsNone(telecommande.annulable("d-0001"))


if __name__ == "__main__":
    unittest.main()
