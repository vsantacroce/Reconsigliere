"""Onglet « Contrôle canton » : une ligne par employé, égal ou différent, et au clic les mois qui diffèrent."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .affichage import px
from . import annee_choisie, bandeau_verification, chaine, controle_canton, employes, impot_source, onglet_etapes, tableaux
from .bandeau_verification import ROUGE

BLANC, CHOISI, FOND_TITRES = "#ffffff", "#dbeafe", "#eef1f5"
ENTRE, BARRE = 12, 18   # valeur fixe : place entre les deux tableaux, et pour une barre de défilement
COURT = 12              # valeur fixe : au-delà, un nom ou « pas de contrat » prend deux lignes
COLONNES_DETAIL = [("Mois", "texte"), ("", "texte"), ("Contrat", "chf"), ("Canton", "chf"), ("Différence", "chf")]


def en_deux_lignes(texte: str) -> str:
    """Un texte long, coupé à l'espace le plus proche du milieu : la colonne reste étroite quand les tableaux sont agrandis."""
    espaces = [i for i, c in enumerate(texte) if c == " "]
    if len(texte) <= COURT or not espaces:
        return texte
    i = min(espaces, key=lambda i: abs(2 * i - len(texte) + 1))
    return f"{texte[:i]}\n{texte[i + 1:]}"


