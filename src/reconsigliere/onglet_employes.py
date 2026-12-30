"""Onglet « Données de l'employé » : douze petits carrés par employé, puis la page d'un employé pour une année : le contrat en vigueur
chaque mois, les contrats de l'année et leur PDF, l'impôt à la source, la famille et les primes."""

from __future__ import annotations

import copy
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import StringVar, filedialog, messagebox, simpledialog, ttk

from .affichage import px
from . import apercu_pdf, bandeau_verification, cadenas, chaine, employes, installation, onglet_etapes, saisie_employe, tableaux, verification
from .bandeau_verification import GRIS, ROUGE

TITRE = "Données de l'employé"
ORANGE, ORANGE_TEXTE, BLEU = "#f59e0b", "#b35900", "#8fb4f0"
COULEURS = {employes.ABSENT: "#c3c7ce", employes.COMPLET: BLEU, employes.CHANGEMENT: ORANGE, employes.A_VENIR: "#ffffff"}
LEGENDE = [(employes.ABSENT, "pas dans la société"), (employes.COMPLET, "a travaillé tout ce qui était prévu, vert quand tu as vérifié sa page"),
           (employes.CHANGEMENT, "changement ce mois-là"), (employes.A_VENIR, "à venir")]
AIDE = ("Seuls les employés qui ont un contrat dans l'année sont ici. Clique sur un nom pour ouvrir sa page, ou sur + pour ajouter un contrat ou une "
        "modification.")
AIDE_MOIS = "Un mois reprend le contrat du mois d'avant. Change le menu d'un mois : les mois suivants suivent, jusqu'au prochain contrat."
LARGEURS = {"date": 11, "mois": 9, "chf": 10, "taux": 6, "semaines": 5, "texte": 17}
CLAUDE = "#1d4ed8"   # le cadre d'une case changée par la télécommande
REPRIS = ("salaire", "taux", "vacances")   # ce qu'une nouvelle ligne de contrat reprend de la précédente
COURTS = {"salaire": "Annuel 100 %", "vacances": "Vac., sem."}   # titres des cases des contrats, à côté du PDF
NOMS_MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
COLONNES_MOIS = ("Mois", "Contrat en vigueur", "Taux", "Vacances", "Annuel\nà 100 %", "Début", "Fin", "Salaire\ndu mois")
FOND, FOND_CHOISI, FOND_TITRES = "#ffffff", "#dbe7fb", "#eaecf0"
ERREURS = (employes.FormatInconnu, employes.SaisieInvalide, verification.PageVerrouillee, OSError)


class PasEnregistre(Exception):
    """Les cases à l'écran ne sont pas celles du fichier."""


def carre(parent, couleur: str, commande=None, texte: str = "") -> tk.Label:
    """Un petit carré de couleur."""
    c = tk.Label(parent, text=texte, width=3, background=couleur, foreground="#ffffff", font=tableaux.GRAS, relief="flat",
                 highlightthickness=1, highlightbackground="#98a2b3")
    if commande:
        c.configure(cursor="hand2")
        c.bind("<Button-1>", lambda _e: commande())
    return c


