"""L'année choisie en haut de la fenêtre : tous les onglets qui ont une année la suivent, et y reviennent quand V change d'onglet.

Un onglet qui a une année a trois méthodes : `annee_montree`, `poser_annee` (sans réafficher ; une saisie pas enregistrée garde son année) et,
s'il a des cases, `laisser_annee` (demande avant de perdre une saisie).
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Iterable
from datetime import date
from tkinter import font as tkfont
from tkinter import ttk

from .affichage import px
from . import chaine, installation

REGLAGE = "annee"
PREMIERE, DERNIERE = 2000, 2100   # valeur fixe : bornes du choix, les mêmes que pour construire une année comptable
BLEU, CLAIR, ORANGE, FOND_ORANGE, ENCRE = "#1d4ed8", "#e4e7ec", "#b35900", "#fff4e5", "#1d2939"
TAILLES_NOM = (26, 20, 16, 13)   # valeur fixe : tailles du nom de l'employé, la première qui tient sert


def retenue() -> int:
    """L'année gardée à la dernière fermeture, sinon l'année en cours."""
    a = installation.lire_reglages().get(REGLAGE)
    return a if type(a) is int and PREMIERE <= a <= DERNIERE else date.today().year


def proposees(connues: Iterable[int], *montrees: int | None) -> list[str]:
    """Les années d'un menu : celles qui ont des données, et celle qui est montrée, même vide."""
    return [str(a) for a in sorted({*connues, *(a for a in montrees if a)})]


def rien(annee: int, connues: Iterable[int]) -> str:
    remplies = ", ".join(str(a) for a in sorted(connues))
    return f"Rien pour {annee} ici." + (f" Années remplies : {remplies}." if remplies else "")


