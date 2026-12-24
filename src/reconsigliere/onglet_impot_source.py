"""Page « Impôt à la source » de Salaires : le tableau de l'année choisie, employé par employé et mois par mois."""

from __future__ import annotations

from tkinter import ttk

from . import bandeau_verification, config, impot_source, onglet_etapes

AIDE = ("Aucun tableau pour l'instant. Envoie à Claude l'image du tableau de l'année : les chiffres sont déposés dans "
        "entrees › 10_impot_source.")
LEGENDE = ("PBI : salaire, allocations pour enfants comprises. PNR : prestations spéciales, comme les bonus. IS : impôt à la "
           "source. Cor : corrections.")


class OngletImpotSource:
    def __init__(self, parent, fenetre) -> None:
        self.f = fenetre
        haut = ttk.Frame(parent)
        haut.pack(fill="x", pady=(0, 6))
        ttk.Label(haut, text="Année").pack(side="left")
        self.choix = ttk.Combobox(haut, state="readonly", width=7)
        self.choix.pack(side="left", padx=(6, 12))
        self.choix.bind("<<ComboboxSelected>>", lambda _e: self._afficher())
        ttk.Button(haut, text="Ouvrir le tableau (Excel)", command=self._ouvrir_tableau).pack(side="left")
        ttk.Button(haut, text="Ouvrir le dossier",
                   command=lambda: fenetre._ouvrir(config.DOSSIER_IMPOT_SOURCE if fenetre.dossier else None)
                   ).pack(side="left", padx=(8, 0))
        self.bandeau = bandeau_verification.Bandeau(parent, fenetre, bandeau_verification.Page(
            relire=lambda: impot_source.lire(self._annee()), valeurs=impot_source.valeurs, actualiser=self._afficher,
            exporter=lambda evenement: impot_source.exporter_copie(self._annee(), evenement)))
        ttk.Label(parent, style="Doux.TLabel", text=LEGENDE, wraplength=960, justify="left").pack(anchor="w")
        self.lbl_message = ttk.Label(parent, text=AIDE, wraplength=960, justify="left")
        self.lbl_message.pack(anchor="w", pady=(4, 6))
        self.arbre = onglet_etapes.tableau(parent, 20)
        onglet_etapes.colonnes(self.arbre, [("Employé", "texte"), ("", "texte"), *[(m, "chf") for m in impot_source.MOIS],
                                            ("Année", "chf")], etroites=True)
        self.arbre.column("0", width=225, minwidth=225)
        self.arbre.column("1", width=62, minwidth=62)
        self.arbre.column("14", width=92, minwidth=92)
        self.arbre.tag_configure("pair", background="#f2f4f7")
        self.arbre.tag_configure(impot_source.BAREME, foreground="#667085")
        self.arbre.tag_configure("IS", font=("Segoe UI", 9, "bold"))
        self.arbre.tag_configure(impot_source.TOTAL, background="#dbeafe", font=("Segoe UI", 9, "bold"))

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
        annee = self._annee()
        if annee is None:
            self.bandeau.cacher()
            self.lbl_message.configure(text=AIDE)
            return
        actuel, erreur = None, ""
        try:
            actuel = impot_source.lire(annee)
        except (impot_source.FormatInconnu, impot_source.FichierOuvert, OSError) as e:
            erreur = str(e)
        # Page vérifiée : la copie gardée par la vérification, jamais le fichier de l'année.
        tableau = self.bandeau.montrer(impot_source.page(annee), f"Impôt à la source {annee}", actuel, erreur)
        if tableau is None:
            self.lbl_message.configure(text=f"Lecture impossible du tableau {annee} : {erreur}" if erreur else AIDE)
            return
        for x in impot_source.lignes(tableau):
            self.arbre.insert("", "end", values=[onglet_etapes.lisible(v) for v in x["valeurs"]],
                              tags=(x["rubrique"], *(["pair"] if x["bloc"] % 2 and x["rubrique"] != impot_source.TOTAL else [])))
        impot = onglet_etapes.lisible(impot_source.somme(tableau["total"]["IS"]))
        self.lbl_message.configure(text=" ".join([f"Impôt à la source {annee} : {impot} CHF.",
                                                  *(["À vérifier :", *tableau["alertes"]] if tableau["alertes"] else [])]))

    def _ouvrir_tableau(self) -> None:
        annee = self._annee()
        self.f._ouvrir(impot_source.chemin(annee) if annee and self.f.dossier else None)


def construire(parent, fenetre) -> OngletImpotSource:
    return OngletImpotSource(parent, fenetre)
