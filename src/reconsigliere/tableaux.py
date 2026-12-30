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
SERRE = "Serre.Treeview"   # le style d'un tableau dont toutes les lignes doivent se voir ensemble, comme les douze mois
REGLAGE = "tableaux"
PETIT, GRAND, PAS = 0.6, 3.0, 0.1   # valeur fixe : agrandissement le plus petit, le plus grand, et un cran de molette
MINIMUM, BORD = 24, 4               # valeur fixe : colonne la plus étroite, et zone où l'on attrape le bord d'une colonne
TOUJOURS_VISIBLES = ("Total", "Année")   # dernière colonne qui reste à droite quand les mois dépassent la fenêtre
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


def _largeurs_gardees(cle: str, nombre: int) -> list | None:
    gardees = _reglages().get("largeurs", {}).get(cle)
    return gardees if isinstance(gardees, list) and len(gardees) == nombre and all(isinstance(x, (int, float)) for x in gardees) else None


def _garder_largeurs(cle: str, largeurs) -> None:
    _retenir(largeurs={**_reglages().get("largeurs", {}), cle: [round(x, 1) for x in largeurs]})


def _cle(titres) -> str:
    """Un tableau est reconnu par ses titres, sans l'année : la même taille chaque année."""
    return " | ".join(re.sub(r"\d+", "", t).strip() for t in titres)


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
    ttk.Style(racine).configure(SERRE, rowheight=round(ligne * 1.18))       # valeur fixe : hauteur des lignes, quand toutes doivent se voir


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
    return round(pixels * _unite())


def _unite() -> float:
    """Combien de points d'écran pour un point pensé à 100 % ; sans arrondi, sinon les largeurs dérivent d'un point à chaque réglage."""
    return px(100_000) / 100_000 * _zoom  # valeur fixe : assez grand pour que l'arrondi ne compte pas


# ------------------------------------------------------------ colonnes et quadrillage d'un tableau

