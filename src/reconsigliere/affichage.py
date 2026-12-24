"""Échelle de l'écran : la même taille de texte et de colonnes à 100, 125, 150 et 200 % d'agrandissement Windows."""

from __future__ import annotations

import os
import subprocess
import sys

POINTS_PAR_POUCE = 72
DPI_NORMAL = 96                         # Windows à 100 %
DEJA_RELANCE = "RECONSIGLIERE_RELANCE"  # évite de relancer sans fin
SANS_MISE_A_JOUR = "RECONSIGLIERE_SANS_MISE_A_JOUR"
_facteur = 1.0  # valeur fixe : affichage à 100 % tant que la fenêtre n'est pas ouverte


def nettete() -> None:
    """À appeler avant la toute première fenêtre : Tk garde l'échelle lue à ce moment-là jusqu'à la fin du programme."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001 - ancien Windows, ou déjà réglé
            pass


def dpi_ecran() -> int | None:
    """Points par pouce annoncés par Windows, None ailleurs."""
    if not sys.platform.startswith("win"):
        return None
    try:
        import ctypes
        return int(ctypes.windll.user32.GetDpiForSystem()) or None
    except Exception:  # noqa: BLE001 - ancien Windows
        return None


def regler(racine) -> float:
    """Lit l'échelle de la fenêtre ; px() et taille() s'en servent ensuite."""
    global _facteur
    _facteur = max(1.0, float(racine.tk.call("tk", "scaling")) * POINTS_PAR_POUCE / DPI_NORMAL)  # valeur fixe : jamais sous 100 %
    return _facteur


def px(pixels: int) -> int:
    """Une largeur pensée à 100 %, agrandie comme le texte."""
    return round(pixels * _facteur)


def taille(fenetre, largeur: int, hauteur: int) -> str:
    """Taille d'une petite fenêtre, agrandie comme le texte et bornée à l'écran."""
    return f"{min(px(largeur), fenetre.winfo_screenwidth() - 40)}x{min(px(hauteur), fenetre.winfo_screenheight() - 80)}"


def echelle_juste(racine) -> bool:
    """Faux si une fenêtre ouverte avant nettete() a laissé à Tk une échelle différente de celle de l'écran."""
    dpi = dpi_ecran()
    return dpi is None or abs(float(racine.tk.call("tk", "scaling")) * POINTS_PAR_POUCE - dpi) <= 2


def relancer() -> bool:
    """Rouvre le programme dans un processus neuf, une seule fois. Vrai si c'est parti : celui-ci doit alors se fermer."""
    if os.environ.get(DEJA_RELANCE):
        return False
    lanceur = os.path.abspath(sys.argv[0]) if sys.argv and sys.argv[0].lower().endswith((".py", ".pyw")) else ""
    if not os.path.isfile(lanceur):
        return False
    try:
        subprocess.Popen([sys.executable, lanceur], env={**os.environ, DEJA_RELANCE: "1", SANS_MISE_A_JOUR: "1"})
    except OSError:
        return False
    return True
