"""Affichage d'une étape de l'onglet Salaires : le tableau de tous les employés, ou le détail de l'employé choisi."""

from __future__ import annotations

from datetime import datetime
from tkinter import ttk

from .affichage import px

LARGEURS = {"chf": 94, "date": 94, "texte": 130}
TEXTES_LONGS = ("Remarque", "Imputation")
COULEURS = {"à payer": "#b35900", "à récupérer": "#1d4ed8", "incomplet": "#667085"}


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
    t.tag_configure("titre", font=("Segoe UI", 9, "bold"))
    return t


def colonnes(t: ttk.Treeview, definition: list, etroites: bool = False) -> None:
    cles = [str(i) for i in range(len(definition))]
    t.configure(columns=cles)
    extensible = next((i for i, (titre, _g) in enumerate(definition) if titre in TEXTES_LONGS), 0)
    for i, (cle, (titre, genre)) in enumerate(zip(cles, definition)):
        largeur = 205 if i == 0 and genre == "texte" else 78 if etroites and genre == "chf" else LARGEURS[genre]
        largeur = max(largeur, 7 * len(titre) + 18)  # valeur fixe : largeur de colonne
        if titre in TEXTES_LONGS:
            largeur = 330
        t.heading(cle, text=titre)
        t.column(cle, width=px(largeur), minwidth=px(largeur), anchor="e" if genre == "chf" else "w", stretch=i == extensible)


class VueEtape:
    """Deux pages au même endroit : la liste des employés, puis le détail de celui sur lequel on clique."""

    def __init__(self, parent, ouvrir_source, texte_source: str = "Ouvrir le document source") -> None:
        self.vue: dict | None = None
        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 6))
        ttk.Button(haut, text=texte_source, command=ouvrir_source).pack(side="right")
        self.btn_taux = ttk.Button(haut, text="Voir les taux et plafonds", command=lambda: self.montrer_detail(""))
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

    def afficher(self, vue: dict) -> None:
        self.vue = vue
        self.arbre.delete(*self.arbre.get_children())
        self.lbl_message.configure(text=vue["message"] or f"Source : {vue['source']}. Clique sur un employé pour voir son détail.")
        colonnes(self.arbre, vue["colonnes"])
        colonnes(self.arbre_detail, vue["colonnes_detail"], etroites=len(vue["colonnes_detail"]) > 8)
        genres = [g for _t, g in vue["colonnes"]]
        for i, x in enumerate(vue["lignes"]):
            self.arbre.insert("", "end", iid=str(i), values=[lisible(v, g) for v, g in zip(x["valeurs"], genres)],
                              tags=(x["etat"],) if x["etat"] else ())
        self.arbre.configure(height=max(3, min(len(vue["lignes"]), 12)))
        if vue["detail"].get(""):
            self.btn_taux.pack(side="right", padx=(0, 6))
        else:
            self.btn_taux.pack_forget()
        self.montrer_liste()

    def montrer_liste(self) -> None:
        self.arbre.selection_set(())
        self.page_detail.pack_forget()
        self.page_liste.pack(fill="both", expand=True)

    def _choisir(self) -> None:
        choix = self.arbre.selection()
        if choix:
            self.montrer_detail(self.vue["lignes"][int(choix[0])]["valeurs"][0])

    def montrer_detail(self, employe: str) -> None:
        """Détail d'un employé, ou les taux et plafonds si `employe` est vide."""
        self.arbre_detail.delete(*self.arbre_detail.get_children())
        self.lbl_detail.configure(text=employe or "Taux et plafonds")
        genres = [g for _t, g in self.vue["colonnes_detail"]]
        for ligne in self.vue["detail"].get(employe, []):
            self.arbre_detail.insert("", "end", values=[lisible(v, g) for v, g in zip(ligne, genres)])
        self.page_liste.pack_forget()
        self.page_detail.pack(fill="both", expand=True)
