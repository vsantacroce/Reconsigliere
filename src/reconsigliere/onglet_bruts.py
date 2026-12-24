"""Page « 1. Employés » de Salaires : salaires, allocations et primes par mois. Rien à saisir ; un clic ouvre les contrats de l'employé."""

from __future__ import annotations

from tkinter import ttk

from .affichage import px
from . import bandeau_verification, chaine, employes, onglet_etapes
from .salaires import bruts

SOURCE = ("Calculé depuis les contrats saisis dans « Données de l'employé » : rien à saisir ici. "
          "Clique sur un employé pour ouvrir ses contrats.")
VIDE = "Aucun contrat pour {annee}. Ajoute les contrats dans « Données de l'employé » : les salaires apparaissent ici tout seuls."
ANCIENNE = "Cette page a été vérifiée sous son ancienne forme, d'après le classeur de paie. Révoque la vérification pour voir les salaires des contrats."
A_COMPARER = "a_comparer"
TITRES = {**bruts.RUBRIQUES, "allocations": "Allocations"}   # titre court : décembre reste visible


class VueBruts:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        self.annee: int | None = None
        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 6))
        ttk.Button(haut, text="Ouvrir « Données de l'employé »", command=lambda: self._ouvrir("")).pack(side="right")
        self.lbl_message = ttk.Label(haut, style="Doux.TLabel", text="", justify="left", wraplength=px(860))
        self.lbl_message.pack(side="left", fill="x", expand=True, anchor="w")
        self.lbl_comparaison = ttk.Label(parent, text="", justify="left", wraplength=px(960))
        self.lbl_comparaison.pack(anchor="w", pady=(0, 6))
        self.arbre = onglet_etapes.tableau(parent, 16)
        # Le total juste après la rubrique : toujours visible, même sur une petite fenêtre.
        onglet_etapes.colonnes(self.arbre, [("Employé", "texte"), ("", "texte"), ("Total", "chf"), *((m, "chf") for m in employes.MOIS)], etroites=True)
        for c, largeur in (("0", 160), ("1", 112), ("2", 82)):  # valeur fixe : largeur des colonnes
            self.arbre.column(c, width=px(largeur), minwidth=px(largeur))
        for m in range(12):
            self.arbre.column(str(m + 3), width=px(73), minwidth=px(73))
        self.arbre.tag_configure("pair", background="#f2f4f7")
        self.arbre.tag_configure(A_COMPARER, foreground=bandeau_verification.ORANGE)
        self.arbre.tag_configure("total", background="#dbeafe", font=("Segoe UI", 9, "bold"))
        self.arbre.bind("<<TreeviewSelect>>", lambda _e: self._choisir())

    def afficher(self, annee: int | None, contenu: dict | None, du_classeur: dict[str, list]) -> None:
        self.arbre.delete(*self.arbre.get_children())
        self.annee, self.lignes = annee, {}
        self.lbl_comparaison.configure(text="", foreground="")
        if contenu is None or "bruts" not in contenu:
            self.lbl_message.configure(text=ANCIENNE if contenu else "")
            return
        if contenu["vide"]:
            self.lbl_message.configure(text=contenu["bruts"]["erreur"] or VIDE.format(annee=annee))
            return
        self.lbl_message.configure(text=SOURCE)
        compares, inconnus = bruts.comparer(contenu, du_classeur)
        self._dire_comparaison(annee, contenu, compares, inconnus, bool(du_classeur))
        etats = chaine.Chaine()
        for i, x in enumerate(contenu["bruts"]["employes"]):
            fond = ("pair",) if i % 2 else ()
            etat, _couleur = bandeau_verification.signe(employes.page(x["employe"], annee), etats)
            noms = iter((x["nom"], f"    contrats : {etat[0].lower()}{etat[1:]}"))
            for r, titre in TITRES.items():
                if r != "primes" or any(x["mois"][r]):
                    self._ligne(x["employe"], next(noms, ""), titre, x["mois"][r], fond)
            if x["employe"] in compares:
                c = compares[x["employe"]]
                self._ligne(x["employe"], "", "Classeur de paie", c["mois"], (*fond, *([A_COMPARER] if c["ecart"] else [])))
        for r, mois in bruts.totaux(contenu).items():
            self._ligne("", "Total" if r == "salaire" else "", TITRES[r], mois, ("total",))

    def _ligne(self, employe: str, nom: str, rubrique: str, mois: list, tags: tuple) -> None:
        valeurs = [nom, rubrique, onglet_etapes.lisible(bruts.somme(mois)) if any(mois) else "", *(onglet_etapes.lisible(v or None) for v in mois)]
        self.lignes[self.arbre.insert("", "end", values=valeurs, tags=tags)] = employe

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
        self.f.montrer_onglet("employes")
        if employe:
            self.f.employes.ouvrir(employe, self.annee)