class AnneeChoisie:
    def __init__(self, parent, fenetre) -> None:
        self.f, self.valeur = fenetre, retenue()
        self.mot_employe = ttk.Label(parent, text="Employé", style="Explication.TLabel")
        self.lbl_employe = tk.Label(parent, background="#ffffff", foreground=ENCRE, highlightthickness=2, highlightbackground=BLEU, padx=px(14), pady=0)
        self.mot_annee = ttk.Label(parent, text="Année", style="Explication.TLabel")
        self.mot_annee.pack(side="left", padx=(0, 8))
        self.btn_avant = self._fleche(parent, "◀", -1)
        self.menu_annee = tk.Menubutton(parent, font=("Segoe UI", 26, "bold"), background=BLEU, foreground="#ffffff", activebackground=BLEU,
                                        activeforeground="#ffffff", relief="flat", padx=px(16), pady=0, cursor="hand2")
        self.menu_annee.pack(side="left", padx=px(4))
        self.cochee = tk.IntVar(value=self.valeur)   # l'année marquée dans le menu
        self.liste = tk.Menu(self.menu_annee, tearoff=False, font=("Segoe UI", 14), postcommand=self._remplir)
        self.menu_annee.configure(menu=self.liste)
        self.btn_apres = self._fleche(parent, "▶", 1)
        self._ecrire()

    def _fleche(self, parent, signe: str, pas: int) -> tk.Button:
        b = tk.Button(parent, text=signe, font=("Segoe UI", 14), background=CLAIR, relief="flat", cursor="hand2",
                      command=lambda: self.choisir(self.valeur + pas))
        b.pack(side="left", fill="y")
        return b

    def construire_bande(self, parent, avant) -> None:
        """La bande orange, au-dessus de la page : elle n'est là que si la page montre une autre année."""
        self.avant = avant
        self.bande = tk.Frame(parent, background=FOND_ORANGE, highlightthickness=1, highlightbackground=ORANGE)
        self.lbl_bande = tk.Label(self.bande, background=FOND_ORANGE, foreground=ORANGE, font=("Segoe UI", 11, "bold"))
        self.lbl_bande.pack(side="left", padx=(10, 12), pady=5)
        self.btn_revenir = ttk.Button(self.bande, command=lambda: self.choisir(self.valeur))
        self.btn_revenir.pack(side="left", pady=3)

    def _remplir(self) -> None:
        connues = chaine.annees() if self.f.dossier else []
        an = date.today().year
        self.liste.delete(0, "end")
        self.cochee.set(self.valeur)
        for a in range(min([*connues, an - 1, self.valeur]), max([*connues, an + 1, self.valeur]) + 1):
            self.liste.add_radiobutton(label=str(a), value=a, variable=self.cochee, command=lambda a=a: self._cliquer(a))

    def _cliquer(self, annee: int) -> None:
        self.choisir(annee)
        self.cochee.set(self.valeur)   # V a pu refuser de quitter une saisie

    def _ecrire(self) -> None:
        self.menu_annee.configure(text=f"{self.valeur} ▾")

    # ------------------------------------------------------------ l'employé ouvert

    def montrer_employe(self) -> None:
        """Le nom de l'employé ouvert dans la page, à gauche de l'année. Rien si la page en montre plusieurs, ou aucun."""
        _nom, page = self.f.page_montree()
        nom = page.employe_montre() if hasattr(page, "employe_montre") else ""
        if not nom:
            self.mot_employe.pack_forget()
            self.lbl_employe.pack_forget()
            return
        annee = sum(w.winfo_reqwidth() for w in (self.mot_annee, self.btn_avant, self.menu_annee, self.btn_apres))
        self.ecrire_employe(nom, max(px(160), self.f.tk.winfo_width() - annee - px(330)))   # valeur fixe : place du titre et du mot « Employé »
        if not self.lbl_employe.winfo_manager():
            self.mot_employe.pack(side="left", padx=(0, 8), before=self.mot_annee)
            self.lbl_employe.pack(side="left", fill="y", padx=(0, px(24)), before=self.mot_annee)

    def ecrire_employe(self, nom: str, place: int) -> None:
        """Le nom rétrécit, puis il est coupé : l'année reste toujours entière."""
        libre = place - 2 * px(14) - 4  # valeur fixe : les marges et le cadre
        for taille in TAILLES_NOM:
            self.police_nom = tkfont.Font(root=self.lbl_employe, font=("Segoe UI", taille, "bold"))
            if self.police_nom.measure(nom) <= libre:
                break
        else:
            while len(nom) > 1 and self.police_nom.measure(nom + "…") > libre:
                nom = nom[:-1].rstrip()
            nom += "…"
        self.lbl_employe.configure(text=nom, font=self.police_nom)

    # ------------------------------------------------------------ choisir

    def remettre(self, annee: int) -> None:
        """Change l'année du haut sans toucher aux onglets."""
        if annee != self.valeur:
            self.valeur = annee
            installation.ecrire_reglage(REGLAGE, annee)
            self._ecrire()

    def choisir(self, annee: int) -> None:
        """V choisit l'année du haut, ou y revient : la page affichée la montre, les autres onglets la prendront en s'ouvrant."""
        if not PREMIERE <= annee <= DERNIERE:
            return
        self.f.navigation.noter()
        _nom, page = self.f.page_montree()
        if hasattr(page, "laisser_annee") and not page.laisser_annee(annee):
            return
        self.remettre(annee)
        if hasattr(page, "poser_annee"):
            page.poser_annee(annee)
            page.actualiser()
        self.montrer_bande()
        self.f.navigation.noter()   # sous Windows, un menu ne transmet pas le clic

    # ------------------------------------------------------------ la bande

    def montrer_bande(self) -> None:
        self.f.ligne_chaine.suivre()   # la ligne du bas suit la page et l'année affichées
        self.montrer_employe()
        self.f.notes.suivre()
        nom, page = self.f.page_montree()
        montree = page.annee_montree() if hasattr(page, "annee_montree") else self.valeur
        if montree == self.valeur:
            self.bande.pack_forget()
            return
        texte = f"{nom} montre {montree or 'toutes les années'}. Ton année est {self.valeur}."
        if getattr(page, "saisie_en_attente", lambda: False)():
            texte += f" Ta saisie de {montree} n'est pas enregistrée."
        self.lbl_bande.configure(text=texte)
        self.btn_revenir.configure(text=f"Revenir à {self.valeur}")
        self.bande.pack(fill="x", pady=(0, 8), before=self.avant)
        self.f.notes.placer()
