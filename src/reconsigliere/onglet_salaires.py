"""Onglet « Salaires » : les pages dans l'ordre du travail, les points à vérifier, les changements lus, l'Excel de la fiduciaire.

« Lire les documents » lit le classeur de paie, met la fiche à jour et garde la lecture. Tout ce qui est affiché vient de la dernière
lecture et de la fiche, sauf une page vérifiée, qui montre sa copie.
"""

from __future__ import annotations

import shutil
from datetime import date, datetime
from pathlib import Path
from tkinter import StringVar, filedialog, messagebox, ttk

from .affichage import px
from . import (annee_choisie, bandeau_verification, chaine, config, contrats, copies, employes, installation, ligne_chaine, onglet_assurances, onglet_bruts,
               onglet_etapes, onglet_fiches, onglet_impot_source, salaires, tableaux)
from .salaires import bruts, copie, etapes, fiche, lectures, reconciliation

TITRE = "Salaires"
ERREURS = (salaires.ClasseurAbsent, salaires.FormatInconnu, salaires.FichierOuvert, salaires.PageVerrouillee)
ASSURANCES, IMPOT = "assurances", "impot_source"   # deux pages avec leurs propres années et leur propre badge
# Ordre voulu par V : ce qui sert au salaire sur la première ligne, le calcul et la réconciliation en dessous.
PAGES = [(cle, {ASSURANCES: "2. Assurances", IMPOT: "3. Impôt à la source"}.get(cle) or copie.TITRES[cle]) for cle in (
    "employes", ASSURANCES, IMPOT, "paye", "calcul", "reconciliation", "points", "historique", "fiduciaire")]
PAGES_PAR_LIGNE = 5
EXCEL = "Excel de paie"   # la page n'a rien pour cette ligne : le chiffre vient du classeur
SOURCES = {"calcul": "Ouvrir le classeur de paie", "reconciliation": "Ouvrir l'Excel des étapes"}
AIDE = ("Dépose ton classeur de paie (forme du classeur 2025) dans entrees › 08_salaires, puis clique sur "
        "« Lire les documents ».")
COLONNES = [("employe", "Employé", 220), ("du", "Dû", 110), ("paye", "Payé dans l'année", 120),
            ("reporte", "Reporté", 125), ("paye_suivant", "Payé l'année suivante", 145), ("ecart", "Écart", 95)]
COLONNES_RESTES = [("employe", "Employé", 230), ("reporte", "Reporté", 140),
                   ("selon", "Selon ton classeur (FRAIS)", 170), ("paye", "Payé", 125),
                   ("ecart", "Écart", 95)]
VUE_VIDE = {"message": " ", "source": "", "colonnes": [("Employé", "texte")], "colonnes_detail": [], "lignes": [], "detail": {}}


def _chf(x) -> str:
    return f"{x:,.2f}".replace(",", "'") if isinstance(x, (int, float)) else ""