class OngletControle:
    def __init__(self, parent, fenetre) -> None:
        self.f, self.annee, self.employe = fenetre, fenetre.choix_annee.valeur, ""   # employe : celui dont le détail est ouvert
        self.affiche: dict | None = None
        self.cases: dict[str, list[tk.Label]] = {}
        self.bandeau = bandeau_verification.Bandeau(parent, fenetre, bandeau_verification.page_tableaux(
            lambda: controle_canton.page(self.annee), lambda: f"Contrôle canton {self.annee}", lambda: controle_canton.contenu(self.annee),
            self.actualiser, "Les contrats ou la fiche du canton ont changé"))
        self.lbl_message = ttk.Label(parent, text="", wraplength=px(960), justify="left")
        self.corps = ttk.Frame(parent)
        self.gauche, self.droite = ttk.Frame(self.corps), ttk.Frame(self.corps)
        self.corps.grid_propagate(False)   # sinon la page demande un pixel, et Tk ne refait pas toujours le partage
        self.gauche.pack_propagate(False)
        self.droite.pack_propagate(False)
        self.corps.columnconfigure(1, weight=1)
        self.corps.rowconfigure(0, weight=1)
        self.gauche.grid(row=0, column=0, sticky="nsew", padx=(0, px(ENTRE)))
        self.grille = tk.Frame(fenetre._page_defilante(self.gauche, large=True), background=tableaux.TRAIT)
        self.grille.pack(anchor="nw")
        self.reglage = tableaux.ReglageGrille(self.grille, total_a_droite=False)
        haut = ttk.Frame(self.droite)
        haut.pack(fill="x", pady=(0, 8))
        self.lbl_nom = ttk.Label(haut, style="Chemin.TLabel", text="")
        self.lbl_nom.pack(side="left")
        self.btn_contrats = ttk.Button(haut, text="Ouvrir ses contrats", command=self._ouvrir_contrats)
        self.btn_contrats.pack(side="left", padx=(12, 0))
        ttk.Button(haut, text="Ouvrir l'impôt", command=self._ouvrir_impot).pack(side="left", padx=(8, 0))
        self.arbre = onglet_etapes.tableau(self.droite, 14)
        onglet_etapes.colonnes(self.arbre, COLONNES_DETAIL, etroites=True, largeurs={0: 50, 1: 56, 2: 76, 3: 76, 4: 76})
        for w in (self.corps, self.grille):
            w.bind("<Configure>", lambda _e: self._partager(), add="+")

    def _partager(self) -> None:
        """La liste prend la largeur de ses cases et le détail le reste. Si la fenêtre est trop étroite, la liste défile avant le détail."""
        libre = self.corps.winfo_width() - px(ENTRE)
        detail = sum(self.arbre.column(c, "width") for c in self.arbre["columns"]) + px(BARRE)
        self.gauche.configure(width=max(1, min(self.grille.winfo_reqwidth() + px(BARRE), max(libre - detail, libre // 2))))

    # ------------------------------------------------------------ année et retour à la souris

    def annee_montree(self) -> int:
        return self.annee

    def employe_montre(self) -> str:
        """Le nom de l'employé dont le détail est ouvert, montré en haut de la fenêtre."""
        return next((x["nom"] for x in self.affiche["employes"] if x["employe"] == self.employe), "") if self.affiche else ""

    def poser_annee(self, annee: int) -> None:
        self.annee = annee

    def lieu(self) -> tuple:
        """Ce que montre la page : (année, employé dont le détail est ouvert)."""
        return self.annee, self.employe

    def aller(self, lieu: tuple) -> None:
        self.annee, self.employe = lieu
        self.actualiser()

    # ------------------------------------------------------------ affichage

    def actualiser(self) -> None:
        for w in self.grille.winfo_children():
            w.destroy()
        self.cases, self.affiche = {}, None
        self.corps.pack_forget()
        self.lbl_message.pack_forget()
        if self.f.dossier is None:
            self.bandeau.cacher()
            return
        actuel, erreur = None, ""
        try:
            actuel = controle_canton.contenu(self.annee)
        except (impot_source.FormatInconnu, impot_source.FichierOuvert, employes.FormatInconnu, OSError) as e:
            erreur = str(e)
        page = controle_canton.page(self.annee)
        self.affiche = self.bandeau.montrer(page, f"Contrôle canton {self.annee}", actuel, erreur)
        if self.affiche is None:
            if not erreur:
                self.bandeau.cacher()
            self.employe = ""
            self.lbl_message.configure(text=f"Lecture impossible : {erreur}" if erreur else annee_choisie.rien(self.annee, impot_source.annees()))
            self.lbl_message.pack(anchor="w", pady=(4, 6))
            return
        self.corps.pack(fill="both", expand=True)
        etats = chaine.Chaine()
        for c, titre in enumerate(("Employé", *controle_canton.CASES.values())):
            self._cellule(0, c, titre, "", gras=True, fond=FOND_TITRES)
        for r, x in enumerate(self.affiche["employes"], 1):
            self._ligne(r, x, etats)
        self.reglage.lire(egales=range(1, 1 + len(controle_canton.CASES)))
        connus = [x["employe"] for x in self.affiche["employes"]]
        if self.employe not in connus:   # d'abord un employé qui diffère
            self.employe = next((x["employe"] for x in self.affiche["employes"] if controle_canton.differe(x)), connus[0] if connus else "")
        self._montrer_detail()

    def _ligne(self, r: int, x: dict, etats: chaine.Chaine) -> None:
        egal = bandeau_verification.egal([impot_source.page(self.annee), employes.page(x["employe"], self.annee)], etats)
        cellules = [self._cellule(r, 0, en_deux_lignes(x["nom"]), "", gras=True)]
        for c, cle in enumerate(controle_canton.CASES, 1):
            texte, couleur = egal if x[cle] == controle_canton.EGAL else (en_deux_lignes(x[cle]), ROUGE)
            cellules.append(self._cellule(r, c, texte, couleur, gras=True))
        for w in cellules:
            w.configure(cursor="hand2")
            w.bind("<Button-1>", lambda _e, cle=x["employe"]: self.ouvrir(cle))
        self.cases[x["employe"]] = cellules

    def _cellule(self, r: int, c: int, texte: str, couleur: str, gras: bool = False, fond: str = BLANC) -> tk.Label:
        w = tk.Label(self.grille, text=texte, width=1, background=fond, font=tableaux.GRAS if gras else tableaux.NORMAL, padx=px(8), pady=px(5),
                     anchor="center" if c else "w", justify="center" if c else "left")
        if couleur:
            w.configure(foreground=couleur)
        w.grid(row=r, column=c, sticky="nsew", padx=(0 if c else 1, 1), pady=(0 if r else 1, 1))
        return w

    def ouvrir(self, employe: str) -> None:
        self.employe = employe
        self._montrer_detail()

    def _montrer_detail(self) -> None:
        self.arbre.delete(*self.arbre.get_children())
        x = next((x for x in self.affiche["employes"] if x["employe"] == self.employe), None)
        for cle, cellules in self.cases.items():
            for w in cellules:
                w.configure(background=CHOISI if cle == self.employe else BLANC)
        if x is None:
            self.droite.grid_forget()
            return
        self.droite.grid(row=0, column=1, sticky="nsew")
        self.lbl_nom.configure(text=f"{x['nom']}, {self.annee}")
        self.btn_contrats.state(["disabled" if x["salaire"] == controle_canton.SANS_CONTRAT else "!disabled"])
        for d in x["details"]:
            self.arbre.insert("", "end", values=[onglet_etapes.lisible(v) for v in d])
        self.arbre.reglage.ajuster("0")

    # ------------------------------------------------------------ les deux pages comparées

    def _ouvrir_contrats(self) -> None:
        self.f.montrer_onglet("employes", self.annee)
        self.f.employes.ouvrir(self.employe, self.annee)

    def _ouvrir_impot(self) -> None:
        self.f.salaires.v_page.set("impot_source")
        self.f.montrer_onglet("salaires", self.annee)


def construire(parent, fenetre) -> OngletControle:
    return OngletControle(parent, fenetre)
