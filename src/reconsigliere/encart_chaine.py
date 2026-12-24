"""L'encart en haut de chaque page : ce qui entre, d'où, si c'est vérifié, et où ça va. Lu dans les contrats, comme « Voir la chaîne »."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import chaine, config
from .affichage import px
from .contrats import CONTRATS, EXTERIEUR, apres, avant
from .vue_chaine import COULEURS, montrer_page, page_affichee

DOCUMENT = "document à toi"


def texte(cle: str, etat: chaine.Etat) -> str:
    """« ✔ Salaires 2. Assurances : vérifié », « Classeur de paie : document à toi »."""
    if etat.statut == chaine.VERIFIEE:
        return f"✔ {CONTRATS[cle].titre} : vérifié"
    if etat.statut == chaine.HORS:
        return f"{CONTRATS[cle].titre} : {DOCUMENT}"
    return f"{CONTRATS[cle].titre} : {etat.detail or (chaine.A_VERIFIER if etat.statut == chaine.ATTEND else etat.statut)}"


class Encart:
    def __init__(self, parent, fenetre, onglet: str) -> None:
        self.f, self.onglet = fenetre, onglet
        self.montre: tuple | None = None   # (année, cases dessinées) : ne redessiner que ce qui change
        self.cases: dict[str, dict[str, tk.Label]] = {"entre": {}, "sort": {}}
        cadre = ttk.Frame(parent)
        cadre.pack(fill="x", pady=(0, 8))
        cadre.columnconfigure(1, weight=1)
        self.lignes = {}
        for r, (zone, titre) in enumerate((("entre", "Ce qui entre"), ("sort", "Où ça va"))):
            ttk.Label(cadre, text=titre, font=("Segoe UI", 10, "bold")).grid(row=r, column=0, sticky="nw", padx=(0, 10), pady=(3, 0))
            self.lignes[zone] = ttk.Frame(cadre, height=1)
            self.lignes[zone].grid(row=r, column=1, sticky="ew")
            self.lignes[zone].bind("<Configure>", lambda _e, z=zone: self._ranger(z))

    def actualiser(self) -> None:
        cle, annee = page_affichee(self.f, self.onglet)
        etats = chaine.Chaine()
        voulu = [("entre", c, texte(c, e), COULEURS[e.statut]) for c in avant(cle) for e in [etats.etat(c, annee)]]
        # Où ça va : des noms de pages, sans état, donc toujours neutres.
        voulu += [("sort", c, CONTRATS[c].titre, COULEURS[chaine.HORS]) for c in apres(cle)]
        if self.montre == (annee, voulu):
            return
        self.montre = annee, voulu
        for zone, ligne in self.lignes.items():
            for w in ligne.winfo_children():
                w.destroy()
            self.cases[zone] = {}
            for _z, c, mots, (fond, bord, encre) in [x for x in voulu if x[0] == zone]:
                case = tk.Label(ligne, text=mots, background=fond, foreground=encre, highlightthickness=1, highlightbackground=bord,
                                font=("Segoe UI", 9, "bold"), padx=px(8), pady=px(2), cursor="hand2")
                case.bind("<Button-1>", lambda _e, vers=c: self._ouvrir(vers))
                self.cases[zone][c] = case
            if not self.cases[zone]:
                self.cases[zone][""] = ttk.Label(ligne, style="Doux.TLabel", text="Aucune autre page pour l'instant.")
            self._ranger(zone)

    def _ranger(self, zone: str) -> None:
        """À la suite, puis à la ligne quand il n'y a plus de place."""
        ligne, x, y, haut = self.lignes[zone], 0, 0, 0
        for case in self.cases[zone].values():
            large, haut = case.winfo_reqwidth(), max(haut, case.winfo_reqheight())
            if x and x + large > ligne.winfo_width():
                x, y = 0, y + haut + px(3)
            case.place(x=x, y=y)
            x += large + px(6)
        if int(str(ligne.cget("height"))) != y + haut:
            ligne.configure(height=y + haut)

    def _ouvrir(self, cle: str) -> None:
        if CONTRATS[cle].genre == EXTERIEUR:
            self.f._ouvrir(config.RACINE / CONTRATS[cle].dossiers[0])
        else:
            montrer_page(self.f, cle, page_affichee(self.f, self.onglet)[1])
