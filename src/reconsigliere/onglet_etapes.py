"""Affichage d'une étape de l'onglet Salaires : le tableau de tous les employés, ou le détail de l'employé choisi."""

from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import ttk

from . import tableaux
from .affichage import px

LARGEURS = {"chf": 94, "date": 94, "texte": 130}
TEXTES_LONGS = ("Remarque", "Imputation", "Point")   # ils prennent la place libre
COULEURS = {"à payer": "#b35900", "à récupérer": "#1d4ed8", "incomplet": "#667085"}
CLAUDE = "#1d4ed8"   # le cadre d'une case changée par la télécommande


def lisible(v, genre: str = "chf") -> str:
    if v is None or v == "":
        return ""
    if isinstance(v, datetime):
        return f"{v:%d.%m.%Y}"
    if isinstance(v, (int, float)) and genre == "chf":
        return f"{v:,.2f}".replace(",", "'")
    return str(v)


def tableau(parent, hauteur: int) -> ttk.Treeview:
    """Tableau avec défilement dans les deux sens."""
    cadre = ttk.Frame(parent)
    cadre.pack(fill="both", expand=True)
    t = ttk.Treeview(cadre, show="headings", height=hauteur)
    vy = ttk.Scrollbar(cadre, orient="vertical", command=t.yview)
    vx = ttk.Scrollbar(cadre, orient="horizontal", command=t.xview)
    t.configure(yscrollcommand=vy.set, xscrollcommand=vx.set)
    t.grid(row=0, column=0, sticky="nsew")
    vy.grid(row=0, column=1, sticky="ns")
    vx.grid(row=1, column=0, sticky="ew")
    cadre.rowconfigure(0, weight=1)
    cadre.columnconfigure(0, weight=1)
    for etat, couleur in COULEURS.items():
        t.tag_configure(etat, foreground=couleur)
    t.tag_configure("titre", font=tableaux.GRAS)
    return t


def colonnes(t: ttk.Treeview, definition: list, etroites: bool = False, largeurs: dict[int, int] | None = None) -> None:
    """`largeurs` : {rang de la colonne : largeur à 100 %}, à la place de celle de son genre."""
    cles = [str(i) for i in range(len(definition))]
    t.configure(columns=cles)
    for i, (cle, (titre, genre)) in enumerate(zip(cles, definition)):
        largeur = 205 if i == 0 and genre == "texte" else 78 if etroites and genre == "chf" else LARGEURS[genre]
        largeur = max(largeur, 7 * len(titre) + 18)  # valeur fixe : largeur de colonne
        if titre in TEXTES_LONGS:
            largeur = 330
        largeur = (largeurs or {}).get(i, largeur)
        t.heading(cle, text=titre)
        t.column(cle, width=px(largeur), anchor="e" if genre == "chf" else "w", stretch=titre in TEXTES_LONGS)
    tableaux.regler(t)


