"""4. Fiches Odoo : la liste des employés et, pour celui choisi, son année par mois et par poste."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from . import config, onglet_etapes, tableaux
from .affichage import px
from .apercu_pdf import ApercuPdf
from .salaires import fiches_odoo
from .salaires.lecture_paie import MOIS

BLEU, CLAIR, NOIR = "#1d4ed8", "#dbeafe", "#111827"
TAILLES = 4   # valeur fixe : du texte des autres tableaux à trois tailles de moins
STYLE, STYLE_NOMS = "Fiches.Treeview", "Noms.Treeview"


def _montant(v: float | None) -> str:
    """0 : la fiche n'a pas ce poste. Un trait : pas de fiche ce mois-là."""
    return "–" if v is None else onglet_etapes.lisible(v) if v else "0"


def _pdf(fiche: dict) -> str:
    """Le PDF d'une fiche, vide si elle vient seulement du relevé Excel."""
    return fiche.get("pdf") or (fiche["fichier"] if fiche["fichier"].lower().endswith(".pdf") else "")


class VueFiches(onglet_etapes.VueEtape):
    """Les noms à gauche, l'année de l'employé à droite. Un mois qui a un PDF s'ouvre à côté de ses montants ; « Tous les mois » revient au tableau."""

    def __init__(self, parent, ouvrir_source, ouvrir_pdf) -> None:
        super().__init__(parent, ouvrir_source, "Ouvrir le dossier des fiches")
        # Le nom choisi est déjà en évidence dans la liste : sa ligne de titre laisse la place à la dernière ligne du tableau.
        self.lbl_detail.master.pack_forget()
        self.btn_liste = ttk.Button(self.lbl_message.master, text="←  Tous les employés", command=self.montrer_liste)
        self.mois: int | None = None   # le mois dont la fiche est montrée
        self.postes: list[dict] = []   # les lignes du tableau, quand il vient des fiches
        self.choisie: tuple[str, str] | None = None   # (poste, titre du mois) : gardée d'un employé à l'autre
        self.etiquettes: list[tk.Label] = []
        self.rang = 0                  # laquelle, quand il y en a plusieurs ce mois-là
        self.barre_mois = ttk.Frame(self.page_detail)
        self.btn_tous = ttk.Button(self.barre_mois, text="Tous les mois", command=self.montrer_mois)
        self.btn_tous.pack(side="left", padx=(0, 8))
        self.boutons = [ttk.Button(self.barre_mois, text=nom, width=6, command=lambda m=m: self.montrer_mois(m)) for m, nom in enumerate(MOIS)]
        for b in self.boutons:
            b.pack(side="left", padx=(0, 2))

        self.page_fiche = ttk.Frame(self.page_detail)
        gauche = ttk.Frame(self.page_fiche)
        gauche.pack(side="left", fill="y", padx=(0, 10))
        haut = ttk.Frame(gauche)
        haut.pack(fill="x", pady=(0, 6))
        self.lbl_fiche = ttk.Label(haut, style="Chemin.TLabel", text="")
        self.lbl_fiche.pack(side="left")
        self.btn_autre = ttk.Button(haut, text="Fiche suivante", command=self._autre)
        self.arbre_fiche = onglet_etapes.tableau(gauche, 14)
        onglet_etapes.colonnes(self.arbre_fiche, [("Sur la fiche", "texte"), ("Montant", "chf")], largeurs={0: 300})
        ttk.Button(gauche, text="Ouvrir le PDF", command=lambda: ouvrir_pdf(self._chemin())).pack(anchor="w", pady=(6, 0))
        droite = ttk.Frame(self.page_fiche)
        droite.pack(side="left", fill="both", expand=True)
        self.apercu = ApercuPdf(droite, sans_marge=True)
        for t in (self.arbre, self.arbre_detail):
            onglet_etapes.defilement_discret(t)
        ttk.Style(parent).map(STYLE, background=[("selected", BLEU)], foreground=[("selected", "white")])
        self.arbre.configure(style=STYLE_NOMS)
        ttk.Style(parent).map(STYLE_NOMS, background=[("selected", BLEU)], foreground=[("selected", "white")])
        self.polices = [tkfont.Font(root=parent, **tkfont.nametofont(modele, root=parent).actual()) for modele in (tableaux.NORMAL, tableaux.GRAS)]
        ttk.Style(parent).configure(STYLE, font=self.polices[0])
        ttk.Style(parent).configure(f"{STYLE}.Heading", font=self.polices[1])
        self.arbre_detail.tag_configure("titre", font=self.polices[1])
        self.arbre_detail.configure(style=STYLE, height=5)   # valeur fixe : hauteur demandée ; le tableau prend toute la place libre
        onglet_etapes.defilement_discret(self.arbre, "vertical")
        self.defilement = next(w for w in self.arbre_detail.master.winfo_children() if w.winfo_class() == "TScrollbar" and str(w.cget("orient")) == "vertical")
        self.arbre_detail.bind("<ButtonPress-1>", self._cliquer)
        self.arbre_detail.bind("<<TreeviewSelect>>", lambda _e: self._cliquer_total(), add="+")
        self.arbre_detail.bind("<Configure>", lambda _e: self._serrer() if self.postes else None, add="+")
        tableaux.au_changement(lambda: self._serrer() if self.postes else None)

    def _fiches(self, m: int | None) -> list[dict]:
        """Les fiches du mois qui ont un PDF à montrer."""
        douze = (self.vue or {}).get("fiches", {}).get(self.employe)
        return [x for x in douze[m] if _pdf(x)] if douze and m is not None else []

    def _chemin(self):
        fiches = self._fiches(self.mois)
        return config.DOSSIER_FICHES_ODOO / _pdf(fiches[self.rang]) if fiches else None

    def montrer_liste(self) -> None:
        super().montrer_liste()
        self.arbre.configure(displaycolumns="#all")
        self.btn_liste.pack_forget()
        self.page_liste.pack(side="top", fill="both", expand=True)

    def _choisir(self) -> None:
        choix = self.arbre.selection()
        if choix and self.vue["lignes"][int(choix[0])]["valeurs"][0] != self.employe:
            super()._choisir()

    def montrer_detail(self, employe: str) -> None:
        """La liste des noms reste à gauche ; à droite, l'année de l'employé : un poste par ligne, un mois par colonne."""
        super().montrer_detail(employe)
        self.arbre.configure(displaycolumns=("0",))
        self.arbre.reglage.ajuster("0")
        self.arbre.selection_set([str(i) for i, x in enumerate(self.vue["lignes"]) if x["valeurs"][0] == employe])
        self.btn_liste.pack(side="right", padx=(0, 8))
        self.page_detail.pack_forget()
        self.page_liste.pack(side="left", fill="y", padx=(0, 10))
        self.page_detail.pack(side="left", fill="both", expand=True)
        douze = self.vue.get("fiches", {}).get(employe)
        self.postes = []
        self.defilement.grid()
        if douze:
            self._tableau_de_l_annee()
        else:   # une année de l'Excel de paie
            onglet_etapes.colonnes(self.arbre_detail, self.vue["colonnes_detail"], etroites=True)
        self.montrer_mois()   # le tableau revient avant de replacer les boutons au-dessus
        if any(self._fiches(m) for m in range(12)):
            self.barre_mois.pack(fill="x", pady=(0, 6), before=self.arbre_detail.master)
        else:
            self.barre_mois.pack_forget()
        for m, b in enumerate(self.boutons):
            b.state(["!disabled" if self._fiches(m) else "disabled"])

    def _tableau_de_l_annee(self) -> None:
        mois, self.postes = fiches_odoo.par_poste(self.vue["fiches"], self.employe)
        titres = [("Poste", "texte"), *((titre, "chf") for titre in mois), ("Total", "chf")]
        largeurs = {0: 215, **{i: 76 if " " not in x else 90 for i, x in enumerate(mois, 1)}, len(mois) + 1: 88}
        self.larges = {str(i): x for i, x in largeurs.items()}
        onglet_etapes.colonnes(self.arbre_detail, titres, largeurs=largeurs)
        self.arbre_detail.reglage.apres = self._colorer
        self.arbre_detail.delete(*self.arbre_detail.get_children())
        for x in self.postes:
            montants = [*x["mois"], round(sum(v or 0 for v in x["mois"]), 2)]
            self.arbre_detail.insert("", "end", iid=x["code"], values=[x["libelle"], *map(_montant, montants)],
                                     tags=("titre",) if x["code"] in (fiches_odoo.BRUT, "ODOO NET", "VERSE") else ())
        if self.choisie and self.choisie[1] not in [t for t, _g in titres]:
            self.choisie = None
        self._serrer()

    # -------- toutes les lignes visibles, et la case choisie en bleu

    def _serrer(self) -> None:
        """Les douze mois, le total et toutes les lignes tiennent dans la place donnée : colonnes et lignes plus serrées d'abord, puis le texte
        de ce tableau un peu plus petit. Dans une fenêtre trop petite, les barres de défilement reviennent."""
        t, style, vides = self.arbre_detail, ttk.Style(self.arbre_detail), self.arbre_detail.get_children()
        place, haut = t.winfo_width() - 4, t.winfo_height() - 2   # valeur fixe : bords du tableau
        if not vides or place < px(200):   # valeur fixe : le tableau n'est pas encore dessiné
            return
        for moins in range(TAILLES):
            essai = []
            for modele in (tableaux.NORMAL, tableaux.GRAS):
                voulu = tkfont.nametofont(modele, root=t).actual()
                taille = tkfont.nametofont(modele, root=t).cget("size")
                essai.append(tkfont.Font(root=t, **{**voulu, "size": taille - moins if taille > 0 else taille + moins}))
            texte = essai[0].metrics("linespace")
            mini = {c: max(map(essai[1].measure, [t.heading(c, "text"), *(t.set(x, c) for x in vides)])) + px(8) for c in t["columns"]}   # valeur fixe : marge
            entete = essai[1].metrics("linespace") + px(12)   # valeur fixe : marge du titre
            tient = entete + texte * len(vides) <= haut
            if tient and sum(mini.values()) <= place:
                break
        for police, choisie in zip(self.polices, essai):
            if police.cget("size") != choisie.cget("size"):
                police.configure(size=choisie.cget("size"))
        hauteur = max(texte, min(round(texte * 1.35), (haut - entete) // len(vides)))  # valeur fixe : hauteur des lignes des autres tableaux
        if style.lookup(STYLE, "rowheight") != hauteur:
            style.configure(STYLE, rowheight=hauteur)
        self.defilement.grid_remove() if tient else self.defilement.grid()
        if not t.reglage.choisies:   # une largeur réglée à la souris est respectée
            voulu = {c: max(mini[c], tableaux.cote(self.larges[c])) for c in mini}
            trop = sum(voulu.values()) - sum(mini.values())
            part = min(1, max(0, place - sum(mini.values())) / trop) if trop else 0
            t.reglage.fixer({c: int(mini[c] + (voulu[c] - mini[c]) * part) for c in mini})
        t.reglage.prevoir()

    def _cliquer(self, e) -> str | None:
        t, colonne = self.arbre_detail, self.arbre_detail.identify_column(e.x)[1:]
        if self.postes and t.identify_region(e.x, e.y) == "cell" and colonne.isdigit() and int(colonne) > 1:
            self.choisir_case(t.identify_row(e.y), t.heading(str(int(colonne) - 1), "text"))
            return "break"
        return None

    def _cliquer_total(self) -> None:
        """La colonne du total gardée à droite choisit sa ligne : c'est la case du total."""
        if self.postes and (choix := self.arbre_detail.selection()):
            self.arbre_detail.selection_set(())
            self.choisir_case(choix[0], "Total")

    def choisir_case(self, poste: str, mois: str) -> None:
        self.choisie = poste, mois
        self._colorer()

    def _colorer(self) -> None:
        """Le mois choisi en bleu clair, son titre et la case en bleu. Un tableau de Windows ne sait colorer que des lignes entières : des
        étiquettes sont posées sur les cases."""
        t, poses = self.arbre_detail, []
        if self.choisie and self.postes and t.exists(self.choisie[0]) and t.winfo_viewable():
            poste, mois = self.choisie
            colonne = next(c for c in t["columns"] if t.heading(c, "text") == mois)
            boites = {x: b for x in t.get_children() if (b := t.bbox(x, colonne))}
            if boites:
                x, y, large, _h = next(iter(boites.values()))
                poses.append((mois, BLEU, "white", "center", (x, 0, large, y), None))
            poses += [(t.set(p, colonne), BLEU if p == poste else CLAIR, "white" if p == poste else NOIR, "e", b, p) for p, b in boites.items()]
            if boite := t.bbox(poste, "0"):
                poses.append((t.set(poste, "0"), CLAIR, NOIR, "w", boite, None))
        while len(self.etiquettes) < len(poses):
            self.etiquettes.append(tk.Label(t, padx=px(3), pady=0, borderwidth=0))
        for w, (texte, fond, encre, cote, (x, y, large, haut), p) in zip(self.etiquettes, poses):
            gras = p is None and cote == "center" or p == self.choisie[0] or bool(p and t.item(p, "tags"))
            w.configure(text=texte, background=fond, foreground=encre, anchor=cote, font=self.polices[1] if gras else self.polices[0])
            w.bind("<Button-1>", lambda _e, p=p, mois=self.choisie[1]: self.choisir_case(p, mois) if p else None)
            w.place(x=x, y=y, width=large - 1, height=haut - 1)   # le quadrillage reste visible
            w.lift()
        for w in self.etiquettes[len(poses):]:
            w.place_forget()
        if t.reglage.fixe and self.choisie and self.choisie[1] != "Total":
            t.reglage.fixe.lift()

    def montrer_mois(self, m: int | None = None, rang: int = 0) -> None:
        fiches = self._fiches(m)
        self.mois, self.rang = (m, rang) if fiches else (None, 0)
        self.btn_tous.state(["!disabled" if fiches else "disabled"])
        if not fiches:
            self.page_fiche.pack_forget()
            self.arbre_detail.master.pack(fill="both", expand=True)
            return
        fiche = fiches[rang]
        self.lbl_fiche.configure(text=MOIS[m] + (f", fiche n° {fiche['numero']}" if fiche.get("numero") else "") + (f" ({rang + 1} sur {len(fiches)})" if len(fiches) > 1 else ""))
        self.btn_autre.pack(side="right") if len(fiches) > 1 else self.btn_autre.pack_forget()
        self.arbre_fiche.delete(*self.arbre_fiche.get_children())
        for x in fiche["lignes"]:
            self.arbre_fiche.insert("", "end", values=[x["libelle"], onglet_etapes.lisible(x["montant"])],
                                    tags=("titre",) if x["code"] in ("5000", "6500") else ())
        self.arbre_detail.master.pack_forget()
        self.page_fiche.pack(fill="both", expand=True)
        chemin = self._chemin()
        self.apercu.montrer(*((chemin, "") if chemin.is_file() else (None, "Ce PDF n'est plus dans le dossier.")))

    def _autre(self) -> None:
        self.montrer_mois(self.mois, (self.rang + 1) % len(self._fiches(self.mois)))
