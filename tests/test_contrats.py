"""Les contrats sont cohérents, le code les respecte, et le contrôle signale ce qui s'en écarte."""

import dataclasses
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolement  # noqa: E402
sys.path.insert(0, str(RACINE / "outils"))

import contrats as controle  # noqa: E402
from reconsigliere import contrats as c  # noqa: E402


class TestListe(unittest.TestCase):
    def test_liste_coherente(self):
        self.assertEqual(c.problemes(), [])

    def modifier(self, cle, **quoi):
        return c.problemes({**c.CONTRATS, cle: dataclasses.replace(c.CONTRATS[cle], **quoi)}.values())

    def test_source_inconnue(self):
        self.assertIn("la source « rien » n'a pas de contrat", self.modifier("banques", entrees=(c.Entree("rien", "x"),))[0])

    def test_information_pas_annoncee_par_la_source(self):
        self.assertIn("« taux inventé » n'est pas annoncé", self.modifier("banques", entrees=(c.Entree("ext/paie", "taux inventé"),))[0])

    def test_boucle(self):
        self.assertTrue(self.modifier("salaires/paye", entrees=(c.Entree("salaires/reconciliation", "À payer ou à récupérer par employé"),)))

    def test_consequences_de_proche_en_proche(self):
        trouvees = c.consequences("ext/polices")
        for page in ("salaires/assurances", "salaires/calcul", "salaires/reconciliation", "salaires/fiduciaire"):
            self.assertIn(page, trouvees)
        self.assertNotIn("banques", trouvees)


class TestCode(unittest.TestCase):
    def test_le_code_respecte_les_contrats(self):
        self.assertEqual(controle.verifier(RACINE), [])


class TestValeursEnDur(unittest.TestCase):
    def test_taux_signales(self):
        for texte, valeur in (("net = brut * 0.053", 0.053), ("x = brut * 5 / 100", 5), ("TAUX = 5.3", 5.3)):
            self.assertEqual([v for _l, v in controle.valeurs_en_dur(texte)], [valeur], texte)

    def test_ce_qui_n_est_pas_un_taux(self):
        for texte in ("x = a[3]", "y = [None] * 7", "z = brut / 12", "s = 0.05  # valeur fixe : arrondi", "t = ' ' * 4"):
            self.assertEqual(controle.valeurs_en_dur(texte), [], texte)


