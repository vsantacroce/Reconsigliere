"""Petite fenêtre à côté d'un chiffre : de quoi il est fait. Ouverte par un clic, fermée par un clic ailleurs ; elle ne change rien."""

from __future__ import annotations

import tkinter as tk

from . import tableaux
from .affichage import px
from .onglet_etapes import lisible

FOND, TEXTE, DOUX, LIEN, TRAIT = "#ffffff", "#1f2937", "#667085", "#1d4ed8", "#98a2b3"
CHOISI = "#fff3c4"   # la case dont le détail est ouvert


class PetitDetail:
    """Une seule ouverte à la fois par page. `detail` : {titre, colonnes, lignes : [{valeurs, gras, trait}]}."""

    def __init__(self, racine: tk.Misc, choisi: str = CHOISI) -> None:
        self.racine, self.choisi = racine, choisi
        self.cadre: tk.Frame | None = None
        self.case, self.fond_case = None, ""
        for geste in ("<ButtonPress>", "<MouseWheel>"):
            racine.bind(geste, self._ailleurs, add="+")
        racine.bind("<Escape>", lambda _e: self.fermer(), add="+")

    def ouvrable(self, case: tk.Label, detail) -> None:
        """Un clic sur la case ouvre ce que rend `detail()` : (détail, [(texte du lien, commande)]).

        Au relâchement : l'appui vient de fermer celui qui était ouvert."""
        case.configure(cursor="hand2")
        case.bind("<ButtonRelease-1>", lambda _e: self.montrer(case, *detail()))

    def montrer(self, case: tk.Label, detail: dict, liens: list) -> None:
        self.fermer()
        self.case, self.fond_case = case, str(case.cget("background"))
        case.configure(background=self.choisi)
        self.cadre = tk.Frame(self.racine, background=TRAIT)
        dedans = tk.Frame(self.cadre, background=FOND, padx=px(6), pady=px(6))
        dedans.pack(padx=1, pady=1)
        dernier = len(detail["colonnes"]) - 1
        self._texte(dedans, 0, 0, detail["titre"], gras=True, large=dernier)
        self._bouton(dedans, "✕", self.fermer, DOUX).grid(row=0, column=dernier, sticky="e")
        for c, titre in enumerate(detail["colonnes"]):
            self._texte(dedans, 1, c, titre, couleur=DOUX)
        r = 2  # valeur fixe : après le titre et les noms des colonnes
        for x in detail["lignes"]:
            if x["trait"]:
                tk.Frame(dedans, height=1, background=TRAIT).grid(row=r, column=0, columnspan=dernier + 1, sticky="ew", padx=px(6), pady=px(3))
                r += 1
            for c, v in enumerate(x["valeurs"]):
                self._texte(dedans, r, c, lisible(v), gras=x["gras"])
            r += 1
        bas = tk.Frame(dedans, background=FOND)
        bas.grid(row=r, column=0, columnspan=dernier + 1, sticky="w", pady=(px(6), 0))
        for texte, commande in liens:
            self._bouton(bas, texte, lambda commande=commande: (self.fermer(), commande()), LIEN).pack(side="left", padx=(0, px(8)))
        self._placer(case)

    def fermer(self) -> None:
        if self.cadre is None:
            return
        self.cadre.destroy()
        self.cadre = None
        if self.case.winfo_exists():   # la page a pu être relue entre-temps
            self.case.configure(background=self.fond_case)

    def _ailleurs(self, e) -> None:
        dedans = str(self.cadre)
        if self.cadre is not None and str(e.widget) != dedans and not str(e.widget).startswith(dedans + "."):
            self.fermer()

    def _placer(self, case: tk.Label) -> None:
        """À gauche de la case, sinon à droite, toujours dans la fenêtre du programme."""
        self.cadre.update_idletasks()
        large, haut, marge = self.cadre.winfo_reqwidth(), self.cadre.winfo_reqheight(), px(6)
        gauche, dessus = case.winfo_rootx() - self.racine.winfo_rootx(), case.winfo_rooty() - self.racine.winfo_rooty()
        x = gauche - large - marge if gauche >= large + marge else gauche + case.winfo_width() + marge
        self.cadre.place(x=max(0, min(x, self.racine.winfo_width() - large)), y=max(0, min(dessus, self.racine.winfo_height() - haut)))
        self.cadre.lift()

    @staticmethod
    def _texte(parent, r: int, c: int, texte: str, gras: bool = False, couleur: str = TEXTE, large: int = 1) -> None:
        tk.Label(parent, text=texte, background=FOND, foreground=couleur, font=tableaux.GRAS if gras else tableaux.NORMAL).grid(
            row=r, column=c, columnspan=large, sticky="e" if c else "w", padx=px(6), pady=px(1))

    @staticmethod
    def _bouton(parent, texte: str, commande, couleur: str) -> tk.Button:
        return tk.Button(parent, text=texte, command=commande, relief="flat", borderwidth=0, highlightthickness=0, background=FOND, activebackground=FOND,
                         foreground=couleur, font=tableaux.NORMAL, cursor="hand2", takefocus=False, padx=px(6))
