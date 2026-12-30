"""Onglet « Banques » : par compte et par année, le relevé bancaire verrouillé mois par mois, le travail et l'historique.

La fenêtre montre et annule ; elle ne sert pas à saisir. Les corrections dictées à Claude arrivent dans le dossier du journal,
relu toutes les 3 secondes tant que l'onglet est affiché.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import StringVar, filedialog, messagebox, simpledialog, ttk

from .affichage import px
from . import annee_choisie, bandeau_verification, cadenas, chaine, config, onglet_etapes, tableaux, verification
from .banques import copie, depot, etiquettes, journal, officiel, par_employe, releve, travail
from .banques.lecteurs import chf, jour
from .salaires.fiche import FichierOuvert

TITRE = "Banques"
TOUS = "Tous les comptes"
TOUS_ETATS = "Toutes les lignes"
SURVEILLER_MS = 3000
A_LA_SUITE = "   |   "   # le détail d'une ligne de Travail tient sur moins de rangées
EMPLOYES = "employes"   # dans Travail : les versements réunis par employé
ECRITURES = "ecritures"   # dans Travail : toutes les lignes du compte
PAGES = ("releve", "travail", "historique")
# Les boutons, dans l'ordre du travail. « Par employé » est une vue de Travail : même contrat, même case de la chaîne.
ETAPES = [("releve", "1. Relevé bancaire"), ("travail", "2. Travail"), (EMPLOYES, "3. Par employé"), ("historique", "Historique")]
FOND, TRAIT, TEXTE = "#ffffff", "#d0d5dd", "#101828"   # une carte de compte ; choisie, elle prend le bleu des onglets
LARGEUR_CARTE = 150
LIBELLE_CONFORTABLE = 100   # place laissée en plus au libellé avant de montrer une colonne de plus dans les mois
MESSAGE_VIDE = ("Clique sur « Ajouter un relevé » et choisis les fichiers de ta banque : le CSV de la ZKB, celui de Revolut, ou un Excel "
                "avec Date, Libellé, Montant (ou Débit et Crédit) et Solde. Tu peux en choisir plusieurs à la fois.")

COLONNES_COMPTES = [("Compte", 90, "w"), ("Verrouillé jusqu'à", 125, "w"), ("Solde initial", 100, "e"), ("Entrées", 100, "e"), ("Sorties", 100, "e"),
                    ("Solde final", 100, "e"), ("Contrôle", 72, "w"), ("Lignes", 54, "e"), ("À compléter", 88, "e"), ("Proposées", 78, "e"), ("Page", 150, "w")]
COLONNES_TRAVAIL = [("N°", 58, "w"), ("Date", 94, "w"), ("Libellé", 190, "w"), ("Montant", 100, "e"), ("État", 98, "w"), ("Partenaire", 170, "w"),
                    ("Catégorie", 130, "w"), ("Sous-catégorie", 130, "w"), ("Employé", 100, "w"), ("Mois concerné", 100, "w"),
                    ("Note", 180, "w")]
COLONNES_MOIS = [("Mois", 86, "w"), ("État", 200, "w"), ("Transactions", 100, "e"), ("Solde au début", 112, "e"), ("Entrées", 100, "e"),
                 ("Sorties", 100, "e"), ("Solde à la fin", 104, "e")]
MOIS_ETROIT, MOIS_LARGE = 2, 3   # colonnes des mois toujours visibles, et quand la fenêtre est large ; les autres en faisant défiler
COLONNES_ECRITURES = [("Date", 84, "w"), ("Transaction", 128, "w"), ("Entrée", 88, "e"), ("Sortie", 88, "e"), ("Solde", 88, "e")]
COLONNES_TOUTES = [("Date", 100, "w"), ("Compte", 90, "w"), ("Transaction", 300, "w"), ("Entrée", 100, "e"), ("Sortie", 100, "e"), ("Solde", 100, "e")]
TOTAUX_DU_MOIS = [("solde_debut", "Solde au début"), ("entrees", "Entrées"), ("sorties", "Sorties"), ("solde_fin", "Solde à la fin")]
COLONNES_EMPLOYES = [("Employé", 134, "w"), ("Nombre", 58, "e"), ("Envoyé", 112, "e")]
COLONNES_VERSEMENTS = [("Étiquettes", 170, "w"), ("Envoyé", 82, "e"), ("Date", 88, "w"), ("Compte", 74, "w"), ("Nature", 104, "w"), ("Nom", 72, "w"), ("Libellé", 130, "w")]
COLONNES_HISTORIQUE = [("Quand", 140, "w"), ("N°", 58, "w"), ("Champ", 115, "w"), ("Avant", 130, "w"), ("Après", 150, "w"),
                       ("État", 75, "w"), ("Auteur", 130, "w"), ("Résultat", 75, "w"), ("Motif ou raison du refus", 330, "w")]


def _colonnes(t: ttk.Treeview, definition: list) -> None:
    t.configure(columns=[str(i) for i in range(len(definition))])
    for i, (titre, largeur, ancre) in enumerate(definition):
        t.heading(str(i), text=titre)
        t.column(str(i), width=px(largeur), anchor=ancre, stretch=titre in ("Libellé", "Transaction", "Motif ou raison du refus") or (definition, titre) == (COLONNES_EMPLOYES, "Employé"))
    tableaux.regler(t)
    t.tag_configure("nouveau", background="#fff3bf")
    t.tag_configure(travail.PROPOSE, foreground="#1d4ed8")
    t.tag_configure(travail.A_COMPLETER, foreground="#b35900")
    t.tag_configure("refusé", foreground="#b42318")
    t.tag_configure("groupe", foreground="#667085")
    t.tag_configure("employe", background="#c9efd3")   # versement à un employé : le fond seulement, le texte vert veut dire « vérifié par V »
    t.tag_configure("ouvert", background="#fff4e5")    # mois pas encore verrouillé dans Relevé bancaire
    t.tag_configure(releve.COMPLET, foreground=bandeau_verification.BLEU)
    t.tag_configure("reste", foreground=bandeau_verification.ORANGE)
    t.tag_configure("mois", background="#e4e7ec", font=tableaux.GRAS)   # le titre d'un mois dans la liste de toutes les transactions


def _entree_sortie(montant: float | None) -> tuple[str, str]:
    """Comme sur un relevé : ce qui entre dans une colonne, ce qui sort dans l'autre."""
    return ("", chf(montant)) if (montant or 0) < 0 else (chf(montant), "")


def _nombre(n: int) -> str:
    return f"{n} transaction{'s' if n > 1 else ''}"


