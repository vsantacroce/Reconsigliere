"""Les tableaux à la taille voulue : colonnes réglées à la souris, Ctrl + molette pour les cases et le texte, quadrillage.

Les tailles choisies sont gardées dans les réglages de ce PC, jamais dans le dossier de travail : chaque écran a les siennes.
"""

from __future__ import annotations

import re
import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont
from tkinter import ttk

from . import installation
from .affichage import px

NORMAL, GRAS, TITRE = "ReconsigliereTableau", "ReconsigliereTableauGras", "ReconsigliereTableauTitre"   # polices qui suivent la molette
REGLAGE = "tableaux"
PETIT, GRAND, PAS = 0.6, 3.0, 0.1   # valeur fixe : agrandissement le plus petit, le plus grand, et un cran de molette
MINIMUM, BORD = 24, 4               # valeur fixe : colonne la plus étroite, et zone où l'on attrape le bord d'une colonne
TRAIT = "#d0d5dd"
AIDE = "Ctrl + molette : taille des tableaux · bord d'un titre : largeur de la colonne"

_zoom = 1.0  # valeur fixe : taille normale tant que rien n'a été choisi
_polices: dict[str, tuple[tkfont.Font, int]] = {}
_abonnes: list[Callable[[], None]] = []


# ------------------------------------------------------------ réglages et agrandissement

def _reglages() -> dict:
    lu = installation.lire_reglages().get(REGLAGE)
    return lu if isinstance(lu, dict) else {}


def _retenir(**changes) -> None:
    try:
        installation.ecrire_reglage(REGLAGE, {**_reglages(), **changes})
    except OSError:   # la taille reste bonne jusqu'à la fermeture
        pass


def _borner(valeur) -> float:
    return min(GRAND, max(PETIT, round(float(valeur), 1))) if isinstance(valeur, (int, float)) else 1.0  # valeur fixe : taille normale


def installer(racine: tk.Tk) -> None:
    """À appeler une fois, avant de construire les onglets."""
    global _zoom
    _zoom = _borner(_reglages().get("zoom"))
    _polices.clear()
    _abonnes.clear()
    for nom, modele, graisse in ((NORMAL, "TkDefaultFont", None), (GRAS, "TkDefaultFont", "bold"), (TITRE, "TkHeadingFont", None)):
        reglage = tkfont.nametofont(modele, root=racine).actual()
        reglage["size"] = tkfont.nametofont(modele, root=racine).cget("size")
        if graisse:
            reglage["weight"] = graisse
        _polices[nom] = tkfont.Font(root=racine, name=nom, **reglage), reglage["size"]
    _regler_polices(racine)
    style = ttk.Style(racine)
    style.configure("Treeview", font=NORMAL)
    style.configure("Treeview.Heading", font=TITRE)
    style.configure("Tableau.TButton", font=NORMAL)
    style.configure("Tableau.TLabel", font=NORMAL)
    for classe in ("Treeview", "all"):
        racine.bind_class(classe, "<Control-MouseWheel>", _molette)
        racine.bind_class(classe, "<Control-Button-4>", lambda _e: agrandir(racine, 1))    # molette sous Linux
        racine.bind_class(classe, "<Control-Button-5>", lambda _e: agrandir(racine, -1))
    racine.bind_class("all", "<Control-Key-0>", lambda _e: agrandir(racine, 0))


def _regler_polices(racine) -> None:
    for police, taille in _polices.values():
        police.configure(size=(1 if taille > 0 else -1) * max(5, round(abs(taille) * _zoom)))  # valeur fixe : texte le plus petit
    ligne = _polices[NORMAL][0].metrics("linespace")
    ttk.Style(racine).configure("Treeview", rowheight=round(ligne * 1.35))  # valeur fixe : hauteur des lignes


_reste = 0


def _molette(e) -> str:
    """Un pavé tactile envoie de petits mouvements : ils s'additionnent jusqu'à un cran."""
    global _reste
    _reste += e.delta
    crans = int(_reste / 120)  # valeur fixe : un cran de molette sous Windows
    if crans:
        _reste -= crans * 120  # valeur fixe : un cran de molette sous Windows
        agrandir(e.widget, crans)
    return "break"


