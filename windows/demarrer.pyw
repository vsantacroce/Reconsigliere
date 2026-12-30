"""Lanceur installé de Reconsigliere : met à jour le programme depuis GitHub, puis ouvre la fenêtre.

Ce fichier est copié par installer.ps1 dans %LOCALAPPDATA%\\Reconsigliere et lancé par l'icône du bureau.
À chaque ouverture :
1. il demande à GitHub le dernier commit de la branche suivie (main par défaut) ;
2. s'il est plus récent que la version installée, il télécharge le code et remplace le dossier app ;
3. il réinstalle les bibliothèques si requirements.txt a changé ;
4. il ouvre la fenêtre.

Une seule ouverture à la fois : si la fenêtre est déjà là, elle revient devant et rien n'est mis à jour.

Sans internet ou en cas d'erreur, la version déjà installée s'ouvre. Elle est gardée dans « app.ancien » tant que
la nouvelle n'est pas en place. Le dossier de données
(Documents\\Reconsigliere par défaut) n'est jamais touché.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request
import zipfile
from pathlib import Path

DEPOT = "vsantacroce/reconsigliere"
DELAI_RESEAU = 5  # secondes


def dossier_base() -> Path:
    if os.environ.get("RECONSIGLIERE_BASE"):
        return Path(os.environ["RECONSIGLIERE_BASE"])
    if sys.platform.startswith("win"):
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Reconsigliere"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "Reconsigliere"


BASE = dossier_base()
APP = BASE / "app"
ANCIEN = BASE / "app.ancien"   # la version d'avant, gardée jusqu'à ce que la nouvelle soit en place
FICHIER_VERSION = BASE / "version.txt"
FICHIER_BRANCHE = BASE / "branche.txt"
JOURNAL = BASE / "journal.txt"
VERROU = BASE / "verrou"
TITRE_FENETRE = "Reconsigliere — réconciliation et état de la société"   # le même que dans fenetre.py
ATTENTE = 0.5      # secondes entre deux essais quand une autre ouverture est en cours
ESSAIS_RENOMMAGE, PAUSE_RENOMMAGE = 20, 0.5   # dix secondes : Windows refuse tant qu'un autre programme (antivirus) lit un fichier du dossier
ATTENTE_MAX = 900  # secondes : une mise à jour avec des bibliothèques peut durer plusieurs minutes


def journaliser(texte: str) -> None:
    try:
        BASE.mkdir(parents=True, exist_ok=True)
        with JOURNAL.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + texte.rstrip() + "\n")
    except OSError:
        pass


def lire(chemin: Path, defaut: str = "") -> str:
    try:
        return chemin.read_text(encoding="utf-8").strip()
    except OSError:
        return defaut


def requete(url: str, accept: str | None = None) -> bytes:
    entetes = {"User-Agent": "Reconsigliere-updater"}
    if accept:
        entetes["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(url, headers=entetes), timeout=DELAI_RESEAU * 6) as r:
        return r.read()


def dernier_commit(branche: str) -> str:
    url = f"https://api.github.com/repos/{DEPOT}/commits/{urllib.request.quote(branche, safe='')}"
    with urllib.request.urlopen(urllib.request.Request(
            url, headers={"User-Agent": "Reconsigliere-updater", "Accept": "application/vnd.github.sha"}),
            timeout=DELAI_RESEAU) as r:
        return r.read().decode().strip()


def python_console() -> str:
    """pythonw.exe n'a pas de sortie : pip doit tourner avec python.exe, dans le même dossier."""
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe" and (exe.parent / "python.exe").exists():
        return str(exe.parent / "python.exe")
    return sys.executable


