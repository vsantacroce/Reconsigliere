"""Page « Impôt à la source » de Salaires : un petit carré par employé et par mois, le détail d'un employé, et le tableau complet."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .affichage import px
from . import annee_choisie, bandeau_verification, chaine, config, impot_source, onglet_etapes, petit_detail, tableaux
from .bandeau_verification import ROUGE

AIDE = ("Aucun tableau pour l'instant. Envoie à Claude l'image du tableau de l'année : les chiffres sont déposés dans "
        "entrees › 10_impot_source.")
AIDE_VIDE = AIDE.split(". ", 1)[1]
LEGENDE = ("PBI : salaire, allocations pour enfants comprises. PNR : prestations spéciales, comme les bonus. IS : impôt à la "
           "source. Cor : corrections.")
BLEU, VIDE = "#8fb4f0", "#c3c7ce"
COULEURS = {impot_source.EGAL: BLEU, impot_source.ECART: ROUGE, impot_source.VIDE: VIDE}   # égal devient vert quand les deux pages comparées sont vérifiées
BLANC, FOND_TOTAL, SEPARE, LIEN = "#ffffff", "#dbeafe", "#98a2b3", "#1d4ed8"
FOND_TITRES = "#eef1f5"
LEGENDE_CARRES = [(BLEU, "égal au contrat, vert quand tu as vérifié cette page et celle de l'employé"),
                  (ROUGE, "différent du contrat"), (VIDE, "rien ce mois-là")]
COTE = 13   # côté d'un carré, avant l'agrandissement de l'écran
CONTROLE, DETAIL, COMPLET = "controle", "detail", "complet"
COLONNES_DETAIL = [("Mois", "texte"), ("Contrat, le mois", "chf"), ("Impôt, le mois", "chf"), ("Contrat, depuis janvier", "chf"),
                   ("Impôt, depuis janvier", "chf"), ("Écart des totaux", "chf")]


class OngletImpotSource:
    def __init__(self, parent, fenetre, v_annee: tk.StringVar) -> None:
        self.f = fenetre
        self.tableau: dict | None = None           # ce que la page montre : la copie vérifiée, sinon le contenu actuel
        self.connues: list[int] = []               # les années qui ont un tableau
        self.cases: dict[tuple[str, int], tk.Frame] = {}
        self.montants: dict[tuple[str, int], tk.Label] = {}   # le premier chiffre de chaque employé et mois
        self.vue, self.employe = CONTROLE, ""      # employe : celui dont le détail est ouvert
        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 6))
        ttk.Label(haut, text="Année").pack(side="left")
        self.choix = ttk.Combobox(haut, state="readonly", width=7, textvariable=v_annee)   # la même année que les autres pages de Salaires
        self.choix.pack(side="left", padx=(6, 12))
        self.choix.bind("<<ComboboxSelected>>", lambda _e: self._afficher())
        self.btn_vue = ttk.Button(haut, text="", command=lambda: self._montrer(COMPLET if self.vue == CONTROLE else CONTROLE))
        self.btn_vue.pack(side="left")
        ttk.Button(haut, text="Ouvrir le tableau (Excel)", command=self._ouvrir_tableau).pack(side="left", padx=(8, 0))
        ttk.Button(haut, text="Ouvrir le dossier",
                   command=lambda: fenetre._ouvrir(config.DOSSIER_IMPOT_SOURCE if fenetre.dossier else None)
                   ).pack(side="left", padx=(8, 0))
        self.bandeau = bandeau_verification.Bandeau(parent, fenetre, bandeau_verification.Page(
            relire=lambda: impot_source.contenu(self._annee()), valeurs=impot_source.valeurs, actualiser=self._afficher,
            exporter=lambda evenement: impot_source.exporter_copie(self._annee(), evenement),
            cause="Le tableau a changé"))
        self.lbl_message = ttk.Label(parent, text=AIDE, wraplength=px(960), justify="left")
        self.lbl_message.pack(anchor="w", pady=(4, 6))
        zone = ttk.Frame(parent)
        zone.pack(fill="both", expand=True)
        self.pages = {v: ttk.Frame(zone) for v in (CONTROLE, DETAIL, COMPLET)}
        legende = ttk.Frame(self.pages[CONTROLE])
        legende.pack(anchor="w", pady=(0, 6))
        for couleur, texte in LEGENDE_CARRES:
            self._carre(legende, couleur).pack(side="left")
            ttk.Label(legende, text=texte, style="Doux.TLabel").pack(side="left", padx=(5, 14))
        zone_carres = ttk.Frame(self.pages[CONTROLE])
        zone_carres.pack(fill="both", expand=True)
        self.grille = tk.Frame(fenetre._page_defilante(zone_carres, large=True), background=tableaux.TRAIT)
        self.grille.pack(anchor="nw")
        self.reglage = tableaux.ReglageGrille(self.grille)
        self.detail_chiffre = petit_detail.PetitDetail(fenetre.tk)
        tableaux.au_changement(self._agrandir)
        self._construire_detail(self.pages[DETAIL])
        self._construire_complet(self.pages[COMPLET])
        self._montrer(CONTROLE)

    def _construire_detail(self, parent) -> None:
        ligne = ttk.Frame(parent)
        ligne.pack(fill="x")
        self.lbl_detail = ttk.Label(ligne, style="Chemin.TLabel", text="")
        self.lbl_detail.pack(side="left")
        self.btn_employe = ttk.Button(ligne, text="Ouvrir ses contrats", command=self._ouvrir_employe)
        self.btn_employe.pack(side="left", padx=(12, 0))
        self.lbl_difference = ttk.Label(parent, text="", wraplength=px(960), justify="left")
        self.lbl_difference.pack(anchor="w", pady=(4, 8))
        self.arbre_detail = onglet_etapes.tableau(parent, 14)
        onglet_etapes.colonnes(self.arbre_detail, COLONNES_DETAIL)
        self.arbre_detail.tag_configure(impot_source.ECART, foreground=ROUGE)

    def _construire_complet(self, parent) -> None:
        ttk.Label(parent, style="Doux.TLabel", text=LEGENDE, wraplength=px(960), justify="left").pack(anchor="w", pady=(0, 6))
        self.arbre = onglet_etapes.tableau(parent, 20)
        definition = [("Employé", "texte"), ("", "texte"), *((m, "chf") for m in impot_source.MOIS), ("Total", "chf")]
        onglet_etapes.colonnes(self.arbre, definition, etroites=True, largeurs={0: 160, 1: 62, 14: 92})
        self.arbre.tag_configure("pair", background="#f2f4f7")
        self.arbre.tag_configure(impot_source.BAREME, foreground="#667085")
        self.arbre.tag_configure("IS", font=tableaux.GRAS)
        self.arbre.tag_configure(impot_source.TOTAL, background="#dbeafe", font=tableaux.GRAS)

    def _montrer(self, vue: str) -> None:
        self.vue = vue
        self.detail_chiffre.fermer()
        for cadre in self.pages.values():
            cadre.pack_forget()
        self.pages[vue].pack(fill="both", expand=True)
        self.btn_vue.configure(text="Voir le tableau complet" if vue == CONTROLE else "←  Tous les employés")

    def _annee(self) -> int | None:
        v = self.choix.get()
        return int(v) if v.isdigit() else None

    def lieu(self) -> tuple:
        """Ce que montre la page, pour y revenir avec la souris : (année, vue, employé dont le détail est ouvert)."""
        return self._annee(), self.vue, self.employe if self.vue == DETAIL else ""

    def employe_montre(self) -> str:
        """Le nom de l'employé dont le détail est ouvert, montré en haut de la fenêtre."""
        lignes = self.tableau.get("controle", []) if self.tableau and self.vue == DETAIL else []
        return next((x["nom"] for x in lignes if x["employe"] == self.employe), "")

    def aller(self, lieu: tuple) -> None:
        annee, vue, employe = lieu
        if annee != self._annee():
            self.choix.set(str(annee))
            self._afficher()
        if self.tableau is None or vue != DETAIL:
            self._montrer(vue if self.tableau else CONTROLE)
        elif any(x["employe"] == employe for x in self.tableau.get("controle", [])):
            self.ouvrir_detail(employe)
        else:
            self._montrer(CONTROLE)

    def actualiser(self) -> None:
        if self.f.dossier is None:
            return
        try:
            self.connues = impot_source.annees()
        except OSError:
            self.connues = []
        self.choix.configure(values=annee_choisie.proposees(self.connues, self._annee(), self.f.choix_annee.valeur))
        self._afficher()

    def _afficher(self) -> None:
        self.detail_chiffre.fermer()
        self.arbre.delete(*self.arbre.get_children())
        for w in self.grille.winfo_children():
            w.destroy()
        self.cases, self.montants, self.noms, self.tableau = {}, {}, {}, None
        annee = self._annee()
        if self.f.dossier is None or annee not in self.connues:
            self.bandeau.cacher()
            self.lbl_message.configure(text=f"{annee_choisie.rien(annee, self.connues)} {AIDE_VIDE}" if self.connues else AIDE)
            self._montrer(CONTROLE)
            return
        actuel, erreur = None, ""
        try:
            actuel = impot_source.contenu(annee)
        except (impot_source.FormatInconnu, impot_source.FichierOuvert, impot_source.employes.FormatInconnu, OSError) as e:
            erreur = str(e)
        # Page vérifiée : la copie gardée par la vérification, jamais le fichier de l'année.
        tableau = self.tableau = self.bandeau.montrer(impot_source.page(annee), f"Impôt à la source {annee}", actuel, erreur)
        if tableau is None:
            self.lbl_message.configure(text=f"Lecture impossible du tableau {annee} : {erreur}" if erreur else AIDE)
            self._montrer(CONTROLE)
            return
        tableau, sans_contrats = {"annee": annee, **tableau}, ""   # une copie d'avant la version 0.21.0 n'a pas l'année
        try:
            tableau = self.tableau = impot_source.comparer(tableau)
        except (impot_source.employes.FormatInconnu, OSError) as e:   # le tableau reste lisible sans les contrats
            tableau = self.tableau = {**tableau, "controle": []}
            sans_contrats = f"Comparaison avec les contrats impossible : {e}"
        for x in impot_source.lignes(tableau):
            self.arbre.insert("", "end", values=[onglet_etapes.lisible(v) for v in x["valeurs"]],
                              tags=(x["rubrique"], *(["pair"] if x["bloc"] % 2 and x["rubrique"] != impot_source.TOTAL else [])))
        impot = onglet_etapes.lisible(impot_source.somme(tableau["total"]["IS"]))
        self.lbl_message.configure(text=" ".join([f"Impôt à la source {annee} : {impot} CHF.",
                                                  *(["À vérifier :", *tableau["alertes"]] if tableau["alertes"] else []),
                                                  *([sans_contrats] if sans_contrats else [])]))
        self.arbre.reglage.ajuster("0")
        self._afficher_controle(tableau)
        if self.vue == DETAIL:
            ligne = next((x for x in tableau.get("controle", []) if x["employe"] == self.employe), None)
            self.ouvrir_detail(ligne["employe"]) if ligne else self._montrer(CONTROLE)

    # ------------------------------------------------------------ un petit carré par mois

    @staticmethod
    def _carre(parent, couleur: str) -> tk.Frame:
        return tk.Frame(parent, width=px(COTE), height=px(COTE), background=couleur)

    @staticmethod
    def _couleur_egal(employe: str, annee: int, etats: chaine.Chaine) -> str:
        """Vert si V a vérifié les deux pages comparées, celle-ci et celle de l'employé : des chiffres égaux ne suffisent pas."""
        couleurs = [bandeau_verification.couleur(p, BLEU, etats) for p in (impot_source.page(annee), impot_source.employes.page(employe, annee))]
        return BLEU if BLEU in couleurs else couleurs[0]

    def _afficher_controle(self, tableau: dict) -> None:
        for c, titre in enumerate(("Employé", "", *impot_source.MOIS, "Total")):
            self._cellule(0, c, titre, FOND_TITRES, gras=True, centre=c > 1)  # valeur fixe : les mois commencent à la troisième colonne
        jusqu_a, etats = impot_source.dernier_mois(tableau), chaine.Chaine()
        impots = self._impots(tableau)
        r = 1
        for x in tableau["controle"]:
            self._separer(r)
            nom = tk.Button(self.grille, text=x["nom"], width=1, anchor="w", justify="left", relief="flat", borderwidth=0, background=BLANC, foreground=LIEN,
                            activebackground=FOND_TITRES, font=tableaux.GRAS, padx=px(8), command=lambda cle=x["employe"]: self._ouvrir_employe(cle))
            nom.configure(state="normal" if x["connu"] else "disabled", cursor="hand2" if x["connu"] else "")
            nom.grid(row=r + 1, column=0, rowspan=3, sticky="nsew", padx=1, pady=(0, 1))
            self.noms[x["employe"]] = nom
            salaires = [a + b for a, b in zip(x["impot"], x["impot_primes"])]
            self._montants(r + 1, "Salaire", salaires, BLANC, x["employe"])
            self._montants(r + 2, "Impôt", impots.get(x["employe"], []), BLANC, x["employe"], zeros=salaires)
            self._cellule(r + 3, 1, "Contrôle", BLANC)
            self._cellule(r + 3, 14, "", BLANC)
            egal = self._couleur_egal(x["employe"], tableau["annee"], etats)
            for m, etat in enumerate(impot_source.etats(x, jusqu_a)):
                fond = tk.Frame(self.grille, background=BLANC, cursor="hand2")
                fond.grid(row=r + 3, column=m + 2, sticky="nsew", padx=(0, 1), pady=(0, 1))
                case = self._carre(fond, egal if etat == impot_source.EGAL else COULEURS[etat])
                case.pack(pady=px(3))
                for w in (fond, case):
                    w.bind("<Button-1>", lambda _e, cle=x["employe"]: self.ouvrir_detail(cle))
                self.cases[x["employe"], m + 1] = case
            r += 4  # valeur fixe : un trait et trois lignes par employé
        self._separer(r)
        total = tableau["total"]
        self._cellule(r + 1, 0, "Total", FOND_TOTAL, gras=True, lignes=2)
        self._montants(r + 1, "Salaire", [impot_source.somme([total[k][m] for k in ("PBI", "PNR")]) for m in range(12)], FOND_TOTAL, "", gras=True)
        self._montants(r + 2, "Impôt", total["IS"], FOND_TOTAL, "", gras=True)
        self._agrandir()
        self.reglage.lire(egales=range(2, 14))

    @staticmethod
    def _impots(tableau: dict) -> dict[str, list]:
        """{employé : son impôt par mois}. La même personne peut avoir deux lignes dans le tableau."""
        trouves: dict[str, list] = {}
        for e in tableau["employes"]:
            cle = impot_source.employes.cle(e["nom"])
            trouves[cle] = [impot_source.somme(x) for x in zip(trouves.get(cle, [0.0] * 12), e["IS"])]
        return trouves

    def _cellule(self, r: int, c: int, texte: str, fond: str, gras: bool = False, centre: bool = False, lignes: int = 1) -> tk.Label:
        case = tk.Label(self.grille, text=texte, width=1, background=fond, font=tableaux.GRAS if gras else tableaux.NORMAL, padx=px(8), pady=px(2),
                 anchor="center" if centre else "w" if c < 2 else "e")
        case.grid(row=r, column=c, rowspan=lignes, sticky="nsew", padx=(0 if c else 1, 1), pady=(0 if r else 1, 1))
        return case

    def _montants(self, r: int, rubrique: str, mois: list, fond: str, employe: str, gras: bool = False, zeros: list | None = None) -> None:
        """Un clic sur un montant ouvre son détail. `employe` : vide pour le total de tous.
        `zeros` : les mois où un montant nul s'écrit « 0.00 » (un salaire sans impôt), au lieu d'une case vide."""
        self._cellule(r, 1, rubrique, fond, gras)
        for m in range(12):
            if mois and (mois[m] or zeros and zeros[m]):
                self._montant(r, m + 2, mois[m], fond, gras, employe, m)
            else:
                self._cellule(r, m + 2, "", fond)
        self._montant(r, 14, impot_source.somme(mois), fond, True, employe, None)

    def _montant(self, r: int, c: int, valeur: float, fond: str, gras: bool, employe: str, mois: int | None) -> None:
        case = self._cellule(r, c, onglet_etapes.lisible(valeur), fond, gras)
        self.detail_chiffre.ouvrable(case, lambda: self._detail_du_montant(employe, mois))
        if mois is not None:
            self.montants.setdefault((employe, mois + 1), case)

    def montrer_chiffre(self, employe: str, mois: int) -> bool:
        """Ouvre le petit détail d'un employé pour un mois, comme un clic sur son chiffre. Faux s'il n'y a rien ce mois-là."""
        case = self.montants.get((employe, mois))
        if case is None:
            return False
        self._montrer(CONTROLE)
        self.f.tk.update_idletasks()
        self.reglage.toile.yview_moveto(max(0, case.winfo_y() - 3 * case.winfo_height()) / max(1, self.grille.winfo_height()))   # valeur fixe : trois lignes au-dessus
        self.f.tk.update_idletasks()
        self.detail_chiffre.montrer(case, *self._detail_du_montant(employe, mois - 1))
        return True

    def _detail_du_montant(self, employe: str, mois: int | None) -> tuple[dict, list]:
        liens = [("Ouvrir le tableau (Excel)", self._ouvrir_tableau)]
        if any(x["employe"] == employe and x["connu"] for x in self.tableau["controle"]):
            liens.append(("Ouvrir ses contrats", lambda: self._ouvrir_employe(employe)))
        return impot_source.detail(self.tableau, employe, mois), liens

    def _separer(self, r: int) -> None:
        """Un trait plus fort entre deux employés."""
        tk.Frame(self.grille, height=px(2), background=SEPARE).grid(row=r, column=0, columnspan=15, sticky="ew")

    def _agrandir(self) -> None:
        self.detail_chiffre.fermer()   # la case a bougé
        for case in self.cases.values():
            case.configure(width=tableaux.cote(COTE), height=tableaux.cote(COTE))

    # ------------------------------------------------------------ le détail d'un employé

    def ouvrir_detail(self, employe: str) -> None:
        self.employe = employe
        x = next(x for x in self.tableau["controle"] if x["employe"] == employe)
        jusqu_a = impot_source.dernier_mois(self.tableau)
        etats = impot_source.etats(x, jusqu_a)
        self.btn_employe.state(["!disabled" if x["connu"] else "disabled"])
        self.lbl_detail.configure(text=f"{x['nom']}, {self.tableau['annee']}")
        depuis = impot_source.debut_ecart(etats, jusqu_a)
        if depuis:
            texte = f"Les totaux sont différents à partir de {depuis}."
        elif impot_source.ECART in etats:
            texte = f"Les totaux sont différents en {impot_source.MOIS_ENTIERS[etats.index(impot_source.ECART)]}, puis de nouveau égaux."
        else:
            texte = "Les totaux depuis janvier sont égaux chaque mois." if impot_source.EGAL in etats else "Rien à comparer."
        if not x["connu"]:
            texte += " Cette personne n'a pas de contrat cette année-là dans « Données de l'employé »."
        elif not x["dans_tableau"]:
            texte += " Selon ses données, elle est soumise à l'impôt à la source, mais elle n'est pas dans le tableau."
        if x["connu"] and self._couleur_egal(employe, self.tableau["annee"], chaine.Chaine()) == BLEU:
            texte += " Rien n'est vert tant que cette page et celle de l'employé ne sont pas vérifiées toutes les deux."
        self.lbl_difference.configure(text=texte, foreground=ROUGE if impot_source.ECART in etats else "")
        self.arbre_detail.delete(*self.arbre_detail.get_children())
        for titre, du, impot in impot_source.COMPARES:
            if not any(x[du]) and not any(x[impot]):
                continue
            self.arbre_detail.insert("", "end", values=[titre], tags=("titre",))
            totaux = zip(impot_source.cumuls(x, du), impot_source.cumuls(x, impot))
            for m, (contrat, tableau) in enumerate(totaux):
                if m >= jusqu_a:
                    break
                ecart = round(tableau - contrat, 2)
                valeurs = [impot_source.MOIS[m], *(onglet_etapes.lisible(v) for v in (x[du][m], x[impot][m], contrat, tableau, ecart))]
                self.arbre_detail.insert("", "end", values=valeurs, tags=(impot_source.ECART,) if ecart else ())
        self._montrer(DETAIL)

    def _ouvrir_employe(self, employe: str = "") -> None:
        self.f.montrer_onglet("employes", self._annee())
        self.f.employes.ouvrir(employe or self.employe, self._annee())

    def _ouvrir_tableau(self) -> None:
        annee = self._annee()
        self.f._ouvrir(impot_source.chemin(annee) if annee and self.f.dossier else None)


def construire(parent, fenetre, v_annee: tk.StringVar) -> OngletImpotSource:
    return OngletImpotSource(parent, fenetre, v_annee)
