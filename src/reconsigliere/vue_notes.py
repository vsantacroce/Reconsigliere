"""Les notes dans la fenêtre : en jaune au-dessus de la page concernée, le bouton « Notes » avec la liste, et la petite fenêtre pour écrire."""

from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from .affichage import px, taille
from . import annee_choisie, chaine, employes, notes, vue_chaine
from .contrats import CONTRATS, PAGE

TITRE = "Notes"
FOND, BORD, ENCRE, GRIS = "#fff7cc", "#e0b400", "#1d2939", "#667085"
MONTREES = 3        # valeur fixe : au plus, au-dessus d'une page ; les autres sont dans la liste
LETTRES = 260       # valeur fixe : le début d'une longue note ; un clic la montre entière
LETTRES_UNE_LIGNE = 120   # valeur fixe : plusieurs notes, une ligne chacune : la page garde sa place
ETATS = {notes.NOTE: "Note", notes.A_FAIRE: "À faire", notes.FAIT: "Fait"}
CASES = {notes.NOTE: "", notes.A_FAIRE: "☐", notes.FAIT: "☑"}
TOUTES, AUCUN, AUCUNE = "Toutes", "Aucun", "Aucune"


def nom_employe(cle: str) -> str:
    if not cle:
        return ""
    try:
        return employes.lire(cle)["nom"]
    except (employes.FormatInconnu, OSError, KeyError):
        return cle


def titre_page(cle: str) -> str:
    return CONTRATS[cle].titre if cle in CONTRATS else cle


def jour(n: dict) -> str:
    return f"{datetime.fromisoformat(n['le']):%d.%m.%Y}"


