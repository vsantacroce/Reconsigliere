"""4. Fiches Odoo : le détail d'un employé, avec chaque fiche PDF à côté des montants lus dedans."""

from __future__ import annotations

from tkinter import ttk

from . import config, onglet_etapes
from .affichage import px
from .apercu_pdf import ApercuPdf
from .salaires.lecture_paie import MOIS


class VueFiches(onglet_etapes.VueEtape):
    """Les douze mois de l'employé, puis, d'un clic sur un mois, sa fiche. « Tous les mois » revient au tableau."""

    def __init__(self, parent, ouvrir_source, ouvrir_pdf) -> None:
        super().__init__(parent, ouvrir_source, "Ouvrir le dossier des fiches")
        self.mois: int | None = None   # le mois dont la fiche est montrée
        self.rang = 0                  # laquelle, quand il y en a plusieurs ce mois-là
        self.barre_mois = ttk.Frame(self.page_detail)
        self.barre_mois.pack(fill="x", pady=(0, 6), before=self.arbre_detail.master)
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
        self.btn_ouvrir = ttk.Button(gauche, text="Ouvrir le PDF", command=lambda: ouvrir_pdf(self._chemin()))
        self.btn_ouvrir.pack(anchor="w", pady=(6, 0))
        self.droite = ttk.Frame(self.page_fiche)
        self.apercu = ApercuPdf(self.droite, sans_marge=True)
        self.arbre_detail.bind("<ButtonRelease-1>", self._cliquer)

    def _fiches(self, m: int | None) -> list[dict]:
        douze = (self.vue or {}).get("fiches", {}).get(self.employe)
        return douze[m] if douze and m is not None else []

    def _chemin(self):
        fiches = self._fiches(self.mois)
        if not fiches:
            return None
        return config.DOSSIER_FICHES_ODOO / fiches[self.rang].get("pdf", fiches[self.rang]["fichier"])

    def _cliquer(self, e) -> None:
        """Un clic dans la colonne d'un mois ouvre la fiche de ce mois."""
        colonne = self.arbre_detail.identify_column(e.x)
        if self.arbre_detail.identify_region(e.x, e.y) == "cell" and self._fiches(m := int(colonne[1:]) - 2 if 2 <= int(colonne[1:]) <= 13 else None):
            self.montrer_mois(m)

    def montrer_detail(self, employe: str) -> None:
        super().montrer_detail(employe)
        self.montrer_mois()   # le tableau des douze mois revient avant de replacer les boutons au-dessus
        if self.vue.get("fiches", {}).get(employe):
            self.barre_mois.pack(fill="x", pady=(0, 6), before=self.arbre_detail.master)
        else:   # une année de l'Excel de paie n'a pas de PDF
            self.barre_mois.pack_forget()
        for m, b in enumerate(self.boutons):
            b.state(["!disabled" if self._fiches(m) else "disabled"])
        self.montrer_mois()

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
        en_pdf = chemin.suffix.lower() == ".pdf"
        self.btn_ouvrir.configure(text="Ouvrir le PDF" if en_pdf else "Ouvrir le relevé Odoo")
        self.droite.pack(side="left", fill="both", expand=True) if en_pdf else self.droite.pack_forget()
        if en_pdf:
            self.apercu.montrer(*((chemin, "") if chemin.is_file() else (None, "Ce PDF n'est plus dans le dossier.")))

    def _autre(self) -> None:
        self.montrer_mois(self.mois, (self.rang + 1) % len(self._fiches(self.mois)))
