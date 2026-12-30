"""Tests du dossier de travail sur OneDrive : données fictives, dossiers temporaires."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

import openpyxl  # noqa: E402
from reconsigliere import config, installation, nuage, societe, sorties  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name).resolve()

    def ecrire(self, chemin, texte="x"):
        chemin = self.tmp / chemin
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(texte, encoding="utf-8")
        return chemin


class TestDossierOneDrive(Base):
    def test_variable_windows(self):
        (self.tmp / "ailleurs").mkdir()
        env = {"OneDriveCommercial": str(self.tmp / "ailleurs")}
        self.assertEqual(nuage.dossier_onedrive(env, self.tmp), self.tmp / "ailleurs")

    def test_dossier_du_profil_sans_variable(self):
        (self.tmp / "OneDrive - Exemple SA").mkdir()
        self.assertEqual(nuage.dossier_onedrive({}, self.tmp), self.tmp / "OneDrive - Exemple SA")

    def test_onedrive_personnel_ignore(self):
        (self.tmp / "OneDrive").mkdir()
        self.assertIsNone(nuage.dossier_onedrive({"OneDrive": str(self.tmp / "OneDrive")}, self.tmp))

    def test_variable_vers_dossier_disparu(self):
        self.assertIsNone(nuage.dossier_onedrive({"OneDriveCommercial": str(self.tmp / "rien")}, self.tmp))

    def test_celui_qui_contient_reconsigliere_passe_avant(self):
        (self.tmp / "OneDrive - A").mkdir()
        (self.tmp / "OneDrive - B" / "Reconsigliere").mkdir(parents=True)
        env = {"OneDriveCommercial": str(self.tmp / "OneDrive - A")}
        self.assertEqual(nuage.dossier_onedrive(env, self.tmp), self.tmp / "OneDrive - B")


class TestProposition(Base):
    def setUp(self):
        super().setUp()
        self.onedrive = self.tmp / "OneDrive - Exemple SA"
        for p in (mock.patch.object(installation, "_fichier_reglages", lambda: self.tmp / "reglages.json"),
                  mock.patch.object(Path, "home", return_value=self.tmp),
                  mock.patch.dict(os.environ)):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("OneDriveCommercial", None)

    def test_propose_onedrive(self):
        self.onedrive.mkdir()
        self.assertEqual(installation.dossier_propose(), self.onedrive / "Reconsigliere")

    def test_propose_documents_sans_onedrive(self):
        (self.tmp / "Documents").mkdir()
        self.assertEqual(installation.dossier_propose(), self.tmp / "Documents" / "Reconsigliere")

    def test_passage_propose_depuis_un_dossier_local(self):
        self.onedrive.mkdir()
        self.assertEqual(installation.passage_propose(self.tmp / "Documents" / "Reconsigliere"),
                         self.onedrive / "Reconsigliere")

    def test_pas_de_passage_si_deja_sur_onedrive(self):
        self.onedrive.mkdir()
        self.assertIsNone(installation.passage_propose(self.onedrive / "Compta" / "Reconsigliere"))

    def test_pas_de_passage_sans_onedrive(self):
        self.assertIsNone(installation.passage_propose(self.tmp / "Documents" / "Reconsigliere"))

    def test_refus_retenu(self):
        self.onedrive.mkdir()
        installation.refuser_passage()
        self.assertIsNone(installation.passage_propose(self.tmp / "Documents" / "Reconsigliere"))


class TestCopierManquants(Base):
    def copier(self):
        return nuage.copier_manquants(self.tmp / "ancien", self.tmp / "nouveau", "PC1")

    def test_copie_ce_qui_manque_sans_toucher_l_ancien(self):
        source = self.ecrire("ancien/entrees/01_factures/a.pdf", "a")
        bilan = self.copier()
        self.assertEqual(bilan.copies, [Path("entrees/01_factures/a.pdf")])
        self.assertEqual((self.tmp / "nouveau/entrees/01_factures/a.pdf").read_text(), "a")
        self.assertTrue(source.exists())

    def test_identique_ignore(self):
        self.ecrire("ancien/entrees/x.csv", "1")
        self.ecrire("nouveau/entrees/x.csv", "1")
        self.assertEqual(self.copier(), nuage.Bilan())

    def test_different_mis_de_cote_sans_ecraser(self):
        rel = "entrees/08_salaires/fiches/fiche_salaires_2025.xlsx"
        self.ecrire(f"ancien/{rel}", "ancien")
        self.ecrire(f"nouveau/{rel}", "nouveau")
        bilan = self.copier()
        self.assertEqual(bilan.de_cote, [Path(rel)])
        self.assertEqual((self.tmp / "nouveau" / rel).read_text(), "nouveau")
        self.assertEqual((self.tmp / "nouveau/versions_ancien_pc/PC1" / rel).read_text(), "ancien")

    def test_relance_garde_chaque_version_une_fois(self):
        self.ecrire("nouveau/entrees/x.csv", "nouveau")
        self.ecrire("ancien/entrees/x.csv", "v1")
        self.copier()
        self.copier()
        self.ecrire("ancien/entrees/x.csv", "v2")
        self.copier()
        cote = self.tmp / "nouveau/versions_ancien_pc/PC1/entrees"
        self.assertEqual({p.name: p.read_text() for p in cote.iterdir()}, {"x.csv": "v1", "x_2.csv": "v2"})

    def test_annee_comptable_en_bloc(self):
        annee = "entrees/06_societe/exercices/2024"
        self.ecrire(f"ancien/{annee}/etat.json", "valide")
        self.ecrire(f"ancien/{annee}/referentiel.xlsx", "A")
        self.ecrire(f"nouveau/{annee}/referentiel.xlsx", "B")
        bilan = self.copier()
        self.assertEqual(bilan.copies, [])
        self.assertEqual(len(bilan.de_cote), 2)
        self.assertFalse((self.tmp / "nouveau" / annee / "etat.json").exists())

    def test_annee_comptable_absente_copiee(self):
        self.ecrire("ancien/entrees/06_societe/exercices/2024/etat.json", "valide")
        self.assertEqual(len(self.copier().copies), 1)

    def test_fichiers_ignores(self):
        for rel in ("entrees/LISEZMOI.md", "entrees/~$ouvert.xlsx", "sorties/pdf_renommes/a.pdf",
                    "sorties/a_comptabiliser/a.pdf", "presence/PC1.json"):
            self.ecrire(f"ancien/{rel}")
        self.assertEqual(self.copier(), nuage.Bilan())

    def test_fichier_illisible_signale_et_les_autres_copies(self):
        self.ecrire("ancien/entrees/a.csv")
        self.ecrire("ancien/entrees/b.csv")
        vraie = nuage.shutil.copy2

        def copie(source, cible):
            if Path(source).name == "a.csv":
                raise PermissionError("ouvert")
            return vraie(source, cible)
        with mock.patch.object(nuage.shutil, "copy2", copie), mock.patch.object(nuage.time, "sleep"):
            bilan = self.copier()
        self.assertEqual(bilan.echecs, [Path("entrees/a.csv")])
        self.assertEqual(bilan.copies, [Path("entrees/b.csv")])

    def test_ancien_dossier_absent(self):
        self.assertEqual(self.copier(), nuage.Bilan())


class TestReessayer(unittest.TestCase):
    def test_reussit_apres_un_blocage(self):
        action = mock.Mock(side_effect=[PermissionError(), "ok"])
        self.assertEqual(nuage.reessayer(action, pause=0), "ok")

    def test_abandonne_et_rend_l_erreur(self):
        action = mock.Mock(side_effect=PermissionError("ouvert"))
        with self.assertRaises(PermissionError):
            nuage.reessayer(action, essais=3, pause=0)
        self.assertEqual(action.call_count, 3)

    def test_autre_erreur_pas_reessayee(self):
        action = mock.Mock(side_effect=ValueError())
        with self.assertRaises(ValueError):
            nuage.reessayer(action, pause=0)
        self.assertEqual(action.call_count, 1)


class TestEnregistrementsReessayes(Base):
    """Un fichier que OneDrive est en train d'envoyer est occupé un instant : l'enregistrement recommence."""

    def setUp(self):
        super().setUp()
        self.addCleanup(config.definir_racine, config.RACINE)
        config.definir_racine(self.tmp)
        p = mock.patch.object(nuage.time, "sleep")
        p.start()
        self.addCleanup(p.stop)

    def bloquer_une_fois(self, objet, nom):
        vraie, appels = getattr(objet, nom), []

        def action(*a, **k):
            appels.append(1)
            if len(appels) == 1:
                raise PermissionError("occupé")
            return vraie(*a, **k)
        p = mock.patch.object(objet, nom, action)
        p.start()
        self.addCleanup(p.stop)

    def test_classeur(self):
        self.bloquer_une_fois(openpyxl.Workbook, "save")
        self.assertTrue(societe.creer_modele_si_absent().exists())

    def test_page(self):
        config.DOSSIER_SORTIES.mkdir()
        self.bloquer_une_fois(Path, "write_text")
        self.assertTrue(sorties.ecrire_html([], []).exists())

    def test_vider(self):
        self.ecrire("sorties/pdf_renommes/a.pdf")
        self.bloquer_une_fois(sorties.shutil, "rmtree")
        sorties.vider(config.DOSSIER_PDF_RENOMMES)
        self.assertEqual(list(config.DOSSIER_PDF_RENOMMES.iterdir()), [])


class TestGarderSurPC(Base):
    def test_commandes_windows(self):
        with mock.patch.object(nuage.sys, "platform", "win32"), mock.patch.object(nuage.subprocess, "run") as run:
            nuage.garder_sur_pc(self.tmp)
        self.assertEqual([a.args[0] for a in run.call_args_list],
                         [["attrib", "+P", "-U", str(self.tmp)],
                          ["attrib", "+P", "-U", str(self.tmp / "*"), "/S", "/D"]])

    def test_rien_hors_windows(self):
        with mock.patch.object(nuage.sys, "platform", "linux"), mock.patch.object(nuage.subprocess, "run") as run:
            nuage.garder_sur_pc(self.tmp)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
