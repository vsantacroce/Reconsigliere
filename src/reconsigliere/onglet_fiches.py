"""4. Fiches et payé : la liste des employés et, pour celui choisi, son année : la banque, la fiche, l'écart et son explication, puis les postes."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from . import config, onglet_etapes, petit_detail, tableaux
from .affichage import px
from .apercu_pdf import ApercuPdf
from .salaires import fiches_odoo, paye
from .salaires.lecture_paie import MOIS

BLEU, CLAIR, NOIR, ORANGE = "#1d4ed8", "#dbeafe", "#111827", "#b35900"
ECART_NUL = "#15803d"   # exception voulue par V le 30.12.2026 : un écart de 0 est en vert, sans coche ; ailleurs le vert veut dire « vérifié »
VIOLET, VIDE = "#e4dcfb", "VIDE"   # ce que la banque a payé ; la ligne qui le sépare de la fiche
TAILLES = 4   # valeur fixe : du texte des autres tableaux à trois tailles de moins
STYLE, STYLE_NOMS = "Fiches.Treeview", "Noms.Treeview"


def _montant(v: float | str | None) -> str:
    """0 : la fiche n'a pas ce poste. Un trait : pas de fiche ce mois-là."""
    if isinstance(v, str):
        return v
    return "–" if v is None else onglet_etapes.lisible(v) if v else "0"


def _encre(ecart: float | None) -> str:
    """Vert à 0, orange dès 0.01, rien sans versement ni fiche."""
    return "" if ecart is None else ORANGE if ecart else ECART_NUL


def _pdf(fiche: dict) -> str:
    """Le PDF d'une fiche, vide si elle vient seulement du relevé Excel."""
    return fiche.get("pdf") or (fiche["fichier"] if fiche["fichier"].lower().endswith(".pdf") else "")


