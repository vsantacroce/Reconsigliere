"""4. Fiches Odoo : la liste des employés et, pour celui choisi, son année par mois et par poste."""

from __future__ import annotations

from tkinter import ttk

from . import config, onglet_etapes
from .affichage import px
from .apercu_pdf import ApercuPdf
from .salaires import fiches_odoo
from .salaires.lecture_paie import MOIS


def _pdf(fiche: dict) -> str:
    """Le PDF d'une fiche, vide si elle vient seulement du relevé Excel."""
    return fiche.get("pdf") or (fiche["fichier"] if fiche["fichier"].lower().endswith(".pdf") else "")


class VueFiches(onglet_etapes.VueEtape):
    """Les noms à gauche, l'année de l'employé à droite. Un mois qui a un PDF s'ouvre à côté de ses montants ; « Tous les mois » revient au tableau."""

    def __init__(self, parent, ouvrir_source, ouvrir_pdf) -> None:
        super().__init__(parent, ouvrir_source, "Ouvrir le dossier des fiches")
        # Le nom choisi est déjà en évidence dans la liste : sa ligne de titre laisse la place à la dernière ligne du tableau.
        self.lbl_detail.master.pack_forget()
        self.btn_liste = ttk.Button(self.lbl_message.master, text="←  Tous les employés", command=self.montrer_liste)
        self.mois: int | None = None   # le mois dont la fiche est montrée
        self.mois_de: list[int] = []   # le mois de chaque colonne du tableau
        self.rang = 0                  # laquelle, quand il y en a plusieurs ce mois-là
        self.barre_mois = ttk.Frame(self.page_detail)
        self.btn_tous = ttk.Button(self.barre_mois, text="Tous les mois", command=self.montrer_mois)
        self.btn_tous.pack(side="left", padx=(0, 8))
        self.boutons = [ttk.Button(self.barre_mois, text=nom, width=6, command=lambda m=m: self.montrer_mois(m)) for m, nom in enumerate(MOIS)]
        for b in self.boutons:
            b.pack(side="left", padx=(0, 2))

        self.page_fiche = ttk.Frame(self.page_detail)
        gauche = ttk.Frame(self.page_fiche)
        gauche.pack(side="left", fill="y", padx=(0, 10))
        haut = ttk.Frame(gauche)
        haut.pack(fill="x", pady=(0, 6))
        self.lbl_fiche = ttk.Label(haut, style="Chemin.TLabel", text="")
        self.lbl_fiche.pack(side="left")
        self.btn_autre = ttk.Button(haut, text="Fiche suivante", command=self._autre)
        self.arbre_fiche = onglet_etapes.tableau(gauche, 14)
        onglet_etapes.colonnes(self.arbre_fiche, [("Sur la fiche", "texte"), ("Montant", "chf")], largeurs={0: 300})
        ttk.Button(gauche, text="Ouvrir le PDF", command=lambda: ouvrir_pdf(self._chemin())).pack(anchor="w", pady=(6, 0))
        droite = ttk.Frame(self.page_fiche)
        droite.pack(side="left", fill="both", expand=True)
        self.apercu = ApercuPdf(droite, sans_marge=True)
        for t in (self.arbre, self.arbre_detail):
            onglet_etapes.defilement_discret(t)
        self.arbre_detail.bind("<ButtonRelease-1>", self._cliquer)

    def _fiches(self, m: int | None) -> list[dict]:
        """Les fiches du mois qui ont un PDF à montrer."""
        douze = (self.vue or {}).get("fiches", {}).get(self.employe)
        return [x for x in douze[m] if _pdf(x)] if douze and m is not None else []

    def _chemin(self):
        fiches = self._fiches(self.mois)
        return config.DOSSIER_FICHES_ODOO / _pdf(fiches[self.rang]) if fiches else None

    def _cliquer(self, e) -> None:
        """Un clic dans la colonne d'un mois ouvre son PDF, s'il en a un."""
        rang = self.arbre_detail.identify_column(e.x)[1:]
        if self.arbre_detail.identify_region(e.x, e.y) == "cell" and rang.isdigit() and 0 <= int(rang) - 2 < len(self.mois_de):
            self.montrer_mois(self.mois_de[int(rang) - 2])

    def montrer_liste(self) -> None:
        super().montrer_liste()
        self.arbre.configure(displaycolumns="#all")
        self.btn_liste.pack_forget()
        self.page_liste.pack(side="top", fill="both", expand=True)

    def _choisir(self) -> None:
        choix = self.arbre.selection()
        if choix and self.vue["lignes"][int(choix[0])]["valeurs"][0] != self.employe:
            super()._choisir()

    def montrer_detail(self, employe: str) -> None:
        """La liste des noms reste à gauche ; à droite, l'année de l'employé : un poste par ligne, un mois par colonne."""
        super().montrer_detail(employe)
        self.arbre.configure(displaycolumns=("0",))
        self.arbre.selection_set([str(i) for i, x in enumerate(self.vue["lignes"]) if x["valeurs"][0] == employe])
        self.btn_liste.pack(side="right", padx=(0, 8))
        self.page_detail.pack_forget()
        self.page_liste.pack(side="left", fill="y", padx=(0, 10))
        self.page_detail.pack(side="left", fill="both", expand=True)
        douze = self.vue.get("fiches", {}).get(employe)
        self.mois_de = []
        if douze:
            self._tableau_de_l_annee(douze)
        else:   # une année de l'Excel de paie
            onglet_etapes.colonnes(self.arbre_detail, self.vue["colonnes_detail"], etroites=True)
        self.montrer_mois()   # le tableau revient avant de replacer les boutons au-dessus
        if any(self._fiches(m) for m in range(12)):
            self.barre_mois.pack(fill="x", pady=(0, 6), before=self.arbre_detail.master)
        else:
            self.barre_mois.pack_forget()
        for m, b in enumerate(self.boutons):
            b.state(["!disabled" if self._fiches(m) else "disabled"])

    def _tableau_de_l_annee(self, douze: list[list[dict]]) -> None:
        mois = fiches_odoo.colonnes(douze)
        self.mois_de = [MOIS.index(titre.split(" ")[0]) for titre, _x in mois]
        titres = [("Poste", "texte"), *((titre, "chf") for titre, _x in mois), ("Total", "chf")]
        onglet_etapes.colonnes(self.arbre_detail, titres, largeurs={0: 215, **{i: 76 if " " not in x[0] else 90 for i, x in enumerate(mois, 1)}, len(mois) + 1: 88})
        self.arbre_detail.delete(*self.arbre_detail.get_children())
        series = fiches_odoo.lignes([fiches for _t, fiches in mois])
        self.arbre_detail.configure(height=len(series))   # toutes les lignes, jusqu'au total de la fiche
        for x in series:
            montants = [*x["mois"], round(sum(v or 0 for v in x["mois"]), 2)]
            self.arbre_detail.insert("", "end", values=[x["libelle"], *map(onglet_etapes.lisible, montants)],
                                     tags=("titre",) if x["code"] in (fiches_odoo.BRUT, "ODOO NET", "VERSE") else ())

    def montrer_mois(self, m: int | None = None, rang: int = 0) -> None:
        fiches = self._fiches(m)
        self.mois, self.rang = (m, rang) if fiches else (None, 0)
        self.btn_tous.state(["!disabled" if fiches else "disabled"])
        if not fiches:
            self.page_fiche.pack_forget()
            self.arbre_detail.master.pack(fill="both", expand=True)
            return
        fiche = fiches[rang]
        self.lbl_fiche.configure(text=MOIS[m] + (f", fiche n° {fiche['numero']}" if fiche.get("numero") else "") + (f" ({rang + 1} sur {len(fiches)})" if len(fiches) > 1 else ""))
        self.btn_autre.pack(side="right") if len(fiches) > 1 else self.btn_autre.pack_forget()
        self.arbre_fiche.delete(*self.arbre_fiche.get_children())
        for x in fiche["lignes"]:
            self.arbre_fiche.insert("", "end", values=[x["libelle"], onglet_etapes.lisible(x["montant"])],
                                    tags=("titre",) if x["code"] in ("5000", "6500") else ())
        self.arbre_detail.master.pack_forget()
        self.page_fiche.pack(fill="both", expand=True)
        chemin = self._chemin()
        self.apercu.montrer(*((chemin, "") if chemin.is_file() else (None, "Ce PDF n'est plus dans le dossier.")))

    def _autre(self) -> None:
        self.montrer_mois(self.mois, (self.rang + 1) % len(self._fiches(self.mois)))
