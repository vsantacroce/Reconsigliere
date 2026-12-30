"""Enferme les tests dans un dossier temporaire. Chaque fichier de tests l'importe avant le programme.

Le 30.12.2026, des tests lancés sous Windows ont écrit dans le vrai dossier OneDrive : ils remplaçaient Path.home, mais pas la variable
OneDriveCommercial, et la fausse boîte de question répondait « oui » au passage vers le OneDrive de l'entreprise.

À l'import :
1. les dossiers personnels, de réglages et temporaires deviennent des sous-dossiers de BASE, et les variables OneDrive disparaissent ;
2. le dossier de travail par défaut est dans BASE ;
3. toute écriture faite par Python hors de BASE arrête la série aussitôt, même dans un autre fil ou sous un « except ».

Les programmes extérieurs lancés par un test (git, LibreOffice) reçoivent les mêmes variables, mais leurs écritures ne sont pas surveillées.
"""

import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

ARRET = 86   # code de sortie de Python quand la série est arrêtée ici


def arreter(raison: str) -> None:
    """Arrêt immédiat : une erreur ordinaire serait avalée par la fenêtre ou par un « except », et la copie continuerait."""
    try:
        sys.__stderr__.write(f"\nSÉRIE DE TESTS ARRÊTÉE : {raison}\nLes tests n'écrivent que dans {BASE or 'un dossier temporaire'} "
                             "(voir tests/isolement.py).\n")
        sys.__stderr__.flush()
    finally:
        os._exit(ARRET)


def _reel(chemin) -> str:
    return os.path.normcase(os.path.realpath(os.fsdecode(chemin)))


def _dans(chemin: str, dossier: str) -> bool:
    return chemin == dossier or chemin.startswith(dossier.rstrip(os.sep) + os.sep)


# ---------------------------------------------------------------- un dossier temporaire, et rien d'autre

BASE = ""
_NUAGES = [os.environ[v] for v in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer") if os.environ.get(v)]
_temporaire = _reel(tempfile.gettempdir())
if any(_dans(_temporaire, _reel(n)) for n in _NUAGES) or any(p.lower().startswith("onedrive") for p in Path(_temporaire).parts):
    arreter(f"le dossier temporaire de ce PC est dans un OneDrive ({_temporaire}).")

BASE = Path(os.path.realpath(tempfile.mkdtemp(prefix="rt_")))
_BASE = _reel(BASE)
atexit.register(shutil.rmtree, BASE, ignore_errors=True)

if "XAUTHORITY" not in os.environ and (Path.home() / ".Xauthority").exists():
    os.environ["XAUTHORITY"] = str(Path.home() / ".Xauthority")   # Linux : l'accès à l'écran est lu dans le dossier personnel
for _v in [v for v in os.environ if v.upper().startswith(("ONEDRIVE", "RECONSIGLIERE_"))]:
    del os.environ[_v]
for _dossier, _variables in {"maison": ("HOME", "USERPROFILE"), "reglages": ("APPDATA", "XDG_CONFIG_HOME"),
                             "programmes": ("LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CACHE_HOME"), "tmp": ("TMPDIR", "TEMP", "TMP")}.items():
    (BASE / _dossier).mkdir()
    os.environ.update({v: str(BASE / _dossier) for v in _variables})
tempfile.tempdir = str(BASE / "tmp")


# ---------------------------------------------------------------- la garde

_ECRITURE = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_VIDES = {os.path.normcase(os.devnull), _reel(os.devnull)}
# Événement de Python → position de chaque chemin touché, et de son dossier ouvert (dir_fd) s'il y en a un.
_CHEMINS = {"os.mkdir": ((0, 2),), "os.remove": ((0, 1),), "os.rmdir": ((0, 1),), "os.rename": ((0, 2), (1, 3)), "os.link": ((1, 3),),
            "os.symlink": ((1, 2),), "os.truncate": ((0, None),), "os.chmod": ((0, 2),), "os.utime": ((0, 3),), "shutil.rmtree": ((0, 1),),
            "shutil.copyfile": ((1, None),), "_winapi.CopyFile2": ((1, None),)}


def _verifier(chemin, dossier_ouvert=None) -> None:
    if not isinstance(chemin, (str, bytes, os.PathLike)):
        return   # un fichier déjà ouvert : contrôlé à son ouverture
    texte = os.fsdecode(chemin)
    if isinstance(dossier_ouvert, int) and dossier_ouvert >= 0 and not os.path.isabs(texte):
        texte = os.path.join(os.path.realpath(f"/proc/self/fd/{dossier_ouvert}"), texte)
    if os.path.normcase(texte) in _VIDES or "__pycache__" in Path(texte).parts:
        return
    reel = _reel(texte)
    if reel not in _VIDES and not _dans(reel, _BASE):
        arreter(f"écriture hors du dossier temporaire ({texte}).")


def _garde(evenement: str, args: tuple) -> None:
    if evenement == "open":
        chemin, mode, drapeaux = args
        if (isinstance(mode, str) and set(mode) & set("wax+")) or (isinstance(drapeaux, int) and drapeaux & _ECRITURE):
            _verifier(chemin)
    elif evenement in _CHEMINS:
        for i, d in _CHEMINS[evenement]:
            _verifier(args[i], args[d] if d is not None and d < len(args) else None)


sys.addaudithook(_garde)


# ---------------------------------------------------------------- le dossier de travail

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reconsigliere import config  # noqa: E402

_definir_racine = config.definir_racine


def definir_racine(racine) -> None:
    if not _dans(_reel(racine), _BASE):
        arreter(f"dossier de travail hors du dossier temporaire ({racine}).")
    _definir_racine(racine)


config.definir_racine = definir_racine
config.definir_racine(BASE / "travail")
