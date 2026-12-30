"""Tests du lanceur qui se met à jour (windows/demarrer.pyw), sans réseau."""

import importlib.machinery
import importlib.util
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]


def charger_lanceur(base: Path):
    os.environ["RECONSIGLIERE_BASE"] = str(base)
    chargeur = importlib.machinery.SourceFileLoader("demarrer", str(RACINE / "windows" / "demarrer.pyw"))
    spec = importlib.util.spec_from_loader("demarrer", chargeur)
    module = importlib.util.module_from_spec(spec)
    chargeur.exec_module(module)
    return module


def archive(sha: str, version: str) -> bytes:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr(f"reconsigliere-{sha}/src/reconsigliere/__init__.py", f'__version__ = "{version}"\n')
        z.writestr(f"reconsigliere-{sha}/requirements.txt", "pandas\n")
    return tampon.getvalue()


class TestMiseAJour(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.base = Path(self.dossier.name)
        self.lanceur = charger_lanceur(self.base)
        self.lanceur.installer_bibliotheques = lambda requirements: None

    def tearDown(self):
        os.environ.pop("RECONSIGLIERE_BASE", None)
        self.dossier.cleanup()

    def test_remplace_le_programme_et_note_la_version(self):
        (self.base / "app" / "ancien").mkdir(parents=True)
        self.lanceur.requete = lambda url, accept=None: archive("abc123", "9.9.9")
        self.lanceur.mettre_a_jour("abc123", lambda texte: None)
        self.assertIn("9.9.9", (self.base / "app" / "src" / "reconsigliere" / "__init__.py").read_text())
        self.assertFalse((self.base / "app" / "ancien").exists())
        self.assertEqual((self.base / "version.txt").read_text(), "abc123")

    def test_hors_ligne_garde_la_version_installee(self):
        def panne(branche):
            raise OSError("pas de réseau")
        self.lanceur.dernier_commit = panne
        (self.base / "app").mkdir()
        (self.base / "version.txt").write_text("ancien")
        self.lanceur.verifier_mise_a_jour()
        self.assertEqual((self.base / "version.txt").read_text(), "ancien")
        self.assertIn("mise à jour impossible", (self.base / "journal.txt").read_text(encoding="utf-8"))

    def test_archive_inattendue_ne_casse_rien(self):
        (self.base / "app").mkdir()
        (self.base / "app" / "garde").write_text("x")
        self.lanceur.requete = lambda url, accept=None: b"PK\x05\x06" + b"\0" * 18  # zip vide
        with self.assertRaises(Exception):
            self.lanceur.mettre_a_jour("zzz", lambda texte: None)
        self.assertTrue((self.base / "app" / "garde").exists())

    # Le 30.12.2026, Windows a refusé de renommer le nouveau dossier : plus aucun « app », et le programme ne s'ouvrait plus.

    def installer(self, version, dossier="app"):
        (self.base / dossier / "src" / "reconsigliere").mkdir(parents=True)
        (self.base / dossier / "src" / "reconsigliere" / "__init__.py").write_text(version)

    def version(self, dossier="app"):
        return (self.base / dossier / "src" / "reconsigliere" / "__init__.py").read_text()

    def refuser(self, combien, refuse=lambda source, but: source.parent.name == "app.nouveau"):
        """Windows répond « Accès refusé » les `combien` premières fois, comme quand l'antivirus lit encore un fichier."""
        self.lanceur.PAUSE_RENOMMAGE = 0
        self.lanceur.requete = lambda url, accept=None: archive("abc123", "9.9.9")
        self.lanceur.dernier_commit = lambda branche: "abc123"
        vrai, self.refus = Path.rename, 0

        def rename(source, but):
            if refuse(source, Path(but)) and self.refus < combien:
                self.refus += 1
                raise PermissionError(13, "Accès refusé")
            return vrai(source, but)
        p = mock.patch.object(Path, "rename", rename)
        p.start()
        self.addCleanup(p.stop)

    def test_dossier_occupe_un_instant(self):
        self.installer("ancienne")
        self.refuser(3)
        self.lanceur.verifier_mise_a_jour()
        self.assertIn("9.9.9", self.version())
        self.assertEqual((self.refus, (self.base / "version.txt").read_text()), (3, "abc123"))
        self.assertFalse((self.base / "app.ancien").exists())

    def test_dossier_toujours_occupe_l_ancienne_version_revient(self):
        self.installer("ancienne")
        (self.base / "version.txt").write_text("vieux")
        self.refuser(10**6)
        self.lanceur.verifier_mise_a_jour()
        self.assertEqual((self.version(), (self.base / "version.txt").read_text()), ("ancienne", "vieux"))
        self.assertIn("Accès refusé", (self.base / "journal.txt").read_text(encoding="utf-8"))

    def test_l_ancienne_ne_revient_pas_non_plus_elle_s_ouvre_ou_elle_est(self):
        self.installer("ancienne")
        self.refuser(10**6, lambda source, but: but.name == "app")
        self.lanceur.verifier_mise_a_jour()
        self.assertEqual((self.version("app.ancien"), self.lanceur.programme_a_ouvrir()), ("ancienne", self.base / "app.ancien"))

    def test_arret_au_mauvais_moment_puis_sans_reseau(self):
        """Le PC s'est éteint entre les deux renommages : il ne reste que « app.ancien »."""
        self.installer("ancienne", "app.ancien")

        def panne(branche):
            raise OSError("pas de réseau")
        self.lanceur.dernier_commit = panne
        self.lanceur.verifier_mise_a_jour()
        self.assertEqual((self.lanceur.programme_a_ouvrir(), self.version()), (self.base / "app", "ancienne"))

    def test_l_ancienne_n_est_pas_effacee_si_le_telechargement_echoue(self):
        self.installer("ancienne", "app.ancien")
        self.refuser(0)
        self.lanceur.requete = lambda url, accept=None: b"PK\x05\x06" + b"\0" * 18  # zip vide
        self.lanceur.verifier_mise_a_jour()
        self.assertEqual(self.version(), "ancienne")

    def test_rien_d_installe(self):
        self.assertIsNone(self.lanceur.programme_a_ouvrir())


class TestUneSeuleOuverture(unittest.TestCase):
    """Deux clics presque en même temps : le 24.12.2026, l'un remplaçait les fichiers pendant que l'autre démarrait."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.addCleanup(os.environ.pop, "RECONSIGLIERE_BASE", None)
        self.base = Path(dossier.name)
        self.premier, self.second = charger_lanceur(self.base), charger_lanceur(self.base)
        self.faits = []
        for nom, lanceur in (("premier", self.premier), ("second", self.second)):
            lanceur.ATTENTE = 0.01
            lanceur.ramener_fenetre = lambda: False
            lanceur.verifier_mise_a_jour = lambda nom=nom: self.faits.append(f"{nom} : mise à jour")
            lanceur.ouvrir = lambda nom=nom: self.faits.append(f"{nom} : ouverture")

    def test_une_ouverture_normale(self):
        self.premier.demarrer()
        self.assertEqual(self.faits, ["premier : mise à jour", "premier : ouverture"])

    def test_fenetre_deja_ouverte_ramenee_devant_sans_mise_a_jour(self):
        self.second.ramener_fenetre = lambda: True
        self.second.demarrer()
        self.assertEqual(self.faits, [])

    def test_le_second_attend_puis_ramene_la_fenetre_du_premier(self):
        verrou = self.premier.prendre_verrou()
        self.addCleanup(verrou.close)
        essais = iter([False, False, False, True])
        self.second.ramener_fenetre = lambda: next(essais)
        self.second.demarrer()
        self.assertEqual(self.faits, [])
        self.assertEqual(list(essais), [])

    def test_le_second_prend_la_suite_si_le_premier_s_arrete(self):
        verrou = self.premier.prendre_verrou()
        tours = []

        def pas_de_fenetre():
            tours.append(1)
            if len(tours) == 3:
                verrou.close()   # le premier se ferme ou plante : Windows libère le verrou
            return False
        self.second.ramener_fenetre = pas_de_fenetre
        self.second.demarrer()
        self.assertEqual(self.faits, ["second : mise à jour", "second : ouverture"])

    def test_attente_limitee(self):
        self.addCleanup(self.premier.prendre_verrou().close)
        self.second.ATTENTE_MAX = 0.05
        self.second.demarrer()
        self.assertEqual(self.faits, [])
        self.assertIn("déjà en cours", (self.base / "journal.txt").read_text(encoding="utf-8"))

    def test_meme_titre_que_la_fenetre(self):
        source = (RACINE / "src" / "reconsigliere" / "fenetre.py").read_text(encoding="utf-8")
        self.assertIn('racine_tk.title(f"{TITRE} — réconciliation et état de la société")', source)
        self.assertIn('TITRE = "Reconsigliere"', source)
        self.assertEqual(self.premier.TITRE_FENETRE, "Reconsigliere — réconciliation et état de la société")


if __name__ == "__main__":
    unittest.main()