class Reglage:
    """Les largeurs d'un tableau. Celles choisies à la souris remplacent celles du programme."""

    def __init__(self, t: ttk.Treeview) -> None:
        self.t, self.traits, self.prevu = t, [], ""   # prevu : le dessin du quadrillage déjà demandé
        self.apres: Callable[[], None] | None = None  # à refaire après chaque dessin, comme les cases choisies
        self.fixe: ttk.Treeview | None = None         # la dernière colonne, quand elle doit rester visible à droite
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
        for action in ("insert", "delete"):
            setattr(t, action, lambda *a, faire=getattr(t, action), **k: (faire(*a, **k), self.prevoir())[0])

    def lire(self) -> None:
        """Prend les largeurs que le programme vient de donner aux colonnes."""
        t = self.t
        self.colonnes = [*(["#0"] if "tree" in str(t.cget("show")) else []), *t["columns"]]
        self.largeurs = {c: t.column(c, "width") * _zoom / _unite() for c in self.colonnes}
        self.etirables = [c for c in self.colonnes if t.column(c, "stretch")]
        self.cle = _cle(t.heading(c, "text") for c in self.colonnes)
        gardees = _largeurs_gardees(self.cle, len(self.colonnes))
        self.choisies = gardees is not None
        if gardees:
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

    def fixer(self, larges: dict[str, int]) -> None:
        """Des largeurs calculées par la page, en points d'écran."""
        self.largeurs = {c: w / _unite() for c, w in larges.items()}
        self.appliquer()

    def ajuster(self, colonne: str) -> None:
        """La colonne prend la largeur de son plus long texte, sauf si elle a été réglée à la souris."""
        if self.choisies:
            return
        textes = [str(self.t.set(i, colonne)) for i in self.t.get_children()]
        police = _polices[GRAS][0]
        self.largeurs[colonne] = (max(map(police.measure, textes), default=0) / _unite() + 14)  # valeur fixe : marge autour du texte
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
        return self._saisir(colonne, e.x) if colonne is not None else None

    def _saisir(self, colonne: str, x: int) -> str:
        self.tiree = colonne, x, self.t.column(colonne, "width")
        return "break"

    def tirer(self, e) -> str | None:
        if self.tiree is None:
            return None
        if not self.choisies:   # les autres colonnes gardent la largeur que l'on voit
            self.choisies = True
            self.largeurs = {c: self.t.column(c, "width") / _unite() for c in self.colonnes}
        colonne, depart, largeur = self.tiree
        self.largeurs[colonne] = max(px(MINIMUM), largeur + e.x - depart) / _unite()
        self.appliquer()
        return "break"

    def lacher(self) -> str | None:
        if self.tiree is None:
            return None
        self.tiree = None
        if self.choisies:
            _garder_largeurs(self.cle, [self.largeurs[c] for c in self.colonnes])
        return "break"

    # -------- le quadrillage

    def prevoir(self) -> None:
        """Une seule fois, quand le tableau a fini de se dessiner."""
        if not self.prevu:
            self.prevu = self.t.after_idle(self._quadriller)

    def _quadriller(self) -> None:
        self.prevu = ""
        self._fixer()
        places = self._places() if self.t.winfo_viewable() else []
        while len(self.traits) < len(places):
            self.traits.append(tk.Frame(self.t, background=TRAIT))
        for trait, place in zip(self.traits, places):
            trait.place(**place)
            trait.lift()
        for trait in self.traits[len(places):]:
            trait.place_forget()
        if self.apres:
            self.apres()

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
        if self._fixee():
            gauche = t.winfo_width() - self._large_fixe()
            bords = [*(x for x in bords if x < gauche), gauche + 1, t.winfo_width()]  # valeur fixe : épaisseur d'un trait
        droite = min(bords[-1], t.winfo_width())
        return [{"x": x - 1, "y": haut, "width": 1, "height": bas - haut} for x in bords if 0 < x <= t.winfo_width()] + [
            {"x": 1, "y": y - 1, "width": droite - 1, "height": 1} for y in range(haut + ligne, bas + 1, ligne)]

    # -------- la colonne du total, toujours visible

    def _large_fixe(self) -> int:
        return self.t.column(self.colonnes[-1], "width") + 2  # valeur fixe : bords du tableau

    def _fixee(self) -> bool:
        """Vrai si le total est caché par le défilement : une copie de sa colonne reste alors à droite."""
        t = self.t
        return (len(self.colonnes) > 2 and t.heading(self.colonnes[-1], "text") in TOUJOURS_VISIBLES
                and self.bords()[self.colonnes[-1]] > t.winfo_width() + 1)  # valeur fixe : bord du tableau

    def _fixer(self) -> None:
        t = self.t
        if not self._fixee():
            if self.fixe:
                self.fixe.place_forget()
            return
        if self.fixe is None:
            f = self.fixe = ttk.Treeview(t, columns=("0",), show="headings", selectmode="none", takefocus=False)
            f.bindtags((str(f), "all"))
            f.bind("<ButtonPress-1>", self._cliquer)
            f.bind("<B1-Motion>", self.tirer)
            f.bind("<ButtonRelease-1>", lambda _e: self.lacher())
            for geste in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                f.bind(geste, lambda e, geste=geste: t.event_generate(geste, x=1, y=e.y, delta=e.delta if isinstance(e.delta, int) else 0))
            t.bind("<<TreeviewSelect>>", lambda _e: self._choisir_fixe(), add="+")
        f, derniere, large = self.fixe, self.colonnes[-1], self._large_fixe()
        f.configure(style=t.cget("style"))   # la même hauteur de ligne, sinon les totaux ne sont plus en face
        f.heading("0", text=t.heading(derniere, "text"))
        f.column("0", width=large - 2, minwidth=px(MINIMUM), stretch=False, anchor=t.column(derniere, "anchor"))  # valeur fixe : bords du tableau
        for tag in {tag for i in t.get_children() for tag in t.item(i, "tags")}:
            f.tag_configure(tag, **{k: v for k, v in t.tag_configure(tag).items() if v})
        f.delete(*f.get_children())
        for i in t.get_children():
            f.insert("", "end", iid=i, values=(t.set(i, derniere),), tags=t.item(i, "tags"))
        self._choisir_fixe()
        f.place(x=t.winfo_width() - large, y=0, width=large, relheight=1)
        f.yview_moveto(t.yview()[0])

    def _choisir_fixe(self) -> None:
        if self.fixe:
            self.fixe.selection_set([i for i in self.t.selection() if self.fixe.exists(i)])

    def _cliquer(self, e) -> str | None:
        """Un clic sur le total vaut un clic sur sa ligne ; le bord du titre règle la largeur."""
        if self.fixe.identify_region(e.x, e.y) in ("heading", "separator"):
            return self._saisir(self.colonnes[-1], e.x) if self._large_fixe() - e.x <= px(BORD) + 2 else None  # valeur fixe : bords du tableau
        ligne = self.fixe.identify_row(e.y)
        if ligne:
            self.t.selection_set(ligne)
        return "break"


