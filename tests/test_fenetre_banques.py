"""Tests de l'onglet Banques (données fictives). Ignorés sans écran ; sous Linux : xvfb-run python -m unittest …"""

import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tkinter as tk
    tk.Tk().destroy()
    ECRAN = True
except Exception:  # noqa: BLE001 - tkinter absent ou pas d'écran
    ECRAN = False

import releves_fictifs as rf  # noqa: E402
from reconsigliere import config, installation, presence, verification  # noqa: E402
from reconsigliere.banques import copie, journal, officiel, travail  # noqa: E402


def ch(numero, champ, nouvelle, ancienne=""):
    return {"numero": numero, "champ": champ, "ancienne": ancienne, "nouvelle": nouvelle, "etat": "validé", "motif": "dicté"}


@unittest.skipUnless(ECRAN, "pas d'écran")
class TestOngletBanques(unittest.TestCase):
    def setUp(self):
        from reconsigliere import bandeau_verification, fenetre, onglet_banques
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dossier = Path(self._tmp.name).resolve()
        self.addCleanup(config.definir_racine, config.RACINE)
        racine = self.dossier / "Reconsigliere"
        installation.creer_dossiers(racine)
        config.definir_racine(racine)
        self.boite, self.fichiers, self.ouvrir, self.question = mock.Mock(), mock.Mock(), mock.Mock(), mock.Mock()
        self.question.askstring.return_value = "contrôlé"
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.dossier / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.dossier),
                  mock.patch.object(installation, "ouvrir", self.ouvrir),
                  mock.patch.object(presence, "nom_pc", return_value="PC1"),
                  mock.patch.object(fenetre, "messagebox", mock.Mock()),
                  mock.patch.object(onglet_banques, "messagebox", self.boite),
                  mock.patch.object(bandeau_verification, "messagebox", self.boite),
                  mock.patch.object(bandeau_verification, "simpledialog", self.question),
                  mock.patch.object(onglet_banques, "filedialog", self.fichiers)):
            p.start()
            self.addCleanup(p.stop)
        installation.memoriser(racine)
        installation.ecrire_reglage("annee", 2025)   # l'année du haut
        self.tk = tk.Tk()
        self.f = fenetre.Fenetre(self.tk)
        self.addCleanup(self.f._fermer)
        self.o = self.f.banques

    def ajouter(self):
        self.fichiers.askopenfilenames.return_value = (
            str(rf.zkb(self.dossier / "zkb.csv")), str(rf.excel(self.dossier / "BCV CHF.xlsx", rf.BCV)))
        self.o._ajouter()

    def ouvrir_zkb(self):
        self.ajouter()
        self.o.choix_compte.set("ZKB-CHF")
        self.o._changer()

    def valeurs(self, arbre):
        return [arbre.item(i, "values") for i in arbre.get_children()]

    def test_vide(self):
        self.o.actualiser()
        self.assertIn("Ajouter un relevé", self.o.lbl_message.cget("text"))

    def test_tous_les_comptes(self):
        self.ajouter()
        lignes = self.valeurs(self.o.arbre_comptes)
        self.assertEqual([l[0] for l in lignes], ["BCV-CHF", "ZKB-CHF"])
        self.assertEqual(lignes[1][1:6], ("10'000.00", "5'000.00", "-10'526.10", "4'473.90", "juste"))
        self.o.arbre_comptes.selection_set("ZKB-CHF")
        self.tk.update()
        self.assertEqual(self.o.choix_compte.get(), "ZKB-CHF")

    def test_listes_et_totaux(self):
        self.ouvrir_zkb()
        self.assertEqual(len(self.o.arbre_officiel.get_children()), 8)
        self.assertEqual(len(self.o.arbre_travail.get_children()), 8)
        self.assertIn("4'473.90", self.o.lbl_totaux.cget("text"))
        self.assertIn("juste", self.o.lbl_totaux.cget("text"))

    def test_correction_deposee_pendant_l_affichage(self):
        self.ouvrir_zkb()
        journal.ecrire("ZKB-CHF", 2025, [ch("3", "categorie", "Ventes")], "V", "c'est une vente")
        self.o._verifier()
        self.assertIn("Ventes", self.o.arbre_travail.item("3", "values"))
        self.assertIn("nouveau", self.o.arbre_travail.item("3", "tags"))
        self.assertEqual(len(self.o.arbre_historique.get_children()), 1)

    def test_filtre(self):
        self.ouvrir_zkb()
        self.o.v_recherche.set("transport")
        self.tk.update()
        self.assertEqual(self.o.arbre_travail.get_children(), ("2", "2.1"))

    def test_annuler(self):
        self.ouvrir_zkb()
        journal.ecrire("ZKB-CHF", 2025, [ch("3", "categorie", "Ventes")], "V", "")
        self.o._verifier()
        self.boite.askyesno.return_value = True
        self.o.arbre_historique.selection_set(self.o.arbre_historique.get_children()[0])
        self.o._annuler()
        self.assertEqual(travail.construire("ZKB-CHF", 2025)["categories"][""], -5526.1)
        self.assertEqual(len(self.o.arbre_historique.get_children()), 2)

    def test_liste_officielle_modifiee_a_refaire(self):
        self.ouvrir_zkb()
        f = officiel.dossier("ZKB-CHF", 2025) / "officiel.csv"
        f.write_bytes(f.read_bytes().replace(b"5000.00", b"5555.00"))
        self.o._verifier()
        self.assertTrue(self.o.btn_refaire.winfo_manager())
        self.o._refaire()
        self.assertFalse(self.o.btn_refaire.winfo_manager())

    # -------------------------------------------------------- badge

    def test_page_verifiee_montre_sa_copie_et_les_refus(self):
        self.ouvrir_zkb()
        self.o.bandeau._agir()
        self.assertIn("VÉRIFIÉ le", self.o.bandeau.badge.cget("text"))
        self.assertIn("verrouillée", self.o.lbl_message.cget("text"))
        d = officiel.dossier("ZKB-CHF", 2025) / "journal"
        d.mkdir(exist_ok=True)
        (d / "dicte.json").write_text(json.dumps({"le": datetime.now().astimezone().isoformat(), "auteur": "V", "demande": "",
                                                  "changements": [ch("3", "categorie", "Ventes")]}), encoding="utf-8")
        self.o._verifier()
        self.assertNotIn("Ventes", self.o.arbre_travail.item("3", "values"))
        self.assertIn("1 correction(s) refusée(s)", self.o.lbl_alerte.cget("text"))
        self.assertEqual(self.valeurs(self.o.arbre_historique)[0][7], "refusé")

    def test_points_a_verifier_demandent_confirmation(self):
        self.ouvrir_zkb()
        self.boite.askyesno.return_value = False
        self.o.bandeau._agir()
        self.assertIn("à compléter", self.boite.askyesno.call_args[0][1])
        self.assertFalse(verification.etat("banques/ZKB-CHF/2025").verifiee)

    def test_correction_arrivee_pendant_la_question(self):
        """La liste se recharge derrière la boîte de dialogue : la page n'est pas certifiée avec des chiffres jamais contrôlés."""
        self.ouvrir_zkb()

        def repondre(*_a, **_k):
            journal.ecrire("ZKB-CHF", 2025, [ch("3", "categorie", "Ventes")], "V", "")
            self.o._verifier()
            return "contrôlé"
        self.question.askstring.side_effect = repondre
        self.o.bandeau._agir()
        self.assertFalse(verification.etat("banques/ZKB-CHF/2025").verifiee)
        self.boite.showwarning.assert_called_once()

    def test_verifiee_sur_un_autre_pc(self):
        self.ouvrir_zkb()
        verification.verifier("banques/ZKB-CHF/2025", copie.relire("ZKB-CHF", 2025))
        self.o._verifier()
        self.assertIn("VÉRIFIÉ le", self.o.bandeau.badge.cget("text"))
        self.o.choix_compte.set("Tous les comptes")
        self.o._changer()
        self.assertEqual([l[-1][:10] for l in self.valeurs(self.o.arbre_comptes)], ["à vérifier", "✔ vérifié "])

    def test_liste_disparue_apres_verification(self):
        self.ouvrir_zkb()
        self.o.bandeau._agir()
        (officiel.dossier("ZKB-CHF", 2025) / "officiel.csv").unlink()
        self.o._verifier()
        self.assertEqual(len(self.o.arbre_officiel.get_children()), 8)
        self.assertIn("n'est plus là", self.o.bandeau.lbl_alerte.cget("text"))

    def test_exporter(self):
        self.ouvrir_zkb()
        self.o._exporter()
        self.assertTrue((config.DOSSIER_SORTIES_BANQUES / "Banque_ZKB-CHF_2025.xlsx").exists())
        self.ouvrir.assert_called_once()


if __name__ == "__main__":
    unittest.main()