class Notes:
    def __init__(self, fenetre, barre, rang: int, colonne: int) -> None:
        """Le bouton prend la place libre à la fin des onglets."""
        self.f = fenetre
        self.liste: Liste | None = None
        self.montre: tuple | None = None
        cadre = tk.Frame(barre)
        cadre.grid(row=rang, column=colonne, sticky="nsew", padx=(0, 4), pady=(0, 4))
        style = {"font": ("Segoe UI", 11), "background": FOND, "activebackground": BORD, "foreground": ENCRE, "relief": "flat", "cursor": "hand2", "pady": 0}
        self.btn_plus = tk.Button(cadre, text="+", command=self.nouvelle, **style)
        self.btn_plus.pack(side="right", fill="y", padx=(2, 0))
        self.btn_liste = tk.Button(cadre, text=TITRE, command=self.ouvrir_liste, **style)
        self.btn_liste.pack(side="left", fill="both", expand=True)
        large, haut = (f(self.btn_plus) + f(self.btn_liste) for f in (tk.Misc.winfo_reqwidth, tk.Misc.winfo_reqheight))
        cadre.configure(width=large, height=1 if colonne else haut // 2)   # la hauteur est celle des onglets d'à côté
        cadre.pack_propagate(False)

    def construire_bande(self, parent, avant) -> None:
        self.avant, self.bande = avant, tk.Frame(parent, background=BORD)

    # ------------------------------------------------------------ l'endroit affiché

    def endroit(self) -> tuple[str, str, int | None]:
        """(page, employé ouvert, année) de ce qui est affiché. La chaîne n'est pas une page."""
        ouvert = self.f.onglets.select()
        onglet = next((cle for cle, cadre in self.f.cadres.items() if str(cadre.master) == ouvert), None)
        if onglet is None:
            return "", "", self.f.choix_annee.valeur
        page, annee = vue_chaine.page_affichee(self.f, onglet)
        _nom, porteur = self.f.page_montree()
        nom = porteur.employe_montre() if hasattr(porteur, "employe_montre") else ""
        return page, employes.cle(nom) if nom else "", annee or self.f.choix_annee.valeur

    def suivre(self) -> None:
        """Après un geste ou un changement : les notes de l'endroit affiché. Ne redessine que si quelque chose a changé."""
        toutes, abimees = notes.lister() if self.f.dossier else ([], [])
        page, employe, annee = self.endroit()
        voulues = notes.ici(toutes, page, employe, annee)
        etat = (page, employe, annee, [(n["id"], n["le"]) for n in toutes], abimees)
        if etat == self.montre:
            return
        self.montre = etat
        self.btn_liste.configure(text=f"{TITRE} ({ouvertes})" if (ouvertes := sum(n["etat"] != notes.FAIT for n in toutes)) else TITRE)
        self._dessiner(voulues, employe)
        if self.liste:
            self.liste.remplir(toutes, abimees)

    def _dessiner(self, voulues: list[dict], employe: str) -> None:
        for w in self.bande.winfo_children():
            w.destroy()
        if not voulues:
            self.bande.pack_forget()
            return
        for n in voulues[:MONTREES]:
            self._ligne(n, employe, LETTRES if len(voulues) == 1 else LETTRES_UNE_LIGNE)
        if reste := len(voulues) - MONTREES if len(voulues) > MONTREES else 0:
            b = tk.Label(self.bande, text=f"et {reste} autre{'s' if reste > 1 else ''}", background=FOND, foreground=ENCRE, font=("Segoe UI", 10), anchor="w", cursor="hand2",
                         padx=px(10))
            b.pack(fill="x", padx=1, pady=(0, 1))
            b.bind("<Button-1>", lambda _e: self.ouvrir_liste())
        self.bande.pack(fill="x", pady=(0, 6), before=self.avant)

    def placer(self) -> None:
        """Toujours juste au-dessus de la page, sous la bande de l'année et celle de Claude : à appeler quand l'une d'elles s'affiche."""
        if self.bande.winfo_manager():
            self.bande.pack(before=self.avant)

    def _ligne(self, n: dict, employe: str, lettres: int) -> None:
        ligne = tk.Frame(self.bande, background=FOND, cursor="hand2")
        ligne.pack(fill="x", padx=1, pady=1)
        tete = [] if not n["employe"] or notes.meme_personne(n["employe"], employe) else [nom_employe(n["employe"])]
        texte = " ".join(n["texte"].split())
        texte = texte if len(texte) <= lettres else texte[:lettres].rstrip() + "…"
        quand = tk.Label(ligne, text=jour(n), background=FOND, foreground=GRIS, font=("Segoe UI", 9))
        quand.pack(side="right", anchor="n", padx=px(8), pady=px(4))
        case = self.case(ligne, n, FOND)
        case.pack(side="left", anchor="n", padx=(px(8), 0))
        for t in tete:
            tk.Label(ligne, text=t, background=FOND, foreground=ENCRE, font=("Segoe UI", 11, "bold")).pack(side="left", anchor="n", padx=(px(10), 0), pady=px(3))
        corps = tk.Label(ligne, text=texte, background=FOND, foreground=ENCRE, font=("Segoe UI", 11), justify="left", anchor="w")
        corps.pack(side="left", fill="x", expand=True, padx=px(10), pady=px(3))
        corps.bind("<Configure>", lambda e: e.widget.configure(wraplength=max(200, e.width - 6)))   # valeur fixe : le texte va à la ligne
        for w in (ligne, *(x for x in ligne.winfo_children() if x is not case)):
            w.bind("<Button-1>", lambda _e, i=n["id"]: self.ouvrir(i))

    # ------------------------------------------------------------ gestes

    def case(self, parent, n: dict, fond: str) -> tk.Label:
        """La case « à faire » : un clic la coche, un autre la décoche. Vide pour une simple note."""
        b = tk.Label(parent, text=CASES[n["etat"]], background=fond, foreground=ENCRE, font=("Segoe UI", 15), cursor="hand2" if CASES[n["etat"]] else "", padx=0, pady=0)
        if CASES[n["etat"]]:
            b.bind("<Button-1>", lambda _e: self.cocher(n))
        return b

    def cocher(self, n: dict) -> None:
        try:
            notes.modifier(n["id"], n["le"], etat=notes.A_FAIRE if n["etat"] == notes.FAIT else notes.FAIT)
        except (notes.NoteInvalide, OSError) as e:
            messagebox.showwarning(TITRE, str(e), parent=self.f.tk)
        self.f.tk.after_idle(self.suivre)   # la ligne cliquée est redessinée après le clic

    def nouvelle(self) -> None:
        if self.f.dossier is None:
            return
        page, employe, annee = self.endroit()
        FenetreNote(self, None, {"texte": "", "etat": notes.NOTE, "employe": employe if employe in employes.liste() else "", "page": page, "annee": annee})

    def ouvrir(self, ident: str) -> None:
        for w in self.f.tk.winfo_children():   # déjà ouverte : elle passe devant, sa saisie reste
            if isinstance(w, FenetreNote) and w.note and w.note["id"] == ident:
                w.lift()
                return
        try:
            n = notes.lire(ident)
        except notes.NoteInvalide as e:
            messagebox.showwarning(TITRE, str(e), parent=self.f.tk)
            self.suivre()
            return
        FenetreNote(self, n, {c: n[c] for c in notes.CHAMPS})

    def ouvrir_liste(self) -> None:
        if self.f.dossier is None:
            return
        if self.liste:
            self.liste.fenetre.destroy()
        self.liste = Liste(self)
        self.liste.remplir(*notes.lister())


class FenetreNote(tk.Toplevel):
    """Écrire, modifier ou effacer une note."""

    def __init__(self, vue: Notes, note: dict | None, valeurs: dict) -> None:
        super().__init__(vue.f.tk)
        self.vue, self.note, self.depart = vue, note, valeurs
        self.title("Note" if note else "Nouvelle note")
        self.transient(vue.f.tk)
        cadre = ttk.Frame(self, padding=14)
        cadre.pack(fill="both", expand=True)
        self.texte = tk.Text(cadre, width=64, height=7, wrap="word", font=("Segoe UI", 12), background=FOND, relief="solid", borderwidth=1, padx=8, pady=6, undo=True)
        self.texte.insert("1.0", valeurs["texte"])
        self.texte.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
        cles = employes.liste()
        self.employes = {AUCUN: "", **{nom_employe(c): c for c in dict.fromkeys([*cles, valeurs["employe"]]) if c}}
        self.pages = {AUCUNE: "", **{x.titre: c for c, x in CONTRATS.items() if x.genre == PAGE}}
        annees = annee_choisie.proposees(chaine.annees(), valeurs["annee"], vue.f.choix_annee.valeur)
        self.v_employe = self._choix(cadre, 1, "Employé", list(self.employes), self._nom(self.employes, valeurs["employe"]))
        self.v_page = self._choix(cadre, 2, "Page", list(self.pages), self._nom(self.pages, valeurs["page"]))
        self.v_annee = self._choix(cadre, 3, "Année", [TOUTES, *annees], str(valeurs["annee"] or TOUTES))
        self.v_etat = self._choix(cadre, 4, "État", list(ETATS.values()), ETATS[valeurs["etat"]])
        bas = ttk.Frame(cadre)
        bas.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.btn_enregistrer = ttk.Button(bas, text="Enregistrer", style="Verrou.TButton", command=self.enregistrer)
        self.btn_enregistrer.pack(side="right")
        ttk.Button(bas, text="Annuler", command=self.fermer).pack(side="right", padx=(0, 6))
        if note:
            self.btn_effacer = ttk.Button(bas, text="Effacer", command=self.effacer)
            self.btn_effacer.pack(side="left")
        cadre.columnconfigure(1, weight=1)
        cadre.rowconfigure(0, weight=1)
        self.protocol("WM_DELETE_WINDOW", self.fermer)
        self.bind("<Escape>", lambda _e: self.fermer())
        self.bind("<Control-Return>", lambda _e: self.enregistrer())
        self.texte.focus_set()

    @staticmethod
    def _nom(choix: dict[str, str], cle: str) -> str:
        return next((nom for nom, c in choix.items() if c == cle), next(iter(choix)))

    @staticmethod
    def _choix(cadre, rang: int, mot: str, valeurs: list[str], choisi: str) -> tk.StringVar:
        v = tk.StringVar(value=choisi)
        ttk.Label(cadre, text=mot).grid(row=rang, column=0, sticky="w", padx=(0, 12), pady=3)
        ttk.Combobox(cadre, textvariable=v, values=valeurs, state="readonly", width=40).grid(row=rang, column=1, sticky="w", pady=3)
        return v

    def valeurs(self) -> dict:
        annee = self.v_annee.get()
        return {"texte": self.texte.get("1.0", "end").strip(), "employe": self.employes[self.v_employe.get()], "page": self.pages[self.v_page.get()],
                "annee": int(annee) if annee != TOUTES else None, "etat": next(e for e, nom in ETATS.items() if nom == self.v_etat.get())}

    def modifie(self) -> bool:
        return self.valeurs() != {**self.depart, "texte": self.depart["texte"].strip()}

    def fermer(self) -> None:
        if not self.modifie() or messagebox.askyesno(TITRE, "Cette note n'est pas enregistrée. Fermer quand même ?", parent=self):
            self.destroy()

    def _faire(self, action) -> None:
        try:
            action()
        except (notes.NoteInvalide, OSError) as e:
            messagebox.showwarning(TITRE, str(e), parent=self)
            return
        self.destroy()
        self.vue.suivre()

    def enregistrer(self) -> None:
        if self.note and not self.modifie():
            self.destroy()
            return
        v = self.valeurs()
        self._faire(lambda: notes.modifier(self.note["id"], self.note["le"], **v) if self.note else notes.creer(**v))

    def effacer(self) -> None:
        if messagebox.askyesno(TITRE, "Effacer cette note ?", parent=self):
            self._faire(lambda: notes.effacer(self.note["id"], self.note["le"]))


class Liste:
    """Toutes les notes, dans l'ordre où elles ont été écrites ; ce qui est fait est à la fin. Un clic ouvre la note, un clic sur la case la coche."""

    def __init__(self, vue: Notes) -> None:
        self.vue, self.fenetre = vue, tk.Toplevel(vue.f.tk)
        self.fenetre.title(TITRE)
        self.fenetre.geometry(taille(self.fenetre, 1100, 620))
        self.fenetre.bind("<Destroy>", lambda e: self._fermee() if e.widget is self.fenetre else None)
        corps = ttk.Frame(self.fenetre, padding=12)
        corps.pack(fill="both", expand=True)
        bas = ttk.Frame(corps)
        bas.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(bas, text="Nouvelle note", command=vue.nouvelle).pack(side="left")
        ttk.Button(bas, text="Fermer", command=self.fenetre.destroy).pack(side="right")
        self.lbl = ttk.Label(bas, text="", foreground="#c2410c")
        self.lbl.pack(side="left", padx=(12, 0))
        zone = ttk.Frame(corps)
        zone.pack(fill="both", expand=True)
        self.lignes = tk.Frame(vue.f._page_defilante(zone), background=BORD)
        self.lignes.pack(fill="x")

    def _fermee(self) -> None:
        if self.vue.liste is self:
            self.vue.liste = None

    def remplir(self, toutes: list[dict], abimees: list[str]) -> None:
        for w in self.lignes.winfo_children():
            w.destroy()
        for n in sorted(toutes, key=lambda n: n["etat"] == notes.FAIT):
            self._ligne(n)
        self.lbl.configure(text=f"Illisible : {', '.join(abimees)}" if abimees else "")

    def _ligne(self, n: dict) -> None:
        fait = n["etat"] == notes.FAIT
        fond, encre = ("#f2f4f7", GRIS) if fait else (FOND, ENCRE)
        ligne = tk.Frame(self.lignes, background=fond, cursor="hand2")
        ligne.pack(fill="x", padx=1, pady=(1, 0))
        colonne = tk.Frame(ligne, background=fond, width=px(34), height=px(26))
        colonne.pack(side="left", anchor="n", padx=(px(6), 0))
        colonne.pack_propagate(False)
        self.vue.case(colonne, n, fond).pack()
        tk.Label(ligne, text=jour(n), background=fond, foreground=GRIS, font=("Segoe UI", 9)).pack(side="right", anchor="n", padx=px(8), pady=px(5))
        ou = ", ".join(str(x) for x in (nom_employe(n["employe"]), titre_page(n["page"]), n["annee"]) if x)
        corps = tk.Frame(ligne, background=fond)
        corps.pack(side="left", fill="x", expand=True, pady=px(3))
        textes = [tk.Label(corps, text=ou, background=fond, foreground=encre, font=("Segoe UI", 10, "bold"), anchor="w")] if ou else []
        textes.append(tk.Label(corps, text=n["texte"], background=fond, foreground=encre, justify="left", anchor="w",
                               font=("Segoe UI", 11, "overstrike") if fait else ("Segoe UI", 11)))
        for t in textes:
            t.pack(fill="x")
        textes[-1].bind("<Configure>", lambda e: e.widget.configure(wraplength=max(200, e.width - 6)))   # valeur fixe : le texte va à la ligne
        for w in (ligne, corps, *textes):
            w.bind("<Button-1>", lambda _e: self.vue.ouvrir(n["id"]))
