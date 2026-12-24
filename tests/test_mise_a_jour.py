"""Tests du lanceur qui se met à jour (windows/demarrer.pyw), sans réseau."""

import importlib.machinery
import importlib.util
import io
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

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
