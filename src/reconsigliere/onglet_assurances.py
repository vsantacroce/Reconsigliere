"""Salaires › Assurances : le tableau croisé des assurances et des années, et la page d'une assurance (taux à gauche, PDF à droite)."""

from __future__ import annotations

import copy
import tkinter as tk
from collections.abc import Callable
from datetime import date
from pathlib import Path
from tkinter import StringVar, filedialog, messagebox, simpledialog, ttk

from .affichage import px
from . import annee_choisie, apercu_pdf, assurances, bandeau_verification, chaine, installation, onglet_etapes, lpp, saisie_assurance, telecommande, verification, vue_lpp
from .bandeau_verification import GRIS, ROUGE
from .salaires import fiche, lectures

TITRE = "Assurances"
VIDE = "#98a2b3"
LARGEUR_TAUX, LARGEUR_LPP = 500, 660
AIDE = ("Clique sur une case pour ouvrir les taux et le PDF. Vert : taux vérifiés. Quand toutes les assurances d'une année sont vertes, "
        "Reconsigliere calcule les salaires nets de cette année avec ces taux.")
ERREURS = (assurances.FormatInconnu, assurances.SaisieInvalide, verification.PageVerrouillee, OSError)


class PasEnregistre(Exception):
    """Les cases à l'écran ne sont pas celles du fichier."""