class TestDepotFictif(unittest.TestCase):
    """Un petit dépôt : la page « b » lit la page « a »."""

    CONTRATS = '''
from types import SimpleNamespace as N
PAGE, EXTERIEUR, SOCLE = "page", "exterieur", "socle"
def _c(cle, groupe, genre, dossiers, *de):
    return N(cle=cle, titre=cle.upper(), groupe=groupe, genre=genre, onglet=cle, dossiers=dossiers, sorties=("x",),
             entrees=tuple(N(de=d, quoi="x", annees=(0,)) for d in de))
CONTRATS = {x.cle: x for x in [_c("e", "", EXTERIEUR, ("entrees/01_a",)), _c("a", "a", PAGE, ("entrees/01_a",), "e"),
                               _c("b", "b", PAGE, (), "a")]}
MODULES = {"a": "a", "b": "b", "config": SOCLE, "contrats": SOCLE}
OUTILS_PARTAGES, DOSSIERS_COMMUNS = {}, set()
def avant(cle): return tuple(e.de for e in CONTRATS[cle].entrees)
def liens(pages=False): return [(s, c) for c in CONTRATS for s in avant(c) if not pages or CONTRATS[s].genre == PAGE]
def utilisee_par(cle, sortie): return [c for s, c in liens() if s == cle]
def consequences(cle): return [p for s, p in liens() if s == cle]
def partie(m): return MODULES.get(m)
def problemes(): return []
'''

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.ecrire("src/reconsigliere/__init__.py", "")
        self.ecrire("src/reconsigliere/config.py", "from pathlib import Path\nRACINE = Path('/r')\nDOSSIER_A = RACINE / 'entrees' / '01_a'\n"
                                                  "DOSSIER_Z = RACINE / 'entrees' / '09_z'\n")
        self.ecrire("src/reconsigliere/contrats.py", self.CONTRATS)
        self.ecrire("src/reconsigliere/a.py", "from . import config\nx = config.DOSSIER_A\n")
        self.ecrire("src/reconsigliere/b.py", "from . import a\n")
        self.ecrire("tests/test_chaine_preuves.py", "@preuve('e', 'a')\ndef f(): ...\n@preuve('a', 'b')\ndef g(): ...\n")
        self.ecrire("docs/contrats.md", "")
        controle.main(["--racine", str(self.d)])
        controle.main(["--racine", str(self.d), "--accord", "départ"])

    def ecrire(self, nom, texte):
        f = self.d / nom
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texte, encoding="utf-8")

    def signale(self, *morceaux):
        trouves = controle.verifier(self.d)
        for m in morceaux:
            self.assertTrue(any(m in t for t in trouves), (m, trouves))

    def test_depot_en_ordre(self):
        self.assertEqual(controle.verifier(self.d), [])

    def test_partie_lue_sans_contrat(self):
        self.ecrire("src/reconsigliere/a.py", "from . import b, config\nx = config.DOSSIER_A\n")
        self.signale("a.py utilise b")

    def test_dossier_pas_annonce(self):
        self.ecrire("src/reconsigliere/b.py", "from . import a, config\nx = config.DOSSIER_Z\n")
        self.signale("b.py utilise le dossier entrees/09_z")

    def test_module_sans_contrat(self):
        self.ecrire("src/reconsigliere/nouveau.py", "x = 1\n")
        self.signale("nouveau.py : module sans contrat")

    def test_onglet_et_etape_sans_contrat(self):
        self.ecrire("src/reconsigliere/onglets_societe.py", "ONGLETS = [('a', 'A'), ('neuf', 'Neuf')]\n")
        self.ecrire("src/reconsigliere/salaires/etapes.py", "TITRES = {'prime': 'Primes'}\n")
        self.signale("L'onglet « Neuf » n'a pas de contrat", "L'étape « prime » de Salaires n'a pas de contrat")

    def test_taux_ecrit_en_dur(self):
        self.ecrire("src/reconsigliere/b.py", "from . import a\ndef net(brut):\n    return brut * 0.05\n")
        self.signale("b.py:3 : valeur 0.05 écrite en dur")

    def test_vert_sans_passer_par_la_chaine(self):
        for texte in ("c = '#1f8a4c'", "c = 'E2EFDA'", "from .bandeau_verification import GRIS, VERT", "c = bandeau_verification.VERT",
                      "c = 'green'", "t = '✔ PDF'"):
            self.ecrire("src/reconsigliere/b.py", f"from . import a\n{texte}\n")
            self.signale("b.py:2 : « ")
        self.ecrire("src/reconsigliere/b.py", "from . import a\nc = ('#1d4ed8', '#f2f4f7', '#b35900', 'VERT')\n")
        self.assertEqual(controle.verifier(self.d), [])

    def test_seul_fond_vert_accepte_par_v(self):
        """Le fond des versements aux employés, dans Banques. La même couleur en texte ou ailleurs reste refusée."""
        self.ecrire("src/reconsigliere/onglet_banques.py", 't.tag_configure("employe", background="#c9efd3")\n')
        self.assertFalse([p for p in controle.verifier(self.d) if "#c9efd3" in p])
        self.ecrire("src/reconsigliere/onglet_banques.py", 't.tag_configure("employe", foreground="#c9efd3")\n')
        self.signale("onglet_banques.py:1 : « #c9efd3 »")
        self.ecrire("src/reconsigliere/b.py", 'from . import a\nc = dict(background="#c9efd3")\n')
        self.signale("b.py:2 : « #c9efd3 »")

    def test_seul_ecart_vert_accepte_par_v(self):
        """Un écart de 0 dans Fiches et payé, demandé par V. La même couleur ailleurs reste refusée."""
        self.ecrire("src/reconsigliere/onglet_fiches.py", 'ECART_NUL = "#a6e9b8"\n')
        self.assertFalse([p for p in controle.verifier(self.d) if "#a6e9b8" in p])
        self.ecrire("src/reconsigliere/onglet_fiches.py", 'AUTRE = "#a6e9b8"\n')
        self.signale("onglet_fiches.py:1 : « #a6e9b8 »")
        self.ecrire("src/reconsigliere/b.py", 'from . import a\nECART_NUL = "#a6e9b8"\n')
        self.signale("b.py:2 : « #a6e9b8 »")

    def test_contrat_change_sans_accord(self):
        self.ecrire("src/reconsigliere/contrats.py", self.CONTRATS.replace('sorties=("x",)', 'sorties=("x", "y")'))
        controle.main(["--racine", str(self.d)])
        self.signale("Contrat changé sans l'accord de V : A.")
        [a] = [x for x in controle.changements(self.d, controle._charger(self.d, "contrats")) if x["titre"] == "A"]
        self.assertEqual((a["avant"], a["apres"], a["touchees"]), ([], ["sort : y"], ["B"]))
        self.assertEqual(controle.main(["--racine", str(self.d), "--accord", " "]), 2)      # il faut les mots de V
        controle.main(["--racine", str(self.d), "--accord", "oui, d'accord"])
        self.assertEqual(controle.verifier(self.d), [])
        accords = json.loads((self.d / controle.ACCORDS).read_text(encoding="utf-8"))["accords"]
        self.assertEqual([x["paroles"] for x in accords], ["départ", "oui, d'accord"])
        self.assertIn("après, sort : y", accords[-1]["changements"][1])

    def test_titre_change_n_est_pas_un_contrat_change(self):
        self.ecrire("src/reconsigliere/contrats.py", self.CONTRATS.replace("titre=cle.upper()", "titre='Page ' + cle"))
        controle.main(["--racine", str(self.d)])
        self.assertEqual(controle.verifier(self.d), [])

    def test_accords_effaces_ou_retouches(self):
        f = self.d / controle.ACCORDS
        f.write_text(f.read_text(encoding="utf-8").replace("entrees/01_a", "entrees/02_b"), encoding="utf-8")
        self.signale("modifié sans accord noté")
        f.unlink()
        self.signale("accords_contrats.json manque")

    def test_lien_sans_preuve_et_preuve_sans_lien(self):
        self.ecrire("tests/test_chaine_preuves.py", "@preuve('e', 'a', 'b')\ndef f(): ...\n")
        self.signale("Lien sans preuve : A → B", "aucun contrat : e → b")

    def test_image_pas_a_jour(self):
        self.ecrire("docs/contrats.md", "ancienne")
        self.signale("docs/contrats.md pas à jour")

    def hook(self, demande):
        erreurs = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO(json.dumps(demande))), redirect_stderr(erreurs):
            code = controle.main(["--racine", str(self.d), "--hook"])
        return code, erreurs.getvalue()

    def test_hook(self):
        fichier = {"tool_input": {"file_path": "C:\\x\\src\\reconsigliere\\b.py"}}
        self.assertEqual(self.hook(fichier), (0, ""))
        self.ecrire("src/reconsigliere/b.py", "from . import a\nT = 0.05\n")
        code, texte = self.hook(fichier)
        self.assertEqual(code, 2)
        self.assertIn("0.05", texte)
        self.assertEqual(self.hook({})[0], 2)                                              # avant de finir
        self.assertEqual(self.hook({"stop_hook_active": True})[0], 0)                      # pas deux fois de suite
        self.assertEqual(self.hook({"tool_input": {"file_path": "/x/README.md"}})[0], 0)   # sans rapport
        self.ecrire("src/reconsigliere/b.py", "def (")
        self.assertEqual(self.hook(fichier)[0], 2)

    def test_les_verifications_de_v_sont_protegees(self):
        def garde(outil):
            with mock.patch.object(sys, "stdin", io.StringIO(json.dumps({"tool_input": outil}))), redirect_stderr(io.StringIO()):
                return controle.main(["--garde"])
        dossier = "C:\\Users\\x\\Reconsigliere\\entrees\\11_verifications\\plan\\1.json"
        for refuse in ({"file_path": dossier, "content": "x"}, {"files": [{"stagedPath": "/tmp/a", "devicePath": dossier}]},
                       {"file_path": "/x/docs/accords_contrats.json", "content": "{}"}, {"command": "echo x > docs/accords_contrats.json"},
                       {"command": "cp a.json /x/entrees/11_verifications/plan/"}, {"command": "echo x > entrees/11_verifications/a"}):
            self.assertEqual(garde(refuse), 2, refuse)
        for permis in ({"file_path": "/x/docs/donnees.md", "content": "entrees/11_verifications"}, {"command": "ls entrees/11_verifications"}, {"command": "python outils/contrats.py --accord 'oui'"},
                       {"command": "rm /tmp/a; ls entrees/11_verifications"}, {}):
            self.assertEqual(garde(permis), 0, permis)


class TestReglages(unittest.TestCase):
    """Le hook, le skill et le contrôle GitHub sont branchés."""

    def test_hooks(self):
        hooks = json.loads((RACINE / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]
        commandes = {e: " ".join(h["command"] for x in l for h in x["hooks"]) for e, l in hooks.items()}
        self.assertIn("outils/contrats.py\" --garde", commandes["PreToolUse"])
        self.assertIn("outils/contrats.py\" --hook", commandes["PostToolUse"])
        self.assertIn("outils/contrats.py\" --hook", commandes["Stop"])

    def test_skill_et_controle_github(self):
        self.assertTrue((RACINE / ".claude/skills/contrats/SKILL.md").read_text(encoding="utf-8").startswith("---\nname: contrats\n"))
        self.assertIn("outils/contrats.py --verifier", (RACINE / ".github/workflows/tests.yml").read_text(encoding="utf-8"))
        self.assertIn("contrats", (RACINE / "CLAUDE.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