class OngletSalaires:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        self.actuels: dict[str, dict] = {}    # ce que donnent les fichiers, par page
        self.affiches: dict[str, dict] = {}   # ce que montre l'onglet : la copie d'une page vérifiée, sinon les fichiers
        self.du_classeur: dict[str, list] = {}   # bruts du classeur de paie, pour comparer
        self.erreur = ""
        self.connues: list[int] = []          # les années qui ont des documents ou des contrats

        s1 = fenetre._section(parent, "Année et documents")
        ligne = ttk.Frame(s1)
        ligne.pack(fill="x")
        ttk.Label(ligne, text="Année").pack(side="left")
        self.v_annee = StringVar(value=str(fenetre.choix_annee.valeur))   # la même pour toutes les pages, Impôt à la source compris
        self.annee_lue: int | None = None   # l'année des chiffres gardés dans `actuels` et `affiches`
        self.choix = ttk.Combobox(ligne, state="readonly", width=7, textvariable=self.v_annee)
        self.choix.pack(side="left", padx=(6, 12))
        self.choix.bind("<<ComboboxSelected>>", lambda _e: self._afficher())
        ttk.Button(ligne, text="Lire les documents", command=self._lire).pack(side="left")
        ttk.Button(ligne, text="Exporter les étapes en Excel", command=self._exporter_etapes).pack(side="left", padx=(8, 0))
        ttk.Button(ligne, text="Ouvrir le dossier",
                   command=lambda: fenetre._ouvrir(config.DOSSIER_SALAIRES if fenetre.dossier else None)
                   ).pack(side="left", padx=(8, 0))
        self.lbl_lecture = ttk.Label(s1, style="Doux.TLabel", wraplength=px(840), justify="left", text=AIDE)
        self.lbl_lecture.pack(anchor="w", pady=(6, 0))

        self.pages: dict[str, ttk.Frame] = {}
        self.v_page = StringVar(value="reconciliation")
        self.section_annee, self.barre = s1, ttk.Frame(parent)
        barre = self.barre
        barre.pack(fill="x", pady=(0, 8))
        self.bandeau = bandeau_verification.Bandeau(parent, fenetre, bandeau_verification.Page(
            relire=self._relire, valeurs=copie.valeurs, actualiser=self._afficher,
            exporter=lambda evenement: copie.exporter(self.v_page.get(), self._annee(), evenement),
            cause="Les documents ont changé"))
        self.zone = ttk.Frame(parent)
        self.zone.pack(fill="both", expand=True)
        for i, (cle, titre) in enumerate(PAGES):
            ttk.Radiobutton(barre, text=titre, value=cle, variable=self.v_page, style="Onglet.TRadiobutton",
                            command=self._montrer).grid(row=i // PAGES_PAR_LIGNE, column=i % PAGES_PAR_LIGNE, sticky="nsew",
                                                        padx=(0, 4), pady=(0, 4))
            self.pages[cle] = ttk.Frame(self.zone)
        for c in range(PAGES_PAR_LIGNE):
            barre.columnconfigure(c, weight=1, uniform="etapes")

        self.bruts = onglet_bruts.VueBruts(self.pages["employes"], fenetre)
        parents = {cle: self.pages[cle] for cle in ("paye", "calcul")}
        parents["reconciliation"] = fenetre._page_defilante(self.pages["reconciliation"])
        self.lbl_total = ttk.Label(parents["reconciliation"], style="Chemin.TLabel", text="", wraplength=px(880), justify="left")
        self.lbl_total.pack(anchor="w", pady=(0, 6))
        self.etapes = {}
        for cle, parent_etape in parents.items():
            cadre = ttk.Frame(parent_etape)
            cadre.pack(fill="both", expand=True, pady=(0, 10))
            ouvrir = lambda c=cle: self._ouvrir_source(c)  # noqa: E731
            self.etapes[cle] = (onglet_fiches.VueFiches(cadre, ouvrir, installation.ouvrir, self._ouvrir_fiche, self._sortir_paye) if cle == "paye" else
                                onglet_etapes.VueEtape(cadre, ouvrir, SOURCES[cle]))
        cadre = fenetre._section(parents["reconciliation"], "Frais, années précédentes, bonus et organismes", extensible=True)
        self.arbre_autres = onglet_etapes.tableau(cadre, 14)
        onglet_etapes.colonnes(self.arbre_autres, [("Rubrique", "texte"), ("Dû", "chf"), ("Payé", "chf"), ("Écart", "chf"),
                                                   ("État", "texte")])
        self.arbre_points = onglet_etapes.tableau(self.pages["points"], 20)
        onglet_etapes.colonnes(self.arbre_points, [("Employé", "texte"), ("Point", "texte")], largeurs={0: 200, 1: 1300})
        self.arbre_points.bind("<<TreeviewSelect>>", lambda _e: self._lire_point())
        self.lbl_point = ttk.Label(self.pages["points"], text="Clique sur un point pour le lire en entier.", wraplength=px(960),
                                   justify="left")
        self.lbl_point.pack(anchor="w", pady=(6, 0), before=self.arbre_points.master)
        self.lbl_historique = ttk.Label(self.pages["historique"], style="Doux.TLabel", text="")
        self.lbl_historique.pack(anchor="w", pady=(0, 6))
        self.arbre_historique = onglet_etapes.tableau(self.pages["historique"], 20)
        onglet_etapes.colonnes(self.arbre_historique, [("Employé", "texte"), ("Lu le", "date"), ("Onglet", "texte"),
                                                       ("Rubrique", "texte"), ("Mois", "date"), ("Avant", "chf"),
                                                       ("Après", "chf")])
        self._construire_fiduciaire(self.pages["fiduciaire"], fenetre)
        self.assurances = onglet_assurances.construire(self.pages[ASSURANCES], fenetre, self._afficher)
        self.impot_source = onglet_impot_source.construire(self.pages[IMPOT], fenetre, self.v_annee)
        self._montrer()

    def _construire_fiduciaire(self, parent, fenetre) -> None:
        s2 = fenetre._section(parent, "Excel pour la fiduciaire")
        ttk.Button(s2, text="Générer", style="Grand.TButton", command=self._generer).pack(side="left")
        ttk.Button(s2, text="Ouvrir", command=self._ouvrir_resultat).pack(side="left", padx=(8, 0))
        ttk.Button(s2, text="Enregistrer sous…", command=self._enregistrer_sous).pack(side="left", padx=(8, 0))
        ttk.Button(s2, text="Ouvrir la fiche", command=self._ouvrir_fiche).pack(side="left", padx=(8, 0))
        self.lbl_resultat = ttk.Label(s2, style="Doux.TLabel", text="", wraplength=px(360), justify="left")
        self.lbl_resultat.pack(side="left", padx=(12, 0))

        self.lbl_resume = ttk.Label(parent, style="Chemin.TLabel", text="", wraplength=px(880), justify="left")
        self.lbl_resume.pack(anchor="w", pady=(0, 6))
        self.cadre_synthese = fenetre._section(parent, "Synthèse de l'année", extensible=True)
        self.arbre = self._tableau(self.cadre_synthese, COLONNES, 11)
        self.cadre_restes = fenetre._section(parent, "Restes de l'année précédente")
        self.arbre_restes = self._tableau(self.cadre_restes, COLONNES_RESTES, 5)

    def _tableau(self, parent, colonnes, hauteur: int) -> ttk.Treeview:
        cadre = ttk.Frame(parent)
        cadre.pack(fill="both", expand=True)
        t = ttk.Treeview(cadre, columns=[c for c, _, _ in colonnes], show="headings", height=hauteur)
        for cle, titre, largeur in colonnes:
            t.heading(cle, text=titre)
            t.column(cle, width=px(largeur), anchor="w" if cle == "employe" else "e", stretch=False)
        t.tag_configure("ecart", foreground="#b35900")
        t.tag_configure("total", font=tableaux.GRAS)
        vy = ttk.Scrollbar(cadre, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=vy.set)
        t.grid(row=0, column=0, sticky="nsew")
        vy.grid(row=0, column=1, sticky="ns")
        cadre.rowconfigure(0, weight=1)
        cadre.columnconfigure(0, weight=1)
        tableaux.regler(t)
        return t

    # ------------------------------------------------------------ données

    def _annee(self) -> int | None:
        v = self.choix.get()
        return int(v) if v.isdigit() else None

    def annee_montree(self) -> int | None:
        """L'année de la page affichée ; une assurance ouverte a la sienne, prise dans le tableau."""
        return self.assurances.annee if self.v_page.get() == ASSURANCES and self.assurances.cle else self._annee()

    def poser_annee(self, annee: int) -> None:
        self.choix.set(str(annee))
        self.assurances.poser_annee(annee)

    def laisser_annee(self, annee: int) -> bool:
        a = self.assurances
        return self.v_page.get() != ASSURANCES or a.laisser((a.cle, annee))

    def saisie_en_attente(self) -> bool:
        return self.v_page.get() == ASSURANCES and self.assurances.saisie_en_attente()

    def employe_montre(self) -> str:
        """Le nom de l'employé ouvert dans l'étape affichée, montré en haut de la fenêtre."""
        page = self.v_page.get()
        if page in self.etapes:
            return self.etapes[page].employe
        if page == ASSURANCES:
            return self.assurances.employe_montre()
        return {"employes": self.bruts, IMPOT: self.impot_source}[page].employe_montre() if page in ("employes", IMPOT) else ""

    def lieu(self) -> tuple:
        """Ce que montre l'onglet, pour y revenir avec la souris : (page, année, ce qui est ouvert dans la page)."""
        page = self.v_page.get()
        if page in (ASSURANCES, IMPOT):   # ce qui y est ouvert
            return page, self._annee(), (self.assurances if page == ASSURANCES else self.impot_source).lieu()
        return page, self._annee(), (self.etapes[page].employe if page in self.etapes else "",)

    def laisser(self, lieu: tuple) -> bool:
        page, _annee, detail = lieu
        return page != ASSURANCES or self.assurances.laisser(detail)

    def aller(self, lieu: tuple) -> None:
        page, annee, detail = lieu
        self.v_page.set(page)
        self.choix.set(str(annee))
        self._montrer()
        if page in (ASSURANCES, IMPOT):
            (self.assurances if page == ASSURANCES else self.impot_source).aller(detail)
        elif page in self.etapes:
            etape = self.etapes[page]
            etape.montrer_detail(*detail) if detail[0] in etape.vue["detail"] else etape.montrer_liste()

    def actualiser(self) -> None:
        if self.f.dossier is None:
            return
        try:
            annees = salaires.exercices_disponibles()
        except OSError:
            annees = []
        self.connues = annees
        self.choix.configure(values=annee_choisie.proposees(annees, self._annee(), self.f.choix_annee.valeur))
        self._afficher()

    def _montrer(self) -> None:
        """Affiche la page choisie, pour l'année choisie."""
        choisie, annee = self.v_page.get(), self._annee()
        for cle, page in self.pages.items():
            if cle == choisie:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()
        if choisie in (ASSURANCES, IMPOT):   # le choix de l'année et les boutons du classeur de paie n'y servent pas
            self.section_annee.pack_forget()
            self.bandeau.cacher()
            if choisie == IMPOT:
                self.impot_source.actualiser()
                return
            self.assurances.actualiser([int(a) for a in self.choix.cget("values")], annee)
            return
        if self.f.dossier and annee != self.annee_lue:   # l'année a changé pendant qu'une autre page était affichée
            self._afficher()
            return
        if not self.section_annee.winfo_manager():
            self.section_annee.pack(fill="x", pady=(0, 10), before=self.barre)
        if choisie == "employes":   # elle vient des contrats : la lecture du classeur n'y change rien
            self.lbl_lecture.pack_forget()
        elif not self.lbl_lecture.winfo_manager():
            self.lbl_lecture.pack(anchor="w", pady=(6, 0))
        if self.f.dossier is None or choisie == "employes":   # 1. Employés se vérifie ligne par ligne, dans sa page
            self.bandeau.cacher()
            return
        contenu = self.bandeau.montrer(copie.page(choisie, annee), copie.titre(choisie, annee),
                                       copie.a_verifier(self.actuels.get(choisie)), self.erreur) or self.actuels.get(choisie)
        if choisie == "paye" and ((contenu or {}).get("vue") or {}).get("fiches"):   # le classeur de paie n'y sert plus : la place va au tableau
            self.section_annee.pack_forget()
        if contenu != self.affiches.get(choisie):   # vérifiée ou révoquée ailleurs depuis l'affichage
            self._remplir(choisie, contenu)

    def _relire(self) -> dict | None:
        self.actuels = salaires.contenus(self._annee())
        return copie.a_verifier(self.actuels[self.v_page.get()])

    def _lire_point(self) -> None:
        choix = self.arbre_points.selection()
        if choix:
            self.lbl_point.configure(text=" : ".join(str(v) for v in self.arbre_points.item(choix[0], "values")))

    def _afficher(self) -> None:
        with chaine.moment():
            self._afficher_annee()

    def _afficher_annee(self) -> None:
        annee = self.annee_lue = self._annee()
        self.actuels, self.erreur, self.du_classeur = {}, "", {}
        tenues: dict[str, dict] = {}
        if annee is not None:
            tenues = copie.verifiees(annee)
            try:
                self.actuels = salaires.contenus(annee)
                self.du_classeur = etapes.bruts_du_classeur(lectures.derniere(annee))
                self._dire_lecture(annee)
            except Exception as e:  # noqa: BLE001 - fichier abîmé ou ouvert : l'onglet reste utilisable
                self.actuels, self.erreur = {}, str(e)
                self.lbl_lecture.configure(text=f"Lecture impossible des documents {annee} : {e}")
        etats = chaine.Chaine()
        for cle in copie.TITRES:
            self._remplir(cle, tenues[cle]["contenu"] if cle in tenues else self.actuels.get(cle), etats)
        self._montrer()

    def _dire_lecture(self, annee: int) -> None:
        lecture = lectures.derniere(annee)
        if lecture is None:
            self.lbl_lecture.configure(text=self.actuels["paye"]["vue"]["message"] if annee in self.connues else f"{annee_choisie.rien(annee, self.connues)} {AIDE}")
            return
        self.lbl_lecture.configure(text=(
            f"{lecture['classeur']}, lu le {datetime.fromisoformat(lecture['le']):%d.%m.%Y à %H:%M}."
            + (" Le classeur a été modifié ou retiré depuis : clique sur « Lire les documents »."
               if lectures.classeur_change(annee) else "")))

    def _remplir(self, cle: str, contenu: dict | None, etats: chaine.Chaine | None = None) -> None:
        """Montre le contenu d'une page, ou la vide."""
        self.affiches[cle] = contenu
        c = copies.relever(contenu) if contenu else {}
        if cle in self.etapes:
            self.etapes[cle].afficher(c.get("vue") or VUE_VIDE, self._signes(cle, c.get("vue"), etats or chaine.Chaine()))
            if cle == "reconciliation":
                self._afficher_autres(c.get("r"))
        elif cle == "employes":
            self.bruts.afficher(self._annee(), contenu, self.du_classeur)
        elif cle == "points":
            self._vider(self.arbre_points)
            for p in c.get("points", []):
                self.arbre_points.insert("", "end", values=[p["employe"] or "Général", p["point"]])
        elif cle == "historique":
            self._afficher_historique(c.get("changements"))
        else:
            self._afficher_fiduciaire(c.get("resume"), c.get("fiche_vide", False))

    def _signes(self, cle: str, vue: dict | None, etats: chaine.Chaine) -> list[tuple[str, dict[str, str]]]:
        """Pour chaque page d'où viennent les chiffres de l'étape : vérifié ou non, employé par employé."""
        annee = self._annee()
        if not vue or not vue["lignes"] or annee is None:
            return []
        noms, trouves = [x["valeurs"][0] for x in vue["lignes"]], []
        for source in sorted(contrats.avant(f"salaires/{cle}"), key=list(contrats.CONTRATS).index):
            if contrats.CONTRATS[source].genre == contrats.EXTERIEUR or cle != "reconciliation" and not config.SALAIRES_DEPUIS_LES_PAGES:
                continue
            etat = etats.etat(source, annee)
            signes = dict.fromkeys(noms, EXCEL if etat.statut == chaine.VIDE and cle != "reconciliation" else bandeau_verification.signe_etat(etat))
            if source == "salaires/employes":
                pages = {n: bruts.page(employes.cle(n), annee) for n in noms}
                connues = chaine.pages_du_jour(source, annee) if etat.statut != chaine.VIDE else {}
                signes = {n: bandeau_verification.signe_etat(etats.etat_page(p)) if p in connues else EXCEL for n, p in pages.items()}
            trouves.append((ligne_chaine.titre_court(source), signes))
        return trouves

    @staticmethod
    def _vider(*arbres) -> None:
        for arbre in arbres:
            arbre.delete(*arbre.get_children())

    def _afficher_historique(self, changements: list[dict] | None) -> None:
        self._vider(self.arbre_historique)
        for x in changements or []:
            self.arbre_historique.insert("", "end", values=[
                x["employe"], f"{datetime.fromisoformat(x['le']):%d.%m.%Y}", x["onglet"], x["libelle"], x["mois"],
                _chf(x["avant"]), _chf(x["apres"])])
        self.lbl_historique.configure(text="" if changements is None else (
            "Valeurs changées dans le classeur de paie entre deux lectures, la plus récente d'abord." if changements else
            "Aucun changement dans le classeur de paie depuis la première lecture."))

    def _afficher_autres(self, r: dict | None) -> None:
        self._vider(self.arbre_autres)
        self.lbl_total.configure(text="")
        if r is None:
            return
        annee = r["annee"]

        def ajouter(titre: str, lignes: list[tuple]) -> None:
            if lignes:
                self.arbre_autres.insert("", "end", values=[titre], tags=("titre",))
                for rubrique, du, paye, ecart, etat in lignes:
                    self.arbre_autres.insert("", "end", values=[f"    {rubrique}", _chf(du), _chf(paye), _chf(ecart), etat],
                                             tags=(etat,))

        def employes(lignes: list[dict]) -> list[tuple]:
            return [(x["employe"], x["du"], x["paye"], x["ecart"],
                     etapes.INCOMPLET if x["ecart"] is None else etapes.etat_de(x["ecart"])) for x in lignes]

        ajouter(f"Frais remboursés en {annee}", employes(r["frais"]))
        for bloc in r["blocs"]:
            ajouter(bloc["titre"], employes(bloc["lignes"]))
        ajouter(f"Dû aux organismes pour {annee}", [(o["organisme"], o["du"], o["paye"], None, o["etat"]) for o in r["organismes"]])
        t = r["total"]
        parties = [f"salaires {annee} {_chf(t['salaires'])}", f"frais {_chf(t['frais'])}",
                   *[f"{b['titre'].lower()} {_chf(b['total'])}" for b in r["blocs"]]]
        self.lbl_total.configure(text=(
            f"Total des employés : {_chf(abs(t['general']))} CHF {etapes.etat_de(t['general'])} ({', '.join(parties)})."
            + (f" {t['incomplets']} employé(s) incomplet(s), pas compté(s)." if t["incomplets"] else "")))

    def _afficher_fiduciaire(self, r: dict | None, fiche_vide: bool) -> None:
        self._vider(self.arbre, self.arbre_restes)
        self.cadre_restes.pack_forget()
        annee = r["annee"] if r else self._annee()
        if r is None:
            self.lbl_resume.configure(text="" if annee is None or self.erreur else
                                      f"Pas encore de fiche {annee} : clique sur « Lire les documents ».")
            return
        t = r["total"]
        self.lbl_resume.configure(text=(
            f"Reste à régler sur {annee} : {_chf(t['ecart'])} CHF"
            + (f" · reste {annee - 2} : {_chf(sum(x['ecart'] for x in r['restes_prec2']))} CHF" if r["restes_prec2"] else "")
            + (f" · bonus {annee - 1} : {_chf(sum(x['ecart'] for x in r['bonus_prec']))} CHF" if r["bonus_prec"] else "")
            + f" · {len(r['points'])} point(s) à vérifier (feuille « Points à vérifier » de l'Excel)"
            + (f" · classeur de paie {annee} pas encore lu" if fiche_vide else "")))
        self.cadre_synthese.configure(text=f"Synthèse {annee} (orange : écart à vérifier)")
        for c, titre in (("paye", f"Payé en {annee}"), ("reporte", f"Reporté à {annee + 1}"),
                         ("paye_suivant", f"Payé en {annee + 1}"), ("du", f"Dû {annee}")):
            self.arbre.heading(c, text=titre)
        for ligne in r["lignes"]:
            self.arbre.insert("", "end", values=[ligne["employe"]] + [_chf(ligne[c]) for c, _, _ in COLONNES[1:]],
                              tags=("ecart",) if ligne["ecart"] else ())
        self.arbre.configure(height=min(len(r["lignes"]) + 1, 11))
        self.arbre.insert("", "end", values=["Total"] + [_chf(t[c]) for c, _, _ in COLONNES[1:]], tags=("total",))
        if r["restes_prec"] is not None:
            self.cadre_restes.pack(fill="x", pady=(0, 10))
            self.cadre_restes.configure(text=f"Restes {annee - 1} payés en {annee}")
            self.arbre_restes.heading("reporte", text=f"Reporté de {annee - 1}")
            self.arbre_restes.heading("paye", text=f"Payé en {annee}")
            for x in r["restes_prec"]:
                self.arbre_restes.insert("", "end", values=[x["employe"], _chf(x["reporte"]), _chf(x["selon_classeur"]),
                                                            _chf(x["paye"]),
                                                            _chf(x["ecart"])], tags=("ecart",) if x["ecart"] else ())

    # ------------------------------------------------------------ boutons

    def _exige(self) -> int | None:
        if self.f.dossier is None:
            messagebox.showinfo(TITRE, "Choisis d'abord le dossier de travail (onglet Réconciliation).", parent=self.f.tk)
            return None
        annee = self._annee()
        if annee is None:
            messagebox.showinfo(TITRE, "Dépose ton classeur de paie (forme du classeur 2025) dans entrees › 08_salaires, "
                                       "puis reviens sur cet onglet.", parent=self.f.tk)
        return annee

    def _lire(self) -> None:
        annee = self._exige()
        if annee is None:
            return
        try:
            self.lire_annee(annee)
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)

    def lire_annee(self, annee: int) -> None:
        """Lit le classeur de paie de l'année et dit ce qui a changé, à l'écran."""
        b = salaires.lire_documents(annee)
        self._afficher()
        if b["virements_illisibles"]:
            texte = f" Virements non mis à jour. {b['virements_illisibles']}"
        else:
            texte = (f" {b['ajoutes']} virement(s) nouveau(x), {b['retires']} retiré(s), {b['gardees']} correction(s) gardée(s), "
                     f"{b['manuels']} ligne(s) ajoutée(s) à la main.")
            if b["controles"]:
                texte += f" {len(b['controles'])} écart(s) avec « Versé selon PAYE » : voir « À vérifier »."
        self.lbl_lecture.configure(text=self.lbl_lecture.cget("text") + texte)

    def _exporter_etapes(self) -> None:
        annee = self._exige()
        if annee is None:
            return
        try:
            chemin = salaires.exporter_etapes(annee)
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return
        self._afficher()
        installation.ouvrir(chemin)

    def _sortir_paye(self) -> None:
        annee = self._exige()
        if annee is None:
            return
        try:
            chemin = salaires.exporter_paye(annee)
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return
        installation.ouvrir(chemin)

    def _ouvrir_source(self, cle: str) -> None:
        """Fiches et payé : le dossier des fiches ; calcul : le classeur de paie ; réconciliation : l'Excel."""
        annee = self._exige()
        if annee is None:
            return
        if cle == "paye":
            dossier = config.DOSSIER_FICHES_ODOO / str(annee)
            self.f._ouvrir(dossier if dossier.is_dir() else config.DOSSIER_FICHES_ODOO)
        elif cle == "reconciliation":
            self._exporter_etapes()
        elif (lecture := lectures.derniere(annee)) is not None:
            self.f._ouvrir(config.DOSSIER_SALAIRES / lecture["classeur"])
        else:
            messagebox.showinfo(TITRE, AIDE, parent=self.f.tk)

    def _generer(self) -> None:
        annee = self._exige()
        if annee is None:
            return
        try:
            chemin, _ = salaires.generer(annee)
        except ERREURS as e:
            messagebox.showerror(TITRE, str(e), parent=self.f.tk)
            return
        self.lbl_resultat.configure(text=f"{chemin.name} écrit le {date.today():%d.%m.%Y}.")
        self._afficher()

    def _ouvrir_fiche(self) -> None:
        annee = self._annee()
        self.f._ouvrir(fiche.chemin_fiche(annee) if annee and self.f.dossier else None)

    def _ouvrir_resultat(self) -> None:
        annee = self._annee()
        self.f._ouvrir(reconciliation.chemin_sortie(annee) if annee and self.f.dossier else None)

    def _enregistrer_sous(self) -> None:
        annee = self._exige()
        if annee is None:
            return
        source = reconciliation.chemin_sortie(annee)
        if not source.exists():
            messagebox.showinfo(TITRE, "Clique d'abord sur « Générer ».", parent=self.f.tk)
            return
        cible = filedialog.asksaveasfilename(parent=self.f.tk, title="Enregistrer l'Excel de réconciliation",
                                             initialfile=source.name, defaultextension=".xlsx",
                                             filetypes=[("Classeur Excel", "*.xlsx")])
        if not cible:
            return
        try:
            shutil.copy2(source, cible)
        except PermissionError:
            messagebox.showerror(TITRE, f"Ferme {Path(cible).name} dans Excel, puis recommence.", parent=self.f.tk)
            return
        except OSError as e:
            messagebox.showerror(TITRE, f"Enregistrement impossible :\n{e}", parent=self.f.tk)
            return
        self.lbl_resultat.configure(text=f"Copié dans {cible}")
        if messagebox.askyesno(TITRE, "Copie enregistrée. L'ouvrir maintenant ?", parent=self.f.tk):
            installation.ouvrir(Path(cible))


def construire(parent, fenetre) -> OngletSalaires:
    return OngletSalaires(parent, fenetre)