def installer_bibliotheques(requirements: Path) -> None:
    marqueur = BASE / "requirements.installe"
    if requirements.exists() and lire(marqueur) == requirements.read_text(encoding="utf-8").strip():
        return
    subprocess.run([python_console(), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                    "-r", str(requirements)],
                   check=True, capture_output=True, timeout=600,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    shutil.copyfile(requirements, marqueur)


def renommer(source: Path, but: Path) -> None:
    for essai in range(ESSAIS_RENOMMAGE):
        try:
            source.rename(but)
            return
        except OSError:
            if essai == ESSAIS_RENOMMAGE - 1:
                raise
            time.sleep(PAUSE_RENOMMAGE)


def complet(dossier: Path) -> bool:
    return (dossier / "src" / "reconsigliere").is_dir()


def remettre_l_ancienne() -> None:
    """Une mise à jour s'est arrêtée au milieu : la version d'avant reprend sa place."""
    if complet(APP) or not complet(ANCIEN):
        return
    shutil.rmtree(APP, ignore_errors=True)
    renommer(ANCIEN, APP)
    journaliser("mise à jour interrompue : la version d'avant est remise en place")


def programme_a_ouvrir() -> Path | None:
    """Le dossier de la version installée ; celui de la version d'avant si elle n'a pas pu être remise à sa place."""
    return next((d for d in (APP, ANCIEN) if complet(d)), None)


def mettre_a_jour(sha: str, afficher) -> None:
    afficher("Téléchargement de la nouvelle version…")
    contenu = requete(f"https://codeload.github.com/{DEPOT}/zip/{sha}")
    temporaire = BASE / "app.nouveau"
    remettre_l_ancienne()   # avant d'effacer « app.ancien » : c'est peut-être la seule version qui reste
    for d in (temporaire, ANCIEN):
        shutil.rmtree(d, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(contenu)) as z:
        z.extractall(temporaire)
    racines = [p for p in temporaire.iterdir() if p.is_dir()]
    if len(racines) != 1 or not complet(racines[0]):
        raise RuntimeError("archive inattendue")
    afficher("Installation des bibliothèques…")
    installer_bibliotheques(racines[0] / "requirements.txt")
    if APP.exists():
        renommer(APP, ANCIEN)
    try:
        renommer(racines[0], APP)
    except OSError:
        remettre_l_ancienne()
        raise
    FICHIER_VERSION.write_text(sha, encoding="utf-8")
    for d in (temporaire, ANCIEN):
        shutil.rmtree(d, ignore_errors=True)
    journaliser(f"mise à jour vers {sha}")
    # Le lanceur se met lui-même à jour pour la prochaine ouverture.
    nouveau_lanceur = APP / "windows" / "demarrer.pyw"
    try:
        ici = Path(__file__).resolve()
        if nouveau_lanceur.exists() and nouveau_lanceur.read_bytes() != ici.read_bytes():
            shutil.copyfile(nouveau_lanceur, ici)
    except OSError:
        pass


def nettete() -> None:
    """Avant la première fenêtre : Tk garde l'échelle lue à ce moment-là, et le programme s'ouvre ensuite dans le même processus."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001 - ancien Windows
            pass


class Ecran:
    """Petite fenêtre « Mise à jour… », créée seulement si une mise à jour a lieu."""

    def __init__(self) -> None:
        self.tk = None
        self.label = None

    def afficher(self, texte: str) -> None:
        try:
            import tkinter as tk
            if self.tk is None:
                nettete()
                self.tk = tk.Tk()
                self.tk.title("Reconsigliere")
                self.tk.resizable(False, False)
                self.label = tk.Label(self.tk, padx=32, pady=24, font=("Segoe UI", 11))
                self.label.pack()
                self.tk.update_idletasks()
                echelle = max(1.0, float(self.tk.tk.call("tk", "scaling")) * 72 / 96)
                largeur, hauteur = round(360 * echelle), round(100 * echelle)
                x = (self.tk.winfo_screenwidth() - largeur) // 2
                y = (self.tk.winfo_screenheight() - hauteur) // 2
                self.tk.geometry(f"{largeur}x{hauteur}+{x}+{y}")
            self.label.configure(text=texte)
            self.tk.update()
        except Exception:  # noqa: BLE001 - l'écran est un confort, jamais un blocage
            pass

    def fermer(self) -> None:
        if self.tk is not None:
            try:
                self.tk.destroy()
            except Exception:  # noqa: BLE001
                pass
            self.tk = None


def verifier_mise_a_jour() -> None:
    if os.environ.get("RECONSIGLIERE_SANS_MISE_A_JOUR"):
        return
    branche = lire(FICHIER_BRANCHE, "main") or "main"
    ecran = Ecran()
    try:
        sha = dernier_commit(branche)
        if sha and sha != lire(FICHIER_VERSION):
            ecran.afficher("Mise à jour de Reconsigliere…")
            mettre_a_jour(sha, ecran.afficher)
    except Exception:  # noqa: BLE001 - hors ligne ou GitHub indisponible : on ouvre la version installée
        journaliser("mise à jour impossible :\n" + traceback.format_exc())
    finally:
        ecran.fermer()
    try:
        remettre_l_ancienne()
    except OSError:
        journaliser("la version d'avant s'ouvre depuis app.ancien :\n" + traceback.format_exc())


def ramener_fenetre() -> bool:
    """Remet devant la fenêtre de Reconsigliere si elle est ouverte. Faux si elle ne l'est pas."""
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32")
        user32.FindWindowW.argtypes, user32.FindWindowW.restype = [wintypes.LPCWSTR, wintypes.LPCWSTR], wintypes.HWND
        for fonction in (user32.IsIconic, user32.SetForegroundWindow):
            fonction.argtypes = [wintypes.HWND]
        user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        fenetre = user32.FindWindowW(None, TITRE_FENETRE)
        if not fenetre:
            return False
        if user32.IsIconic(fenetre):
            user32.ShowWindow(fenetre, 9)   # 9 : sortir de la barre des tâches
        user32.SetForegroundWindow(fenetre)
        return True
    except Exception:  # noqa: BLE001 - un confort : au pire, le verrou suffit
        return False


def prendre_verrou():
    """Le fichier verrouillé, à garder ouvert jusqu'à la fin du programme, ou None si une autre ouverture le tient.

    Le système le libère tout seul quand le programme se ferme ou plante : il ne peut pas rester coincé.
    """
    BASE.mkdir(parents=True, exist_ok=True)
    fichier = VERROU.open("a+b")
    try:
        if sys.platform.startswith("win"):
            import msvcrt
            fichier.seek(0)
            msvcrt.locking(fichier.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fichier, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fichier.close()
        return None
    return fichier


def ouvrir() -> None:
    programme = programme_a_ouvrir()
    if programme is None:
        import tkinter.messagebox as mb
        mb.showerror("Reconsigliere", "Le programme n'est pas installé et la mise à jour a échoué.\n"
                                      f"Vérifie la connexion internet, puis relance.\n\nDétails : {JOURNAL}")
        return
    sys.path.insert(0, str(programme / "src"))
    os.environ["RECONSIGLIERE_COMMIT"] = lire(FICHIER_VERSION)[:7]
    from reconsigliere import fenetre
    fenetre.lancer()


def demarrer() -> None:
    fin = time.monotonic() + ATTENTE_MAX
    while True:
        if ramener_fenetre():
            return
        verrou = prendre_verrou()
        if verrou is not None:
            break
        if time.monotonic() > fin:
            journaliser("une autre ouverture est déjà en cours : abandon")
            return
        time.sleep(ATTENTE)
    try:
        verifier_mise_a_jour()
        ouvrir()
    finally:
        verrou.close()


if __name__ == "__main__":
    try:
        demarrer()
    except Exception:  # noqa: BLE001
        journaliser("erreur au lancement :\n" + traceback.format_exc())
        raise
