"""Les tests n'écrivent jamais hors de leur dossier temporaire : python -m unittest discover -s tests"""

import ast
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402

TESTS = Path(__file__).resolve().parent

# L'incident du 30.12.2026 : un dossier de travail en règle, une question à laquelle le faux objet répond « oui », et le OneDrive du PC.
INCIDENT = """
import sys, tempfile, time
from pathlib import Path
from unittest import mock
sys.path.insert(0, {tests!r})
{avant}
sys.path.insert(0, {src!r})
import tkinter as tk
from reconsigliere import fenetre, installation, nuage
{apres}
d = Path(tempfile.mkdtemp())
with mock.patch.object(Path, "home", return_value=d), mock.patch.object(fenetre, "messagebox"), mock.patch.object(installation, "ouvrir"):
    installation.memoriser(d / "Reconsigliere")
    (d / "Reconsigliere").mkdir()
    f = fenetre.Fenetre(tk.Tk())
    fin = time.monotonic() + 3
    while time.monotonic() < fin:
        f.tk.update()
        time.sleep(0.02)
print("jusqu'au bout")
"""


class TestIsolement(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pc = Path(tmp.name).resolve()   # un faux PC, vu par un autre Python : hors du dossier temporaire de cet autre Python
        self.onedrive = self.pc / "OneDrive - Exemple SA"
        self.temp = self.pc / "Temp"
        for d in (self.onedrive / "Reconsigliere", self.temp, self.pc / "reglages"):
            d.mkdir(parents=True)
        (self.onedrive / "Reconsigliere" / "vrai.txt").write_text("vrai", encoding="utf-8")

    def lancer(self, code, **env):
        reglages = str(self.pc / "reglages")
        env = {**os.environ, "OneDriveCommercial": str(self.onedrive), "OneDrive": str(self.onedrive), "APPDATA": reglages, "XDG_CONFIG_HOME": reglages,
               **{k: str(self.temp) for k in ("TMPDIR", "TEMP", "TMP")}, "PYTHONIOENCODING": "utf-8", **env}
        return subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)

    def ecrire(self, instruction, **env):
        return self.lancer(f"import os, shutil, sys\nfrom pathlib import Path\nsys.path.insert(0, {str(TESTS)!r})\nimport isolement\n"
                           f"d = Path({str(self.onedrive / 'Reconsigliere')!r})\ntry:\n    {instruction}\nexcept Exception:\n    pass\nprint('continue')", **env)

    def intact(self):
        self.assertEqual([(f.relative_to(self.onedrive).as_posix(), f.read_text(encoding="utf-8")) for f in self.onedrive.rglob("*") if f.is_file()],
                         [("Reconsigliere/vrai.txt", "vrai")])

    def incident(self, avant="import isolement", apres=""):
        r = self.lancer(INCIDENT.format(tests=str(TESTS), src=str(TESTS.parent / "src"), avant=avant, apres=apres))
        if "no display name" in r.stderr or "couldn't connect to display" in r.stderr:
            self.skipTest("pas d'écran")
        return r

    def test_l_incident_ne_se_refait_pas(self):
        r = self.incident()
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "jusqu'au bout"), r.stderr)
        self.intact()

    def test_si_un_test_retrouve_le_onedrive_la_serie_s_arrete(self):
        """La variable revient : le programme veut y copier ses données, dans un autre fil et sous un « except »."""
        r = self.incident(apres=f"nuage.dossier_onedrive = lambda *a: Path({str(self.onedrive)!r})")
        self.assertEqual(r.returncode, isolement.ARRET, r.stderr)
        self.assertIn("SÉRIE DE TESTS ARRÊTÉE", r.stderr)
        self.assertIn(str(self.onedrive), r.stderr)
        self.assertNotIn("jusqu'au bout", r.stdout)
        self.intact()

    def test_chaque_facon_d_ecrire_est_arretee(self):
        for instruction in ("(d / 'x.txt').write_text('x')", "open(d / 'vrai.txt', 'a')", "os.open(d / 'x', os.O_CREAT | os.O_WRONLY)", "(d / 'x').mkdir()",
                            "(d / 'vrai.txt').unlink()", "os.replace(d / 'vrai.txt', d / 'y')", "shutil.rmtree(d)", "shutil.copy2(d / 'vrai.txt', d / 'y')",
                            "os.utime(d / 'vrai.txt', (1, 1))", "os.chdir(d); open('x', 'w')", "open(str(d / 'x').encode(), 'w')"):
            with self.subTest(instruction):
                r = self.ecrire(instruction)
                self.assertEqual((r.returncode, r.stdout), (isolement.ARRET, ""), r.stderr)
                self.intact()

    def test_lire_reste_possible(self):
        r = self.ecrire("print((d / 'vrai.txt').read_text())")
        self.assertEqual((r.returncode, r.stdout.split()), (0, ["vrai", "continue"]), r.stderr)

    def test_un_dossier_de_travail_hors_du_temporaire_est_refuse(self):
        """Même sans rien y écrire : une page qui lit de vraies données est déjà de trop."""
        r = self.ecrire("from reconsigliere import config; config.definir_racine(d)")
        self.assertEqual(r.returncode, isolement.ARRET, r.stderr)

    def test_un_dossier_temporaire_sur_onedrive_est_refuse(self):
        r = self.ecrire("pass", **{k: str(self.onedrive) for k in ("TMPDIR", "TEMP", "TMP")})
        self.assertEqual((r.returncode, r.stdout), (isolement.ARRET, ""), r.stderr)
        self.intact()

    def test_les_dossiers_personnels_et_le_dossier_par_defaut_sont_temporaires(self):
        from reconsigliere import config, installation, nuage
        self.assertIsNone(nuage.dossier_onedrive())
        for d in (Path.home(), installation._fichier_reglages(), installation.dossier_propose(), config.RACINE, Path(tempfile.gettempdir())):
            self.assertTrue(d.resolve().is_relative_to(isolement.BASE), d)

    def test_chaque_fichier_de_tests_commence_par_l_isolement(self):
        """Avant toute partie du programme ou autre fichier de tests, pour qu'il protège aussi un fichier lancé seul."""
        for f in sorted(TESTS.glob("test_*.py")):
            noms = [n for i in ast.parse(f.read_text(encoding="utf-8")).body if isinstance(i, (ast.Import, ast.ImportFrom))
                    for n in ([i.module] if isinstance(i, ast.ImportFrom) else [a.name for a in i.names])]
            du_projet = [n for n in noms if n.split(".")[0] not in sys.stdlib_module_names | {"openpyxl", "pandas", "pypdf", "PIL"}]
            self.assertEqual(du_projet[:1], ["isolement"], f"{f.name} : ajouter « import isolement » avant les autres")


if __name__ == "__main__":
    unittest.main()
