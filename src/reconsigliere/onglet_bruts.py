"""Page « 1. Employés » de Salaires : salaires, allocations et primes par mois. Rien à saisir ; un clic ouvre les contrats de l'employé.

Un clic sur le cadenas d'un employé vérifie et verrouille sa ligne pour l'année, ou la déverrouille."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .affichage import px
from . import bandeau_verification, cadenas, chaine, employes, onglet_etapes, tableaux, verification
from .salaires import bruts, copie

SOURCE = ("Calculé depuis les contrats saisis dans « Données de l'employé » : rien à saisir ici. "
          "Le cadenas vérifie et verrouille un employé, un clic sur son nom ouvre ses contrats.")
VIDE = "Aucun contrat pour {annee}. Ajoute les contrats dans « Données de l'employé » : les salaires apparaissent ici tout seuls."
A_COMPARER = "a_comparer"
CADENAS = 15   # valeur fixe : hauteur du cadenas dans une ligne, à 100 %
TITRES = {**bruts.RUBRIQUES, "allocations": "Allocations"}   # titre court : décembre reste visible


class VueBruts:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        self.annee: int | None = None
        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 6))
        ttk.Button(haut, text="Ouvrir « Données de l'employé »", command=lambda: self._ouvrir("")).pack(side="right")
        self.badge = tk.Label(haut)
        self.lbl_message = ttk.Label(haut, style="Doux.TLabel", text="", justify="left", wraplength=px(860))
        self.lbl_message.pack(side="left", fill="x", expand=True, anchor="w")
        fenetre._texte_souple(self.lbl_message)
        self.lbl_comparaison = ttk.Label(parent, text="", justify="left", wraplength=px(960))
        self.lbl_comparaison.pack(anchor="w", pady=(0, 6))
        # L'employé dont on a touché le cadenas : son badge, son journal, ce qui a changé.
        self.employe = ""
        choisi = ttk.Frame(parent)
        choisi.pack(fill="x")
        self.lbl_choisi = ttk.Label(choisi, style="Chemin.TLabel", text="")
        self.bandeau = bandeau_verification.Bandeau(choisi, fenetre, bandeau_verification.Page(
            relire=lambda: bruts.du_jour(self.annee).get(self.employe), valeurs=copie.valeurs, actualiser=lambda: fenetre.salaires._afficher(),
            exporter=lambda evenement: copie.exporter_ligne(self.employe, self.annee, evenement), cause="Ses contrats ont changé"))
        self.arbre = onglet_etapes.tableau(parent, 16)
        self.arbre.configure(show="tree headings")
        self.arbre.heading("#0", text="Validation")
        self.arbre.column("#0", width=px(150), stretch=False)
        definition = [("Employé", "texte"), ("", "texte"), *((m, "chf") for m in employes.MOIS), ("Total", "chf")]
        onglet_etapes.colonnes(self.arbre, definition, largeurs={0: 160, 1: 112, 14: 82, **dict.fromkeys(range(2, 14), 73)})  # valeur fixe : largeur des colonnes
        self.arbre.tag_configure("pair", background="#f2f4f7")
        self.arbre.tag_configure(A_COMPARER, foreground=bandeau_verification.ORANGE)
        self.arbre.tag_configure("total", background="#dbeafe", font=tableaux.GRAS)
        self.arbre.bind("<<TreeviewSelect>>", lambda _e: self._choisir())
        self.arbre.bind("<Button-1>", self._cliquer)
        self.arbre.bind("<Motion>", lambda e: self.arbre.configure(cursor="hand2" if self._cadenas_sous(e) else ""))

    def afficher(self, annee: int | None, contenu: dict | None, du_classeur: dict[str, list]) -> None:
        with chaine.moment():
            self._afficher(annee, contenu, du_classeur)

    def _afficher(self, annee: int | None, contenu: dict | None, du_classeur: dict[str, list]) -> None:
        self.arbre.delete(*self.arbre.get_children())
        if annee != self.annee or not contenu or contenu.get("vide"):
            self.employe = ""
        self.annee, self.lignes, self.cadenas = annee, {}, {}
        self._montrer_choisi()
        self.badge.pack_forget()
        self.lbl_comparaison.configure(text="", foreground="")
        if contenu is None or "bruts" not in contenu:
            self.lbl_message.configure(text="")
            return
        if contenu["vide"]:
            self.lbl_message.configure(text=contenu["bruts"]["erreur"] or VIDE.format(annee=annee))
            return
        self.lbl_message.configure(text=SOURCE)
        compares, inconnus = bruts.comparer(contenu, du_classeur)
        self._dire_comparaison(annee, contenu, compares, inconnus, bool(du_classeur))
        etats = chaine.Chaine()
        lignes = [etats.etat_page(bruts.page(x["employe"], annee)).statut for x in contenu["bruts"]["employes"]]
        bandeau_verification.poser_badge(self.badge, *bandeau_verification.badge_ensemble(
            etats.etat("salaires/employes", annee), f"{lignes.count(chaine.VERIFIEE)} employé(s) vérifié(s) sur {len(lignes)}"))
        self.badge.pack(side="left", padx=(0, 12), before=self.lbl_message)
        for i, x in enumerate(contenu["bruts"]["employes"]):
            fond = ("pair",) if i % 2 else ()
            etat, _couleur = bandeau_verification.signe(employes.page(x["employe"], annee), etats)
            noms = iter((x["nom"], f"    contrats : {etat[0].lower()}{etat[1:]}"))
            for r, titre in TITRES.items():
                if r != "primes" or any(x["mois"][r]):
                    ligne = self._ligne(x["employe"], next(noms, ""), titre, x["mois"][r], fond)
                    if r == "salaire":
                        self._poser_cadenas(ligne, x["employe"], etats)
            if x["employe"] in compares:
                c = compares[x["employe"]]
                self._ligne(x["employe"], "", "Classeur de paie", c["mois"], (*fond, *([A_COMPARER] if c["ecart"] else [])))
        for r, mois in bruts.totaux(contenu).items():
            self._ligne("", "Total" if r == "salaire" else "", TITRES[r], mois, ("total",))
        self.arbre.reglage.ajuster("0")   # la largeur des noms, pas plus

    def _poser_cadenas(self, ligne: str, employe: str, etats: chaine.Chaine) -> None:
        nom = bruts.page(employe, self.annee)
        ferme, etat = verification.etat(nom).verifiee, etats.etat_page(nom)
        texte, couleur = bandeau_verification.signe(nom, etats)
        if etat.statut == chaine.ATTEND:
            texte, couleur = "Contrats d'abord", bandeau_verification.INACTIF
        elif not ferme:
            texte = "Vérifier…"
        self.arbre.item(ligne, text=f" {texte}", image=cadenas.image(self.arbre, ferme, couleur, CADENAS))
        self.cadenas[ligne] = employe

    def _cadenas_sous(self, e) -> str:
        """L'employé dont le cadenas est sous la souris."""
        return self.cadenas.get(self.arbre.identify_row(e.y), "") if self.arbre.identify_column(e.x) == "#0" and self.arbre.identify_region(e.x, e.y) != "heading" else ""

    def _cliquer(self, e) -> str | None:
        employe = self._cadenas_sous(e)
        if not employe:
            return None
        self.basculer(employe)
        return "break"

    def basculer(self, employe: str) -> None:
        """Vérifie et verrouille la ligne d'un employé, ou la déverrouille. Si ses contrats ne sont pas vérifiés, la page dit lesquels."""
        self.employe = employe
        self._montrer_choisi()
        if not self.bandeau.btn_action.instate(["disabled"]):
            self.bandeau._agir()

    def employe_montre(self) -> str:
        return self.lbl_choisi.cget("text").rsplit(",", 1)[0] if self.lbl_choisi.winfo_manager() else ""

    def montrer_employe(self, employe: str) -> None:
        """Sa ligne, avec son badge et son bouton, sans rien vérifier."""
        self.employe = employe
        self._montrer_choisi()

    def _montrer_choisi(self) -> None:
        contenu = bruts.du_jour(self.annee).get(self.employe) if self.employe else None
        tenue = bruts.verifiees(self.annee).get(self.employe) if self.employe else None
        if not (contenu or tenue):
            self.lbl_choisi.pack_forget()
            self.bandeau.cacher()
            return
        nom = (tenue or contenu)["bruts"]["employes"][0]["nom"]
        self.lbl_choisi.configure(text=f"{nom}, {self.annee}")
        self.lbl_choisi.pack(anchor="w", pady=(0, 4), before=self.bandeau.place)
        self.bandeau.montrer(bruts.page(self.employe, self.annee), f"{nom}, {self.annee}", contenu)

    def _ligne(self, employe: str, nom: str, rubrique: str, mois: list, tags: tuple) -> str:
        valeurs = [nom, rubrique, *(onglet_etapes.lisible(v or None) for v in mois), onglet_etapes.lisible(bruts.somme(mois)) if any(mois) else ""]
        ligne = self.arbre.insert("", "end", values=valeurs, tags=tags)
        self.lignes[ligne] = employe
        return ligne

    def _dire_comparaison(self, annee: int, contenu: dict, compares: dict, inconnus: list[str], lu: bool) -> None:
        ecarts = [x["nom"] for x in contenu["bruts"]["employes"] if compares.get(x["employe"], {}).get("ecart")]
        if not lu:
            textes = [f"Classeur de paie {annee} pas encore lu : rien à comparer pour l'instant."]
        else:
            textes = [f"Différent du classeur de paie (en orange) : {', '.join(ecarts)}." if ecarts else
                      "Les bruts du classeur de paie sont les mêmes que ceux des contrats."]
        if inconnus:
            textes.append(f"Dans le classeur de paie, mais sans contrat : {', '.join(inconnus)}.")
        self.lbl_comparaison.configure(text=" ".join(textes), foreground=bandeau_verification.ORANGE if ecarts or inconnus else "")

    def _choisir(self) -> None:
        choix = self.arbre.selection()
        if choix and self.lignes[choix[0]]:
            self._ouvrir(self.lignes[choix[0]])

    def _ouvrir(self, employe: str) -> None:
        self.arbre.selection_set(())
        self.f.montrer_onglet("employes", self.annee)
        if employe:
            self.f.employes.ouvrir(employe, self.annee)