class OngletEmployes:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        self.employe, self.annee = "", fenetre.choix_annee.valeur   # l'employé ouvert ; vide : la liste
        self.donnees: dict | None = None
        self.enregistre: dict = {}
        self.vu: dict | None = None                        # la page calculée avec les cases, même pas enregistrées
        self.mois = 0                                      # le mois sur lequel V a cliqué, 0 : aucun
        self.saisie: dict = {}   # ce qui est à l'écran : {section: [{champ: texte, « document »: PDF}], « choix »: {mois: rang du contrat}}
        self.verrouillee, self.contrat = False, 0          # contrat : la ligne dont le PDF est montré
        self.carres: dict[tuple[str, int], tk.Label] = {}
        self.plus: dict[str, ttk.Button] = {}
        self.verrous: dict[str, ttk.Label] = {}

        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 8))
        self.btn_retour = ttk.Button(haut, text="←  Tous les employés", command=self.fermer)
        self.lbl_annee = ttk.Label(haut, text="Année")
        self.lbl_annee.pack(side="left")
        self.choix = ttk.Combobox(haut, state="readonly", width=7)
        self.choix.pack(side="left", padx=(6, 12))
        self.choix.bind("<<ComboboxSelected>>", lambda _e: self._changer_annee())
        self.haut, self.nom_montre = haut, ""   # le nom est écrit en haut de la fenêtre
        self.btn_nouveau = ttk.Button(haut, text="+ Nouvel employé…", command=self._nouvel_employe)
        self.btn_nouveau.pack(side="right")
        self._construire_liste(parent)
        self._construire_page(parent)
        self.page_liste.pack(fill="both", expand=True)

    # ------------------------------------------------------------ les douze carrés

    def _construire_liste(self, parent) -> None:
        self.page_liste = ttk.Frame(parent)
        ttk.Label(self.page_liste, style="Doux.TLabel", text=AIDE, wraplength=px(960), justify="left").pack(anchor="w", pady=(0, 6))
        legende = ttk.Frame(self.page_liste)
        legende.pack(anchor="w", pady=(0, 10))
        for etat, texte in LEGENDE:
            carre(legende, COULEURS[etat]).pack(side="left")
            ttk.Label(legende, text=texte, style="Doux.TLabel").pack(side="left", padx=(5, 16))
        zone = ttk.Frame(self.page_liste)
        zone.pack(fill="both", expand=True)
        dedans = self.f._page_defilante(zone, large=True)
        self.grille = ttk.Frame(dedans)
        self.grille.pack(anchor="nw")
        self.lbl_vide = ttk.Label(dedans, style="Doux.TLabel", text="", wraplength=px(900), justify="left")
        self.lbl_vide.pack(anchor="w", pady=(10, 0))

    def _afficher_liste(self) -> None:
        for w in self.grille.winfo_children():
            w.destroy()
        self.carres, self.plus, self.verrous = {}, {}, {}
        for m, nom in enumerate(employes.MOIS):
            self.grille.columnconfigure(m + 1, uniform="mois")
            ttk.Label(self.grille, text=nom, style="Doux.TLabel", font=tableaux.NORMAL).grid(row=0, column=m + 1, padx=2)
        lignes, r, etats = [], 0, chaine.Chaine()
        for e in employes.liste():
            try:
                donnees = employes.lire(e)
                contenu = employes.contenu(e, donnees, self.annee)
            except employes.FormatInconnu as erreur:
                r += 1
                ttk.Label(self.grille, text=str(erreur), foreground=ROUGE, wraplength=px(700)).grid(row=r, column=0, columnspan=15, sticky="w")
                continue
            if contenu or verification.etat(employes.page(e, self.annee)).verifiee:
                lignes.append((donnees["nom"].lower(), e, donnees["nom"], contenu))
        for r, (_ordre, e, nom, contenu) in enumerate(sorted(lignes, key=lambda x: x[:2]), r + 1):
            self._ligne(r, e, nom, contenu, etats)
        self.lbl_vide.configure(text="" if r else f"Aucun employé n'a de contrat en {self.annee}. Clique sur « + Nouvel employé… ».")

    def _ligne(self, r: int, employe: str, nom: str, contenu: dict | None, etats: chaine.Chaine) -> None:
        ttk.Button(self.grille, text=nom, width=28, style="Tableau.TButton", command=lambda: self.ouvrir(employe)).grid(row=r, column=0, sticky="w", padx=(0, 10), pady=4)
        page = employes.page(employe, self.annee)
        complet = bandeau_verification.couleur(page, BLEU, etats)   # vert seulement si V a vérifié la page
        for m, etat in enumerate(employes.carres(contenu, self.annee)):
            c = carre(self.grille, complet if etat == employes.COMPLET else COULEURS[etat], lambda: self.ouvrir(employe))
            c.grid(row=r, column=m + 1, padx=2, ipady=4)
            self.carres[employe, m + 1] = c
        self.plus[employe] = ttk.Button(self.grille, text="+", width=3, style="Tableau.TButton", command=lambda: self._ajouter_depuis_la_liste(employe))
        self.plus[employe].grid(row=r, column=13, padx=(12, 10))
        e = verification.etat(page)
        texte, couleur = (("Copie modifiée", ROUGE) if e.verifiee and not e.intacte else bandeau_verification.signe(page, etats)
                          if e.verifiee or contenu else ("Pas de contrat", GRIS))
        verrou = ttk.Label(self.grille, text=f" {texte}", foreground=couleur, font=tableaux.NORMAL, compound="left",
                           image=cadenas.image(self.grille, e.verifiee, couleur), cursor="hand2")   # fermé : la page est verrouillée
        verrou.bind("<Button-1>", lambda _e: self.ouvrir(employe))
        verrou.grid(row=r, column=14, sticky="w")
        self.verrous[employe] = verrou

    def _nouvel_employe(self) -> None:
        nom = simpledialog.askstring(TITRE, "Nom de l'employé, écrit comme dans le tableau de l'impôt à la source. "
                                             "Si l'employé a déjà travaillé dans la société, sa page s'ouvre pour l'année choisie :", parent=self.f.tk)
        if not nom:
            return
        employe = employes.cle(nom)
        if not employe or employe not in employes.liste():
            try:
                employe = employes.creer(nom)
            except ERREURS as e:
                messagebox.showerror(TITRE, str(e), parent=self.f.tk)
                return
        elif self._present(employe):
            self.ouvrir(employe)
            return
        self._ajouter_depuis_la_liste(employe)

    def _present(self, employe: str) -> bool:
        """L'employé a déjà un contrat dans l'année ; un fichier illisible compte comme présent, sa page dira pourquoi."""
        try:
            return employes.present(employes.lire(employe), self.annee)
        except employes.FormatInconnu:
            return True

    def _ajouter_depuis_la_liste(self, employe: str) -> None:
        self.ouvrir(employe)
        if not self.verrouillee:
            self._ajouter("contrats")

    # ------------------------------------------------------------ la page d'un employé

    def _construire_page(self, parent) -> None:
        self.page_detail = ttk.Frame(parent)
        self.bandeau = bandeau_verification.Bandeau(self.haut, self.f, bandeau_verification.Page(
            relire=self._relire, valeurs=employes.valeurs, actualiser=lambda: self._charger(garder_saisie=self._modifie()),
            exporter=employes.exporter, cause="Les données de l'employé ont changé"))
        self.bandeau.place.pack_forget()   # sur la ligne du haut, quand un employé est ouvert : les douze mois ont besoin de la hauteur
        bas = ttk.Frame(self.page_detail)
        bas.pack(side="bottom", fill="x")
        # Une seule ligne pour les boutons, l'état et les changements : les douze mois ont besoin de la hauteur.
        actions = ttk.Frame(bas)
        actions.pack(fill="x", pady=(2, 2))
        self.btn_enregistrer = ttk.Button(actions, text="Enregistrer", style="Verrou.TButton", command=self._enregistrer)
        self.btn_enregistrer.pack(side="left")
        self.btn_retirer = ttk.Button(actions, text="Retirer l'employé…", command=self._retirer_employe)
        self.btn_retirer.pack(side="right", padx=(10, 0))
        textes = ttk.Frame(actions)
        textes.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self.lbl_etat = ttk.Label(textes, text="", justify="left")
        self.lbl_etat.pack(fill="x", anchor="w")
        self.lbl_changements = ttk.Label(textes, text="", foreground=ORANGE_TEXTE, justify="left")
        self.lbl_changements.pack(fill="x", anchor="w")
        for etiquette in (self.lbl_etat, self.lbl_changements):
            self.f._texte_souple(etiquette)
        self.arbre = onglet_etapes.tableau(bas, 4)
        onglet_etapes.defilement_discret(self.arbre)
        onglet_etapes.colonnes(self.arbre, [("À payer", "texte"), *((m, "chf") for m in employes.MOIS), ("Année", "chf")], etroites=True)
        corps = ttk.Frame(self.page_detail)
        corps.pack(fill="both", expand=True)
        corps.columnconfigure(0, weight=8, uniform="corps")
        corps.columnconfigure(1, weight=5, uniform="corps")
        corps.rowconfigure(0, weight=1)
        gauche, droite = ttk.Frame(corps), ttk.Frame(corps)
        gauche.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        droite.grid(row=0, column=1, sticky="nsew")

        zone = ttk.Frame(gauche)
        zone.pack(fill="both", expand=True)
        dedans = self.f._page_defilante(zone, large=True)
        self.grille_mois = tk.Frame(dedans, background=tableaux.TRAIT)
        self.grille_mois.pack(anchor="nw")
        self._construire_mois()
        ttk.Label(dedans, text=AIDE_MOIS, style="Doux.TLabel", wraplength=px(640), justify="left").pack(anchor="w", pady=(4, 0))
        self.cases = ttk.Frame(dedans)
        self.cases.pack(anchor="nw")
        self.cases_contrats = ttk.Frame(droite)
        self.cases_contrats.pack(fill="x", pady=(0, 6))

        ligne = ttk.Frame(droite)
        ligne.pack(fill="x", pady=(0, 4))
        self.btn_pdf = ttk.Button(ligne, text="Choisir le PDF…", command=self._choisir_pdf)
        self.btn_pdf.pack(side="left")
        self.btn_ouvrir_pdf = ttk.Button(ligne, text="Ouvrir le PDF", command=self._ouvrir_pdf)
        self.btn_ouvrir_pdf.pack(side="left", padx=(6, 0))
        self.lbl_pdf = ttk.Label(droite, style="Doux.TLabel", text="", justify="left")
        self.lbl_pdf.pack(anchor="w", pady=(0, 4))
        self.apercu = apercu_pdf.ApercuPdf(droite)
        self.chemin_pdf: Path | None = None
        self.document: dict | None = None   # celui dont le PDF est affiché

    def _construire_mois(self) -> None:
        """Une ligne par mois : le menu du contrat, puis ce que ce contrat donne. Les textes changent, les cases restent."""
        g = self.grille_mois

        def cellule(l: int, c: int, texte: str, fond: str, gras: bool = False) -> tk.Label:
            x = tk.Label(g, text=texte, width=1, background=fond, font=tableaux.GRAS if gras else tableaux.NORMAL, padx=px(5), pady=px(1),
                         anchor="w" if c < 2 else "e")
            x.grid(row=l, column=c, sticky="nsew", padx=(0 if c else 1, 1), pady=(0 if l else 1, 1))
            return x

        for c, titre in enumerate(COLONNES_MOIS):
            cellule(0, c, titre, FOND_TITRES, True)
        ttk.Style(self.f.tk).configure("Mois.TCombobox", padding=0)   # les douze mois doivent tenir dans la fenêtre
        self.menus: list[ttk.Combobox] = []
        self.textes_mois: list[list[tk.Label]] = []
        for m, nom in enumerate(NOMS_MOIS, 1):
            textes = [cellule(m, c, nom if not c else "", FOND, c == len(COLONNES_MOIS) - 1) for c in range(len(COLONNES_MOIS)) if c != 1]
            for x in textes:
                x.bind("<Button-1>", lambda _e, m=m: self._voir_mois(m))
            menu = ttk.Combobox(g, state="readonly", width=23, font=tableaux.NORMAL, style="Mois.TCombobox")
            menu.grid(row=m, column=1, sticky="ew", padx=(0, 1), pady=(0, 1))
            menu.bind("<Button-1>", lambda _e, m=m: self._voir_mois(m), add="+")
            menu.bind("<<ComboboxSelected>>", lambda _e, m=m: self._choisir_mois(m, self.menus[m - 1].current()))
            menu.bind("<Control-MouseWheel>", lambda e: tableaux.agrandir(e.widget, 1 if e.delta > 0 else -1))
            menu.bind("<MouseWheel>", self._defiler)   # la molette fait défiler la page, elle ne change pas le contrat
            self.menus.append(menu)
            self.textes_mois.append(textes)
        self.totaux_mois = [cellule(13, c, "Année" if not c else "", FOND_TITRES, True) for c in range(len(COLONNES_MOIS))]
        self.reglage_mois = tableaux.ReglageGrille(g, total_en_bas=True)

    @staticmethod
    def _defiler(e) -> str:
        e.widget.master.event_generate("<MouseWheel>", delta=e.delta)
        return "break"

    def actualiser(self) -> None:
        if self.f.dossier is None:
            return
        try:
            annees = employes.annees()
        except (employes.FormatInconnu, OSError):
            annees = [date.today().year]
        self.choix.configure(values=[str(a) for a in sorted({*annees, self.annee, date.today().year + 1})])
        self.choix.set(str(self.annee))
        if self.employe:
            self._charger(garder_saisie=self._modifie())
        else:
            self._afficher_liste()

    def _annee(self) -> int:
        return self.annee

    annee_montree = _annee

    def poser_annee(self, annee: int) -> None:
        """Une saisie pas enregistrée garde la page et son année : rien n'est perdu sans que V l'ait demandé."""
        if annee != self.annee and not self._modifie():
            self.annee, self.contrat, self.mois = annee, 0, 0

    def laisser_annee(self, annee: int) -> bool:
        return self.laisser((annee, self.employe))

    def employe_montre(self) -> str:
        """Le nom de l'employé ouvert, montré en haut de la fenêtre. Vide : la liste."""
        return self.nom_montre if self.employe else ""

    def saisie_en_attente(self) -> bool:
        return self._modifie()

    def _changer_annee(self) -> None:
        if not self._quitter():
            self.choix.set(str(self.annee))
            return
        self.annee = int(self.choix.get())
        if self.employe:
            self.contrat = self.mois = 0
            self._charger()
        else:
            self._afficher_liste()

    def _quitter(self, question: str = "Quitter quand même la page ?") -> bool:
        return not self._modifie() or messagebox.askyesno(TITRE, f"Ce qui est dans les cases n'est pas enregistré. {question}", parent=self.f.tk)

    def lieu(self) -> tuple:
        """Ce que montre l'onglet, pour y revenir avec la souris : (année, employé ouvert)."""
        return self.annee, self.employe

    def laisser(self, lieu: tuple) -> bool:
        """Avant d'aller à `lieu` : demande s'il faut quitter des cases pas enregistrées. Faux : V veut rester."""
        if lieu == self.lieu():
            return True
        if not self._quitter():
            return False
        self.saisie = self.enregistre
        return True

    def aller(self, lieu: tuple) -> None:
        annee, employe = lieu
        if employe and employe not in employes.liste():   # retiré depuis
            return
        if employe:
            self.ouvrir(employe, annee)
            return
        self.annee = annee
        self.choix.set(str(annee))
        self.fermer() if self.employe else self._afficher_liste()

    def ouvrir(self, employe: str, annee: int | None = None) -> None:
        if not self._quitter():
            return
        self.employe, self.annee, self.contrat, self.mois = employe, annee or self.annee, 0, 0
        if str(self.annee) not in self.choix.cget("values"):
            self.choix.configure(values=sorted({*map(str, self.choix.cget("values")), str(self.annee)}))
        self.choix.set(str(self.annee))
        self.page_liste.pack_forget()
        self.btn_nouveau.pack_forget()
        self.btn_retour.pack(side="left", padx=(0, 12), before=self.lbl_annee)
        self.bandeau.place.pack(side="left", fill="x", expand=True)
        self.haut.pack_configure(pady=0)   # le bandeau a déjà sa marge
        self.page_detail.pack(fill="both", expand=True)
        self._charger()

    def fermer(self) -> None:
        if not self._quitter():
            return
        self.employe, self.donnees, self.saisie, self.enregistre = "", None, {}, {}
        self.nom_montre = ""
        self.bandeau.place.pack_forget()
        self.haut.pack_configure(pady=(0, 8))
        self.page_detail.pack_forget()
        self.btn_retour.pack_forget()
        self.btn_nouveau.pack(side="right")
        self.page_liste.pack(fill="both", expand=True)
        self._afficher_liste()

    def _modifie(self) -> bool:
        return bool(self.employe) and not self.verrouillee and self.saisie != self.enregistre

    def _charger(self, garder_saisie: bool = False) -> None:
        """Relit la page. `garder_saisie` : ce qui est dans les cases n'est pas remplacé."""
        erreur, actuel, self.donnees = "", None, None
        try:
            self.donnees = employes.lire(self.employe)
            actuel = employes.contenu(self.employe, self.donnees, self.annee)
        except employes.FormatInconnu as e:
            erreur = str(e)
        nom = self.donnees["nom"] if self.donnees else self.employe
        self.nom_montre = nom
        self.contenu = self.bandeau.montrer(employes.page(self.employe, self.annee), employes.titre(nom, self.annee), actuel, erreur)
        etat = self.bandeau.etat
        self.verrouillee = etat.verrouillee or bool(erreur)   # un fichier illisible ne doit pas être remplacé
        if etat.verifiee and etat.intacte and self.contenu != actuel:   # le fichier a changé depuis : la copie seule
            lignes = {s: self.contenu[s] for s in employes.SECTIONS}
            lignes["contrats"] = employes.avec_les_fins(lignes["contrats"], self.donnees)
            choix = {str(m): v["contrats"][0]["debut"] for m, v in enumerate(employes.vigueur(self.contenu), 1) if v and v["choisi"]}
        else:
            lignes = employes.lignes_de(self.donnees, self.annee) if self.donnees else {s: [] for s in employes.SECTIONS}
            choix = employes.choix_de(self.donnees, self.annee) if self.donnees else {}
        self.vu = self.contenu
        self.enregistre = self._en_textes(lignes, choix)
        if self.verrouillee or not garder_saisie:
            self.saisie = self._en_textes(lignes, choix)
            self.contrat = max(0, len(self.contenu["contrats"]) - 1) if self.contenu else 0   # ceux des années suivantes sont après
        if rangs := self._rangs(self.mois) if self.mois else []:   # à droite, toujours le contrat du mois choisi
            self.contrat = rangs[-1]
        self._montrer_cases()
        if erreur:
            self.lbl_etat.configure(text=erreur, foreground=ROUGE)

    @staticmethod
    def _en_textes(lignes: dict, choix: dict[str, str]) -> dict:
        """Les cases, et le rang du contrat choisi pour un mois : une date de début peut ainsi être corrigée sans perdre le choix."""
        debuts = [x["debut"] for x in lignes["contrats"]]
        cases = {s: [{**{c.champ: employes.en_texte(x.get(c.champ), c.genre) for c in section.colonnes},
                     **({"document": x.get("document")} if s == "contrats" else {})} for x in lignes[s]]
                 for s, section in employes.SECTIONS.items()}
        return {**cases, "choix": {m: debuts.index(d) for m, d in choix.items() if d in debuts}}

    # ------------------------------------------------------------ les douze mois

    def _rang(self, debut: str) -> int | None:
        """Le rang, à l'écran, du contrat qui commence ce jour-là."""
        return next((i for i, x in enumerate(self.saisie["contrats"]) if self._date(x["debut"]) == debut), None)

    @staticmethod
    def _date(texte: str) -> str | None:
        try:
            return employes.depuis_texte(texte, employes.SECTIONS["contrats"].colonnes[0], "")
        except employes.SaisieInvalide:
            return None

    def _rangs(self, m: int) -> list[int]:
        """Les contrats du mois, par leur rang à l'écran : deux si le contrat change en cours de mois."""
        v = employes.vigueur(self.vu)[m - 1] if self.vu else None
        rangs = [self._rang(x["debut"]) for x in v["contrats"]] if v else []
        return [i for i in rangs if i is not None]

    def _calculer(self) -> bool:
        """Refait la page avec ce qui est dans les cases, sans rien écrire. Faux si une case n'est pas encore juste."""
        if self.verrouillee:
            return True
        try:
            self.vu = employes.essayer(self.donnees, self.annee, self._lire_cases())
        except employes.SaisieInvalide:
            return False
        return True

    def _choisir_mois(self, m: int, i: int) -> None:
        """V a pris le menu d'un mois. Le contrat que ce mois aurait sans choix n'est pas noté comme un choix."""
        self.saisie["choix"].pop(str(m), None)
        juste = self._calculer()
        if i < len(self.saisie["contrats"]) and not (juste and self._rangs(m) == [i]):
            self.saisie["choix"][str(m)] = i
        self._saisie_changee()
        self._voir_mois(m)

    def _voir_mois(self, m: int) -> None:
        """Montre à droite le contrat du mois ; le plus récent si deux contrats se le partagent."""
        self.mois, rangs = m, self._rangs(m)
        self._montrer_mois()
        if rangs:
            self.contrat = rangs[-1]
            self.f.tk.update_idletasks()   # les chiffres d'abord : un gros PDF met du temps à s'ouvrir
            self._montrer_pdf(relire=False)

    def _montrer_mois(self) -> None:
        contrats = self.saisie["contrats"]
        noms = [f"Contrat {i}, dès le {x['debut'] or '…'}" for i, x in enumerate(contrats, 1)]
        par_mois = employes.vigueur(self.vu) if self.vu else [None] * 12
        for m, v in enumerate(par_mois, 1):
            menu, rangs = self.menus[m - 1], self._rangs(m)
            deux = [f"Contrats {' et '.join(str(i + 1) for i in self._partage(m))}, au jour près"] if len(self._partage(m)) > 1 else []
            menu.configure(values=[*noms, *deux])
            menu.set(deux[0] if len(rangs) > 1 and deux else noms[rangs[0]] if rangs else "")
            menu.state(["disabled" if self.verrouillee or not contrats else "!disabled"])
            textes = [""] * 6 if not v else [   # deux contrats dans le mois : une ligne de texte pour chacun
                "\n".join(f"{employes.en_texte(x['taux'], 'taux')} %" for x in v["contrats"]),
                "" if v["vacances"] is None else f"{v['vacances']:.2f} j",
                "\n".join(onglet_etapes.lisible(x["salaire"]).removesuffix(".00") for x in v["contrats"]),
                "\n".join(employes.en_texte(x["debut"], "date") for x in v["contrats"]),
                "\n".join(self._fin(x) for x in v["contrats"]), onglet_etapes.lisible(self.vu["mois"]["salaire"][m - 1])]
            for x, texte in zip(self.textes_mois[m - 1][1:], textes):
                x.configure(text=texte)
            for x in self.textes_mois[m - 1]:
                x.configure(background=FOND_CHOISI if m == self.mois else FOND)
            self.textes_mois[m - 1][0].configure(foreground=ORANGE_TEXTE if v and v["choisi"] else "#000000")
        vacances = employes.vacances_de_l_annee(self.vu) if self.vu else None
        self.totaux_mois[3].configure(text="" if vacances is None else f"{vacances:.2f} j")
        self.totaux_mois[-1].configure(text=onglet_etapes.lisible(sum(x or 0 for x in self.vu["mois"]["salaire"])) if self.vu else "")
        self.reglage_mois.lire()

    def _fin(self, contrat: dict) -> str:
        """La fin d'un contrat. Le calcul de l'année laisse de côté une fin au 31 décembre ou plus tard : elle est alors lue dans sa case."""
        rang = self._rang(contrat["debut"])
        return employes.en_texte(contrat["fin"], "date") or (self.saisie["contrats"][rang]["fin"] if rang is not None else "") or "sans fin"

    def _partage(self, m: int) -> list[int]:
        """Les contrats qui couvrent chacun une partie du mois, selon leurs dates."""
        premier, dernier = f"{self.annee}-{m:02d}-01", f"{self.annee}-{m:02d}-31"
        return [i for x in (self.vu["contrats"] if self.vu else []) if x["debut"] <= dernier and (x["fin"] or dernier) >= premier
                if (i := self._rang(x["debut"])) is not None]

    # ------------------------------------------------------------ à payer

    def _montrer_a_payer(self) -> None:
        self.arbre.delete(*self.arbre.get_children())
        c = self.vu
        self.arbre.configure(height=2 + sum(any(c["mois"][k]) for k in ("allocations", "primes")) if c else 2)   # la place va aux mois
        self.lbl_changements.configure(text=" | ".join(f"{employes.MOIS[int(m) - 1]} : {t}" for m, t in c["changements"].items()) if c else "")
        if not c:
            return
        totaux = []
        for cle, titre in employes.MONTANTS.items():
            mois = c["mois"][cle]
            if cle != "salaire" and not any(mois):
                continue
            totaux.append(mois)
            self._ligne_a_payer(titre, mois)
        self._ligne_a_payer("Total", [None if all(x[m] is None for x in totaux) else sum(x[m] or 0 for x in totaux) for m in range(12)], ("titre",))

    def _ligne_a_payer(self, titre: str, mois: list, tags=()) -> None:
        self.arbre.insert("", "end", values=[titre, *(onglet_etapes.lisible(v) for v in mois),
                                             onglet_etapes.lisible(sum(v or 0 for v in mois))], tags=tags)

    # ------------------------------------------------------------ les cases

    def _montrer_cases(self) -> None:
        """Refait les cases. La page raccourcit puis s'allonge : sans remettre le défilement, la ligne sous la souris sortirait de l'écran."""
        toile = self.grille_mois.master.master
        haut = toile.canvasy(0)
        self._refaire_cases()
        self.f.tk.update_idletasks()
        toile.yview_moveto(haut / max(1, self.grille_mois.master.winfo_reqheight()))

    def _refaire_cases(self) -> None:
        for w in (*self.cases.winfo_children(), *self.cases_contrats.winfo_children()):
            w.destroy()
        self.vars: dict[tuple[str, int, str], StringVar] = {}
        self.entrees: dict[tuple[str, int, str], ttk.Entry] = {}
        for s, section in employes.SECTIONS.items():
            parent, titre = (self.cases_contrats, f"Contrats de {self.annee}{' et après' if self._apres(s) else ''}") if s == "contrats" else (self.cases, section.titre)
            entete = ttk.Frame(parent)
            entete.pack(fill="x", pady=(0 if s == "contrats" else 6, 2))
            ttk.Label(entete, text=titre, style="Chemin.TLabel").pack(side="left")
            if not self.verrouillee:
                ttk.Button(entete, text="+", width=3, command=lambda s=s: self._ajouter(s)).pack(side="left", padx=(8, 0))
            if not self.saisie[s]:
                ttk.Label(entete, style="Doux.TLabel", text={"impot": f"pas soumis en {self.annee}", "etat_civil": "à indiquer",
                                                             "contrats": "à ajouter"}.get(s, "aucun" if s == "enfants" else "aucune")
                          ).pack(side="left", padx=(10, 0))
                continue
            grille = ttk.Frame(parent)
            grille.pack(anchor="w")
            for c, colonne in enumerate(section.colonnes):
                titre = COURTS.get(colonne.champ, colonne.titre) if s == "contrats" else colonne.titre
                ttk.Label(grille, text=titre, style="Doux.TLabel").grid(row=0, column=c + 1, sticky="w", padx=(0, 6))
            for i, ligne in enumerate(self.saisie[s]):
                self._montrer_ligne(grille, s, i, ligne)
        libre = "disabled" if self.verrouillee else "!disabled"
        self.btn_enregistrer.state([libre])
        self.btn_retirer.state([libre])
        self._montrer_pdf()
        self._saisie_changee()

    def _montrer_ligne(self, grille, s: str, i: int, ligne: dict) -> None:
        colonnes = employes.SECTIONS[s].colonnes
        for c, colonne in enumerate(colonnes):
            v = StringVar(master=self.f.tk, value=ligne[colonne.champ])
            if colonne.champ == "etat":
                case = ttk.Combobox(grille, textvariable=v, values=employes.ETATS_CIVILS, width=22)
            else:
                case = ttk.Entry(grille, textvariable=v, width=LARGEURS[colonne.genre], justify="right" if colonne.genre in ("chf", "taux", "semaines") else "left")
            case.grid(row=i + 1, column=c + 1, sticky="w", padx=(0, 6), pady=2)
            if self.verrouillee:
                case.state(["disabled"])
            v.trace_add("write", lambda *_a, s=s, i=i, champ=colonne.champ, v=v: self._ecrire_case(s, i, champ, v.get()))
            self.vars[s, i, colonne.champ], self.entrees[s, i, colonne.champ] = v, case
        if s == "contrats":
            ttk.Label(grille, text=str(i + 1)).grid(row=i + 1, column=0, padx=(0, 6))
            ttk.Button(grille, text="Voir" if ligne["document"] else "PDF…", width=6, command=lambda: self._choisir_contrat(i)
                       ).grid(row=i + 1, column=len(colonnes) + 1, padx=(0, 4))
        elif i in self._apres(s):
            ttk.Label(grille, style="Doux.TLabel", text=f"compte dès {self._apres(s)[i]}").grid(row=i + 1, column=len(colonnes) + 3, padx=(6, 0))
        if not self.verrouillee:
            ttk.Button(grille, text="✕", width=2, command=lambda: self._retirer(s, i)).grid(row=i + 1, column=len(colonnes) + 2)

    def _apres(self, s: str) -> dict[int, str]:
        """{rang : année} des lignes qui ne comptent que plus tard : elles se voient ici, mais ne changent pas l'année de la page."""
        annees = {i: ligne["mois" if s == "primes" else "debut"].strip()[-4:] for i, ligne in enumerate(self.saisie[s])}
        return {i: a for i, a in annees.items() if a.isdigit() and int(a) > self.annee}

    def _ecrire_case(self, s: str, i: int, champ: str, texte: str) -> None:
        self.saisie[s][i][champ] = texte
        self._saisie_changee()

    def _saisie_changee(self) -> None:
        juste = self._calculer()
        self._montrer_mois()
        self._montrer_a_payer()
        if self.verrouillee:
            texte, couleur = "Page vérifiée : déverrouille la page pour la modifier.", GRIS
        elif self._modifie():
            texte, couleur = "Pas encore enregistré." if juste else "Pas encore enregistré. Une case est vide ou mal écrite.", ORANGE_TEXTE
        elif not self.saisie.get("contrats"):
            texte, couleur = f"Pas de contrat en {self.annee}. Clique sur + à côté de « Contrats de {self.annee} ».", ORANGE_TEXTE
        else:
            texte, couleur = "Enregistré, pas encore vérifié. Contrôle avec le contrat, puis vérifie la page.", GRIS
        self.lbl_etat.configure(text=texte, foreground=couleur)
        if not self.verrouillee:   # on ne vérifie que ce qui est enregistré
            self.bandeau.bloquer("Clique d'abord sur « Enregistrer », en bas." if self._modifie() else "" if self.contenu else "Ajoute d'abord un contrat.")

    def _ajouter(self, s: str) -> None:
        """Une nouvelle ligne. Une modification de contrat reprend le salaire, le taux et les vacances de la ligne précédente."""
        ligne = {c.champ: "" for c in employes.SECTIONS[s].colonnes}
        if s == "contrats":
            ligne["document"] = None
            if self.saisie[s]:
                ligne.update({c: self.saisie[s][-1][c] for c in REPRIS})
            self.contrat = len(self.saisie[s])
        self.saisie[s].append(ligne)
        self._montrer_cases()
        self.entrees[s, len(self.saisie[s]) - 1, employes.SECTIONS[s].colonnes[0].champ].focus_set()

    def _retirer(self, s: str, i: int) -> None:
        saisie_employe.retirer(self.saisie, s, i)
        self.contrat = max(0, min(self.contrat, len(self.saisie["contrats"]) - 1))
        self._montrer_cases()

    def _vide(self, s: str, i: int) -> bool:
        """V n'a rien écrit dans cette ligne. Dans un contrat, le salaire, le taux et les vacances repris par « + » ne comptent pas."""
        ligne = self.saisie[s][i]
        if s != "contrats":
            return not any(x.strip() for x in ligne.values())
        repris = [[x[c] for c in REPRIS] for j, x in enumerate(self.saisie[s]) if j != i]
        return (not (ligne["debut"].strip() or ligne["fin"].strip() or ligne["document"]) and i not in self.saisie["choix"].values()
                and [ligne[c] for c in REPRIS] in [[""] * len(REPRIS), *repris])

    def _lire_cases(self) -> dict:
        """Ce qui est dans les cases, sans les lignes laissées vides."""
        lues, debuts = {}, {}
        for s, section in employes.SECTIONS.items():
            lues[s] = []
            for i, x in enumerate(self.saisie[s]):
                if self._vide(s, i):
                    continue
                lues[s].append({**{c.champ: employes.depuis_texte(x[c.champ], c, section.titre) for c in section.colonnes},
                                **({"document": x["document"]} if s == "contrats" else {})})
                if s == "contrats":
                    debuts[i] = lues[s][-1]["debut"]
        lues["choix"] = {m: debuts[i] for m, i in self.saisie["choix"].items()}
        return lues

    def modifier(self, changements: list[dict]) -> list[dict]:
        """Ce que Claude écrit dans les cases à la demande de V, puis « Enregistrer ». Tout, ou rien si une seule case est refusée.
        Rend ce qui a changé : [{quoi, avant, apres}], relu dans le fichier."""
        avant = copy.deepcopy(self.enregistre)
        try:
            self.saisie, faits = saisie_employe.appliquer(
                avant, changements, [(self._rangs(m) or [None])[-1] for m in range(1, 13)])
            if any(self._vide(s, i) for s in employes.SECTIONS for i in range(len(self.saisie[s]))):
                raise employes.SaisieInvalide("Une ligne resterait vide. Pour enlever une ligne, demande de la retirer.")
            employes.enregistrer(self.employe, self.annee, self._lire_cases())
        except Exception:
            self.saisie = copy.deepcopy(avant)
            self._montrer_cases()
            raise
        self._charger()
        self.entourees: list[tuple[str, int, str]] = []
        for s, debut, champ in faits.cases:
            self._entourer(s, debut, champ)
        ecrites = [x["quoi"] for x in faits.notes]
        return [*faits.notes, *(x for x in saisie_employe.fermees(avant, self.saisie) if x["quoi"].replace("fin écrite par le programme", "fin") not in ecrites)]

    def montrer_entourees(self) -> None:
        """Fait défiler jusqu'à la première case changée, si elle est sous les douze mois."""
        case = next((self.entrees[s, i, c] for s, i, c in self.entourees if s != "contrats"), None)
        if case is None:
            return
        self.f.tk.update_idletasks()
        interieur = self.grille_mois.master
        interieur.master.yview_moveto((case.winfo_rooty() - interieur.winfo_rooty() - px(4)) / max(1, interieur.winfo_reqheight()))

    def _entourer(self, s: str, debut: str, champ: str) -> None:
        """Un cadre bleu autour d'une case que Claude vient de changer ; il disparaît au prochain changement de la page."""
        premier = employes.SECTIONS[s].colonnes[0]
        i = next((i for i, x in enumerate(self.saisie[s]) if saisie_employe.pareil(x[premier.champ], debut, premier)), None)
        if i is None:
            return
        case = self.entrees[s, i, champ]
        self.entourees.append((s, i, champ))
        for x, y, large, haut in ((0, 0, 1, 0), (0, 1, 1, 0), (0, 0, 0, 1), (1, 0, 0, 1)):   # les quatre côtés
            tk.Frame(case.master, background=CLAUDE).place(in_=case, relx=x, rely=y, anchor="ne" if x else "sw" if y else "nw",
                                                           relwidth=large, relheight=haut, width=0 if large else px(3), height=0 if haut else px(3), bordermode="outside")

    def _enregistrer(self) -> bool:
        try:
            employes.enregistrer(self.employe, self.annee, self._lire_cases())
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return False
        ecrites = sum(not self._vide(s, i) for s in employes.SECTIONS for i in range(len(self.saisie[s])))
        self._charger()
        if ecrites > sum(len(self.saisie[s]) for s in employes.SECTIONS):
            self.lbl_etat.configure(text=f"Enregistré. Une ligne finie avant {self.annee} se voit en choisissant son année.")
        return True

    def _relire(self) -> dict | None:
        if self._modifie():
            raise PasEnregistre("enregistre d'abord ce qui est dans les cases.")
        return employes.contenu(self.employe, employes.lire(self.employe), self.annee)

    def _retirer_employe(self) -> None:
        if not messagebox.askyesno(TITRE, f"Retirer {self.nom_montre} de la liste, pour toutes les années ? "
                                          "Son fichier est gardé dans le dossier « retires ».", parent=self.f.tk):
            return
        try:
            employes.retirer(self.employe)
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return
        self.saisie = self.enregistre
        self.fermer()

    # ------------------------------------------------------------ PDF du contrat

    def _choisir_contrat(self, i: int) -> None:
        self.contrat = i
        self._montrer_pdf()
        if not self.verrouillee and not self.saisie["contrats"][i]["document"]:
            self._choisir_pdf()

    def _choisir_pdf(self) -> None:
        choisi = filedialog.askopenfilename(parent=self.f.tk, title="PDF du contrat ou de la modification", filetypes=[("PDF", "*.pdf")])
        if not choisi:
            return
        try:
            self.saisie["contrats"][self.contrat]["document"] = employes.garder_pdf(Path(choisi))
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return
        self._montrer_cases()

    def _montrer_pdf(self, relire: bool = True) -> None:
        """`relire` faux : un PDF déjà affiché n'est pas relu quand seul le mois change."""
        contrats = self.saisie["contrats"]
        ligne = contrats[self.contrat] if self.contrat < len(contrats) else None
        document = ligne["document"] if ligne else None
        deja = not relire and self.chemin_pdf is not None and document is not None and self.document == document
        if not deja:
            self.chemin_pdf, probleme = employes.pdf(document)
            self.document = document
        self.btn_pdf.configure(text="Changer le PDF…" if document else "Choisir le PDF…")
        self.btn_pdf.state(["!disabled" if ligne and not self.verrouillee else "disabled"])
        self.btn_ouvrir_pdf.state(["!disabled" if self.chemin_pdf else "disabled"])
        mois = f"{NOMS_MOIS[self.mois - 1].capitalize()} : contrat" if self.mois and self.contrat in self._rangs(self.mois) else "Contrat"
        self.lbl_pdf.configure(text=f"{mois} {self.contrat + 1}, dès le {ligne['debut'] or '…'}. {document['nom'] if document else 'pas de PDF'}" if ligne else "")
        if not deja:
            self.apercu.montrer(self.chemin_pdf, probleme)

    def _ouvrir_pdf(self) -> None:
        if self.chemin_pdf:
            installation.ouvrir(self.chemin_pdf)


def construire(parent, fenetre) -> OngletEmployes:
    return OngletEmployes(parent, fenetre)