class VueEtape:
    """Deux pages au même endroit : la liste des employés, puis le détail de celui sur lequel on clique."""

    def __init__(self, parent, ouvrir_source, texte_source: str = "Ouvrir le document source") -> None:
        self.vue: dict | None = None
        self.employe = ""   # celui dont le détail est ouvert
        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 6))
        ttk.Button(haut, text=texte_source, command=ouvrir_source).pack(side="right")
        self.lbl_message = ttk.Label(haut, style="Doux.TLabel", text="", justify="left", wraplength=px(560))
        self.lbl_message.pack(side="left", fill="x", expand=True, anchor="w")

        self.page_liste = ttk.Frame(parent)
        self.arbre = tableau(self.page_liste, 10)
        self.arbre.bind("<<TreeviewSelect>>", lambda _e: self._choisir())

        self.page_detail = ttk.Frame(parent)
        titre = ttk.Frame(self.page_detail)
        titre.pack(fill="x", pady=(0, 6))
        ttk.Button(titre, text="←  Tous les employés", command=self.montrer_liste).pack(side="left")
        self.lbl_detail = ttk.Label(titre, style="Chemin.TLabel", text="")
        self.lbl_detail.pack(side="left", padx=(12, 0))
        self.arbre_detail = tableau(self.page_detail, 13)

    def afficher(self, vue: dict, signes: list | None = None) -> None:
        """`signes` : [(titre de la source, {employé : « À vérifier »…})], une colonne par page d'où viennent les chiffres. Ils sont ceux du jour, jamais
        ceux d'une copie."""
        self.vue, signes = vue, signes or []
        self.arbre.delete(*self.arbre.get_children())
        self.lbl_message.configure(text=vue["message"] or f"Source : {vue['source']}. Clique sur un employé pour voir son détail.")
        colonnes(self.arbre, [*vue["colonnes"], *((titre, "texte") for titre, _s in signes)])
        colonnes(self.arbre_detail, vue["colonnes_detail"], etroites=len(vue["colonnes_detail"]) > 8)
        genres = [g for _t, g in vue["colonnes"]]
        for i, x in enumerate(vue["lignes"]):
            self.arbre.insert("", "end", iid=str(i), values=[*(lisible(v, g) for v, g in zip(x["valeurs"], genres)),
                                                                *(s.get(x["valeurs"][0], "") for _t, s in signes)],
                              tags=(x["etat"],) if x["etat"] else ())
        self.arbre.configure(height=max(3, min(len(vue["lignes"]), 12)))
        self.montrer_liste()

    def montrer_liste(self) -> None:
        self.employe = ""
        self.arbre.selection_set(())
        self.page_detail.pack_forget()
        self.page_liste.pack(fill="both", expand=True)

    def _choisir(self) -> None:
        choix = self.arbre.selection()
        if choix:
            self.montrer_detail(self.vue["lignes"][int(choix[0])]["valeurs"][0])

    def montrer_detail(self, employe: str) -> None:
        self.arbre_detail.delete(*self.arbre_detail.get_children())
        self.employe = employe
        self.lbl_detail.configure(text=employe)
        genres = [g for _t, g in self.vue["colonnes_detail"]]
        for ligne in self.vue["detail"].get(employe, []):
            self.arbre_detail.insert("", "end", values=[lisible(v, g) for v, g in zip(ligne, genres)])
        self.page_liste.pack_forget()
        self.page_detail.pack(fill="both", expand=True)


def defilement_discret(t: ttk.Treeview, sens: str = "horizontal") -> None:
    """La barre du bas ne prend de la place que si des colonnes dépassent ; celle de droite (« vertical »), que si des lignes dépassent."""
    barre = next(w for w in t.master.winfo_children() if w.winfo_class() == "TScrollbar" and str(w.cget("orient")) == sens)

    def placer(debut: str, fin: str) -> None:
        barre.set(debut, fin)
        if float(debut) <= 0 and float(fin) >= 0.99:   # valeur fixe : les deux points du bord du tableau ne comptent pas
            barre.grid_remove()
        else:
            barre.grid()
    t.configure(**{"xscrollcommand" if sens == "horizontal" else "yscrollcommand": placer})


def entourer(case) -> None:
    """Un cadre bleu autour d'une case que Claude vient de changer ; il disparaît au prochain changement de la page."""
    for x, y, large, haut in ((0, 0, 1, 0), (0, 1, 1, 0), (0, 0, 0, 1), (1, 0, 0, 1)):   # les quatre côtés
        tk.Frame(case.master, background=CLAUDE).place(in_=case, relx=x, rely=y, anchor="ne" if x else "sw" if y else "nw",
                                                       relwidth=large, relheight=haut, width=0 if large else px(3), height=0 if haut else px(3), bordermode="outside")


def faire_voir(case, interieur) -> None:
    """Fait défiler la page (`interieur` : voir Fenetre._page_defilante) jusqu'à cette case."""
    interieur.winfo_toplevel().update_idletasks()
    interieur.master.yview_moveto((case.winfo_rooty() - interieur.winfo_rooty() - px(4)) / max(1, interieur.winfo_reqheight()))