class OngletBanques:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        self.vue: dict | None = None         # ce qui est affiché : la copie vérifiée, sinon la liste du jour
        self.lots_connus: set[str] = set()   # lots déjà là quand le compte a été ouvert : les suivants sont surlignés
        self.signature: tuple = ()
        self.mois: list[dict] = []           # les douze mois du relevé affiché
        self.mois_choisi: int | None = None
        self.mois_montre: int | None = None  # celui dont les écritures sont dans le tableau du bas

        haut = fenetre._section(parent, "Compte et année")
        ligne = ttk.Frame(haut)
        ligne.pack(fill="x")
        ttk.Label(ligne, text="Compte").pack(side="left")
        self.choix_compte = ttk.Combobox(ligne, state="readonly", width=17, values=[TOUS])
        self.choix_compte.set(TOUS)
        self.choix_compte.pack(side="left", padx=(6, 12))
        ttk.Label(ligne, text="Année").pack(side="left")
        self.choix_annee = ttk.Combobox(ligne, state="readonly", width=6)
        self.choix_annee.set(str(fenetre.choix_annee.valeur))
        self.choix_annee.pack(side="left", padx=(6, 12))
        for c in (self.choix_compte, self.choix_annee):
            c.bind("<<ComboboxSelected>>", lambda _e: self._changer())
        ttk.Button(ligne, text="Ajouter un relevé…", command=self._ajouter).pack(side="left")
        self.btn_exporter = ttk.Button(ligne, text="Exporter en Excel", command=self._exporter)
        self.btn_exporter.pack(side="left", padx=(8, 0))
        ttk.Button(ligne, text="Ouvrir le dossier",
                   command=lambda: fenetre._ouvrir(config.DOSSIER_BANQUES if fenetre.dossier else None)).pack(side="left", padx=(8, 0))
        self.cartes: dict[str, tk.Frame] = {}   # une carte par compte de l'année, et une pour tous
        self.cadre_cartes = ttk.Frame(haut)
        self.cadre_cartes.pack(fill="x", pady=(8, 0))
        self.cadre_cartes.bind("<Configure>", lambda _e: self._ranger_cartes())
        self.lbl_totaux = ttk.Label(haut, style="Chemin.TLabel", text="", justify="left")
        self.lbl_totaux.pack(fill="x", anchor="w", pady=(8, 0))
        self.lbl_message = ttk.Label(haut, style="Doux.TLabel", text=MESSAGE_VIDE, justify="left")
        self.lbl_message.pack(fill="x", anchor="w", pady=(4, 0))
        self.lbl_alerte = ttk.Label(haut, foreground="#c2410c", text="", justify="left")
        for etiquette in (self.lbl_totaux, self.lbl_message, self.lbl_alerte):
            fenetre._texte_souple(etiquette)
        self.btn_refaire = ttk.Button(haut, text="Refaire le relevé bancaire depuis les fichiers gardés", command=self._refaire)

        self.cadre_compte = ttk.Frame(parent)   # les étapes et leur page
        self.cadre_compte.pack(fill="both", expand=True)
        self._construire_compte(self.cadre_compte)
        self._surveiller()

    def _construire_tous(self, parent) -> None:
        """« Tous les comptes » : toutes les transactions de l'année, ou dans Travail ce qui reste à faire par compte."""
        self.cadre_toutes, self.cadre_comptes = ttk.Frame(parent), ttk.Frame(parent)
        self.lbl_toutes = ttk.Label(self.cadre_toutes, style="ListeBanque.TLabel", text="")
        self.lbl_soldes = ttk.Label(self.cadre_comptes, style="ListeBanque.TLabel", text="Soldes par compte")
        for titre in (self.lbl_toutes, self.lbl_soldes):
            titre.pack(anchor="w", pady=(0, 6))
        self.arbre_toutes, self.arbre_comptes = onglet_etapes.tableau(self.cadre_toutes, 12), onglet_etapes.tableau(self.cadre_comptes, 12)
        for arbre, colonnes in ((self.arbre_toutes, COLONNES_TOUTES), (self.arbre_comptes, COLONNES_COMPTES)):
            onglet_etapes.defilement_discret(arbre)
            _colonnes(arbre, colonnes)
        self.arbre_toutes.configure(selectmode="browse")
        self.arbre_toutes.bind("<<TreeviewSelect>>", lambda _e: self._ouvrir_transaction())
        self.arbre_comptes.bind("<<TreeviewSelect>>", lambda _e: self._ouvrir_compte())

    def _construire_compte(self, parent) -> None:
        self.bandeau = bandeau_verification.Bandeau(parent, self.f, bandeau_verification.Page(
            relire=lambda: copie.relire(self._compte(), self._annee()), valeurs=copie.valeurs, actualiser=self._recharger,
            exporter=lambda evenement: copie.exporter_copie(self._compte(), self._annee(), evenement)))
        self.barre = barre = ttk.Frame(parent)
        barre.pack(fill="x", pady=(0, 6))
        self.v_page = StringVar(value="releve")
        self.v_vue = StringVar(value=ECRITURES)      # dans Travail : toutes les lignes, ou par employé
        self.v_etape = StringVar(value="releve")     # le bouton choisi
        self.pages: dict[str, ttk.Frame] = {}
        self.boutons: dict[str, ttk.Radiobutton] = {}
        for i, (cle, titre) in enumerate(ETAPES):
            self.boutons[cle] = ttk.Radiobutton(barre, text=titre, value=cle, variable=self.v_etape, style="Onglet.TRadiobutton",
                                                command=self._changer_etape)
            self.boutons[cle].grid(row=0, column=i, sticky="nsew", padx=(0, 4))
            barre.columnconfigure(i, weight=1, uniform="banques")
        for cle in PAGES:
            self.pages[cle] = ttk.Frame(parent)
        self._construire_tous(parent)

        self.filtres = ttk.Frame(parent)
        ttk.Label(self.filtres, text="Montrer").pack(side="left")
        self.choix_etat = ttk.Combobox(self.filtres, state="readonly", width=17,
                                       values=[TOUS_ETATS, travail.A_COMPLETER, travail.PROPOSE, travail.VALIDE])
        self.choix_etat.set(TOUS_ETATS)
        self.choix_etat.pack(side="left", padx=(6, 14))
        self.choix_etat.bind("<<ComboboxSelected>>", lambda _e: self._remplir_listes())
        ttk.Label(self.filtres, text="Chercher un nom, un montant ou un numéro").pack(side="left")
        self.v_recherche = StringVar()
        ttk.Entry(self.filtres, textvariable=self.v_recherche, width=24).pack(side="left", padx=(6, 0))
        self.v_recherche.trace_add("write", lambda *_a: self._remplir_listes())
        self.lbl_nombre = ttk.Label(self.filtres, style="Doux.TLabel", text="")
        self.lbl_nombre.pack(side="right")

        self.vues = {cle: ttk.Frame(self.pages["travail"]) for cle in (ECRITURES, EMPLOYES)}
        self._construire_employes(self.vues[EMPLOYES])
        self.arbre_travail = onglet_etapes.tableau(self.vues[ECRITURES], 14)
        _colonnes(self.arbre_travail, COLONNES_TRAVAIL)
        self._construire_releve(self.pages["releve"])
        bas = ttk.Frame(self.pages["historique"])
        bas.pack(fill="x", pady=(0, 6))
        self.btn_annuler = ttk.Button(bas, text="Annuler ce changement", command=self._annuler, state="disabled")
        self.btn_annuler.pack(side="left")
        ttk.Label(bas, style="Doux.TLabel", text="Choisis un changement pour le lire en entier ou l'annuler. Rien n'est effacé.").pack(
            side="left", padx=(10, 0))
        self.arbre_historique = onglet_etapes.tableau(self.pages["historique"], 14)
        _colonnes(self.arbre_historique, COLONNES_HISTORIQUE)

        self.lbl_detail = ttk.Label(parent, text="", justify="left")
        self.f._texte_souple(self.lbl_detail)
        self.arbre_travail.bind("<<TreeviewSelect>>", lambda _e: self._decrire_ligne(self.arbre_travail))
        self.arbre_ecritures.bind("<<TreeviewSelect>>", lambda _e: self._decrire_ecriture())
        self.arbre_historique.bind("<<TreeviewSelect>>", lambda _e: self._decrire_changement())
        self._montrer_page()

    def _construire_employes(self, parent) -> None:
        """À gauche les employés, à droite tout ce qui a été envoyé à celui que l'on choisit."""
        self.employes: dict[str, dict] = {}
        self.noms: dict[str, str] = {}   # les employés lus dans le libellé de la banque, par numéro de ligne
        self.lbl_versements = ttk.Label(parent, style="ListeBanque.TLabel", text="")
        self.lbl_versements.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        parent.rowconfigure(2, weight=1)
        parent.columnconfigure(0, weight=1)   # les employés gardent leur largeur, les versements prennent ou cèdent le reste
        parent.columnconfigure(1, weight=999, minsize=px(260))
        self.lbl_employe = ttk.Label(parent, style="Chemin.TLabel", text="")
        self.lbl_employe.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        gauche, droite = ttk.Frame(parent), ttk.Frame(parent)
        gauche.grid(row=1, rowspan=2, column=0, sticky="nsew")
        droite.grid(row=2, column=1, sticky="nsew", padx=(10, 0))
        self.arbre_employes, self.arbre_versements = onglet_etapes.tableau(gauche, 12), onglet_etapes.tableau(droite, 12)
        for arbre, colonnes in ((self.arbre_employes, COLONNES_EMPLOYES), (self.arbre_versements, COLONNES_VERSEMENTS)):
            onglet_etapes.defilement_discret(arbre)
            _colonnes(arbre, colonnes)
        self.arbre_employes.configure(selectmode="browse")
        self.arbre_employes.bind("<<TreeviewSelect>>", lambda _e: self._montrer_versements())
        self.arbre_versements.bind("<<TreeviewSelect>>", lambda _e: self._decrire_versement())

    def _construire_releve(self, parent) -> None:
        """À gauche les douze mois, à droite les transactions du mois choisi, sur toute la hauteur."""
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(2, weight=1)
        ligne = ttk.Frame(parent)
        ligne.grid(row=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.btn_verrouiller = ttk.Button(ligne, text="", style="Verrou.TButton", compound="left", command=self._verrouiller)
        self.btn_verrouiller.pack(side="left")
        self.btn_ouvrir_mois = ttk.Button(ligne, text="Déverrouiller", style="Verrou.TButton", compound="left", command=self._deverrouiller)
        self.btn_ouvrir_mois.pack(side="left", padx=(8, 0))
        self.lbl_empeche = ttk.Label(ligne, foreground=bandeau_verification.ORANGE, text="")
        self.lbl_empeche.pack(side="left", padx=(10, 0))
        self.cadre_mois = ttk.Frame(parent)
        self.cadre_mois.grid(row=1, rowspan=2, column=0, sticky="nsew", padx=(0, 12))
        self.cadre_mois.pack_propagate(False)   # sa largeur suit ses premières colonnes, pas tout le tableau
        self.arbre_mois = onglet_etapes.tableau(self.cadre_mois, len(releve.MOIS))
        _colonnes(self.arbre_mois, COLONNES_MOIS)
        self.arbre_mois.configure(selectmode="browse", style=tableaux.SERRE)
        self.arbre_mois.bind("<<TreeviewSelect>>", lambda _e: self._choisir_mois())
        parent.bind("<Configure>", lambda _e: self._partager_largeur())
        tableaux.au_changement(self._partager_largeur)
        tete = ttk.Frame(parent)
        tete.grid(row=1, column=1, sticky="ew", pady=(0, 6))
        self.lbl_mois = ttk.Label(tete, style="ListeBanque.TLabel", text="")
        self.lbl_mois.pack(anchor="w")
        totaux = ttk.Frame(tete)
        totaux.pack(anchor="w", pady=(4, 0))
        self.lbl_du_mois: dict[str, ttk.Label] = {}
        for i, (cle, titre) in enumerate(TOTAUX_DU_MOIS):
            ttk.Label(totaux, style="Doux.TLabel", text=titre).grid(row=0, column=i, sticky="w", padx=(0, px(26)))
            self.lbl_du_mois[cle] = ttk.Label(totaux, style="Chemin.TLabel", text="")
            self.lbl_du_mois[cle].grid(row=1, column=i, sticky="w", padx=(0, px(26)))
        bas = ttk.Frame(parent)
        bas.grid(row=2, column=1, sticky="nsew")
        self.arbre_ecritures = onglet_etapes.tableau(bas, 8)
        onglet_etapes.defilement_discret(self.arbre_ecritures)
        _colonnes(self.arbre_ecritures, COLONNES_ECRITURES)

    def _partager_largeur(self) -> None:
        """Les mois montrent leurs premières colonnes en entier ; les transactions prennent le reste."""
        t, page = self.arbre_mois, self.pages["releve"].winfo_width()
        larges = [t.column(c, "width") for c in t["columns"]]
        transactions = sum(tableaux.cote(largeur) for _titre, largeur, _ancre in COLONNES_ECRITURES) + tableaux.cote(LIBELLE_CONFORTABLE)
        barre = px(24)   # la barre de défilement et les bords
        voulu = sum(larges[:MOIS_LARGE]) + barre
        if voulu + transactions + barre > page:
            voulu = sum(larges[:MOIS_ETROIT]) + barre
        if self.cadre_mois.winfo_reqwidth() != voulu:
            self.cadre_mois.configure(width=voulu)

    # ------------------------------------------------------------ les cartes des comptes

    def _remplir_cartes(self, comptes: dict[str, list[int]]) -> None:
        """Une carte par compte de l'année : son nom, son solde et son nombre de transactions. Un clic l'ouvre."""
        textes = {}
        for compte, annees in comptes.items():
            if self._annee() in annees:
                off = officiel.lire(compte, self._annee())
                textes[compte] = (f"{chf(off['solde_final'])} {off['devise']}", sum(not l["parent"] for l in off["lignes"]))
        if textes:
            n = len(textes)
            textes = {TOUS: (f"{n} compte{'s' if n > 1 else ''}", sum(nombre for _solde, nombre in textes.values())), **textes}
        if list(textes) != list(self.cartes):
            for carte in self.cartes.values():
                carte.destroy()
            self.cartes = {cle: self._carte(cle) for cle in textes}
            self._ranger_cartes()
        for cle, (solde, nombre) in textes.items():
            carte, choisie = self.cartes[cle], cle == (self._compte() or TOUS)
            fond = bandeau_verification.BLEU if choisie else FOND
            carte.configure(background=fond, highlightbackground=fond if choisie else TRAIT)
            for etiquette, texte, couleur in zip(carte.winfo_children(), (cle, solde, _nombre(nombre)), (TEXTE, TEXTE, bandeau_verification.GRIS)):
                etiquette.configure(text=texte, background=fond, foreground=FOND if choisie else couleur)

    def _carte(self, cle: str) -> tk.Frame:
        carte = tk.Frame(self.cadre_cartes, highlightthickness=px(1), cursor="hand2", padx=px(10), pady=px(5))
        for police in (("Segoe UI", 10, "bold"), ("Segoe UI", 12, "bold"), ("Segoe UI", 9)):
            tk.Label(carte, font=police, anchor="w").pack(fill="x")
        for w in (carte, *carte.winfo_children()):
            w.bind("<Button-1>", lambda _e: self._choisir_compte(cle))
        return carte

    def _ranger_cartes(self) -> None:
        """Sur une rangée si elles y tiennent, sinon sur plusieurs."""
        if not self.cartes:
            return
        par_rangee = min(len(self.cartes), max(1, self.cadre_cartes.winfo_width() // px(LARGEUR_CARTE)))
        for i in range(len(self.cartes) + 1):
            self.cadre_cartes.columnconfigure(i, weight=0, uniform="")
        for i, carte in enumerate(self.cartes.values()):
            carte.grid(row=i // par_rangee, column=i % par_rangee, sticky="ew", padx=(0, px(6)), pady=(0, px(4)))
            self.cadre_cartes.columnconfigure(i % par_rangee, minsize=px(LARGEUR_CARTE), weight=1, uniform="cartes")

    def _choisir_compte(self, cle: str) -> None:
        if cle != self.choix_compte.get():
            self.choix_compte.set(cle)
            self._changer()

    # ------------------------------------------------------------ toutes les transactions de l'année

    def _remplir_toutes(self, comptes: list[str]) -> None:
        """Tous les comptes ensemble, mois par mois, la plus récente en haut. Un mois verrouillé montre sa copie."""
        groupes = []   # une transaction et son détail restent ensemble
        for compte in comptes:
            du_compte: list[list[dict]] = []
            for m in releve.mois(compte, self._annee()):
                for l in m["ecritures"]:
                    if l["parent"] and du_compte:
                        du_compte[-1].append({**l, "compte": compte})
                    else:
                        du_compte.append([{**l, "compte": compte}])
            groupes += reversed(du_compte)
        groupes.sort(key=lambda g: g[0]["date"], reverse=True)
        par_mois: dict[int, list] = {}
        for g in groupes:
            par_mois.setdefault(int(g[0]["date"][5:7]), []).append(g)  # valeur fixe : le mois dans AAAA-MM-JJ
        self.lbl_toutes.configure(text=f"Transactions {self._annee()} : {len(groupes)}" if groupes else "")

        def remplir() -> None:
            for mois, du_mois in par_mois.items():
                self.arbre_toutes.insert("", "end", iid=f"mois {mois}", tags=("mois",), values=[
                    releve.MOIS[mois - 1], "", _nombre(len(du_mois)), "", "", ""])
                for l in (l for g in du_mois for l in g):
                    detail = bool(l["parent"])
                    self.arbre_toutes.insert("", "end", iid=f"{l['compte']} {l['numero']}", tags=("groupe",) if detail else (), values=[
                        "" if detail else jour(l["date"]), "" if detail else l["compte"], f"      {l['libelle']}" if detail else l["libelle"],
                        *_entree_sortie(l["montant"]), "" if detail else chf(l["solde"])])
        self._garder_choix(self.arbre_toutes, remplir)

    def _ouvrir_transaction(self) -> None:
        """La transaction choisie, dans le relevé de son compte et de son mois."""
        choix = self.arbre_toutes.selection()
        if not choix:
            return
        compte, numero = choix[0].split(" ", 1)
        self.arbre_toutes.selection_set(())
        if compte == "mois":
            return
        self.choix_compte.set(compte)
        self.montrer_page("releve")
        self._changer()
        m = next((m for m in self.mois if any(l["numero"] == numero for l in m["ecritures"])), None)
        if m and self.choisir_mois(m["mois"]):
            self.arbre_ecritures.selection_set(numero)
            self.voir_lignes_choisies()

    def _detailler(self, texte: str) -> None:
        """Sous le tableau : la ligne choisie, en entier. Rien de choisi : la place revient au tableau."""
        self.lbl_detail.configure(text=texte)
        if texte:
            self.lbl_detail.pack(side="bottom", fill="x", anchor="w", pady=(6, 0), before=self.barre)
        else:
            self.lbl_detail.pack_forget()

    # ------------------------------------------------------------ choix du compte

    def _compte(self) -> str | None:
        v = self.choix_compte.get()
        return None if v in ("", TOUS) else v

    def _annee(self) -> int | None:
        v = self.choix_annee.get()
        return int(v) if v.isdigit() else None

    annee_montree = _annee

    def poser_annee(self, annee: int) -> None:
        if annee != self._annee():
            self.choix_annee.set(str(annee))
            self.lots_connus = self._lots_presents()   # une autre année : plus rien n'est « nouveau »
            self.mois_choisi = None
            self._detailler("")

    def lieu(self) -> tuple:
        """Ce que montre l'onglet, pour y revenir avec la souris : (compte, année, page du compte)."""
        page = EMPLOYES if self._par_employe() else self.v_page.get()
        return self._compte(), self._annee(), page if self._compte() or page != "releve" else ""

    def _par_employe(self) -> bool:
        return self.v_page.get() == "travail" and self.v_vue.get() == EMPLOYES

    def aller(self, lieu: tuple) -> None:
        compte, annee, page = lieu
        page = page or "releve"
        if page != (self.lieu()[2] or "releve"):
            self.v_page.set("travail" if page == EMPLOYES else page)
            self.v_vue.set(EMPLOYES if page == EMPLOYES else ECRITURES)
            self._montrer_page()
        if (compte, annee) != (self._compte(), self._annee()):
            self.choix_compte.set(compte or TOUS)
            self.choix_annee.set(str(annee or ""))
            self._changer()

    def _ouvrir_compte(self) -> None:
        choix = self.arbre_comptes.selection()
        if choix:
            self.choix_compte.set(choix[0])
            self._changer()

    def _changer(self) -> None:
        """Un autre compte ou une autre année : plus rien n'est « nouveau »."""
        self.lots_connus = self._lots_presents()
        self.mois_choisi = None
        self._detailler("")
        self._recharger()

    def _lots_presents(self) -> set[str]:
        if not (self._compte() and self._annee()):
            return set()
        return {f.stem for f in journal.fichiers(self._compte(), self._annee())}

    def _montrer_cadre(self) -> None:
        un_compte = self._compte() is not None
        self.boutons["historique"].state(["!disabled" if un_compte else "disabled"])   # il y en a un par compte
        if not un_compte and self.v_page.get() == "historique":
            self.v_page.set("releve")
        montre = next((c for c in self._cadres() if c.winfo_manager()), None)
        if montre is not self._cadre_voulu():
            self._montrer_page()
        self.btn_exporter.configure(state="normal" if un_compte else "disabled")

    def _cadres(self) -> list[ttk.Frame]:
        return [*self.pages.values(), self.cadre_toutes, self.cadre_comptes]

    def _cadre_voulu(self) -> ttk.Frame:
        if self._compte() or self._par_employe():   # « Par employé » réunit déjà tous les comptes
            return self.pages[self.v_page.get()]
        return self.cadre_comptes if self.v_page.get() == "travail" else self.cadre_toutes

    def montrer_page(self, cle: str) -> None:
        self.v_page.set(cle)
        self.v_vue.set(ECRITURES)
        self._changer_page()

    def _changer_etape(self) -> None:
        cle = self.v_etape.get()
        self.v_page.set("travail" if cle == EMPLOYES else cle)
        self.v_vue.set(EMPLOYES if cle == EMPLOYES else ECRITURES)
        self._changer_page()

    def _changer_page(self) -> None:
        self._montrer_page()
        self.f.rafraichir_chaine()   # le relevé et le travail ont chacun leur case

    def _montrer_page(self) -> None:
        self.v_etape.set(EMPLOYES if self._par_employe() else self.v_page.get())
        for cadre in self._cadres():
            cadre.pack_forget()
        self.filtres.pack_forget()
        self.bandeau.place.pack_forget()
        for cadre in self.vues.values():
            cadre.pack_forget()
        self.vues[self.v_vue.get()].pack(fill="both", expand=True)
        self._remplir_employes()
        if self._compte() and self.v_page.get() != "releve" and not self._par_employe():   # le relevé se verrouille mois par mois ; « Par employé » réunit tous les comptes
            self.bandeau.place.pack(fill="x", after=self.barre)
        if self.v_page.get() == "travail" and not self._par_employe():
            self.filtres.pack(in_=self.vues[ECRITURES], side="top", fill="x", pady=(0, 6), before=self.arbre_travail.master)
        self._cadre_voulu().pack(fill="both", expand=True)
        self._detailler("")
        self._dire_message()

    # ------------------------------------------------------------ lecture

    def actualiser(self) -> None:
        self._recharger()

    def _relire_choix(self) -> dict[str, list[int]]:
        comptes = copie.comptes()
        annees = {a for l in comptes.values() for a in l}
        self.choix_compte.configure(values=[TOUS, *comptes])
        if self._compte() not in comptes:
            self.choix_compte.set(TOUS)
        if self._compte():
            annees = set(comptes[self._compte()])
        self.connues = annees
        self.choix_annee.configure(values=annee_choisie.proposees(annees, self._annee(), self.f.choix_annee.valeur)[::-1])
        return comptes

    def _recharger(self) -> None:
        if self.f.dossier is None:
            return
        avant = (self._compte(), self._annee())
        comptes = self._relire_choix()
        if (self._compte(), self._annee()) != avant:
            self.lots_connus = self._lots_presents()
        self.signature = self._signature()
        self._montrer_cadre()
        self._remplir_cartes(comptes)
        self.btn_refaire.pack_forget()
        self.lbl_totaux.pack(fill="x", anchor="w", pady=(8, 0), after=self.cadre_cartes)
        self.lbl_message.pack(fill="x", anchor="w", pady=(4, 0), after=self.lbl_totaux)
        self.lbl_alerte.pack_forget()
        try:
            if self._compte():
                self._afficher_compte(copie.relire(self._compte(), self._annee()))
            else:
                self.vue = None
                self._afficher_tous(comptes)
        except OSError as e:
            self._alerter([f"Lecture impossible pour l'instant : {e}"])

    def _alerter(self, textes: list[str]) -> None:
        if textes:
            suite = [f"… et {len(textes) - 4} autres, dans la feuille « Totaux » de l'Excel."] if len(textes) > 4 else []
            self.lbl_alerte.configure(text="\n".join(f"• {t}" for t in [*textes[:4], *suite]))
            self.lbl_alerte.pack(fill="x", anchor="w", pady=(4, 0))

    @staticmethod
    def _controle(off: dict) -> str:
        if not off["intact"]:
            return "modifiée"
        if off["ruptures"]:
            return f"{len(off['ruptures'])} écart{'s' if len(off['ruptures']) > 1 else ''}"
        return "à vérifier" if off["alertes"] else "juste"

    def _etat_verifie(self, compte: str, le) -> str:
        if not le:
            return "à vérifier"
        texte, _couleur = bandeau_verification.signe(officiel.page(compte, self._annee()))
        return f"{texte.lower()} (le {le:%d.%m.%Y})"

    def _afficher_tous(self, comptes: dict[str, list[int]]) -> None:
        self.arbre_comptes.delete(*self.arbre_comptes.get_children())
        self.lbl_totaux.configure(text="")
        self.lbl_message.configure(text=MESSAGE_VIDE if not comptes else annee_choisie.rien(self._annee(), self.connues)
                                   if self._annee() not in self.connues else "")
        if self.lbl_message.cget("text") == "":
            self.lbl_message.pack_forget()
        self.lbl_totaux.pack_forget()
        presents = [compte for compte, annees in comptes.items() if self._annee() in annees]
        self._remplir_toutes(presents)
        self._remplir_employes()
        for compte, annees in comptes.items():
            if self._annee() not in annees:
                continue
            vue, le = copie.affichee(compte, self._annee())
            off, n = vue["officiel"], vue["comptage"]
            controle = self._controle(off)
            self.arbre_comptes.insert("", "end", iid=compte, tags=() if controle == "juste" else (travail.A_COMPLETER,), values=[
                compte, self._verrouille_jusqu_a(compte), chf(off["solde_initial"]), chf(off["entrees"]), chf(off["sorties"]), chf(off["solde_final"]), controle,
                sum(not l["parent"] for l in vue["lignes"]), n[travail.A_COMPLETER], n[travail.PROPOSE],
                self._etat_verifie(compte, le)])

    def _verrouille_jusqu_a(self, compte: str) -> str:
        """Le dernier mois verrouillé sans trou depuis janvier."""
        dernier = ""
        for m, nom in enumerate(releve.MOIS, 1):
            if not verification.etat(releve.page(compte, self._annee(), m)).verifiee:
                break
            dernier = nom.lower()
        return dernier

    def _afficher_vide(self) -> None:
        """Le compte n'a rien pour cette année : la page est vide et le dit."""
        self.vue = None
        self.mois = []
        self._remplir_mois()
        self.bandeau.cacher()
        for arbre in (self.arbre_travail, self.arbre_historique):
            arbre.delete(*arbre.get_children())
        self._detailler("")
        for etiquette in (self.lbl_totaux, self.lbl_nombre):
            etiquette.configure(text="")
        self.lbl_message.configure(text=annee_choisie.rien(self._annee(), self.connues))
        self.btn_exporter.configure(state="disabled")

    def _dire_message(self) -> None:
        """Sous les totaux : ce qui reste à faire dans Travail. Rien sur le relevé, qui le montre mois par mois."""
        if self.vue is None:
            return
        n = self.vue["comptage"]
        if self.v_page.get() == "releve" or self._par_employe():
            self.lbl_message.pack_forget()
            return
        self.lbl_message.pack(fill="x", anchor="w", pady=(4, 0), after=self.lbl_totaux)
        self.lbl_message.configure(text=(
            f"{n[travail.A_COMPLETER]} à compléter, {n[travail.PROPOSE]} à confirmer, {n[travail.VALIDE]} validées. "
            + ("Page verrouillée : déverrouille la page avant de corriger." if self.bandeau.etat.verrouillee else
               "Pour corriger, dis à Claude le compte, l'année et le numéro de la ligne : la correction apparaît ici.")))

    def _afficher_compte(self, actuel: dict | None) -> None:
        contenu = self.bandeau.montrer(officiel.page(self._compte(), self._annee()), f"Banque {self._compte()} {self._annee()}", actuel)
        if contenu is None:
            self._afficher_vide()
            return
        self.vue = copie.vue(contenu)
        verrouillee, refusees = self.bandeau.etat.verrouillee, 0
        if actuel is not None:
            # L'historique est toujours celui du jour : une correction refusée depuis la vérification doit se voir.
            self.vue["historique"] = [{**h, "annulable": h["annulable"] and not verrouillee} for h in copie.vue(actuel)["historique"]]
        if self.bandeau.etat.verifiee:
            refusees = sum(h["raison"] == travail.PENDANT_VERIFICATION and h["le"] >= self.bandeau.etat.evenement["le"]
                           for h in self.vue["historique"])
        off = self.vue["officiel"]
        self.lbl_totaux.configure(text=(
            f"Solde initial {chf(off['solde_initial'])}  |  Entrées {chf(off['entrees'])}  |  Sorties {chf(off['sorties'])}  |  "
            f"Solde final {chf(off['solde_final'])} {off['devise']}  |  Contrôle : {self._controle(off)}"))
        self._dire_message()
        self._remplir_employes()
        self.mois = releve.mois(self._compte(), self._annee())
        self._remplir_mois()
        alertes = []
        if refusees:
            alertes.append(f"{refusees} correction(s) refusée(s) depuis la vérification : voir la page « Historique ».")
        if actuel is not None and not actuel["officiel"]["intact"]:
            alertes.append("Le relevé bancaire ne correspond plus à celui que Reconsigliere a écrit. Si OneDrive est en train de "
                           "synchroniser, attends la fin ; sinon, refais-le depuis les fichiers gardés.")
            self.btn_refaire.pack(anchor="w", pady=(6, 0))
        alertes += [f"Ligne {r['numero']} du {jour(r['date'])} : le solde attendu est {chf(r['attendu'])}, le relevé donne {chf(r['trouve'])}."
                    for r in off["ruptures"]]
        if actuel is not None and actuel["illisibles"]:
            alertes.append(f"{len(actuel['illisibles'])} correction(s) pas encore lisible(s), sans doute en cours de synchronisation.")
        self._alerter(alertes + off["alertes"])
        self._remplir_listes()
        self._remplir_historique()

    # ------------------------------------------------------------ relevé bancaire

    def _etat_mois(self, m: dict, etats: chaine.Chaine) -> tuple[str, str]:
        """(texte, couleur de la ligne). Le vert vient de la chaîne : seulement un mois verrouillé par V et inchangé."""
        if m["verrouille"]:
            nom = releve.page(m["compte"], m["annee"], m["mois"])
            juste = etats.etat_page(nom).statut == chaine.VERIFIEE
            self.arbre_mois.tag_configure("verrouille", foreground=bandeau_verification.couleur(nom, bandeau_verification.ORANGE, etats))
            return (f"Verrouillé le {m['verrouille']:%d.%m.%Y}", "verrouille") if juste else ("Verrouillé, à revoir", "reste")
        if m["etat"] == releve.COMPLET:
            return "Complet", releve.COMPLET
        fin = f"{jour(m['dernier'])[:5]}"  # valeur fixe : jour et mois
        return {releve.EN_COURS: f"En cours, jusqu'au {fin}", releve.NON_PROUVE: f"Le relevé s'arrête au {fin}", releve.A_VENIR: "À venir",
                releve.MANQUE: "Il manque des écritures"}[m["etat"]], "groupe" if m["etat"] == releve.A_VENIR else "reste"

    def _remplir_mois(self) -> None:
        """Le mois choisi reste choisi. Au départ : le dernier qui peut être verrouillé sans rien demander de plus."""
        etats = chaine.Chaine()
        place = self.arbre_mois.yview()[0]
        self.arbre_mois.delete(*self.arbre_mois.get_children())
        for m in self.mois:
            texte, couleur = self._etat_mois(m, etats)
            self.arbre_mois.insert("", "end", iid=str(m["mois"]), tags=(couleur,), values=[
                releve.MOIS[m["mois"] - 1], texte, sum(not l["parent"] for l in m["ecritures"]), chf(m["solde_debut"]), chf(m["entrees"]),
                chf(m["sorties"]), chf(m["solde_fin"])])
        if self.mois:
            choix = str(self.mois_choisi or releve.dernier_complet(self.mois) or self.mois[0]["mois"])
            self.arbre_mois.selection_set(choix)
        self.arbre_mois.yview_moveto(place if self.mois_choisi else 0)   # au départ, la liste commence à janvier
        self._montrer_mois()

    def _choisir_mois(self) -> None:
        choix = self.arbre_mois.selection()
        if choix:
            autre, self.mois_choisi = int(choix[0]) != self.mois_montre, int(choix[0])
            self._detailler("")
            self._montrer_mois()
            if autre:
                self.arbre_ecritures.yview_moveto(0)   # un autre mois commence à son premier jour

    def _mois(self) -> dict | None:
        choix = self.arbre_mois.selection()
        return next((m for m in self.mois if choix and m["mois"] == int(choix[0])), None)

    def _montrer_mois(self) -> None:
        m = self._mois()
        self.mois_montre = m["mois"] if m else None
        verrouille = bool(m and m["verrouille"])
        nom = releve.MOIS[m["mois"] - 1] if m else ""
        nombre = sum(not l["parent"] for l in m["ecritures"]) if m else 0
        self.lbl_mois.configure(text=f"{nom} {m['annee']} : {_nombre(nombre)}" if m else "")
        for cle, etiquette in self.lbl_du_mois.items():
            etiquette.configure(text=f"{chf(m[cle])} {m['devise']}" if m and m[cle] is not None else "")
        raison = releve.empechement(self.mois, m["mois"]) if m and not verrouille else ""
        for bouton, texte, ferme, actif in (
                (self.btn_verrouiller, f"Verrouiller jusqu'à {nom.lower()}" if m else "Verrouiller", True, bool(m) and not verrouille and not raison),
                (self.btn_ouvrir_mois, "Déverrouiller", False, verrouille)):
            bouton.configure(text=texte, image=(cadenas.image(bouton, ferme, bandeau_verification.GRIS), "disabled",
                                                cadenas.image(bouton, ferme, bandeau_verification.INACTIF)))
            bouton.state(["!disabled" if actif else "disabled"])
        self.lbl_empeche.configure(text=raison if raison else " ".join(m["alertes"]) if m else "")

        def remplir() -> None:
            for l in m["ecritures"] if m else []:
                self.arbre_ecritures.insert("", "end", iid=l["numero"], tags=("groupe",) if l["parent"] else (), values=[
                    "" if l["parent"] else jour(l["date"]), f"      {l['libelle']}" if l["parent"] else l["libelle"], *_entree_sortie(l["montant"]),
                    "" if l["parent"] else chf(l["solde"])])
        self._garder_choix(self.arbre_ecritures, remplir)

    def choisir_mois(self, mois: int) -> bool:
        """Faux si ce mois n'est pas dans la liste."""
        if not any(m["mois"] == mois for m in self.mois):
            return False
        self.arbre_mois.selection_set(str(mois))
        self.arbre_mois.see(str(mois))
        self._choisir_mois()
        self.arbre_ecritures.yview_moveto(0)   # demandé, même si une date de ce mois était déjà montrée
        return True

    def lignes_choisies(self) -> list[dict]:
        arbre = None if self._par_employe() else self._arbre_des_lignes()
        return [{"numero": n, "date": arbre.set(n, 1 if arbre is self.arbre_travail else 0)} for n in arbre.selection()] if arbre else []

    def montrer_lignes(self, numeros: list[str]) -> bool:
        """Choisit ces lignes dans Travail, ou dans le mois choisi du relevé, et les rend visibles. Un filtre qui en cache une est retiré.
        Faux si l'une n'est pas dans la page."""
        self._recharger()
        arbre = self._arbre_des_lignes()
        if arbre is self.arbre_travail and not all(arbre.exists(n) for n in numeros):
            self.choix_etat.set(TOUS_ETATS)
            self.v_recherche.set("")
            self._remplir_listes()
        if not all(arbre.exists(n) for n in numeros):
            return False
        arbre.selection_set(numeros)
        self.voir_lignes_choisies()
        return True

    def _arbre_des_lignes(self) -> ttk.Treeview | None:
        return self.arbre_versements if self._par_employe() else {"releve": self.arbre_ecritures, "travail": self.arbre_travail}.get(self.v_page.get())

    def voir_lignes_choisies(self) -> None:
        """À refaire quand la bande de Claude a pris de la hauteur au tableau. Une deuxième fois quand le détail de la ligne est écrit en bas."""
        self._voir()
        self.f.tk.after(50, self._voir)  # valeur fixe : le temps que Tk annonce la ligne choisie

    def _voir(self) -> None:
        if (arbre := self._arbre_des_lignes()) is None:
            return
        self.f.tk.update_idletasks()   # la hauteur du tableau, sinon il ne défile pas assez
        for a in (self.arbre_mois, arbre):
            for n in reversed(a.selection()):
                a.see(n)
                if (place := a.bbox(n)) and place[1] + place[3] > a.winfo_height():
                    a.yview_scroll(1, "units")   # la dernière ligne n'était montrée qu'à moitié

    def _verrouiller(self) -> None:
        m = self._mois()
        if m is None:
            return
        try:
            releve.verrouiller(self._compte(), self._annee(), m["mois"], self.mois)
        except (releve.VerrouImpossible, verification.PageVerrouillee) as e:
            messagebox.showwarning(TITRE, str(e), parent=self.f.tk)
        except OSError as e:
            messagebox.showerror(TITRE, f"Enregistrement impossible : {e}", parent=self.f.tk)
        self._recharger()

    def _deverrouiller(self) -> None:
        m = self._mois()
        try:
            verification.revoquer(releve.page(m["compte"], m["annee"], m["mois"]))
        except ValueError:
            pass   # déjà déverrouillé sur un autre PC : la page se relit
        except OSError as e:
            messagebox.showerror(TITRE, f"Enregistrement impossible : {e}", parent=self.f.tk)
        self._recharger()

    def _decrire_ecriture(self) -> None:
        choix, m = self.arbre_ecritures.selection(), self._mois()
        l = next((l for l in m["ecritures"] if choix and l["numero"] == choix[0]), None) if m else None
        if l:
            suite = [f"{titre} : {l[c]}" for titre, c in (("Contrepartie", "contrepartie"), ("Référence", "reference")) if l[c] and l[c] != l["libelle"]]
            self._detailler(A_LA_SUITE.join([f"N° {l['numero']}, {jour(l['date'])}, {chf(l['montant'])} : {l['libelle']}", *suite]))

    # ------------------------------------------------------------ versements par employé

    def versement(self, compte: str, numero: str) -> dict | None:
        """Le versement affiché dans « Par employé », avec le nom de la personne et ses étiquettes en texte."""
        return next(({**l, "personne": g["nom"], "texte": etiquettes.texte(l["etiquettes"])} for g in par_employe.grouper(copie.du_jour(self._annee())[0])
                     for l in g["lignes"] if (l["banque"], l["numero"]) == (compte, numero)), None)

    def versements_montres(self) -> list[dict]:
        g = self.employes.get((self.arbre_employes.selection() or ("",))[0])
        return [{"compte": l["banque"], "numero": l["numero"], "date": jour(l["date"]), "etiquettes": etiquettes.texte(l["etiquettes"])}
                for l in g["lignes"]] if g else []

    def employe_montre(self) -> str:
        """Le nom choisi dans « Par employé », pour le haut de la fenêtre."""
        choix = self.arbre_employes.selection() if self._par_employe() else ()
        return choix[0] if choix and choix[0] != par_employe.SANS_NOM else ""

    def choisir_employe(self, nom: str) -> None:
        self.arbre_employes.selection_set(nom)
        self.arbre_employes.see(nom)
        self._montrer_versements()

    def choisir_versement(self, compte: str, numero: str) -> None:
        self.arbre_versements.selection_set(f"{compte} {numero}")
        self.voir_lignes_choisies()

    def _remplir_employes(self) -> None:
        """Tous les comptes de l'année, relus seulement quand la vue est à l'écran."""
        self.lbl_versements.configure(text="")
        if not self._par_employe() or self._annee() is None or self.f.dossier is None:
            return
        self.employes = {g["nom"]: g for g in par_employe.grouper(copie.du_jour(self._annee())[0])}
        totaux: dict[str, float] = {}
        for g in self.employes.values():
            for devise, montant in g["totaux"].items():
                totaux[devise] = totaux.get(devise, 0) + montant
        nombre = sum(len(g["lignes"]) for g in self.employes.values())
        self.lbl_versements.configure(text=f"Tous les comptes {self._annee()} : {nombre} versements, {self._sommes(totaux)}" if nombre else "")

        def remplir() -> None:
            for nom, g in self.employes.items():
                self.arbre_employes.insert("", "end", iid=nom, tags=self._etat_du_nom(g), values=[
                    nom, len(g["lignes"]), self._sommes(g["totaux"])])
        self._garder_choix(self.arbre_employes, remplir)
        self._au_plus_juste(self.arbre_employes, "0", "2")
        if self.employes and not self.arbre_employes.selection():
            self.arbre_employes.selection_set(next(iter(self.employes)))
        self._montrer_versements()

    @staticmethod
    def _etat_du_nom(g: dict) -> tuple[str, ...]:
        """Orange : sans nom. Bleu : au moins un nom proposé, à confirmer."""
        if g["nom"] == par_employe.SANS_NOM:
            return (travail.A_COMPLETER,)
        return (travail.PROPOSE,) if any(l["origine"] == par_employe.PROPOSE for l in g["lignes"]) else ()

    @staticmethod
    def _sommes(totaux: dict[str, float]) -> str:
        return " + ".join(f"{chf(montant)} {devise}" for devise, montant in sorted(totaux.items()))

    def _montrer_versements(self) -> None:
        choix = self.arbre_employes.selection()
        g = self.employes.get(choix[0]) if choix else None
        self.lbl_employe.configure(text=f"{g['nom']} : {self._sommes(g['totaux'])}" if g else "")

        def remplir() -> None:
            for l in g["lignes"] if g else []:
                self.arbre_versements.insert("", "end", iid=f"{l['banque']} {l['numero']}", tags=(travail.PROPOSE,) if l["origine"] == par_employe.PROPOSE else (), values=[
                    etiquettes.texte(l["etiquettes"]), chf(-l["montant"]), jour(l["date"]), l["banque"], par_employe.nature(l), l["origine"], l.get("libelle_corrige") or l["libelle"]])
        self._garder_choix(self.arbre_versements, remplir)
        self._au_plus_juste(self.arbre_versements, "0", "1")
        self.f.choix_annee.montrer_employe()   # le nom en haut suit la liste, même sans clic

    @staticmethod
    def _au_plus_juste(arbre, *colonnes: str) -> None:
        """Ces colonnes se lisent en entier et ne prennent pas plus de place que leur texte, quelle que soit la police du PC."""
        if arbre.get_children():
            for colonne in colonnes:
                arbre.reglage.ajuster(colonne)

    def _decrire_versement(self) -> None:
        """Pourquoi ce nom, et le texte entier de la banque."""
        choix = self.arbre_versements.selection()
        l = next((l for g in self.employes.values() for l in g["lignes"] if choix and f"{l['banque']} {l['numero']}" == choix[0]), None)
        if l:
            textes = [f"{l['banque']}, n° {l['numero']}", f"{etiquettes.texte(l['etiquettes'])} : {l['pourquoi']}", f"Nom {l['origine']} : {l['raison']}" if l["raison"] else "", l["contrepartie"]]
            self._detailler(A_LA_SUITE.join(t for t in textes if t))

    # ------------------------------------------------------------ travail et historique

    @staticmethod
    def _garder_choix(arbre: ttk.Treeview, remplir) -> None:
        """Remplit le tableau sans perdre la ligne choisie ni la position."""
        choix, position = arbre.selection(), arbre.yview()[0]
        arbre.delete(*arbre.get_children())
        remplir()
        gardes = [i for i in choix if arbre.exists(i)]
        if gardes:
            arbre.selection_set(gardes)
        arbre.yview_moveto(position)

    def _remplir_listes(self) -> None:
        if self.vue is None:
            return
        etat = "" if self.choix_etat.get() == TOUS_ETATS else self.choix_etat.get()
        lignes = travail.filtrer(self.vue["lignes"], etat, self.v_recherche.get())
        nouvelles = {h["numero"] for h in self.vue["historique"] if h["lot"] not in self.lots_connus and h["resultat"] == "appliqué"}

        employes = travail.versements_employes(self.vue["lignes"])
        verts = [l for l in self.vue["lignes"] if l["numero"] in employes and l["compte"]]
        self.noms = noms = dict(((l["numero"], nom) for l, (nom, _origine) in zip(verts, par_employe.noms(verts))))   # à l'affichage seulement : rien n'est écrit
        ouverts = {m["mois"] for m in self.mois if not m["verrouille"]}

        def remplir_travail() -> None:
            for l in lignes:
                ouvert = int(l["date"][5:7]) in ouverts  # valeur fixe : le mois dans AAAA-MM-JJ
                fond = "nouveau" if l["numero"] in nouvelles else "employe" if l["numero"] in employes else "ouvert" if ouvert else ""
                tags = [t for t in (fond, l["etat"] or "groupe") if t]
                self.arbre_travail.insert("", "end", iid=l["numero"], tags=tags, values=[
                    l["numero"], jour(l["date"]) if not l["parent"] else "", l.get("libelle_corrige") or l["libelle"], chf(l["montant"]), l["etat"], l["partenaire"],
                    l["categorie"], l["sous_categorie"], l["employe"] or noms.get(l["numero"], ""), l["periode"], l["note"]])

        self._garder_choix(self.arbre_travail, remplir_travail)
        self.lbl_nombre.configure(text=f"{len(lignes)} sur {len(self.vue['lignes'])} lignes")

    def _remplir_historique(self) -> None:
        def remplir() -> None:
            for h in reversed(self.vue["historique"]):
                tags = [t for t in ("nouveau" if h["lot"] not in self.lots_connus else "", "refusé" if h["raison"] else "") if t]
                self.arbre_historique.insert("", "end", iid=f"{h['lot']}|{h['rang']}", tags=tags, values=[
                    f"{h['le']:%d.%m.%Y %H:%M}", h["numero"], travail.CHAMPS.get(h["champ"], h["champ"]), h["ancienne"], h["nouvelle"], h["etat"],
                    journal.AUTEURS.get(h["auteur"], h["auteur"]), h["resultat"], h["raison"] or h["motif"]])
        self._garder_choix(self.arbre_historique, remplir)
        if not self.arbre_historique.selection():
            self.btn_annuler.configure(state="disabled")

    # ------------------------------------------------------------ détail

    def _decrire_ligne(self, arbre: ttk.Treeview) -> None:
        choix = arbre.selection()
        l = next((l for l in self.vue["lignes"] if choix and l["numero"] == choix[0]), None) if self.vue else None
        if l is None:
            return
        morceaux = [f"N° {l['numero']}, {jour(l['date'])}, {chf(l['montant'])} : {l['libelle']}"]
        for titre, valeur in (("Libellé corrigé", l.get("libelle_corrige", "")), ("Contrepartie", l["contrepartie"]), ("IBAN", l["iban"]), ("Référence", l["reference"]), ("Note", l["note"])):
            if valeur and valeur != l["libelle"]:
                morceaux.append(f"{titre} : {valeur}")
        self._detailler(A_LA_SUITE.join(morceaux))

    def _changement(self) -> dict | None:
        choix = self.arbre_historique.selection()
        if not choix or self.vue is None:
            return None
        lot, rang = choix[0].rsplit("|", 1)
        return next((h for h in self.vue["historique"] if h["lot"] == lot and h["rang"] == int(rang)), None)

    def _decrire_changement(self) -> None:
        h = self._changement()
        self.btn_annuler.configure(state="normal" if h and h["annulable"] else "disabled")
        if h:
            morceaux = [f"N° {h['numero']}, {travail.CHAMPS.get(h['champ'], h['champ'])} : « {h['ancienne'] or 'vide'} » devient « {h['nouvelle'] or 'vide'} »"]
            morceaux += [f"{t} : {v}" for t, v in (("Demande", h["demande"]), ("Motif", h["motif"]), ("Refusé", h["raison"])) if v]
            self._detailler("\n".join(morceaux))

    # ------------------------------------------------------------ surveillance du journal

    def _signature(self) -> tuple:
        """Change dès qu'un fichier des listes affichées est ajouté ou modifié."""
        if self._annee() is None:
            motif = "*/*/officiel.csv"
            fichiers = config.DOSSIER_BANQUES.glob(motif)
        else:
            compte = "*" if self._par_employe() else self._compte() or "*"
            racine = f"{compte}/{self._annee()}"
            fichiers = [*config.DOSSIER_BANQUES.glob(f"{racine}/journal/*.json"), *config.DOSSIER_BANQUES.glob(f"{racine}/officiel.csv"),
                        *config.DOSSIER_BANQUES.glob(f"{racine}/etat.json"),
                        *config.DOSSIER_VERIFICATIONS.glob(f"{copie.ONGLET}/{racine}/*.json"),
                        *config.DOSSIER_VERIFICATIONS.glob(f"{releve.ONGLET}/{compte}_*/{self._annee()}/*.json")]
        vus = []
        for f in fichiers:
            try:
                s = f.stat()
            except OSError:
                continue
            vus.append((str(f), s.st_mtime_ns, s.st_size))
        return tuple(sorted(vus))

    def _verifier(self) -> None:
        if self.f.dossier is not None and self._signature() != self.signature:
            self._recharger()

    def _surveiller(self) -> None:
        try:
            if self.cadre_compte.winfo_viewable():
                self._verifier()
        except OSError:
            pass   # OneDrive déplace un fichier : relu au passage suivant
        finally:
            self.f.tk.after(SURVEILLER_MS, self._surveiller)

    # ------------------------------------------------------------ actions

    def _demander_compte(self, nom: str) -> str | None:
        return simpledialog.askstring(TITRE, f"{nom}\n\nDe quel compte s'agit-il ? Écris la banque et la devise, par exemple BCV-CHF.",
                                      parent=self.f.tk)

    def _ajouter(self) -> None:
        if self.f.dossier is None:
            messagebox.showinfo(TITRE, "Choisis d'abord ton dossier de travail dans l'onglet Réconciliation.", parent=self.f.tk)
            return
        fichiers = filedialog.askopenfilenames(parent=self.f.tk, title="Relevés de banque ou liste annotée",
                                               filetypes=[("Relevés", "*.csv *.xlsx *.xlsm"), ("Tous les fichiers", "*.*")])
        if not fichiers:
            return
        self.f.tk.configure(cursor="watch")
        self.f.tk.update_idletasks()
        try:
            messages = depot.ajouter(list(fichiers), self._demander_compte)
        except OSError as e:
            messages = [f"Écriture impossible : {e}"]
        finally:
            self.f.tk.configure(cursor="")
        self._changer()
        messagebox.showinfo(TITRE, "\n\n".join(messages), parent=self.f.tk)

    def _exporter(self) -> None:
        try:
            chemin = copie.exporter(self._compte(), self._annee())
        except (FichierOuvert, OSError) as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return
        self.f._ouvrir(chemin)

    def _refaire(self) -> None:
        try:
            officiel.refaire(self._compte(), self._annee())
        except (officiel.ListeModifiee, OSError) as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
        self._recharger()

    def _annuler(self) -> None:
        h = self._changement()
        if h is None or not messagebox.askyesno(
                TITRE, f"Remettre « {h['ancienne'] or 'vide'} » à la place de « {h['nouvelle'] or 'vide'} » (n° {h['numero']}, "
                       f"{travail.CHAMPS[h['champ']]}) ?", parent=self.f.tk):
            return
        try:
            travail.annuler(self._compte(), self._annee(), h["lot"], h["rang"])
        except (travail.AnnulationImpossible, verification.PageVerrouillee, OSError) as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
        self._recharger()


def construire(parent, fenetre) -> OngletBanques:
    return OngletBanques(parent, fenetre)
