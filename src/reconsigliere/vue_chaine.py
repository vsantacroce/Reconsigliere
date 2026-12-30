"""La vue ouverte par un clic sur la ligne du bas : d'où vient chaque information, où elle va, et ce qui est vérifié. Dessiné depuis les contrats, jamais à la main."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .affichage import px
from . import annee_choisie, chaine, config
from .bandeau_verification import VERT
from .contrats import CONTRATS, EXTERIEUR, consequences, utilisee_par

# largeur et hauteur d'une case, espace entre les colonnes et entre les lignes, marge, taille du texte
AUTOUR, ENSEMBLE = (218, 52, 62, 16, 24, 10), (196, 34, 44, 6, 12, 9)
BLEU, TRAIT, ENCRE = "#1d4ed8", "#98a2b3", "#1d2939"
# état → (fond, bord, texte)
COULEURS = {
    chaine.VERIFIEE: (VERT, VERT, "#ffffff"), chaine.A_VERIFIER: ("#667085", "#667085", "#ffffff"),
    chaine.ATTEND: ("#fff4e5", "#b35900", "#7a3d00"), chaine.A_REVOIR: ("#fef3f2", "#b42318", "#b42318"),
    chaine.VIDE: ("#f2f4f7", "#d0d5dd", "#667085"), chaine.HORS: ("#ffffff", TRAIT, ENCRE)}
LEGENDE = ((chaine.VERIFIEE, "Vérifié"), (chaine.A_VERIFIER, "À vérifier"), (chaine.ATTEND, "Attend une page avant elle"),
           (chaine.A_REVOIR, "À revoir"), (chaine.VIDE, "Rien à vérifier"), (chaine.HORS, "Vient de l'extérieur"))
TITRES_COLONNES = {-3: "Départ", -2: "Avant", -1: "Ce qui entre", 0: "Tu es ici", 1: "Où ça va", 2: "Et ensuite"}


# ---------------------------------------------------------------- la page affichée dans chaque onglet

def page_affichee(fenetre, onglet: str) -> tuple[str, int | None]:
    """(contrat, année) de ce que montre l'onglet : l'étape de Salaires, le type de document, sinon l'onglet lui-même."""
    porteur = getattr(fenetre, onglet, None)
    annee = porteur.annee_montree() if hasattr(porteur, "annee_montree") else None
    if onglet == "salaires":
        page = porteur.v_page.get()
        return "impot_source" if page == "impot_source" else f"salaires/{page}", annee   # l'impôt a son contrat à lui
    if onglet == "banques" and porteur.v_page.get() == "releve":
        return "releve_bancaire", annee
    return f"documents/{porteur._type()}" if onglet == "documents" else onglet, annee


def montrer_page(fenetre, cle: str, annee: int | None) -> None:
    """Va à la page d'un contrat : son onglet, son année, son étape ou son type de document."""
    onglet = CONTRATS[cle].onglet
    if onglet == "salaires":
        fenetre.salaires.v_page.set(cle.split("/")[-1])
    if onglet == "banques":
        fenetre.banques.montrer_page("releve" if cle == "releve_bancaire" else "travail")
    fenetre.montrer_onglet(onglet, annee)
    if onglet == "documents":
        fenetre.documents.montrer_type(cle.split("/")[1])