class OngletAssurances:
    def __init__(self, parent, fenetre, apres: Callable[[], None]) -> None:
        self.f, self.apres = fenetre, apres      # apres : recalculer les étapes quand une page est vérifiée ou révoquée
        self.cle, self.annee = "", 0             # la page ouverte ; vide : le tableau croisé
        self.enregistre: list[dict] = []         # ce que contient le fichier, tel qu'il s'écrit dans les cases
        self.saisie: list[dict] = []             # [{des, textes: {code: texte}}] : ce qui est à l'écran
        self.depart: list[dict] = []             # les cases telles que la page les a montrées en s'ouvrant
        self.serie, self.verrouillee, self.repris = 0, False, False
        self.lu: dict | None = None
        self.boutons: dict[tuple[str, int], tk.Button] = {}
        self.vars: dict[str, StringVar] = {}
        self.exercices: list[int] = []
        self.choisie: int = fenetre.choix_annee.valeur

        self.page_tableau = ttk.Frame(parent)
        ttk.Label(self.page_tableau, style="Doux.TLabel", text=AIDE, wraplength=px(900), justify="left").pack(anchor="w", pady=(0, 10))
        self.grille = ttk.Frame(self.page_tableau)
        self.grille.pack(anchor="nw")

        self.page_detail = ttk.Frame(parent)
        haut = self.haut = ttk.Frame(self.page_detail)
        haut.pack(fill="x", pady=(0, 6))
        ttk.Button(haut, text="←  Toutes les assurances", command=self.fermer).pack(side="left")
        self.lbl_titre = ttk.Label(haut, style="Chemin.TLabel", text="")
        self.lbl_titre.pack(side="left", padx=(12, 0))
        self.bandeau = bandeau_verification.Bandeau(self.page_detail, fenetre, bandeau_verification.Page(
            relire=self._relire, valeurs=assurances.valeurs, actualiser=self._apres_verification, exporter=assurances.exporter,
            cause="Les taux enregistrés ont changé"))
        corps = ttk.Frame(self.page_detail)
        corps.pack(fill="both", expand=True)
        gauche = self.gauche = ttk.Frame(corps, width=px(LARGEUR_TAUX))
        gauche.pack(side="left", fill="y", padx=(0, 12))
        gauche.pack_propagate(False)
        droite = ttk.Frame(corps)
        droite.pack(side="left", fill="both", expand=True)
        self._construire_taux(gauche)
        self._construire_pdf(droite)
        self.page_tableau.pack(fill="both", expand=True)

    def _construire_taux(self, parent) -> None:
        bas = self.bas = ttk.Frame(self.page_detail)     # en bas des taux ; pour la LPP, en haut de la page (voir _placer_boutons)
        self.btn_enregistrer = ttk.Button(bas, text="Enregistrer les taux", style="Grand.TButton", command=self._enregistrer)
        self.btn_enregistrer.pack(side="left")
        self.btn_employe = ttk.Button(bas, text="Ajouter un employé…", command=self._ajouter_employe)
        self.lbl_etat = ttk.Label(self.page_detail, text="", justify="left")
        self.lbl_aide = ttk.Label(parent, style="Doux.TLabel", text="", wraplength=px(LARGEUR_TAUX - 20), justify="left")
        ligne = self.ligne_serie = ttk.Frame(parent)
        ligne.pack(fill="x", pady=(0, 8))
        ttk.Label(ligne, text="Valable dès").pack(side="left")
        self.choix_serie = ttk.Combobox(ligne, state="readonly", width=10)
        self.choix_serie.pack(side="left", padx=(6, 8))
        self.choix_serie.bind("<<ComboboxSelected>>", lambda _e: self._montrer_serie(self.choix_serie.current()))
        self.btn_ajouter = ttk.Button(ligne, text="+ Taux changé dès…", command=self._ajouter_serie)
        self.btn_ajouter.pack(side="left")
        self.btn_retirer = ttk.Button(ligne, text="Retirer", command=self._retirer_serie)
        self.btn_retirer.pack(side="left", padx=(6, 0))
        zone = ttk.Frame(parent)
        zone.pack(fill="both", expand=True)
        self.cases = ttk.Frame(self.f._page_defilante(zone))
        self.cases.pack(anchor="nw")
        self.zone_cases, self.lpp = zone, vue_lpp.VueLpp(self, self.cases.master)

    def _construire_pdf(self, parent) -> None:
        ligne = ttk.Frame(parent)
        ligne.pack(fill="x", pady=(0, 4))
        self.btn_pdf = ttk.Button(ligne, text="Choisir le PDF…", command=self._choisir_pdf)
        self.btn_pdf.pack(side="left")
        self.btn_ouvrir_pdf = ttk.Button(ligne, text="Ouvrir le PDF", command=self._ouvrir_pdf)
        self.btn_ouvrir_pdf.pack(side="left", padx=(6, 0))
        self.lbl_pdf = ttk.Label(ligne, style="Doux.TLabel", text="")
        self.lbl_pdf.pack(side="left", padx=(8, 0))
        self.apercu = apercu_pdf.ApercuPdf(parent)
        self.chemin_pdf: Path | None = None

    # ------------------------------------------------------------ tableau croisé

    def actualiser(self, exercices: list[int] | None = None, choisie: int | None = None) -> None:
        """`choisie` : l'année de Salaires, mise en avant dans le tableau."""
        self.choisie = choisie or self.choisie
        if exercices is not None:
            self.exercices = exercices
        if self.f.dossier is None:
            return
        self._afficher_tableau()
        if self.cle:
            self._charger(garder_saisie=self._modifie())

    def _afficher_tableau(self) -> None:
        try:
            enregistrees = assurances.annees()
        except OSError:
            enregistrees = set()
        annees = sorted({*self.exercices, *enregistrees, date.today().year, self.choisie})
        for w in self.grille.winfo_children():
            w.destroy()
        self.boutons, self.titres = {}, {}
        for c, annee in enumerate(annees, 1):
            titre = tk.Label(self.grille, text=str(annee), font=("Segoe UI", 10, "bold"), pady=3)
            if annee == self.choisie:
                titre.configure(background=annee_choisie.BLEU, foreground="#ffffff", font=("Segoe UI", 14, "bold"))
            titre.grid(row=0, column=c, padx=4, pady=(0, 6), sticky="sew")
            self.titres[annee] = titre
        for r, a in enumerate(assurances.ASSURANCES.values(), 1):
            ttk.Label(self.grille, text=a.titre).grid(row=r, column=0, sticky="w", padx=(0, 18))
            for c, annee in enumerate(annees, 1):
                texte, couleur = self._etat_de(a.cle, annee)
                b = tk.Button(self.grille, text=texte, background=couleur, activebackground=couleur, foreground="#ffffff",
                              activeforeground="#ffffff", font=("Segoe UI", 10, "bold"), relief="flat", width=16, pady=6, cursor="hand2",
                              command=lambda cle=a.cle, an=annee: self.ouvrir(cle, an))
                b.grid(row=r, column=c, padx=4, pady=4)
                self.boutons[(a.cle, annee)] = b

    @staticmethod
    def _etat_de(cle: str, annee: int) -> tuple[str, str]:
        page = assurances.page(cle, annee)
        e = verification.etat(page)
        if e.verifiee:
            return bandeau_verification.signe(page) if e.intacte else ("Copie modifiée", ROUGE)
        if cle == "lpp" and lpp.verrous(annee):   # vérifiée mois par mois, ou un mois a changé
            texte, couleur = bandeau_verification.signe(page)
            if couleur != GRIS:
                return texte, couleur
        try:
            return ("À vérifier", GRIS) if assurances.a_verifier(assurances.lire(cle, annee)) else ("À remplir", VIDE)
        except assurances.FormatInconnu:
            return "Illisible", ROUGE

    def ouvrir(self, cle: str, annee: int, employe: str = "") -> None:
        self.cle, self.annee, self.serie, self.saisie, self.enregistre = cle, annee, 0, [], []
        self.lbl_titre.configure(text=assurances.titre(cle, annee))
        self.lbl_aide.configure(text=assurances.ASSURANCES[cle].aide)
        self.btn_enregistrer.configure(text="Enregistrer les montants" if cle == "lpp" else "Enregistrer les taux")
        self.lpp.employe = employe
        self.gauche.configure(width=px(LARGEUR_LPP if cle == "lpp" else LARGEUR_TAUX))
        self._placer_boutons(cle == "lpp")
        self.page_tableau.pack_forget()
        self.page_detail.pack(fill="both", expand=True)
        self._charger()

    def _placer_boutons(self, en_haut: bool) -> None:
        """`en_haut` (LPP) : l'enregistrement est sur la ligne du titre, toute la hauteur va aux employés et aux douze mois."""
        for w in (self.bas, self.lbl_etat, self.lbl_aide, self.ligne_serie, self.btn_employe):
            w.pack_forget()
        self.btn_enregistrer.configure(style="TButton" if en_haut else "Grand.TButton")
        self.lbl_etat.configure(wraplength=0 if en_haut else px(LARGEUR_TAUX - 20))
        if en_haut:
            self.bas.pack(in_=self.haut, side="left", padx=(24, 0))
            self.lbl_etat.pack(in_=self.haut, side="left", padx=(12, 0))
            self.btn_employe.pack(side="left", padx=(8, 0))
        else:
            self.bas.pack(in_=self.gauche, side="bottom", fill="x", pady=(8, 0), before=self.zone_cases)
            self.lbl_etat.pack(in_=self.gauche, side="bottom", anchor="w", pady=(8, 0), before=self.zone_cases)
            self.lbl_aide.pack(side="bottom", anchor="w", before=self.zone_cases)
            self.ligne_serie.pack(fill="x", pady=(0, 8), before=self.zone_cases)
        self.bas.lift()
        self.lbl_etat.lift()

    def montrer_liste_lpp(self, oui: bool) -> None:
        """Dans la liste, un seul cadenas pour tous les employés ; chez un employé, seulement les siens."""
        self.bandeau.nommer("Vérifier et verrouiller tous les employés…" if oui and not self.verrouillee else "", cacher=not oui and not self.verrouillee)

    def poser_annee(self, annee: int) -> None:
        """L'assurance ouverte passe à cette année. Une saisie pas enregistrée garde la page et son année."""
        self.choisie = annee
        if self.cle and annee != self.annee and not self.saisie_en_attente():
            self.ouvrir(self.cle, annee, self.employe_montre())

    def employe_montre(self) -> str:
        """L'employé dont les douze mois sont affichés."""
        return self.lpp.employe if self.cle == "lpp" else ""

    def lieu(self) -> tuple:
        """Ce que montre la page, pour y revenir avec la souris : (assurance, année, et l'employé ouvert), ou vide pour le tableau."""
        return (self.cle, self.annee, *filter(None, [self.employe_montre()])) if self.cle else ()

    def laisser(self, lieu: tuple) -> bool:
        """Avant d'aller à `lieu` : demande s'il faut quitter des cases pas enregistrées. Faux : V veut rester."""
        if lieu[:2] == self.lieu()[:2]:   # de la liste LPP à un employé, la saisie reste
            return True
        if not self._quitter():
            return False
        self.saisie = self.enregistre
        return True

    def aller(self, lieu: tuple) -> None:
        if lieu == self.lieu():
            return
        if lieu and lieu[:2] == self.lieu()[:2]:
            self.lpp.ouvrir("".join(lieu[2:]))
            return
        if self.cle:
            self.fermer()
        if lieu:
            self.ouvrir(*lieu)

    def _quitter(self, question: str = "Quitter quand même la page ?") -> bool:
        return not self.saisie_en_attente() or messagebox.askyesno(TITRE, f"Ce qui est dans les cases n'est pas enregistré. {question}", parent=self.f.tk)

    def fermer(self) -> None:
        if not self._quitter():
            return
        self.cle, self.saisie, self.enregistre = "", [], []
        self.page_detail.pack_forget()
        self.page_tableau.pack(fill="both", expand=True)
        self._afficher_tableau()

    # ------------------------------------------------------------ page d'une assurance

    @property
    def unite(self) -> str:
        return assurances.ASSURANCES[self.cle].unite

    def _unite_de(self, code: str) -> str:
        return saisie_assurance.unite(self.cle, code)

    def _en_textes(self, periodes: list[dict]) -> list[dict]:
        return [{"des": p["des"], "textes": {c: saisie_assurance.en_texte(v, self._unite_de(c)) for c, v in p["valeurs"].items()}} for p in periodes]

    def _modifie(self) -> bool:
        return bool(self.cle) and not self.verrouillee and not self._pareil(self.enregistre)

    def _pareil(self, autre: list[dict]) -> bool:
        return lpp.pareilles(self.saisie, autre) if self.cle == "lpp" else self.saisie == autre

    def saisie_en_attente(self) -> bool:
        """V a écrit dans les cases. Une proposition reprise du classeur de paie n'est pas une saisie."""
        return self._modifie() and not self._pareil(self.depart)

    def _charger(self, garder_saisie: bool = False) -> None:
        """Relit la page. `garder_saisie` : ce qui est dans les cases n'est pas remplacé."""
        erreur, self.lu = "", None
        try:
            self.lu = assurances.lire(self.cle, self.annee)
        except assurances.FormatInconnu as e:
            erreur = str(e)
        montre = self.bandeau.montrer(assurances.page(self.cle, self.annee), assurances.titre(self.cle, self.annee),
                                      assurances.a_verifier(self.lu), erreur)
        self.bandeau.nommer("")
        etat = self.bandeau.etat
        self.verrouillee = etat.verrouillee or bool(erreur)   # un fichier illisible ne doit pas être remplacé
        contenu = montre if etat.verifiee and etat.intacte else self.lu
        self.enregistre = self._en_textes(contenu["periodes"]) if contenu else []
        if self.verrouillee or not garder_saisie:
            self.saisie = [{"des": p["des"], "textes": dict(p["textes"])} for p in self.enregistre] or self._en_textes(self._proposition())
            self.depart = copy.deepcopy(self.saisie)
        self._montrer_serie(min(self.serie, len(self.saisie) - 1))
        self._montrer_pdf(contenu)
        self._montrer_avancement()
        if erreur:
            self.lbl_etat.configure(text=erreur, foreground=ROUGE)

    def _montrer_avancement(self) -> None:
        """LPP : le badge compte les mois verrouillés, employé par employé."""
        faits, total, _change = lpp.avancement(self.annee) if self.cle == "lpp" and not self.verrouillee else (0, 0, False)
        if faits:
            etat = chaine.Chaine().etat_page(assurances.page("lpp", self.annee))
            bandeau_verification.poser_badge(self.bandeau.badge, *bandeau_verification.badge_ensemble(etat, f"{faits} mois verrouillé{'s' if faits > 1 else ''} sur {total}"))
            if faits == total:
                self.bandeau.bloquer("Chaque mois est déjà verrouillé.")

    def _proposition(self) -> list[dict]:
        lecture = lectures.derniere(self.annee)
        noms: list[str] = []
        if lecture is None and self.cle == "lpp":
            try:
                trouvee = fiche.lire(self.annee) or fiche.lire(self.annee - 1)
                noms = [d["employe"] for d in trouvee["du"]] if trouvee else []
            except Exception:  # noqa: BLE001 - fiche ouverte ou abîmée : les employés s'ajoutent à la main
                noms = []
        self.repris = lecture is not None
        return assurances.proposer(self.cle, self.annee, lecture, noms)

    def _montrer_serie(self, i: int) -> None:
        self.serie = i
        self.choix_serie.configure(values=[assurances.MOIS[p["des"] - 1] for p in self.saisie])
        self.choix_serie.current(i)
        for w in self.cases.winfo_children():
            w.destroy()
        self.vars, self.totaux, self.entrees, self.entourees = {}, [], {}, []
        self.lpp.cacher()
        self.cases.pack_forget()
        if self.cle != "lpp":
            self.cases.pack(anchor="nw")
        else:
            self.lpp.montrer()
            self.btn_enregistrer.state(["disabled" if self.verrouillee else "!disabled"])
            for b in (self.btn_employe, self.btn_pdf):
                b.state(["disabled" if self.verrouillee else "!disabled"])
            self._saisie_changee()
            return
        textes = self.saisie[i]["textes"]
        for c, t in enumerate(["", f"Employé, {self.unite}", f"Employeur, {self.unite}", f"Total, {self.unite}"]):
            ttk.Label(self.cases, text=t, style="Doux.TLabel").grid(row=0, column=c, sticky="e", padx=(0, 8), pady=(0, 4))
        lignes = assurances.lignes(self.cle, [{"valeurs": p["textes"]} for p in self.saisie])
        r = 0
        for r, (libelle, *codes) in enumerate(lignes, 1):
            ttk.Label(self.cases, text=libelle, wraplength=px(165), justify="left").grid(row=r, column=0, sticky="w", padx=(0, 8), pady=3)
            for c, code in enumerate(codes, 1):
                if code:
                    self._case(code, textes, r, c)
            total = ttk.Label(self.cases, text="")
            total.grid(row=r, column=3, sticky="e", padx=(0, 8))
            self.totaux.append((total, [c for c in codes if c]))
            if self.cle == "lpp" and not self.verrouillee:
                ttk.Button(self.cases, text="✕", width=2, command=lambda n=libelle: self._retirer_employe(n)).grid(row=r, column=4)
        if len(lignes) > 1:
            r += 1
            ttk.Label(self.cases, text="Total", style="Chemin.TLabel").grid(row=r, column=0, sticky="w", pady=(6, 3))
            for c, choisis in enumerate([[x[1] for x in lignes if x[1]], [x[2] for x in lignes if x[2]],
                                        [y for x in lignes for y in x[1:] if y]], 1):
                etiquette = ttk.Label(self.cases, text="", style="Chemin.TLabel")
                etiquette.grid(row=r, column=c, sticky="e", padx=(0, 8))
                self.totaux.append((etiquette, choisis))
        for libelle, code in assurances.ASSURANCES[self.cle].limites:
            r += 1
            ttk.Label(self.cases, text=libelle, wraplength=px(255), justify="left").grid(row=r, column=0, columnspan=2, sticky="w", pady=(10, 3))
            self._case(code, textes, r, 2)
        libre = "!disabled" if not self.verrouillee else "disabled"
        for b in (self.btn_ajouter, self.btn_enregistrer, self.btn_employe, self.btn_pdf):
            b.state([libre])
        self.btn_retirer.state(["!disabled" if not self.verrouillee and self.saisie[i]["des"] != 1 else "disabled"])
        self._saisie_changee()

    def _case(self, code: str, textes: dict, r: int, c: int) -> None:
        v = StringVar(master=self.f.tk, value=textes.get(code, ""))
        entree = ttk.Entry(self.cases, textvariable=v, width=11, justify="right")
        entree.grid(row=r, column=c, sticky="e", padx=(0, 8), pady=3)
        if self.verrouillee:
            entree.state(["disabled"])
        v.trace_add("write", lambda *_a: self._ecrire_case(code, v.get()))
        self.vars[code], self.entrees[code] = v, entree

    def _ecrire_case(self, code: str, texte: str) -> None:
        self.saisie[self.serie]["textes"][code] = texte
        self._saisie_changee()

    def _saisie_changee(self) -> None:
        textes = self.saisie[self.serie]["textes"]
        for etiquette, codes in self.totaux:
            try:
                montants = [assurances.nombre(textes.get(c, ""), self.unite) for c in codes]
                texte = "" if None in montants else saisie_assurance.en_texte(round(sum(montants), 4), self.unite)
            except assurances.SaisieInvalide:
                texte = ""
            etiquette.configure(text=texte)
        if self.verrouillee:
            texte, couleur = "Page vérifiée : déverrouille la page pour changer les taux ou le PDF.", GRIS
        elif self._modifie():
            texte = ("Pas encore enregistré." if self.enregistre else
                     "Repris de ton classeur de paie : contrôle avec le PDF, puis enregistre." if self.repris else
                     "Remplis les cases d'après le PDF, puis enregistre.")
            couleur = "#b35900"
        else:
            vides = (lpp.manquants(self.lu) if self.cle == "lpp" else assurances.manquants(self.lu)) if self.lu else []
            texte = f"Il manque : {', '.join(vides[:4])}{'…' if len(vides) > 4 else ''}. Écris 0 s'il n'y a rien à payer." if vides else "Enregistré."
            couleur = "#b35900" if vides else "#1d4ed8"
        self.lbl_etat.configure(text=texte, foreground=couleur)
        if not self.verrouillee:   # on ne vérifie que ce qui est enregistré
            self.bandeau.bloquer("Clique d'abord sur « Enregistrer », en bas." if self._modifie() else
                                 "" if assurances.a_verifier(self.lu) else "Remplis d'abord toutes les cases.")

    def _relire(self) -> dict | None:
        if self._modifie():
            raise PasEnregistre("enregistre d'abord ce qui est dans les cases.")
        return assurances.a_verifier(assurances.lire(self.cle, self.annee))

    def _apres_verification(self) -> None:
        self._charger(garder_saisie=self._modifie())
        self.apres()

    # ------------------------------------------------------------ boutons

    def _en_periodes(self, saisie: list[dict]) -> list[dict]:
        return [{"des": p["des"], "valeurs": {c: assurances.nombre(t, self._unite_de(c)) for c, t in p["textes"].items()}} for p in saisie]

    def modifier(self, changements: list[dict]) -> tuple[list[dict], dict]:
        """Ce que Claude écrit à la demande de V, puis « Enregistrer ». Tout, ou rien si une seule case est refusée.
        Rend ce qui a changé, et de quoi l'annuler : {avant, apres} pour chaque assurance touchée."""
        self._charger()
        saisie, pdf, faits = saisie_assurance.appliquer(self.cle, self.saisie, changements)
        source = telecommande.fichier(pdf) if pdf else None
        if source:
            assurances.lire_pdf(source)   # contrôlé avant d'écrire quoi que ce soit
        avant, taux = assurances.brutes(self.annee), any(x["faire"] != "pdf" for x in changements)
        if taux and not self.enregistre and (n := sum(bool(t) for p in self.saisie for t in p["textes"].values())):
            faits.noter("Repris du classeur de paie", "", f"{n} valeur{'s' if n > 1 else ''}")
        if taux:
            assurances.enregistrer(self.cle, self.annee, self._en_periodes(saisie))
        if source:
            ancien = ((avant[self.cle] or {}).get("document") or {}).get("nom", "")
            autres = assurances.garder_pdf(self.cle, self.annee, source)
            faits.noter("PDF", ancien, source.name + (f", aussi pour {', '.join(autres)}" if autres else ""))
        apres = assurances.brutes(self.annee)
        self._charger()
        if faits.cases:
            des = faits.cases[0][0]
            if self.cle == "lpp":   # ouvrir l'employé touché ; ses cases sont rangées par mois
                self.lpp.ouvrir(faits.cases[0][1].rsplit("|", 1)[0])
                self.entourees = [x for d, c in faits.cases if (x := f"{d}|{c}") in self.lpp.entrees]
                self.entrees = self.lpp.entrees
                for x in self.entourees:
                    onglet_etapes.entourer(self.entrees[x])
        if faits.cases and self.cle != "lpp":
            self._montrer_serie(next(i for i, p in enumerate(self.saisie) if p["des"] == des))
            self.entourees = [c for d, c in faits.cases if d == des and c in self.entrees]
            for c in self.entourees:
                onglet_etapes.entourer(self.entrees[c])
        touchees = [c for c in avant if avant[c] != apres[c]]
        return faits.notes, {"avant": {c: avant[c] for c in touchees}, "apres": {c: apres[c] for c in touchees}}

    def montrer_entourees(self) -> None:
        if self.entourees:
            onglet_etapes.faire_voir(self.entrees[self.entourees[0]], self.cases.master)

    def _enregistrer(self) -> bool:
        try:
            assurances.enregistrer(self.cle, self.annee, self._en_periodes(self.saisie))
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return False
        self._charger()
        return True

    def _ajouter_serie(self) -> None:
        mois = simpledialog.askinteger(TITRE, "À partir de quel mois les montants changent-ils ?\n(2 = février … 12 = décembre)",
                                       parent=self.f.tk, minvalue=2, maxvalue=12)
        if mois is None:
            return
        if any(p["des"] == mois for p in self.saisie):
            messagebox.showinfo(TITRE, f"Il y a déjà une série dès {assurances.MOIS[mois - 1]}.", parent=self.f.tk)
            return
        nouvelle = saisie_assurance.ajouter_serie(self.saisie, mois)
        self._montrer_serie(self.saisie.index(nouvelle))

    def _retirer_serie(self) -> None:
        del self.saisie[self.serie]
        self._montrer_serie(self.serie - 1)

    def _ajouter_employe(self) -> None:
        nom = simpledialog.askstring(TITRE, "Nom de l'employé, écrit comme dans le classeur de paie :", parent=self.f.tk)
        nom = " ".join((nom or "").replace("|", " ").split())
        if not nom or assurances.codes_lpp(nom)[0] in self.saisie[0]["textes"]:
            return
        for p in self.saisie:
            p["textes"].update({c: "" for c in assurances.codes_lpp(nom)})
        self._montrer_serie(self.serie)

    def _retirer_employe(self, nom: str) -> None:
        for p in self.saisie:
            for c in assurances.codes_lpp(nom):
                p["textes"].pop(c, None)
        self._montrer_serie(self.serie)

    def _choisir_pdf(self) -> None:
        choisi = filedialog.askopenfilename(parent=self.f.tk, title="PDF de la caisse ou de l'assurance", filetypes=[("PDF", "*.pdf")])
        if not choisi:
            return
        try:
            autres = assurances.garder_pdf(self.cle, self.annee, Path(choisi))
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return
        self._charger(garder_saisie=self._modifie())
        if autres:
            messagebox.showinfo(TITRE, f"Ce PDF a aussi été ajouté à : {', '.join(autres)}.", parent=self.f.tk)

    def _montrer_pdf(self, contenu: dict | None) -> None:
        self.chemin_pdf, probleme = assurances.pdf(contenu)
        document = (contenu or {}).get("document")
        self.btn_pdf.configure(text="Changer le PDF…" if document else "Choisir le PDF…")
        self.btn_ouvrir_pdf.state(["!disabled" if self.chemin_pdf else "disabled"])
        self.lbl_pdf.configure(text=document["nom"] if document else "")
        self.apercu.montrer(self.chemin_pdf, probleme)

    def _ouvrir_pdf(self) -> None:
        if self.chemin_pdf:
            installation.ouvrir(self.chemin_pdf)


def construire(parent, fenetre, apres: Callable[[], None]) -> OngletAssurances:
    return OngletAssurances(parent, fenetre, apres)