def agrandir(widget, crans: int) -> str:
    """Tous les tableaux grandissent ou rétrécissent ensemble. 0 cran : retour à la taille normale."""
    global _zoom
    voulu = _borner(_zoom + crans * PAS) if crans else 1.0  # valeur fixe : taille normale
    if voulu != _zoom:
        _zoom = voulu
        racine = widget.nametowidget(".")
        _regler_polices(racine)
        for t in _tous(racine):
            t.reglage.appliquer()
        for f in _abonnes:
            f()
        _retenir(zoom=_zoom)
    return "break"


def _tous(w):
    for x in w.winfo_children():
        if hasattr(x, "reglage"):
            yield x
        yield from _tous(x)


def au_changement(f: Callable[[], None]) -> None:
    """`f` est appelée quand la taille change : pour ce qui n'est pas un tableau de colonnes, comme les petits carrés."""
    _abonnes.append(f)


def cote(pixels: int) -> int:
    """Une taille pensée à 100 %, agrandie comme l'écran et comme les tableaux."""
    return round(px(pixels) * _zoom)


# ------------------------------------------------------------ colonnes et quadrillage d'un tableau

class Reglage:
    """Les largeurs d'un tableau. Celles choisies à la souris remplacent celles du programme."""

    def __init__(self, t: ttk.Treeview) -> None:
        self.t, self.traits, self.prevu = t, [], ""   # prevu : le dessin du quadrillage déjà demandé
        self.lire()
        t.bindtags(("Reglage", *t.bindtags()))
        t.bind_class("Reglage", "<ButtonPress-1>", lambda e: e.widget.reglage.prendre(e))
        t.bind_class("Reglage", "<B1-Motion>", lambda e: e.widget.reglage.tirer(e))
        t.bind_class("Reglage", "<ButtonRelease-1>", lambda e: e.widget.reglage.lacher())
        t.bind_class("Reglage", "<Configure>", lambda e: e.widget.reglage.appliquer())
        t.bind_class("Reglage", "<Map>", lambda e: e.widget.reglage.prevoir())
        t.bind_class("Reglage", "<Destroy>", lambda e: e.widget.reglage.fermer())
        for option in ("xscrollcommand", "yscrollcommand"):   # défiler ou remplir déplace le quadrillage
            suite = str(t.cget(option))
            t.configure(**{option: lambda *a, suite=suite: (suite and t.tk.call(suite, *a), self.prevoir())[1]})

    def lire(self) -> None:
        """Prend les largeurs que le programme vient de donner aux colonnes."""
        t = self.t
        self.colonnes = [*(["#0"] if "tree" in str(t.cget("show")) else []), *t["columns"]]
        self.largeurs = {c: t.column(c, "width") / px(100) * 100 for c in self.colonnes}  # valeur fixe : largeur à 100 %
        self.etirables = [c for c in self.colonnes if t.column(c, "stretch")]
        self.cle = " | ".join(re.sub(r"\d+", "", t.heading(c, "text")).strip() for c in self.colonnes)   # sans l'année : la même taille chaque année
        gardees = _reglages().get("largeurs", {}).get(self.cle)
        self.choisies = isinstance(gardees, list) and len(gardees) == len(self.colonnes) and all(isinstance(x, (int, float)) for x in gardees)
        if self.choisies:
            self.largeurs = dict(zip(self.colonnes, gardees))
        self.tiree: tuple | None = None
        for c in self.colonnes:
            t.column(c, stretch=False, minwidth=px(MINIMUM))
        self.appliquer()

    def appliquer(self) -> None:
        """Donne sa largeur à chaque colonne. Un texte long prend la place libre, tant que rien n'a été réglé à la souris."""
        larges = {c: max(px(MINIMUM), cote(w)) for c, w in self.largeurs.items()}
        libre = self.t.winfo_width() - 2 - sum(larges.values())  # valeur fixe : bords du tableau
        if self.etirables and not self.choisies and libre > 0:
            for c in self.etirables:
                larges[c] += libre // len(self.etirables)
        for c, w in larges.items():
            if self.t.column(c, "width") != w:
                self.t.column(c, width=w)
        self.prevoir()

    def ajuster(self, colonne: str) -> None:
        """La colonne prend la largeur de son plus long texte, sauf si elle a été réglée à la souris."""
        if self.choisies:
            return
        textes = [str(self.t.set(i, colonne)) for i in self.t.get_children()]
        police = _polices[GRAS][0]
        self.largeurs[colonne] = (max(map(police.measure, textes), default=0) / _zoom / px(100) * 100 + 14)  # valeur fixe : marge autour du texte
        self.appliquer()

    # -------- à la souris

    def bords(self) -> dict[str, int]:
        """{colonne : position de son bord droit à l'écran}."""
        larges = [self.t.column(c, "width") for c in self.colonnes]
        x = 1 - round(self.t.xview()[0] * sum(larges))  # valeur fixe : bord du tableau
        return {c: (x := x + w) for c, w in zip(self.colonnes, larges)}

    def prendre(self, e) -> str | None:
        if self.t.identify_region(e.x, e.y) not in ("heading", "separator"):
            return None
        colonne = next((c for c, x in reversed(self.bords().items()) if abs(x - e.x) <= px(BORD)), None)
        if colonne is None:
            return None
        self.tiree = colonne, e.x, self.t.column(colonne, "width")
        return "break"

    def tirer(self, e) -> str | None:
        if self.tiree is None:
            return None
        if not self.choisies:   # les autres colonnes gardent la largeur que l'on voit
            self.choisies = True
            self.largeurs = {c: self.t.column(c, "width") / cote(100) * 100 for c in self.colonnes}  # valeur fixe : largeur à 100 %
        colonne, depart, largeur = self.tiree
        self.largeurs[colonne] = max(px(MINIMUM), largeur + e.x - depart) / cote(100) * 100  # valeur fixe : largeur à 100 %
        self.appliquer()
        return "break"

    def lacher(self) -> str | None:
        if self.tiree is None:
            return None
        self.tiree = None
        if self.choisies:
            _retenir(largeurs={**_reglages().get("largeurs", {}), self.cle: [round(self.largeurs[c], 1) for c in self.colonnes]})
        return "break"

    # -------- le quadrillage

    def prevoir(self) -> None:
        """Une seule fois, quand le tableau a fini de se dessiner."""
        if not self.prevu:
            self.prevu = self.t.after_idle(self._quadriller)

    def _quadriller(self) -> None:
        self.prevu = ""
        places = self._places() if self.t.winfo_viewable() else []
        while len(self.traits) < len(places):
            self.traits.append(tk.Frame(self.t, background=TRAIT))
        for trait, place in zip(self.traits, places):
            trait.place(**place)
        for trait in self.traits[len(places):]:
            trait.place_forget()

    def fermer(self) -> None:
        if self.prevu:
            self.t.after_cancel(self.prevu)
            self.prevu = "fermé"

    def _places(self) -> list[dict]:
        t = self.t
        premiere = next((i for y in range(1, t.winfo_height(), 4) if (i := t.identify_row(y)) and t.bbox(i)), None)  # valeur fixe : pas de recherche
        if premiere is None:
            return []
        _x, haut, _l, ligne = t.bbox(premiere)
        bas = haut
        while bas < t.winfo_height() and t.identify_row(bas + ligne // 2):
            bas += ligne
        bas, bords = min(bas, t.winfo_height()), list(self.bords().values())
        droite = min(bords[-1], t.winfo_width())
        return [{"x": x - 1, "y": haut, "width": 1, "height": bas - haut} for x in bords if 0 < x <= t.winfo_width()] + [
            {"x": 1, "y": y - 1, "width": droite - 1, "height": 1} for y in range(haut + ligne, bas + 1, ligne)]


def regler(t: ttk.Treeview) -> Reglage:
    """À appeler quand les colonnes et les défilements du tableau sont posés, et chaque fois que ses colonnes changent."""
    if hasattr(t, "reglage"):
        t.reglage.lire()
    else:
        t.reglage = Reglage(t)
    return t.reglage
