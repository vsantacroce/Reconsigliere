"""La fenêtre se rouvre sur le même écran, à la même taille, agrandie si elle l'était. Gardé dans les réglages de ce PC."""

from __future__ import annotations

import re
import sys

from . import installation

REGLAGE = "fenetre"
_PLACE = re.compile(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)")
ATTENDRE = 1000   # valeur fixe : millisecondes sans mouvement avant de retenir, pour ne pas écrire pendant qu'on déplace la fenêtre


def lire(texte) -> tuple[int, int, int, int] | None:
    """(largeur, hauteur, gauche, haut). À gauche ou au-dessus de l'écran principal, la place est négative."""
    trouve = _PLACE.fullmatch(texte) if isinstance(texte, str) else None
    return tuple(int(x) for x in trouve.groups()) if trouve else None


def visible(racine, place: tuple[int, int, int, int]) -> bool:
    """Le haut de la fenêtre est sur un écran branché : un deuxième écran a pu être retiré depuis."""
    largeur, _hauteur, gauche, haut = place
    x, y = gauche + largeur // 2, haut + 10   # valeur fixe : dans la barre du titre
    if not sys.platform.startswith("win"):
        return 0 <= x < racine.winfo_screenwidth() and 0 <= y < racine.winfo_screenheight()
    import ctypes
    from ctypes import wintypes
    trouver = ctypes.WinDLL("user32").MonitorFromPoint
    trouver.argtypes, trouver.restype = [wintypes.POINT, wintypes.DWORD], wintypes.HMONITOR
    return bool(trouver(wintypes.POINT(x, y), 0))   # valeur fixe : 0, ne pas chercher l'écran le plus proche


def agrandie(racine) -> bool:
    return racine.state() == "zoomed" if sys.platform.startswith("win") else bool(racine.attributes("-zoomed"))


def agrandir(racine) -> None:
    racine.state("zoomed") if sys.platform.startswith("win") else racine.attributes("-zoomed", True)


class Place:
    def __init__(self, racine, normale: str) -> None:
        """`normale` : la taille de la première ouverture."""
        self.racine, self.prevu = racine, ""
        lu = installation.lire_reglages().get(REGLAGE)
        lu = lu if isinstance(lu, dict) else {}
        place = lire(lu.get("place"))
        if place and visible(racine, place):
            racine.geometry(lu["place"])
            if lu.get("agrandie") is True:
                agrandir(racine)
            self.taille = place[:2]
        else:
            racine.geometry(normale)
            self.taille = tuple(int(x) for x in normale.split("x"))
        racine.bind("<Configure>", self._bouge, add="+")

    def _bouge(self, e) -> None:
        if e.widget is self.racine:
            if self.prevu:
                self.racine.after_cancel(self.prevu)
            self.prevu = self.racine.after(ATTENDRE, self.retenir)

    def fermer(self) -> None:
        if self.prevu:
            self.racine.after_cancel(self.prevu)
        self.retenir()

    def retenir(self) -> None:
        self.prevu = ""
        r = self.racine
        if r.state() not in ("normal", "zoomed"):   # réduite dans la barre des tâches : la place d'avant reste bonne
            return
        grande = agrandie(r)
        if grande:   # la taille d'avant l'agrandissement, sur l'écran où elle est maintenant
            place = f"{self.taille[0]}x{self.taille[1]}+{r.winfo_rootx()}+{r.winfo_rooty()}"
        else:
            place = r.geometry()
            if (lu := lire(place)) is None:
                return
            self.taille = lu[:2]
        voulu = {"place": place, "agrandie": grande}
        try:
            if installation.lire_reglages().get(REGLAGE) != voulu:
                installation.ecrire_reglage(REGLAGE, voulu)
        except OSError:   # un confort, jamais un blocage
            pass