class VueFiches(onglet_etapes.VueEtape):
    """Les noms à gauche, l'année de l'employé à droite. Un mois qui a un PDF s'ouvre à côté de ses montants ; « Tous les mois » revient au tableau."""

    def __init__(self, parent, ouvrir_source, ouvrir_pdf, ouvrir_fiche, sortir) -> None:
        super().__init__(parent, ouvrir_source, "Ouvrir le dossier des fiches")
        # Le nom choisi est déjà en évidence dans la liste : sa ligne de titre laisse la place à la dernière ligne du tableau.
        self.lbl_detail.master.pack_forget()
        self.btn_liste = ttk.Button(self.lbl_message.master, text="←  Tous les employés", command=self.montrer_liste)
        ttk.Button(self.lbl_message.master, text="Ouvrir la fiche", command=ouvrir_fiche).pack(side="right", padx=(0, 8), before=self.lbl_message)
        ttk.Button(self.lbl_message.master, text="Sortir le document", command=sortir).pack(side="right", padx=(0, 8), before=self.lbl_message)
        self.detail_case = petit_detail.PetitDetail(parent.winfo_toplevel(), BLEU)
        self.mois: int | None = None   # le mois dont la fiche est montrée
        self.postes: list[dict] = []   # les lignes du tableau, quand il vient des fiches
        self.choisie: tuple[str, str] | None = None   # (poste, titre du mois) : gardée d'un employé à l'autre
        self.etiquettes: list[tk.Label] = []
        self.total_ecart = tk.Label(self.arbre_detail, padx=px(3), pady=0, borderwidth=0, background="white", anchor="e")
        self.total_ecart.bind("<Button-1>", lambda _e: self.choisir_case(paye.ECART, "Total"))
        self.ecarts_liste: list[tk.Label] = []
        self.etiquette: tk.Label | None = None   # la case choisie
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
        self.arbre_detail.tag_configure("banque", background=VIOLET)
        self.arbre_detail.configure(style=STYLE, height=5)   # valeur fixe : hauteur demandée ; le tableau prend toute la place libre
        onglet_etapes.defilement_discret(self.arbre, "vertical")
        self.defilement = next(w for w in self.arbre_detail.master.winfo_children() if w.winfo_class() == "TScrollbar" and str(w.cget("orient")) == "vertical")
        self.arbre_detail.bind("<ButtonPress-1>", self._cliquer)
        self.arbre_detail.bind("<ButtonRelease-1>", self._relacher)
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

    def afficher(self, vue: dict, signes: list | None = None) -> None:
        super().afficher(vue, signes)
        for i, (titre, _g) in enumerate(vue["colonnes"]):
            if titre in ("Versements", "Fiches", "Noms à confirmer"):
                self.arbre.column(str(i), anchor="center")
        self.arbre.reglage.apres = self._colorer_liste
        self.arbre.reglage.prevoir()

    def _colorer_liste(self) -> None:
        """La couleur des écarts dans la liste des employés."""
        t, poses = self.arbre, []
        rang = next((i for i, (titre, _g) in enumerate(self.vue["colonnes"]) if titre == "Écart"), None)
        if rang is not None and not self.employe:
            for i, x in enumerate(self.vue["lignes"]):
                if (encre := _encre(x["valeurs"][rang])) and (boite := t.bbox(str(i), str(rang))):
                    poses.append((str(i), t.set(str(i), str(rang)), encre, boite))
        while len(self.ecarts_liste) < len(poses):
            self.ecarts_liste.append(tk.Label(t, padx=px(3), pady=0, borderwidth=0, background="white", anchor="e", font=tableaux.NORMAL))
        for w, (i, texte, encre, (x, y, large, haut)) in zip(self.ecarts_liste, poses):
            w.configure(text=texte, foreground=encre)
            w.bind("<Button-1>", lambda _e, i=i: t.selection_set(i))
            w.place(x=x, y=y, width=large - 1, height=haut - 1)   # le quadrillage reste visible
            w.lift()
        for w in self.ecarts_liste[len(poses):]:
            w.place_forget()
        if t.reglage.fixe:
            t.reglage.fixe.lift()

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
        self.detail_case.fermer()
        super().montrer_detail(employe)
        self.arbre.configure(displaycolumns=("0",))
        self.arbre.reglage.ajuster("0")
        self.arbre.selection_set([str(i) for i, x in enumerate(self.vue["lignes"]) if x["valeurs"][0] == employe])
        self.btn_liste.pack(side="right", padx=(0, 8))
        self.page_detail.pack_forget()
        self.page_liste.pack(side="left", fill="y", padx=(0, 10))
        self.page_detail.pack(side="left", fill="both", expand=True)
        self.defilement.grid()
        self._tableau_de_l_annee()
        self.montrer_mois()   # le tableau revient avant de replacer les boutons au-dessus
        if any(self._fiches(m) for m in range(12)):
            self.barre_mois.pack(fill="x", pady=(0, 6), before=self.arbre_detail.master)
        else:
            self.barre_mois.pack_forget()
        for m, b in enumerate(self.boutons):
            b.state(["!disabled" if self._fiches(m) else "disabled"])

    def _tableau_de_l_annee(self) -> None:
        mois, self.postes = paye.tableau(self.vue, self.employe)
        titres = [("Poste", "texte"), *((titre, "chf") for titre in mois), ("Total", "chf")]
        largeurs = {0: 215, **{i: 76 if " " not in x else 90 for i, x in enumerate(mois, 1)}, len(mois) + 1: 88}
        self.larges = {str(i): x for i, x in largeurs.items()}
        onglet_etapes.colonnes(self.arbre_detail, titres, largeurs=largeurs)
        self.arbre_detail.reglage.apres = self._colorer
        self.arbre_detail.delete(*self.arbre_detail.get_children())
        for x in self.postes:
            total = round(sum(v or 0 for v in x["mois"]), 2) if not any(isinstance(v, str) for v in x["mois"]) else ""
            montants = [*x["mois"], total]
            self.arbre_detail.insert("", "end", iid=x["code"], values=[x["libelle"], *map(_montant, montants)],
                                     tags=("titre",) if x["code"].split()[0] in (paye.BANQUE, paye.FICHE, paye.ECART, fiches_odoo.BRUT, "ODOO NET", "VERSE") else ())
            if x["code"] in (paye.BANQUE, paye.JOUR):
                self.arbre_detail.item(x["code"], tags=(*self.arbre_detail.item(x["code"], "tags"), "banque"))
            if x["code"] == paye.JOUR:
                self.arbre_detail.insert("", "end", iid=VIDE, values=[""] * len(titres))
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
            mini = {c: max(essai[1].measure(t.heading(c, "text")) + px(12), *(essai[1].measure(t.set(x, c)) + px(8) for x in vides)) for c in t["columns"]}   # valeur fixe : marges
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
            if t.identify_row(e.y) == VIDE:
                return "break"
            self.choisir_case(t.identify_row(e.y), t.heading(str(int(colonne) - 1), "text"))
            return "break"
        return None

    def _cliquer_total(self) -> None:
        """La colonne du total gardée à droite choisit sa ligne : c'est la case du total."""
        if self.postes and (choix := self.arbre_detail.selection()):
            self.arbre_detail.selection_set(())
            if choix[0] != VIDE:
                self.choisir_case(choix[0], "Total")

    def _relacher(self, e) -> None:
        """Au relâchement : l'appui vient de fermer la petite fenêtre qui était ouverte."""
        if self.choisie and self.arbre_detail.identify_region(e.x, e.y) == "cell" and self.arbre_detail.identify_column(e.x) != "#1" \
                and self.arbre_detail.identify_row(e.y) != VIDE:
            self.ouvrir_case()

    def ouvrir_case(self) -> None:
        """Les versements et la fiche du mois choisi, à côté de la case."""
        case = next((c for c in (self.vue or {}).get("cases", {}).get(self.employe, []) if self.choisie and c["titre"] == self.choisie[1]), None)
        if case is None or not case["long"] or self.etiquette is None:
            return
        liens = []
        if case["mois"] and case["fiche"] and _pdf(case["fiche"]):
            m = case["mois"] - 1
            rang = next(i for i, x in enumerate(self._fiches(m)) if _pdf(x) == _pdf(case["fiche"]))
            liens = [("Ouvrir la fiche", lambda: self.montrer_mois(m, rang))]
        self.detail_case.montrer(self.etiquette, {"titre": f"{case['titre']} : {case['long']}", "colonnes": ["", "Date", "Montant"],
                                                  "lignes": paye.detail(case)}, liens)

    def choisir_case(self, poste: str, mois: str) -> None:
        self.choisie = poste, mois
        self._colorer()

    def _colorer(self) -> None:
        """Le mois choisi en bleu clair, son titre et la case en bleu. Un tableau de Windows ne sait colorer que des lignes entières : des
        étiquettes sont posées sur les cases."""
        t, poses, self.etiquette = self.arbre_detail, [], None
        if self.postes and t.winfo_viewable():
            poses += self._signaler()
        if self.choisie and self.postes and t.exists(self.choisie[0]) and t.winfo_viewable():
            poste, mois = self.choisie
            couleur = _encre(self._total_ecart() if mois == "Total" else next((c["ecart"] for c in self.vue["cases"][self.employe] if c["titre"] == mois), None))
            colonne = next(c for c in t["columns"] if t.heading(c, "text") == mois)
            boites = {x: b for x in t.get_children() if x != VIDE and (b := t.bbox(x, colonne))}
            if boites:
                x, y, large, _h = next(iter(boites.values()))
                poses.append((mois, BLEU, "white", "center", (x, 0, large, y), None))
            poses += [(t.set(p, colonne), BLEU if p == poste else CLAIR, "white" if p == poste else couleur if p == paye.ECART and couleur else NOIR, "e", b, p) for p, b in boites.items()]
            if boite := t.bbox(poste, "0"):
                poses.append((t.set(poste, "0"), CLAIR, NOIR, "w", boite, None))
        def mois_de(x: int) -> str:
            colonne = t.identify_column(x + 1)[1:]
            return t.heading(str(int(colonne) - 1), "text") if colonne.isdigit() and int(colonne) > 1 else ""
        while len(self.etiquettes) < len(poses):
            self.etiquettes.append(tk.Label(t, padx=px(3), pady=0, borderwidth=0))
        for w, (texte, fond, encre, cote, (x, y, large, haut), p) in zip(self.etiquettes, poses):
            if p == (self.choisie or ("",))[0] and fond == BLEU:
                self.etiquette = w
            gras = p is None and cote == "center" or p == (self.choisie or ("",))[0] or bool(p and "titre" in t.item(p, "tags"))
            w.configure(text=texte, background=fond, foreground=encre, anchor=cote, font=self.polices[1] if gras else self.polices[0])
            w.bind("<Button-1>", lambda _e, p=p, mois=mois_de(x): self.choisir_case(p, mois) if p and mois else None)
            w.bind("<ButtonRelease-1>", lambda _e, p=p: self.ouvrir_case() if p else None)
            w.place(x=x, y=y, width=large - 1, height=haut - 1)   # le quadrillage reste visible
            w.lift()
        for w in self.etiquettes[len(poses):]:
            w.place_forget()
        if t.reglage.fixe and self.choisie and self.choisie[1] != "Total":
            t.reglage.fixe.lift()
        self._colorer_total()

    def _total_ecart(self) -> float | None:
        ecarts = [c["ecart"] for c in self.vue["cases"].get(self.employe, []) if c["ecart"] is not None]
        return round(sum(ecarts), 2) if ecarts else None

    def _colorer_total(self) -> None:
        """L'écart de l'année, aussi quand la colonne du total est gardée à droite."""
        t, encre = self.arbre_detail, _encre(self._total_ecart()) if self.postes else ""
        boite = t.bbox(paye.ECART, t["columns"][-1]) if encre and t.winfo_viewable() else ""
        fixe = t.reglage.fixe if t.reglage.fixe and t.reglage.fixe.winfo_manager() else None
        ligne = t.bbox(paye.ECART) if fixe and encre else ""
        if not (boite or ligne) or self.choisie and self.choisie[1] == "Total":
            self.total_ecart.place_forget()
            return
        x, large = (fixe.winfo_x(), fixe.winfo_width()) if fixe else (boite[0], boite[2])
        _x, y, _l, haut = ligne or boite
        self.total_ecart.configure(text=t.set(paye.ECART, t["columns"][-1]), foreground=encre, font=self.polices[1])
        self.total_ecart.place(x=x + bool(fixe), y=y, width=large - 1 - bool(fixe), height=haut - 1)   # le quadrillage reste visible
        self.total_ecart.lift()

    def _signaler(self) -> list[tuple]:
        """Un écart de 0 en vert, un autre en orange, un nom seulement proposé en bleu. La colonne choisie garde ses couleurs."""
        t, poses = self.arbre_detail, []
        for i, c in enumerate(self.vue["cases"].get(self.employe, []), 1):
            if self.choisie and self.choisie[1] == c["titre"]:
                continue
            for poste, encre in ((paye.ECART, _encre(c["ecart"])), (paye.JOUR, BLEU if any(v["propose"] for v in c["versements"]) else "")):
                if encre and (boite := t.bbox(poste, str(i))):
                    poses.append((t.set(poste, str(i)), VIOLET if poste == paye.JOUR else "white", encre, "e", boite, poste))
        return poses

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
