"""Page « Impôt à la source » de Salaires : un petit carré par employé et par mois, le détail d'un employé, et le tableau complet."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .affichage import px
from . import bandeau_verification, chaine, config, impot_source, onglet_etapes
from .bandeau_verification import ROUGE

AIDE = ("Aucun tableau pour l'instant. Envoie à Claude l'image du tableau de l'année : les chiffres sont déposés dans "
        "entrees › 10_impot_source.")
LEGENDE = ("PBI : salaire, allocations pour enfants comprises. PNR : prestations spéciales, comme les bonus. IS : impôt à la "
           "source. Cor : corrections.")
BLEU, VIDE = "#8fb4f0", "#c3c7ce"
COULEURS = {impot_source.EGAL: BLEU, impot_source.ECART: ROUGE, impot_source.VIDE: VIDE}   # égal devient vert avec la page de l'employé vérifiée
LEGENDE_CARRES = [(BLEU, "égal au contrat, vert quand tu as vérifié la page de l'employé"),
                  (ROUGE, "différent du contrat"), (VIDE, "rien ce mois-là")]
COTE = 13   # côté d'un carré, avant l'agrandissement de l'écran
CONTROLE, DETAIL, COMPLET = "controle", "detail", "complet"
COLONNES_DETAIL = [("Mois", "texte"), ("Contrat, le mois", "chf"), ("Impôt, le mois", "chf"), ("Contrat, depuis janvier", "chf"),
                   ("Impôt, depuis janvier", "chf"), ("Écart des totaux", "chf")]


class OngletImpotSource:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        self.tableau: dict | None = None           # ce que la page montre : la copie vérifiée, sinon le contenu actuel
        self.cases: dict[tuple[str, int], tk.Frame] = {}
        self.vue, self.employe = CONTROLE, ""      # employe : celui dont le détail est ouvert
        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 6))
        ttk.Label(haut, text="Année").pack(side="left")
        self.choix = ttk.Combobox(haut, state="readonly", width=7)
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
            cause="Le tableau ou les données des employés ont changé"))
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
        self.grille = ttk.Frame(fenetre._page_defilante(zone_carres))
        self.grille.pack(anchor="nw", fill="x")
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
        onglet_etapes.colonnes(self.arbre, [("Employé", "texte"), ("", "texte"), ("Total", "chf"),
                                            *[(m, "chf") for m in impot_source.MOIS]], etroites=True)   # le total d'abord : toujours visible
        self.arbre.column("0", width=px(225), minwidth=px(225))
        self.arbre.column("1", width=px(62), minwidth=px(62))
        self.arbre.column("2", width=px(92), minwidth=px(92))
        self.arbre.tag_configure("pair", background="#f2f4f7")
        self.arbre.tag_configure(impot_source.BAREME, foreground="#667085")
        self.arbre.tag_configure("IS", font=("Segoe UI", 9, "bold"))
        self.arbre.tag_configure(impot_source.TOTAL, background="#dbeafe", font=("Segoe UI", 9, "bold"))

    def _montrer(self, vue: str) -> None:
        self.vue = vue
        for cadre in self.pages.values():
            cadre.pack_forget()
        self.pages[vue].pack(fill="both", expand=True)
        self.btn_vue.configure(text="Voir le tableau complet" if vue == CONTROLE else "←  Tous les employés")

    def _annee(self) -> int | None:
        v = self.choix.get()
        return int(v) if v.isdigit() else None

    def actualiser(self, voulue: int | None = None) -> None:
        """Relit les années. `voulue` : l'année à montrer si elle a un tableau, sinon celle qui était affichée reste."""
        if self.f.dossier is None:
            return
        try:
            annees = impot_source.annees()
        except OSError:
            annees = []
        courante = voulue if voulue in annees else self._annee()
        self.choix.configure(values=[str(a) for a in annees])
        self.choix.set(str(courante if courante in annees else annees[-1]) if annees else "")
        self._afficher()

    def _afficher(self) -> None:
        self.arbre.delete(*self.arbre.get_children())
        for w in self.grille.winfo_children():
            w.destroy()
        self.cases, self.noms, self.tableau = {}, {}, None
        annee = self._annee()
        if annee is None:
            self.bandeau.cacher()
            self.lbl_message.configure(text=AIDE)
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
        for x in impot_source.lignes(tableau):
            nom, rubrique, *mois, total = x["valeurs"]
            self.arbre.insert("", "end", values=[onglet_etapes.lisible(v) for v in (nom, rubrique, total, *mois)],
                              tags=(x["rubrique"], *(["pair"] if x["bloc"] % 2 and x["rubrique"] != impot_source.TOTAL else [])))
        impot = onglet_etapes.lisible(impot_source.somme(tableau["total"]["IS"]))
        self.lbl_message.configure(text=" ".join([f"Impôt à la source {annee} : {impot} CHF.",
                                                  *(["À vérifier :", *tableau["alertes"]] if tableau["alertes"] else [])]))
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
        """Vert si V a vérifié la page de l'employé : des chiffres égaux ne suffisent pas."""
        return bandeau_verification.couleur(impot_source.employes.page(employe, annee), BLEU, etats)

    def _afficher_controle(self, tableau: dict) -> None:
        if "controle" not in tableau:   # copie vérifiée avant que les contrats existent
            ttk.Label(self.grille, text="Cette page a été vérifiée avant la comparaison avec les contrats. "
                                        "Révoque la vérification pour comparer.").grid(row=0, column=0)
            return
        ttk.Label(self.grille, text="Total", style="Chemin.TLabel").grid(row=0, column=2, sticky="e", padx=(0, 10))
        for m, nom in enumerate(impot_source.MOIS):
            self.grille.columnconfigure(m + 3, weight=1, uniform="mois")
            ttk.Label(self.grille, text=nom, style="Doux.TLabel").grid(row=0, column=m + 3)
        jusqu_a, etats = impot_source.dernier_mois(tableau), chaine.Chaine()
        for i, x in enumerate(tableau["controle"]):
            r = 1 + 3 * i  # valeur fixe : trois lignes par employé
            nom = ttk.Button(self.grille, text=x["nom"], width=27, command=lambda cle=x["employe"]: self._ouvrir_employe(cle))
            nom.state(["!disabled" if x["connu"] else "disabled"])
            nom.grid(row=r, column=0, rowspan=2, sticky="w")
            egal = self._couleur_egal(x["employe"], tableau["annee"], etats)
            self.noms[x["employe"]] = nom
            ttk.Label(self.grille, text="Salaire", style="Doux.TLabel").grid(row=r, column=1, sticky="w", padx=(8, 8))
            ttk.Label(self.grille, text="Contrôle", style="Doux.TLabel").grid(row=r + 1, column=1, sticky="w", padx=(8, 8))
            total = impot_source.somme([*x["impot"], *x["impot_primes"]])
            ttk.Label(self.grille, text=onglet_etapes.lisible(total), font=("Segoe UI", 9, "bold")).grid(row=r, column=2, sticky="e", padx=(0, 10))
            for m, etat in enumerate(impot_source.etats(x, jusqu_a)):
                montant = x["impot"][m] + x["impot_primes"][m]
                ttk.Label(self.grille, text=onglet_etapes.lisible(montant) if montant else "", font=("Segoe UI", 9)).grid(row=r, column=m + 3, padx=2)
                case = self._carre(self.grille, egal if etat == impot_source.EGAL else COULEURS[etat])
                case.configure(cursor="hand2")
                case.grid(row=r + 1, column=m + 3, pady=(1, 0))
                case.bind("<Button-1>", lambda _e, cle=x["employe"]: self.ouvrir_detail(cle))
                self.cases[x["employe"], m + 1] = case
            ttk.Frame(self.grille, height=14).grid(row=r + 2, column=0)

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
            texte += (" Rien n'est vert, car sa page n'est pas encore vérifiée : clique sur « Ouvrir ses contrats », contrôle-la, "
                      "puis vérifie-la.")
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
        self.f.montrer_onglet("employes")
        self.f.employes.ouvrir(employe or self.employe, self._annee())

    def _ouvrir_tableau(self) -> None:
        annee = self._annee()
        self.f._ouvrir(impot_source.chemin(annee) if annee and self.f.dossier else None)


def construire(parent, fenetre) -> OngletImpotSource:
    return OngletImpotSource(parent, fenetre)