# ------------------------------------------------------------ une page faite de cases, comme Impôt à la source

class ReglageGrille:
    """Les mêmes gestes pour des cases posées une à une. Les cases demandent peu de place : c'est la colonne qui décide."""

    def __init__(self, cadre: tk.Frame, total_en_bas: bool = False, total_a_droite: bool = True) -> None:
        """`cadre` : la grille, dans une page qui défile (fenetre._page_defilante). `total_en_bas` : la dernière ligne reste visible.
        `total_a_droite` : la dernière colonne aussi."""
        self.cadre, self.toile, self.total_a_droite = cadre, cadre.master.master, total_a_droite
        self.fixe = tk.Frame(cadre.master, background=TRAIT)   # copie de la dernière colonne, gardée visible à droite
        self.bas = tk.Frame(self.toile, background=TRAIT) if total_en_bas else None   # copie de la dernière ligne, gardée visible en bas
        self.titres: list[tk.Label] = []
        self.largeurs: list[float] = []
        self.choisies, self.tiree, self.prevu = False, None, ""
        au_changement(self.appliquer)
        suite = str(self.toile.cget("xscrollcommand"))
        self.toile.configure(xscrollcommand=lambda *a: (self.toile.tk.call(suite, *a), self.prevoir())[1])
        if total_en_bas:
            suite_y = str(self.toile.cget("yscrollcommand"))
            self.toile.configure(yscrollcommand=lambda *a: (self.toile.tk.call(suite_y, *a), self.prevoir())[1])
        for w in (self.toile, cadre):
            w.bind("<Configure>", lambda _e: self.prevoir(), add="+")
        self.toile.bind("<Destroy>", lambda _e: self.fermer(), add="+")

    def lire(self, egales: range = range(0)) -> None:
        """À appeler quand les cases sont posées, titres sur la première ligne. `egales` : colonnes de même largeur, comme les mois."""
        self.titres = sorted(self.cadre.grid_slaves(row=0), key=lambda w: int(w.grid_info()["column"]))
        self.cle = "Cases | " + _cle(w.cget("text") for w in self.titres)
        gardees = _largeurs_gardees(self.cle, len(self.titres))
        self.choisies = gardees is not None
        if gardees:
            self.largeurs = list(gardees)
        else:
            self.largeurs = [max(self._large(w) for w in self.cadre.grid_slaves(column=c)) for c in range(len(self.titres))]
            for c in egales:
                self.largeurs[c] = max(self.largeurs[i] for i in egales)
        for c, w in enumerate(self.titres):
            self._ecouter(w, c)
        self.appliquer()

    @staticmethod
    def _large(w) -> float:
        if w.winfo_class() not in ("Label", "Button"):
            return 0
        police = tkfont.nametofont(str(w.cget("font")), root=w)
        texte = max(map(police.measure, w.cget("text").split("\n")))
        return texte / _unite() + 18  # valeur fixe : marge autour du texte, à 100 %

    def appliquer(self) -> None:
        for c, large in enumerate(self.largeurs):
            self.cadre.columnconfigure(c, minsize=max(px(MINIMUM), cote(large)))
        self.toile.event_generate("<Configure>")   # la page revoit son défilement en largeur
        self.prevoir()

    # -------- à la souris

    def _ecouter(self, w, c: int) -> None:
        w.bind("<Motion>", lambda e: w.configure(cursor="sb_h_double_arrow" if self._colonne(e, c) is not None else ""))
        w.bind("<ButtonPress-1>", lambda e: self.prendre(e, c))
        w.bind("<B1-Motion>", self.tirer)
        w.bind("<ButtonRelease-1>", lambda _e: self.lacher())

    def _colonne(self, e, c: int) -> int | None:
        """La colonne dont le bord droit est sous la souris."""
        if e.x >= e.widget.winfo_width() - px(BORD):
            return c
        return c - 1 if e.x <= px(BORD) and c and e.widget.master is self.cadre else None

    def prendre(self, e, c: int) -> None:
        colonne = self._colonne(e, c)
        self.tiree = None if colonne is None else (colonne, e.x_root, self.cadre.grid_bbox(colonne, 0)[2])

    def tirer(self, e) -> None:
        if self.tiree is None:
            return
        colonne, depart, large = self.tiree
        self.choisies = True
        self.largeurs[colonne] = max(px(MINIMUM), large + e.x_root - depart) / _unite()
        self.appliquer()

    def lacher(self) -> None:
        if self.tiree and self.choisies:
            _garder_largeurs(self.cle, self.largeurs)
        self.tiree = None

    # -------- la dernière colonne, toujours visible

    def prevoir(self) -> None:
        if not self.prevu:
            self.prevu = self.toile.after_idle(self._fixer)

    def fermer(self) -> None:
        if self.prevu and self.prevu != "fermé":
            self.toile.after_cancel(self.prevu)
        self.prevu = "fermé"

    def _fixer(self) -> None:
        self.prevu = ""
        if self.total_a_droite:
            self._fixer_colonne()
        if self.bas is not None:
            self._fixer_ligne()

    def _fixer_ligne(self) -> None:
        """Tant que la ligne du total est plus bas que la fenêtre, sa copie reste au bord du bas."""
        derniere = self.cadre.grid_size()[1] - 1   # -1 : la grille est vide
        cases = sorted(self.cadre.grid_slaves(row=derniere) if derniere >= 0 else [], key=lambda w: int(w.grid_info()["column"]))
        haut = round(self.toile.canvasy(0))
        fin = self.cadre.winfo_y() + cases[0].winfo_y() + cases[0].winfo_height() if cases else 0
        if fin <= haut + self.toile.winfo_height():
            self.bas.place_forget()
            return
        copies = self.bas.winfo_children()
        while len(copies) < len(cases):
            copies.append(tk.Label(self.bas))
        gauche, large = round(self.toile.canvasx(0)), self.toile.winfo_width()
        derniere = cases[-1].winfo_x() + cases[-1].winfo_width() - gauche   # le total de la ligne reste aussi à droite
        for c, w in zip(copies, cases):
            c.configure(**{o: w.cget(o) for o in ("text", "background", "font", "anchor", "padx", "pady")})
            recul = max(0, derniere - large) if w is cases[-1] else 0
            c.place(x=w.winfo_x() - gauche - recul, y=1, width=w.winfo_width(), height=w.winfo_height())
        copies[-1].lift()
        self.bas.place(x=0, rely=1, anchor="sw", width=min(large, derniere + 1), height=cases[0].winfo_height() + 2)  # valeur fixe : deux traits
        self.bas.lift()

    def _fixer_colonne(self) -> None:
        cases = sorted((w for w in self.cadre.grid_slaves(column=len(self.titres) - 1) if w.winfo_class() == "Label"),
                       key=lambda w: int(w.grid_info()["row"])) if self.titres else []
        droite = round(self.toile.canvasx(self.toile.winfo_width()))
        if not cases or cases[0].winfo_x() + cases[0].winfo_width() <= droite:
            self.fixe.place_forget()
            return
        copies = self.fixe.winfo_children()
        if self.tiree is None and [c.cget("text") for c in copies] != [w.cget("text") for w in cases]:
            for c in copies:
                c.destroy()
            copies = [tk.Label(self.fixe, **{o: w.cget(o) for o in ("text", "background", "font", "anchor", "padx", "pady")}) for w in cases]
            self._ecouter(copies[0], len(self.titres) - 1)
        for c, w in zip(copies, cases):
            c.configure(cursor=w.cget("cursor"))
            if w is not cases[0]:   # un clic sur la copie vaut un clic sur la case ; le titre, lui, règle la largeur
                c.bind("<ButtonRelease-1>", lambda _e, w=w: w.event_generate("<ButtonRelease-1>"))
            c.place(x=1, y=w.winfo_y(), width=w.winfo_width(), height=w.winfo_height())
        large = cases[0].winfo_width() + 2  # valeur fixe : un trait de chaque côté
        self.fixe.place(x=droite - large, y=0, width=large, height=self.cadre.winfo_height())
        self.fixe.lift()


def regler(t: ttk.Treeview) -> Reglage:
    """À appeler quand les colonnes et les défilements du tableau sont posés, et chaque fois que ses colonnes changent."""
    if hasattr(t, "reglage"):
        t.reglage.lire()
    else:
        t.reglage = Reglage(t)
    return t.reglage
