"""La ligne de cases en bas de chaque page : les étapes de la chaîne, de la première source à ce qui utilise la page. Un clic ouvre la chaîne.

Une case par page, avec tout ce qui y entre : grise sans données, orange si une donnée n'est pas vérifiée, verte quand toutes le sont.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from . import bandeau_verification, chaine, vue_chaine
from .affichage import px
from .contrats import CONTRATS, PAGE

# (taille du texte, marge autour, lettres gardées dans un nom), du plus grand au plus petit : la première qui tient sur une ligne sert.
TAILLES = [(9, 9, 99), (8, 7, 99), (8, 4, 99), (7, 3, 99), (7, 3, 14), (7, 2, 9), (6, 1, 6), (6, 1, 4), (6, 0, 3)]   # valeur fixe : tailles d'affichage
ENTRE, FLECHE, HAUT, BORD = 5, 18, 26, 3   # valeur fixe : entre deux cases, pour une flèche, hauteur d'une case, et cadre de la page affichée
ICI, TRAIT = "#1d4ed8", "#667085"


def titre_court(cle: str) -> str:
    titre = CONTRATS[cle].titre
    return titre.removeprefix("Salaires ") if CONTRATS[cle].onglet == "salaires" else titre


def court(cle: str, lettres: int) -> str:
    titre = titre_court(cle)
    return titre if len(titre) <= lettres else titre[:lettres - 1].rstrip() + "…"


class LigneChaine:
    def __init__(self, parent, fenetre, pied: str) -> None:
        self.f = fenetre
        self.page: tuple[str, int | None] | None = None
        self.etats: dict[str, chaine.Etat] = {}
        self.attente = ""
        self.bas = ttk.Frame(parent)   # tout le bas de la fenêtre : la ligne à gauche, la version à droite
        self.bas.pack(side="bottom", fill="x", pady=(6, 0), before=fenetre.barre_onglets)
        self.cadre = ttk.Frame(self.bas)
        mot = ttk.Label(self.cadre, text="Chaîne", style="Doux.TLabel")
        mot.pack(side="left", padx=(0, 8))
        fond = ttk.Style(fenetre.tk).lookup("TFrame", "background") or "#f0f0f0"
        self.toile = tk.Canvas(self.cadre, width=1, height=px(HAUT) + 2 * BORD, highlightthickness=0, background=fond)
        self.toile.pack(side="left", fill="x", expand=True)
        self.toile.bind("<Configure>", lambda _e: self._tracer())
        self.toile.tag_bind("case", "<Enter>", lambda _e: self.toile.configure(cursor="hand2"))
        self.toile.tag_bind("case", "<Leave>", lambda _e: self.toile.configure(cursor=""))
        self.toile.bind("<Destroy>", lambda _e: self.fermer())
        self.texte_pied = pied
        self.pied = ttk.Label(self.bas, text=pied, justify="right", style="Doux.TLabel")
        self.long_pied = tkfont.nametofont("TkDefaultFont", fenetre.tk).measure(pied.replace("\n", " · "))
        pages = [chaine.etapes(c) for c, contrat in CONTRATS.items() if contrat.genre == PAGE]
        self.place = max(self._largeur(e, TAILLES[0]) for e in pages) + mot.winfo_reqwidth() + self.pied.winfo_reqwidth() + px(FLECHE)
        self.bas.bind("<Configure>", lambda e: self._placer(e.width))
        self._placer(self.bas.winfo_reqwidth())

    def _placer(self, large: int) -> None:
        """La version à droite de la ligne si la plus longue y tient aussi, sinon en dessous : elle ne bouge pas d'une page à l'autre."""
        cote = "right" if self.place <= large else "bottom"
        self.pied.configure(text=self.texte_pied.replace("\n", " · ") if cote == "bottom" and self.long_pied <= large else self.texte_pied)   # jamais coupé
        if not self.pied.winfo_manager() or self.pied.pack_info()["side"] != cote:
            avant = {"before": self.cadre} if self.cadre.winfo_manager() else {}
            self.pied.pack(side=cote, anchor="e", padx=(12, 0), **avant)

    def _largeur(self, etapes: list[list[str]], reglage: tuple[int, int, int]) -> int:
        """La place que prennent les cases avec cette taille de texte, cette marge et cette longueur de nom."""
        police, (_t, marge, long) = self._police(reglage), reglage
        cases = [police.measure(court(c, long)) + 2 * px(marge) + px(ENTRE) for e in etapes for c in e]
        return sum(cases) + px(FLECHE) * (len(etapes) - 1) + 2 * BORD

    def _police(self, reglage: tuple[int, int, int]) -> tkfont.Font:
        return tkfont.Font(root=self.toile, font=("Segoe UI", reglage[0], "bold"))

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
        self.etapes = chaine.etapes(cle)
        with chaine.moment():
            etats = chaine.Chaine()
            self.etats = {c: etats.etat(c, annee) for etape in self.etapes for c in etape}
        if not self.cadre.winfo_manager():
            self.cadre.pack(side="left", fill="x", expand=True)
        self._tracer()

    def _tracer(self) -> None:
        """Toutes les cases sur une seule ligne. Si la fenêtre est étroite, le texte et les marges rétrécissent, puis les noms sont coupés."""
        t = self.toile
        t.delete("all")
        if not self.etats or self.page is None:
            return
        reglage = next((r for r in TAILLES if self._largeur(self.etapes, r) <= t.winfo_width()), TAILLES[-1])
        police, (_t, marge, long) = self._police(reglage), reglage
        x, y, haut = BORD, BORD, px(HAUT)
        for rang, etape in enumerate(self.etapes):
            if rang:
                t.create_line(x, y + haut // 2, x + px(FLECHE - ENTRE), y + haut // 2, arrow="last", fill=TRAIT, width=2)
                x += px(FLECHE)
            for cle in etape:
                texte = court(cle, long)
                l = police.measure(texte) + 2 * px(marge)
                fond, encre = bandeau_verification.case(self.etats[cle])
                tags = ("case", cle)
                t.create_rectangle(x, y, x + l, y + haut, fill=fond, outline=ICI if cle == self.page[0] else fond, width=3 if cle == self.page[0] else 1, tags=tags)
                t.create_text(x + l // 2, y + haut // 2, text=texte, fill=encre, font=police, tags=tags)
                t.tag_bind(cle, "<Button-1>", lambda _e, c=cle: self.ouvrir(c))
                x += l + px(ENTRE)
        self.police = police   # tkinter oublie une police que plus rien ne garde

    def ouvrir(self, cle: str) -> None:
        """La chaîne, avec la case cliquée au milieu."""
        self.f.chaine.aller((self.page, cle, self.page[1]))


def construire(parent, fenetre, pied: str) -> LigneChaine:
    return LigneChaine(parent, fenetre, pied)
