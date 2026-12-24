"""Onglet « Données de l'employé » : douze petits carrés par employé, puis la page d'un employé pour une année (données et PDF du contrat)."""

from __future__ import annotations

import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import StringVar, filedialog, messagebox, simpledialog, ttk

from .affichage import px
from . import apercu_pdf, bandeau_verification, chaine, employes, installation, onglet_etapes, tableaux, verification
from .bandeau_verification import GRIS, ROUGE

TITRE = "Données de l'employé"
ORANGE, ORANGE_TEXTE, BLEU = "#f59e0b", "#b35900", "#8fb4f0"
COULEURS = {employes.ABSENT: "#c3c7ce", employes.COMPLET: BLEU, employes.CHANGEMENT: ORANGE, employes.A_VENIR: "#ffffff"}
LEGENDE = [(employes.ABSENT, "pas dans la société"), (employes.COMPLET, "a travaillé tout ce qui était prévu, vert quand tu as vérifié sa page"),
           (employes.CHANGEMENT, "changement ce mois-là"), (employes.A_VENIR, "à venir")]
AIDE = "Clique sur un employé pour ouvrir sa page, ou sur + pour ajouter un contrat ou une modification dans l'année choisie."
LARGEURS = {"date": 11, "mois": 9, "chf": 13, "taux": 8, "texte": 17}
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
        self.employe, self.annee = "", date.today().year   # l'employé ouvert ; vide : la liste
        self.donnees: dict | None = None
        self.enregistre: dict[str, list[dict]] = {}
        self.saisie: dict[str, list[dict]] = {}            # {section: [{champ: texte, « document »: PDF}]} : ce qui est à l'écran
        self.verrouillee, self.contrat = False, 0          # contrat : la ligne dont le PDF est montré
        self.carres: dict[tuple[str, int], tk.Label] = {}
        self.plus: dict[str, ttk.Button] = {}

        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 8))
        self.btn_retour = ttk.Button(haut, text="←  Tous les employés", command=self.fermer)
        self.lbl_annee = ttk.Label(haut, text="Année")
        self.lbl_annee.pack(side="left")
        self.choix = ttk.Combobox(haut, state="readonly", width=7)
        self.choix.pack(side="left", padx=(6, 12))
        self.choix.bind("<<ComboboxSelected>>", lambda _e: self._changer_annee())
        self.lbl_titre = ttk.Label(haut, style="Chemin.TLabel", text="")
        self.lbl_titre.pack(side="left")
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
        self.carres, self.plus = {}, {}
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
            lignes.append((contenu is None, donnees["nom"].lower(), e, donnees["nom"], contenu))
        for r, (*_ordre, e, nom, contenu) in enumerate(sorted(lignes, key=lambda x: x[:2]), r + 1):   # sans contrat cette année : à la fin
            self._ligne(r, e, nom, contenu, etats)
        self.lbl_vide.configure(text="" if r else "Aucun employé pour l'instant. Clique sur « + Nouvel employé… ».")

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
        ttk.Label(self.grille, text=texte, foreground=couleur, font=tableaux.NORMAL).grid(row=r, column=14, sticky="w")

    def _nouvel_employe(self) -> None:
        nom = simpledialog.askstring(TITRE, "Nom de l'employé, écrit comme dans le tableau de l'impôt à la source :", parent=self.f.tk)
        if not nom:
            return
        try:
            employe = employes.creer(nom)
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return
        self._ajouter_depuis_la_liste(employe)

    def _ajouter_depuis_la_liste(self, employe: str) -> None:
        self.ouvrir(employe)
        if not self.verrouillee:
            self._ajouter("contrats")

    # ------------------------------------------------------------ la page d'un employé

    def _construire_page(self, parent) -> None:
        self.page_detail = ttk.Frame(parent)
        self.bandeau = bandeau_verification.Bandeau(self.page_detail, self.f, bandeau_verification.Page(
            relire=self._relire, valeurs=employes.valeurs, actualiser=lambda: self._charger(garder_saisie=self._modifie()),
            exporter=employes.exporter, cause="Les données de l'employé ont changé"))
        bas = ttk.Frame(self.page_detail)
        bas.pack(side="bottom", fill="x")
        self.lbl_changements = ttk.Label(bas, text="", foreground=ORANGE_TEXTE, justify="left")
        self.lbl_changements.pack(fill="x", anchor="w", pady=(4, 2))
        self.f._texte_souple(self.lbl_changements)
        self.arbre = onglet_etapes.tableau(bas, 4)
        onglet_etapes.colonnes(self.arbre, [("À payer", "texte"), *((m, "chf") for m in employes.MOIS), ("Année", "chf")], etroites=True)
        corps = ttk.Frame(self.page_detail)
        corps.pack(fill="both", expand=True)
        corps.columnconfigure(0, weight=3, uniform="corps")
        corps.columnconfigure(1, weight=2, uniform="corps")
        corps.rowconfigure(0, weight=1)
        gauche, droite = ttk.Frame(corps), ttk.Frame(corps)
        gauche.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        droite.grid(row=0, column=1, sticky="nsew")

        actions = ttk.Frame(gauche)
        actions.pack(side="bottom", fill="x", pady=(6, 0))
        self.btn_enregistrer = ttk.Button(actions, text="Enregistrer", style="Grand.TButton", command=self._enregistrer)
        self.btn_enregistrer.pack(side="left")
        self.lbl_etat = ttk.Label(actions, text="", wraplength=px(400), justify="left")
        self.lbl_etat.pack(side="left", padx=(10, 0))
        self.btn_retirer = ttk.Button(actions, text="Retirer l'employé…", command=self._retirer_employe)
        self.btn_retirer.pack(side="right")
        zone = ttk.Frame(gauche)
        zone.pack(fill="both", expand=True)
        self.cases = ttk.Frame(self.f._page_defilante(zone))
        self.cases.pack(anchor="nw")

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

    def _afficher(self) -> None:
        """Après un changement d'année fait par un autre onglet (Chaîne, Impôt à la source)."""
        self._changer_annee()

    def _changer_annee(self) -> None:
        if not self._quitter():
            self.choix.set(str(self.annee))
            return
        self.annee = int(self.choix.get())
        if self.employe:
            self.contrat = 0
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
        self.employe, self.annee, self.contrat = employe, annee or self.annee, 0
        if str(self.annee) not in self.choix.cget("values"):
            self.choix.configure(values=sorted({*map(str, self.choix.cget("values")), str(self.annee)}))
        self.choix.set(str(self.annee))
        self.page_liste.pack_forget()
        self.btn_nouveau.pack_forget()
        self.btn_retour.pack(side="left", padx=(0, 12), before=self.lbl_annee)
        self.page_detail.pack(fill="both", expand=True)
        self._charger()

    def fermer(self) -> None:
        if not self._quitter():
            return
        self.employe, self.donnees, self.saisie, self.enregistre = "", None, {}, {}
        self.lbl_titre.configure(text="")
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
        self.lbl_titre.configure(text=nom)
        self.contenu = self.bandeau.montrer(employes.page(self.employe, self.annee), employes.titre(nom, self.annee), actuel, erreur)
        etat = self.bandeau.etat
        self.verrouillee = etat.verrouillee or bool(erreur)   # un fichier illisible ne doit pas être remplacé
        if etat.verifiee and etat.intacte:
            lignes = {s: self.contenu[s] for s in employes.SECTIONS}
        else:
            lignes = employes.lignes_de(self.donnees, self.annee) if self.donnees else {s: [] for s in employes.SECTIONS}
        self.enregistre = self._en_textes(lignes)
        if self.verrouillee or not garder_saisie:
            self.saisie = self._en_textes(lignes)
            self.contrat = max(0, len(self.saisie["contrats"]) - 1)
        self._montrer_a_payer()
        self._montrer_cases()
        if erreur:
            self.lbl_etat.configure(text=erreur, foreground=ROUGE)

    @staticmethod
    def _en_textes(lignes: dict) -> dict:
        return {s: [{**{c.champ: employes.en_texte(x[c.champ], c.genre) for c in section.colonnes},
                     **({"document": x.get("document")} if s == "contrats" else {})} for x in lignes[s]]
                for s, section in employes.SECTIONS.items()}

    def _montrer_a_payer(self) -> None:
        self.arbre.delete(*self.arbre.get_children())
        c = self.contenu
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
        for w in self.cases.winfo_children():
            w.destroy()
        self.vars: dict[tuple[str, int, str], StringVar] = {}
        self.entrees: dict[tuple[str, int, str], ttk.Entry] = {}
        for s, section in employes.SECTIONS.items():
            entete = ttk.Frame(self.cases)
            entete.pack(fill="x", pady=(6, 2))
            ttk.Label(entete, text=section.titre, style="Chemin.TLabel").pack(side="left")
            if not self.verrouillee:
                ttk.Button(entete, text="+", width=3, command=lambda s=s: self._ajouter(s)).pack(side="left", padx=(8, 0))
            if not self.saisie[s]:
                ttk.Label(entete, style="Doux.TLabel", text={"impot": f"pas soumis en {self.annee}", "etat_civil": "à indiquer",
                                                             "contrats": "à ajouter"}.get(s, "aucun" if s == "enfants" else "aucune")
                          ).pack(side="left", padx=(10, 0))
                continue
            grille = ttk.Frame(self.cases)
            grille.pack(anchor="w")
            for c, colonne in enumerate(section.colonnes):
                ttk.Label(grille, text=colonne.titre, style="Doux.TLabel").grid(row=0, column=c, sticky="w", padx=(0, 6))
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
                case = ttk.Entry(grille, textvariable=v, width=LARGEURS[colonne.genre], justify="right" if colonne.genre in ("chf", "taux") else "left")
            case.grid(row=i + 1, column=c, sticky="w", padx=(0, 6), pady=2)
            if self.verrouillee:
                case.state(["disabled"])
            v.trace_add("write", lambda *_a, s=s, i=i, champ=colonne.champ, v=v: self._ecrire_case(s, i, champ, v.get()))
            self.vars[s, i, colonne.champ], self.entrees[s, i, colonne.champ] = v, case
        if s == "contrats":
            ttk.Button(grille, text="PDF joint" if ligne["document"] else "PDF…", width=9, command=lambda: self._choisir_contrat(i)
                       ).grid(row=i + 1, column=len(colonnes), padx=(0, 4))
        if not self.verrouillee:
            ttk.Button(grille, text="✕", width=2, command=lambda: self._retirer(s, i)).grid(row=i + 1, column=len(colonnes) + 1)

    def _ecrire_case(self, s: str, i: int, champ: str, texte: str) -> None:
        self.saisie[s][i][champ] = texte
        self._saisie_changee()

    def _saisie_changee(self) -> None:
        if self.verrouillee:
            texte, couleur = "Page vérifiée : révoque la vérification pour la modifier.", GRIS
        elif self._modifie():
            texte, couleur = "Pas encore enregistré.", ORANGE_TEXTE
        elif not self.saisie.get("contrats"):
            texte, couleur = f"Pas de contrat en {self.annee}. Clique sur + à côté de « Contrats et modifications ».", ORANGE_TEXTE
        else:
            texte, couleur = "Enregistré, pas encore vérifié. Contrôle avec le contrat, puis vérifie la page.", GRIS
        self.lbl_etat.configure(text=texte, foreground=couleur)
        if not self.verrouillee:   # on ne vérifie que ce qui est enregistré
            self.bandeau.btn_action.state(["!disabled" if self.contenu and not self._modifie() else "disabled"])

    def _ajouter(self, s: str) -> None:
        """Une nouvelle ligne. Une modification de contrat reprend le salaire et le taux de la ligne précédente."""
        ligne = {c.champ: "" for c in employes.SECTIONS[s].colonnes}
        if s == "contrats":
            ligne["document"] = None
            if self.saisie[s]:
                ligne.update({c: self.saisie[s][-1][c] for c in ("salaire", "taux")})
            self.contrat = len(self.saisie[s])
        self.saisie[s].append(ligne)
        self._montrer_cases()
        self.entrees[s, len(self.saisie[s]) - 1, employes.SECTIONS[s].colonnes[0].champ].focus_set()

    def _retirer(self, s: str, i: int) -> None:
        del self.saisie[s][i]
        self.contrat = max(0, min(self.contrat, len(self.saisie["contrats"]) - 1))
        self._montrer_cases()

    def _lire_cases(self) -> dict[str, list[dict]]:
        lues = {}
        for s, section in employes.SECTIONS.items():
            lues[s] = [{**{c.champ: employes.depuis_texte(x[c.champ], c, section.titre) for c in section.colonnes},
                        **({"document": x["document"]} if s == "contrats" else {})} for x in self.saisie[s]]
        return lues

    def _enregistrer(self) -> bool:
        try:
            employes.enregistrer(self.employe, self.annee, self._lire_cases())
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return False
        self._charger()
        return True

    def _relire(self) -> dict | None:
        if self._modifie():
            raise PasEnregistre("enregistre d'abord ce qui est dans les cases.")
        return employes.contenu(self.employe, employes.lire(self.employe), self.annee)

    def _retirer_employe(self) -> None:
        if not messagebox.askyesno(TITRE, f"Retirer {self.lbl_titre.cget('text')} de la liste, pour toutes les années ? "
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

    def _montrer_pdf(self) -> None:
        contrats = self.saisie["contrats"]
        ligne = contrats[self.contrat] if self.contrat < len(contrats) else None
        document = ligne["document"] if ligne else None
        self.chemin_pdf, probleme = employes.pdf(document)
        self.btn_pdf.configure(text="Changer le PDF…" if document else "Choisir le PDF…")
        self.btn_pdf.state(["!disabled" if ligne and not self.verrouillee else "disabled"])
        self.btn_ouvrir_pdf.state(["!disabled" if self.chemin_pdf else "disabled"])
        self.lbl_pdf.configure(text=f"Contrat dès le {ligne['debut'] or '…'} : {document['nom'] if document else 'pas de PDF'}" if ligne else "")
        self.apercu.montrer(self.chemin_pdf, probleme)

    def _ouvrir_pdf(self) -> None:
        if self.chemin_pdf:
            installation.ouvrir(self.chemin_pdf)


def construire(parent, fenetre) -> OngletEmployes:
    return OngletEmployes(parent, fenetre)
