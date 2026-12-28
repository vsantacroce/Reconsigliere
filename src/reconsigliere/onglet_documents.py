"""Onglet « Documents » : ce qui a été importé, type par type, avec sources, contrôles et tableau.

Les données viennent de importation.catalogue (les classeurs de entrees/06_societe/imports).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .affichage import px
from . import annee_choisie, bandeau_verification, copies, tableaux, verification
from .importation import catalogue
from .importation.classement import LIBELLES

TOUS = "Tous"
ONGLETS_TYPES = ["plan_comptable", "bilan", "compte_resultat", "grand_livre", "annexe", "autre"]
TITRES = {**LIBELLES, "autre": "Autres pages"}
METHODES = {"regles": "règles", "continuite": "suite", "ia": "IA", "manuel": "manuel",
            "a_verifier": "à vérifier", "illisible": "illisible"}
COLONNES_TABLE = {
    "plan_comptable": [("code", "Code", 80), ("nom", "Nom", 260), ("type", "Type", 160), ("exercice", "Exercice", 70),
                       ("source", "Source", 180)],
    "grand_livre": [("date", "Date", 88), ("compte", "Compte", 64), ("libelle_compte", "Nom du compte", 105),
                    ("piece", "Pièce", 120), ("partenaire", "Partenaire", 110), ("libelle", "Libellé", 140),
                    ("debit", "Débit", 85), ("credit", "Crédit", 85), ("source", "Source", 150)],
    "annexe": [("page", "Page", 50), ("texte", "Texte", 620), ("source", "Source", 150)],
    "autre": [("page", "Page", 50), ("texte", "Texte", 620), ("source", "Source", 150)],
}
MONTANTS = {"debit", "credit", "montant", "precedent"}


def _montant(v) -> str:
    return "" if v in (None, "") else f"{float(v):,.2f}".replace(",", "'")


def _texte(v, cle: str) -> str:
    if cle in MONTANTS:
        return _montant(v)
    if v is None:
        return ""
    if cle == "date" and len(str(v)) >= 10 and str(v)[4] == "-":  # 2024-01-05 → 05.01.2024
        a, m, j = str(v)[:10].split("-")
        return f"{j}.{m}.{a}"
    texte = " ".join(str(v).split())
    return texte[:300] + "…" if len(texte) > 300 else texte


class OngletDocuments:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        self.imports: list[catalogue.Import] = []
        self.actuels: dict[str, dict | None] = {}    # ce que donnent les classeurs importés, par page
        self.affiches: dict[str, dict | None] = {}   # ce que montre l'onglet : la copie d'une page vérifiée, sinon les classeurs

        haut = ttk.Frame(parent)
        haut.pack(fill="x")
        fenetre.btn_importer = ttk.Button(haut, text="▶  Importer les documents", style="Grand.TButton",
                                          command=fenetre._importer)
        fenetre.btn_importer.pack(side="left")
        ttk.Button(haut, text="Réglages IA…", command=fenetre._reglages_ia).pack(side="left", padx=(8, 0))
        ttk.Button(haut, text="Dossier à importer", command=lambda: fenetre._ouvrir(
            fenetre.dossier / "entrees" / "07_documents" if fenetre.dossier else None)).pack(side="left", padx=(8, 0))
        ttk.Label(haut, text="Exercice").pack(side="left", padx=(20, 4))
        self.v_exercice = tk.StringVar(value=TOUS)
        self.cb_exercice = ttk.Combobox(haut, textvariable=self.v_exercice, values=[TOUS], width=8, state="readonly")
        self.cb_exercice.pack(side="left")
        self.cb_exercice.bind("<<ComboboxSelected>>", lambda _e: self.actualiser())
        self.lbl_rien = ttk.Label(haut, style="Doux.TLabel", text="")
        self.lbl_rien.pack(side="left", padx=(10, 0))
        self.lbl_etat = ttk.Label(parent, style="Doux.TLabel", wraplength=px(860),
                                  text="Dépose tes documents dans « Dossier à importer », puis clique sur Importer.")
        self.lbl_etat.pack(anchor="w", pady=(6, 6))

        self.bandeau = bandeau_verification.Bandeau(parent, fenetre, bandeau_verification.page_tableaux(
            lambda: catalogue.page(self._type(), self._exercice()), lambda: catalogue.titre(self._type(), self._exercice()),
            self._relire, self.actualiser, "Les documents importés ont changé"))
        self.carnet = ttk.Notebook(parent)
        self.carnet.pack(fill="both", expand=True)
        self._construire_ensemble(self.carnet)
        self.pages_types: dict[str, dict] = {}
        for type_ in ONGLETS_TYPES:
            cadre = ttk.Frame(self.carnet, padding=(0, 8, 0, 0))
            self.carnet.add(cadre, text=f" {TITRES[type_]} ")
            self.pages_types[type_] = self._construire_type(cadre, type_)
        self.carnet.bind("<<NotebookTabChanged>>", lambda _e: self._montrer_badge())

    # ------------------------------------------------------------ vue d'ensemble

    def _construire_ensemble(self, carnet) -> None:
        cadre = ttk.Frame(carnet, padding=(0, 8, 0, 0))
        carnet.add(cadre, text=" Vue d'ensemble ")
        colonnes = [("fichier", "Fichier", 170), ("exercice", "Exercice", 60), ("pages", "Pages", 45),
                    ("sections", "Sections trouvées", 290), ("methodes", "Reconnu par", 150), ("etat", "État", 100)]
        self.arbre_ensemble = self._tableau(cadre, colonnes)
        self.arbre_ensemble.bind("<Double-1>", lambda _e: self._ouvrir_ensemble("html"))
        boutons = ttk.Frame(cadre)
        boutons.pack(anchor="w", pady=(6, 0))
        ttk.Button(boutons, text="Document source", command=lambda: self._ouvrir_ensemble("source")).pack(side="left")
        ttk.Button(boutons, text="Classeur", command=lambda: self._ouvrir_ensemble("classeur")).pack(side="left", padx=6)
        ttk.Button(boutons, text="Page lisible", command=lambda: self._ouvrir_ensemble("html")).pack(side="left")
        ttk.Label(cadre, style="Doux.TLabel",
                  text="Double-clic sur une ligne : page lisible du document. Les onglets suivants montrent chaque type.").pack(anchor="w", pady=(4, 0))
        self.ensemble_items: dict[str, catalogue.Import] = {}

    def _ouvrir_ensemble(self, quoi: str) -> None:
        choix = self.arbre_ensemble.selection()
        imp = self.ensemble_items.get(choix[0]) if choix else (self.imports[0] if self.imports else None)
        self._ouvrir_import(imp, quoi)

    def _ouvrir_import(self, imp, quoi: str) -> None:
        if imp is None:
            return
        self.f._ouvrir({"source": imp.chemin_source, "classeur": imp.classeur, "html": imp.html}[quoi])

    # ------------------------------------------------------------ onglet d'un type

    def _tableau(self, parent, colonnes, arbre: bool = False) -> ttk.Treeview:
        cadre = ttk.Frame(parent)
        cadre.pack(fill="both", expand=True)
        t = ttk.Treeview(cadre, columns=[c for c, _, _ in colonnes], show="tree headings" if arbre else "headings",
                         height=12)
        if arbre:
            t.heading("#0", text="Libellé")
            t.column("#0", width=px(520))
        for cle, titre, largeur in colonnes:
            t.heading(cle, text=titre)
            t.column(cle, width=px(largeur), anchor="e" if cle in MONTANTS else "w", stretch=False)
        vy = ttk.Scrollbar(cadre, orient="vertical", command=t.yview)
        vx = ttk.Scrollbar(cadre, orient="horizontal", command=t.xview)
        t.configure(yscrollcommand=vy.set, xscrollcommand=vx.set)
        t.grid(row=0, column=0, sticky="nsew")
        vy.grid(row=0, column=1, sticky="ns")
        vx.grid(row=1, column=0, sticky="ew")
        cadre.rowconfigure(0, weight=1)
        cadre.columnconfigure(0, weight=1)
        t.tag_configure("ecart", foreground="#b35900")
        t.tag_configure("total", font=tableaux.GRAS)
        tableaux.regler(t)
        return t

    def _construire_type(self, cadre, type_: str) -> dict:
        sources = ttk.Label(cadre, text="", wraplength=px(860), justify="left")
        sources.pack(anchor="w")
        controles = ttk.Frame(cadre)
        controles.pack(anchor="w", fill="x", pady=(4, 6))
        arbre = type_ in ("bilan", "compte_resultat")
        colonnes = [("montant", "Exercice", 110), ("precedent", "Exercice précédent", 130)] if arbre \
            else COLONNES_TABLE[type_]
        table = self._tableau(cadre, colonnes, arbre=arbre)
        boutons = ttk.Frame(cadre)
        boutons.pack(anchor="w", pady=(6, 0))
        page = {"sources": sources, "controles": controles, "table": table, "colonnes": colonnes,
                "arbre": arbre, "items": {}}
        for texte, quoi in [("Document source", "source"), ("Classeur", "classeur"), ("Page lisible", "html")]:
            ttk.Button(boutons, text=texte, command=lambda q=quoi, p=page: self._ouvrir_type(p, q)).pack(side="left", padx=(0, 6))
        return page

    def _ouvrir_type(self, page: dict, quoi: str) -> None:
        choix = page["table"].selection()
        imp = page["items"].get(choix[0]) if choix else None
        if imp is None and page.get("sources_imports"):
            imp = page["sources_imports"][0]
        self._ouvrir_import(imp, quoi)

    # ------------------------------------------------------------ remplissage

    def actualiser(self) -> None:
        self.imports = catalogue.charger(self.f.dossier) if self.f.dossier else []
        connus = {*catalogue.exercices(self.imports), *(catalogue.exercices_verifies() if self.f.dossier else ())}
        self.cb_exercice.configure(values=[TOUS, *annee_choisie.proposees(connus, self._exercice(), self.f.choix_annee.valeur)])
        vide = self._exercice() is not None and self._exercice() not in connus
        self.lbl_rien.configure(text=annee_choisie.rien(self._exercice(), connus) if vide else "")
        self.afficher()

    def _exercice(self) -> int | None:
        v = self.v_exercice.get()
        return None if v == TOUS else int(v)

    def _type(self) -> str:
        """La page affichée : la vue d'ensemble ou un type de document."""
        i = self.carnet.index("current")
        return ONGLETS_TYPES[i - 1] if i else catalogue.ENSEMBLE

    annee_montree = _exercice

    def poser_annee(self, annee: int) -> None:
        self.v_exercice.set(str(annee))

    def lieu(self) -> tuple:
        """Ce que montre l'onglet, pour y revenir avec la souris : (type de document, exercice)."""
        return self._type(), self._exercice()

    def aller(self, lieu: tuple) -> None:
        type_, exercice = lieu
        if exercice != self._exercice():
            self.v_exercice.set(str(exercice or TOUS))
            self.actualiser()
        self.montrer_type(type_)

    def montrer_type(self, type_: str) -> None:
        self.carnet.select(0 if type_ == catalogue.ENSEMBLE else ONGLETS_TYPES.index(type_) + 1)

    def _contenu(self, type_: str) -> dict | None:
        exercice = self._exercice()
        return catalogue.contenu_ensemble(self.imports, exercice) if type_ == catalogue.ENSEMBLE else \
            catalogue.contenu(self.imports, type_, exercice)

    def _relire(self) -> dict | None:
        self.imports = catalogue.charger(self.f.dossier)
        return self._contenu(self._type())

    def _montrer_badge(self) -> None:
        exercice, type_ = self._exercice(), self._type()
        if self.f.dossier is None or type_ not in self.actuels:
            self.bandeau.cacher()
        elif exercice is None:
            self.bandeau.cacher("Choisis un exercice en haut pour vérifier cette page : une page se vérifie année par année.")
        else:
            contenu = self.bandeau.montrer(catalogue.page(type_, exercice), catalogue.titre(type_, exercice), self.actuels[type_])
            if contenu != self.affiches[type_]:   # vérifiée ou révoquée ailleurs depuis l'affichage
                self._remplir(type_, contenu)

    def afficher(self) -> None:
        exercice = self._exercice()
        for type_ in (catalogue.ENSEMBLE, *ONGLETS_TYPES):
            self.actuels[type_] = self._contenu(type_)
            e = verification.etat(catalogue.page(type_, exercice)) if exercice and self.f.dossier else verification.Etat()
            self._remplir(type_, e.evenement["contenu"] if e.verifiee and e.intacte else self.actuels[type_])
        self._montrer_badge()

    def _remplir(self, type_: str, contenu: dict | None) -> None:
        self.affiches[type_] = contenu
        if type_ == catalogue.ENSEMBLE:
            self._remplir_ensemble(contenu["documents"] if contenu else [])
            return
        page = self.pages_types[type_]
        self._remplir_type(page, copies.relever(contenu) if contenu else {"sources": [], "lignes": [], "controles": []})
        n = len(page["table"].get_children())
        self.carnet.tab(ONGLETS_TYPES.index(type_) + 1, text=f" {TITRES[type_]} ({n}) " if n else f" {TITRES[type_]} ")

    def _import(self, fichier: str):
        """Le document importé qui porte ce nom, ou None s'il n'est plus là (une copie vérifiée peut lui survivre)."""
        exercice = self._exercice()
        return next((i for i in self.imports if i.source == fichier and exercice in (None, i.exercice)), None)

    def _remplir_ensemble(self, documents: list[dict]) -> None:
        t = self.arbre_ensemble
        t.delete(*t.get_children())
        self.ensemble_items = {}
        for d in documents:
            methodes = ", ".join(f"{METHODES.get(m, m)} {n}" for m, n in d["methodes"].items())
            ok = d["etat"] == "ok"
            item = t.insert("", "end", values=(d["fichier"], d["exercice"] or "", d["pages"], d["sections"], methodes,
                                               "contrôles justes" if ok else "⚠ à vérifier"), tags=() if ok else ("ecart",))
            self.ensemble_items[item] = self._import(d["fichier"])
        a_verifier = sum(1 for d in documents if d["etat"] != "ok")
        self.lbl_etat.configure(text=f"{len(documents)} document(s) importé(s)"
                                     + (f", {a_verifier} à vérifier." if a_verifier else ", contrôles justes.")
                                if documents else "Aucun document importé pour l'instant.")

    def _remplir_type(self, page: dict, v: dict) -> None:
        page["sources_imports"] = [i for i in (self._import(s["fichier"]) for s in v["sources"]) if i]
        if v["sources"]:
            lignes = [f"• {s['fichier']} {s['pages']} (exercice {s['exercice']}) — reconnu par "
                      + ", ".join(f"{METHODES.get(m, m)} {n}" for m, n in s["methodes"].items())
                      for s in v["sources"]]
            page["sources"].configure(text="Sources :\n" + "\n".join(lignes))
        else:
            page["sources"].configure(text="Aucun document de ce type importé pour cet exercice.")
        for w in page["controles"].winfo_children():
            w.destroy()
        for c in v["controles"]:
            signe = {"ok": "•", "info": "ℹ"}.get(c["resultat"], "⚠")
            couleur = {"ok": "#1d4ed8", "info": "#57606a"}.get(c["resultat"], "#b35900")
            tk.Label(page["controles"], text=f"{signe} {c['controle']} : {c['detail']}", fg=couleur,
                     anchor="w", justify="left").pack(anchor="w")
        t = page["table"]
        t.delete(*t.get_children())
        page["items"] = {}
        fichiers = {s["fichier"]: self._import(s["fichier"]) for s in v["sources"]}

        def fichier_de(ligne) -> str | None:
            source = str(ligne.get("source") or "")
            return next((nom for nom in fichiers if source.startswith(nom)), None)
        if page["arbre"]:
            def inserer(parent, noeuds):
                for n in noeuds:
                    item = t.insert(parent, "end", text=n["libelle"], open=True,
                                    values=(_montant(n["montant"]), _montant(n["precedent"])),
                                    tags=("total",) if n.get("groupe") or n.get("niveau") == 1 else ())
                    inserer(item, n["enfants"])
            for s in v["sources"]:
                racine = t.insert("", "end", text=f"{s['fichier']} {s['pages']}", open=True, tags=("total",))
                page["items"][racine] = fichiers[s["fichier"]]
                lignes = [l for l in v["lignes"] if fichier_de(l) == s["fichier"]]
                inserer(racine, catalogue.arbre(lignes))
            return
        for l in v["lignes"][:5000]:
            item = t.insert("", "end", values=[_texte(l.get(c), c) for c, _, _ in page["colonnes"]])
            page["items"][item] = fichiers.get(fichier_de(l))


def construire(parent, fenetre) -> OngletDocuments:
    return OngletDocuments(parent, fenetre)