class VueChaine:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        self.centre: str | None = None              # la page au milieu, ou None pour toute la chaîne
        self.origine: tuple[str, int | None] | None = None
        self.vue = chaine.Vue([], [])
        self.boites: dict[str, tuple] = {}
        haut = ttk.Frame(parent)
        haut.pack(fill="x")
        self.btn_retour = ttk.Button(haut, text="", command=lambda: montrer_page(self.f, *self.origine))
        self.btn_retour.pack(side="left", padx=(0, 12))
        self.lbl_titre = ttk.Label(haut, style="Chemin.TLabel", text="")
        self.lbl_titre.pack(side="left")
        self.btn_toute = ttk.Button(haut, text="Voir toute la chaîne", command=lambda: self.montrer(None))
        self.btn_toute.pack(side="right")
        self.v_annee = tk.StringVar()
        self.choix = ttk.Combobox(haut, state="readonly", width=7, textvariable=self.v_annee)
        self.choix.pack(side="right", padx=(6, 14))
        self.choix.bind("<<ComboboxSelected>>", lambda _e: self.dessiner())
        ttk.Label(haut, text="Année").pack(side="right")

        ttk.Label(parent, style="Doux.TLabel", text="Clique sur une case pour la placer au milieu, ou sur un nom en bleu sous l'image pour l'ouvrir.").pack(anchor="w", pady=(6, 0))
        legende = ttk.Frame(parent)
        legende.pack(fill="x", pady=(6, 4))
        for statut, texte in LEGENDE:
            fond, bord, _encre = COULEURS[statut]
            tk.Frame(legende, width=14, height=14, background=fond, highlightthickness=2, highlightbackground=bord).pack(side="left")
            ttk.Label(legende, text=texte, style="Doux.TLabel").pack(side="left", padx=(4, 14))

        self.bas = ttk.Frame(parent)
        self.contrat = self._construire_contrat(self.bas)
        self.cadre = cadre = ttk.Frame(parent)
        cadre.pack(fill="both", expand=True)
        self.toile = tk.Canvas(cadre, background="#f7f8fa", highlightthickness=1, highlightbackground="#d0d5dd")
        vy = ttk.Scrollbar(cadre, orient="vertical", command=self.toile.yview)
        vx = ttk.Scrollbar(cadre, orient="horizontal", command=self.toile.xview)
        self.toile.configure(yscrollcommand=vy.set, xscrollcommand=vx.set)
        self.toile.grid(row=0, column=0, sticky="nsew")
        vy.grid(row=0, column=1, sticky="ns")
        vx.grid(row=1, column=0, sticky="ew")
        cadre.rowconfigure(0, weight=1)
        cadre.columnconfigure(0, weight=1)
        self.toile.bind("<MouseWheel>", lambda e: self.toile.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.toile.bind("<Configure>", lambda _e: self._tracer())

    def _construire_contrat(self, bas) -> dict[str, tk.Text]:
        """Le contrat de la page du milieu, en bas : trois colonnes qui défilent si le texte est long."""
        ligne = ttk.Frame(bas)
        ligne.pack(fill="x")
        self.lbl_contrat = ttk.Label(ligne, style="Chemin.TLabel", text="")
        self.lbl_contrat.pack(side="left")
        self.btn_ouvrir = ttk.Button(ligne, text="Ouvrir cette page", command=lambda: self._ouvrir(self.choisie))
        self.lbl_etat = ttk.Label(bas, text="", justify="left")
        self.lbl_etat.pack(fill="x", anchor="w", pady=(2, 4))
        self.f._texte_souple(self.lbl_etat)
        colonnes = ttk.Frame(bas)
        colonnes.pack(fill="x")
        textes = {}
        for i, cle in enumerate(("entre", "sort", "change")):
            t = tk.Text(colonnes, height=8, width=20, wrap="word", relief="flat", font=("Segoe UI", 10), background="#ffffff", padx=8, pady=6)
            t.tag_bind("lien", "<Enter>", lambda _e, w=t: w.configure(cursor="hand2"))
            t.tag_bind("lien", "<Leave>", lambda _e, w=t: w.configure(cursor=""))
            t.tag_configure("titre", foreground=BLEU, font=("Segoe UI", 10, "bold"))
            t.tag_configure(chaine.VERIFIEE, foreground=VERT)
            t.tag_configure("reste", foreground="#b35900")
            t.tag_configure("lien", foreground=BLEU, underline=True)
            t.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))
            colonnes.columnconfigure(i, weight=1, uniform="contrat")
            textes[cle] = t
        return textes

    # ------------------------------------------------------------ quoi montrer

    def _annee(self) -> int | None:
        return int(self.v_annee.get()) if self.v_annee.get().isdigit() else None

    annee_montree = _annee

    def poser_annee(self, annee: int) -> None:
        """L'année du haut : le bouton « Revenir à… » y ramène aussi."""
        self.v_annee.set(str(annee))
        if self.origine and self.origine[1]:
            self.origine = self.origine[0], annee

    def depuis(self, onglet: str) -> None:
        """La page affichée dans un onglet se place au milieu."""
        origine = page_affichee(self.f, onglet)
        self.aller((origine, *origine))

    def lieu(self) -> tuple:
        """Ce que montre la vue, pour y revenir : (page de départ, page au milieu, année)."""
        return self.origine, self.centre, self._annee()

    def aller(self, lieu: tuple) -> None:
        self.origine, self.centre, annee = lieu
        self.v_annee.set(str(annee or self.f.choix_annee.valeur))
        depart = CONTRATS[self.origine[0]]
        self.f.v_onglet.set(str(self.f.cadres[depart.onglet].master))
        self.f.montrer_chaine()
        self.btn_retour.configure(text=f"←  Revenir à {depart.titre}")
        self.montrer(self.centre)

    def montrer(self, cle: str | None) -> None:
        self.centre = cle
        self.actualiser()
        self.f.tk.update_idletasks()   # la place laissée par le contrat est connue : la page du milieu est mise à mi-hauteur
        self._tracer()
        milieu = (self.boites[cle][1] + self.boites[cle][3]) / 2 if cle in self.boites else 0
        total = float(self.toile.cget("scrollregion").split()[3]) if self.boites else 1
        self.toile.xview_moveto(0)
        self.toile.yview_moveto(max(0, milieu - self.toile.winfo_height() / 2) / total)

    def actualiser(self) -> None:
        if self.f.dossier is None:
            return
        self.choix.configure(values=annee_choisie.proposees(chaine.annees(), self._annee(), self.f.choix_annee.valeur))
        self.dessiner()

    def dessiner(self) -> None:
        annee = self._annee()
        self.vue = chaine.vue(self.centre, annee) if self.centre else chaine.vue_complete(annee)
        titre = f"Chaîne vue depuis : {CONTRATS[self.centre].titre}" if self.centre else "Toute la chaîne"
        self.lbl_titre.configure(text=f"{titre}{f', {annee}' if annee else ''}")
        self.btn_toute.state(["!disabled" if self.centre else "disabled"])
        if self.centre:
            self.bas.pack(side="bottom", fill="x", pady=(8, 0), before=self.cadre)
            self._decrire(self.centre)
        else:   # toute la place pour l'image
            self.bas.pack_forget()
        self._tracer()

    # ------------------------------------------------------------ l'image

    def _tracer(self) -> None:
        t, cases = self.toile, self.vue.cases
        t.delete("all")
        self.boites = {}
        if not cases:
            return
        *mesures, police = AUTOUR if self.centre else ENSEMBLE
        larg, haut, entre_colonnes, entre_lignes, marge = (px(m) for m in mesures)
        pas_x, pas_y = larg + entre_colonnes, haut + entre_lignes
        colonnes = sorted({c.colonne for c in cases})
        entete = marge if self.centre else 0
        etendue = marge * 2 + (len(colonnes) - 1) * pas_x + larg
        gauche = marge + max(0, (t.winfo_width() - etendue) // 2)
        for c in cases:
            x, y = gauche + colonnes.index(c.colonne) * pas_x, marge + entete + round(c.ligne * pas_y)
            self.boites[c.cle] = (x, y, x + larg, y + haut)
        if self.centre:
            for i, n in enumerate(colonnes):
                t.create_text(gauche + i * pas_x, marge, text=TITRES_COLONNES[n], anchor="w", fill="#667085", font=("Segoe UI", 10, "bold"))
        arrivees: dict[str, list[str]] = {}
        for s, p in self.vue.liens:
            arrivees.setdefault(p, []).append(s)
        for p, sources in arrivees.items():
            sources.sort(key=lambda s: self.boites[s][1])
            for i, s in enumerate(sources):
                self._lier(s, p, (i + 1) * haut // (len(sources) + 1), entre_colonnes)
        for c in cases:
            self._case(c, larg, police)
        x0, y0, x1, y1 = t.bbox("all")
        t.configure(scrollregion=(min(0, x0 - marge), 0, max(x1 + marge, t.winfo_width()), max(y1 + marge, t.winfo_height())))

    def _lier(self, source: str, page: str, dy: int, espace: int) -> None:
        a, b = self.boites[source], self.boites[page]
        y1, y2, x2 = (a[1] + a[3]) // 2, b[1] + dy, b[0] - 2
        touche = self.centre in (source, page)
        depart = max(a[2], x2 - espace)   # tout droit jusqu'à l'espace libre avant la page, puis la courbe
        points = [a[2], y1, a[2], y1, depart, y1, depart, y1, depart + espace // 2, y1, depart + espace // 2, y2, x2, y2, x2, y2]
        self.toile.create_line(*points, smooth=True, arrow="last", fill=BLEU if touche else TRAIT, width=2 if touche else 1.0,
                               tags=("lien", f"{source}>{page}"))

    def _case(self, c: chaine.Case, larg: int, police: int) -> None:
        x0, y0, x1, y1 = self.boites[c.cle]
        fond, bord, encre = COULEURS[c.etat.statut]
        if CONTRATS[c.cle].genre == EXTERIEUR and c.etat.statut == chaine.VERIFIEE:
            fond, encre = "#ffffff", VERT
        tags = ("case", c.cle)
        if c.cle == self.centre:
            self.toile.create_rectangle(x0 - 7, y0 - 7, x1 + 7, y1 + 7, outline=BLEU, width=4, tags=("centre",))
        self.toile.create_rectangle(x0, y0, x1, y1, fill=fond, outline=bord, width=2, tags=tags)
        self.toile.create_text(x0 + 10, y0 + (y1 - y0) // (3 if c.note else 2), anchor="w", width=larg - 16, fill=encre, font=("Segoe UI", police, "bold"),
                               text=f"{'✔ ' if c.etat.statut == chaine.VERIFIEE else ''}{c.titre}", tags=tags)
        if c.note:
            self.toile.create_text(x0 + 10, y1 - 4, anchor="sw", fill="#667085", font=("Segoe UI", police - 2), text=_tenir(self.toile, c.note, police - 2, larg - 16), tags=tags)
        self.toile.tag_bind(c.cle, "<Button-1>", lambda _e, cle=c.cle: self.montrer(cle))

    # ------------------------------------------------------------ le contrat

    def _decrire(self, cle: str) -> None:
        self.choisie, c, etats, annee = cle, CONTRATS[cle], chaine.Chaine(), self._annee()
        self.lbl_contrat.configure(text=f"Contrat : {c.titre}")
        if c.genre == EXTERIEUR:
            self.btn_ouvrir.configure(text="Ouvrir le dossier")
        else:
            self.btn_ouvrir.configure(text="Ouvrir cette page")
        self.btn_ouvrir.pack(side="right")
        self.lbl_etat.configure(text=phrase(etats.etat(cle, annee), c.genre == EXTERIEUR))
        entre = []
        for e in c.entrees:
            if e.de == cle:
                entre.append((f"{e.quoi} ← la même page, l'année précédente", [], "", ""))
            else:
                etat = etats.etat(e.de, annee)
                entre.append((f"{e.quoi} ← ", [e.de], f" ({resume(etat)}{', seulement pour comparer' if e.comparaison else ''}{', sans attendre son cadenas' if e.sans_cadenas else ''})", etat.statut))
        self._ecrire("entre", "Ce qui entre", entre or [("Fichiers déposés dans ", [cle], "", "")])
        self._ecrire("sort", "Ce qui sort et où ça va", [
            (f"{s} → " + ("" if vers else "repris par aucune autre page"), vers, "", "" if vers else "reste")
            for s in c.sorties for vers in [utilisee_par(cle, s)]])
        self._ecrire("change", "Si tu modifies cette page, changent aussi", [("", [p], "", "") for p in consequences(cle)]
                     or [("Aucune autre page.", [], "", "")])

    def _ecrire(self, zone: str, titre: str, lignes: list[tuple]) -> None:
        """Une ligne : (texte, contrats à ouvrir d'un clic, suite, couleur de la suite ou du texte sans lien)."""
        t = self.contrat[zone]
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.insert("end", f"{titre}\n", "titre")
        for texte, vers, suite, marque in lignes:
            t.insert("end", f"• {texte}", "" if vers else marque)
            for i, p in enumerate(vers):
                t.insert("end", ", " if i else "")
                t.insert("end", CONTRATS[p].titre if p != self.choisie else ", ".join(CONTRATS[p].dossiers), ("lien", f"vers {p}"))
                t.tag_bind(f"vers {p}", "<Button-1>", lambda _e, cle=p: self._ouvrir(cle))
            t.insert("end", f"{suite}\n", marque)
        t.configure(state="disabled")

    def _ouvrir(self, cle: str) -> None:
        """Un nom en bleu : la page dans son onglet, ou le dossier d'un document extérieur."""
        if CONTRATS[cle].genre == EXTERIEUR:
            self.f._ouvrir(config.RACINE / CONTRATS[cle].dossiers[0])
        else:
            montrer_page(self.f, cle, self._annee())


def _tenir(toile, texte: str, taille: int, large: int) -> str:
    """Le texte, coupé avec « … » s'il est plus long que la case."""
    police = tkfont.Font(root=toile, font=("Segoe UI", taille))
    if police.measure(texte) <= large:
        return texte
    while texte and police.measure(texte + "…") > large:
        texte = texte[:-1]
    return texte.rstrip() + "…"


def resume(etat: chaine.Etat) -> str:
    """« vérifié », « 6 page(s) vérifiée(s) sur 7 », « document à toi »."""
    if etat.statut == chaine.HORS:
        return "document à toi"
    if etat.statut == chaine.VERIFIEE:
        return f"✔ {etat.statut}"
    return etat.detail or (chaine.A_VERIFIER if etat.statut == chaine.ATTEND else etat.statut)


def phrase(etat: chaine.Etat, exterieur: bool = False) -> str:
    """L'état d'une page en une phrase."""
    if exterieur:
        return ("Document extérieur vérifié avec les pages qui le lisent." if etat.statut == chaine.VERIFIEE else
                "Document extérieur : il est couvert quand toutes les pages qui le lisent sont vérifiées.")
    if etat.statut == chaine.ATTEND:
        return f"À vérifier d'abord : {', '.join(etat.attend)}."
    suite = f", {etat.detail}" if etat.detail else ""
    avant = f" À vérifier d'abord : {', '.join(etat.attend)}." if etat.attend else ""
    return f"État : {etat.statut}{suite}.{avant}"


def construire(parent, fenetre) -> VueChaine:
    return VueChaine(parent, fenetre)
