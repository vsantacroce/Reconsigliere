"""La ligne de cases en bas de chaque page : les étapes de la chaîne, de la première source à ce qui utilise la page. Un clic ouvre la chaîne.

Une case par page, avec tout ce qui y entre : grise sans données, orange si une donnée n'est pas vérifiée, verte quand toutes le sont.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from . import bandeau_verification, chaine, vue_chaine
from .affichage import px
from .contrats import CONTRATS

POLICE = ("Segoe UI", 9, "bold")
MARGE, ENTRE, FLECHE, HAUT = 9, 5, 18, 26   # valeur fixe : place autour du texte, entre deux cases, pour une flèche, et hauteur, à 100 %
ICI, TRAIT = "#1d4ed8", "#667085"


def titre_court(cle: str) -> str:
    titre = CONTRATS[cle].titre
    return titre.removeprefix("Salaires ") if CONTRATS[cle].onglet == "salaires" else titre


class LigneChaine:
    def __init__(self, parent, fenetre, pied: str) -> None:
        self.f = fenetre
        self.page: tuple[str, int | None] | None = None
        self.etats: dict[str, chaine.Etat] = {}
        self.attente = ""
        self.bas = ttk.Frame(parent)   # tout le bas de la fenêtre : la ligne à gauche, la version à droite
        self.bas.pack(side="bottom", fill="x", pady=(6, 0), before=fenetre.barre_onglets)
        self.cadre = ttk.Frame(self.bas)
        ttk.Label(self.cadre, text="Chaîne", style="Doux.TLabel").pack(side="left", padx=(0, 8))
        fond = ttk.Style(fenetre.tk).lookup("TFrame", "background") or "#f0f0f0"
        self.toile = tk.Canvas(self.cadre, height=px(HAUT) + 6, highlightthickness=0, background=fond)
        self.toile.pack(side="left", fill="x", expand=True)
        self.toile.bind("<Configure>", lambda _e: self._tracer())
        self.toile.tag_bind("case", "<Enter>", lambda _e: self.toile.configure(cursor="hand2"))
        self.toile.tag_bind("case", "<Leave>", lambda _e: self.toile.configure(cursor=""))
        self.toile.bind("<Destroy>", lambda _e: self.fermer())
        self.texte_pied = pied
        self.pied = ttk.Label(self.bas, text=pied, justify="right", style="Doux.TLabel")
        self.large_pied = self.pied.winfo_reqwidth()
        self.bas.bind("<Configure>", lambda e: self._placer(e.width))
        self._placer(self.bas.winfo_reqwidth())

    def _placer(self, large: int) -> None:
        """La version à droite de la ligne, ou en dessous si elle lui prendrait plus de la moitié de la place (texte agrandi, petite fenêtre)."""
        cote = "right" if 2 * self.large_pied <= large else "bottom"
        if not self.pied.winfo_manager() or self.pied.pack_info()["side"] != cote:
            avant = {"before": self.cadre} if self.cadre.winfo_manager() else {}
            self.pied.configure(text=self.texte_pied if cote == "right" else self.texte_pied.replace("\n", " · "))   # en dessous : une seule ligne
            self.pied.pack(side=cote, anchor="e", padx=(12, 0), **avant)

    def rafraichir(self) -> None:
        """Une seule fois, quand la page a fini de s'afficher."""
        if not self.attente:
            self.attente = self.toile.after_idle(self._calculer)

    def suivre(self) -> None:
        """Après un geste : ne recalcule que si la page ou l'année affichée a changé."""
        if self._affichee() != self.page:
            self.rafraichir()

    def fermer(self) -> None:
        if self.attente and self.attente != "fermé":
            self.toile.after_cancel(self.attente)
        self.attente = "fermé"

    def _affichee(self) -> tuple[str, int | None] | None:
        ouvert = self.f.onglets.select()
        onglet = next((cle for cle, cadre in self.f.cadres.items() if str(cadre.master) == ouvert), None)   # la chaîne elle-même n'en a pas
        return vue_chaine.page_affichee(self.f, onglet) if onglet and self.f.dossier else None

    def _calculer(self) -> None:
        self.attente = ""
        self.page = self._affichee()
        if self.page is None:
            self.cadre.pack_forget()
            return
        cle, annee = self.page
        etats = chaine.Chaine()
        self.etapes = chaine.etapes(cle)
        self.etats = {c: etats.etat(c, annee) for etape in self.etapes for c in etape}
        if not self.cadre.winfo_manager():
            self.cadre.pack(side="left", fill="x", expand=True)
        self._tracer()

    def _tracer(self) -> None:
        """Les cases à la suite, sur une deuxième ligne si la fenêtre est étroite."""
        t = self.toile
        t.delete("all")
        if not self.etats or self.page is None:
            return
        police, haut, large = tkfont.Font(root=t, font=POLICE), px(HAUT), t.winfo_width()
        x, y = 3, 3   # valeur fixe : place du cadre de la page affichée
        for rang, etape in enumerate(self.etapes):
            for i, cle in enumerate(etape):
                texte = titre_court(cle)
                l = police.measure(texte) + 2 * px(MARGE)
                fleche = px(FLECHE) if rang and i == 0 else 0
                if x > 3 and x + fleche + l + 3 > large > 1:
                    x, y = 3, y + haut + px(ENTRE) + 2   # valeur fixe : place du cadre
                if fleche:
                    t.create_line(x, y + haut // 2, x + fleche - px(ENTRE), y + haut // 2, arrow="last", fill=TRAIT, width=2)
                    x += fleche
                fond, encre = bandeau_verification.case(self.etats[cle])
                tags = ("case", cle)
                t.create_rectangle(x, y, x + l, y + haut, fill=fond, outline=ICI if cle == self.page[0] else fond, width=3 if cle == self.page[0] else 1, tags=tags)
                t.create_text(x + l // 2, y + haut // 2, text=texte, fill=encre, font=POLICE, tags=tags)
                t.tag_bind(cle, "<Button-1>", lambda _e, c=cle: self.ouvrir(c))
                x += l + px(ENTRE)
        voulue = y + haut + 3
        if int(t.cget("height")) != voulue:
            t.configure(height=voulue)

    def ouvrir(self, cle: str) -> None:
        """La chaîne, avec la case cliquée au milieu."""
        self.f.chaine.aller((self.page, cle, self.page[1]))


def construire(parent, fenetre, pied: str) -> LigneChaine:
    return LigneChaine(parent, fenetre, pied)
