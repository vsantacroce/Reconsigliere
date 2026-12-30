"""Les cases de la page LPP : la liste des employés pour l'année, puis les douze mois d'un employé, chacun avec son cadenas."""

from __future__ import annotations

import tkinter as tk
from tkinter import StringVar, messagebox, ttk

from .affichage import px
from . import assurances, bandeau_verification, cadenas, chaine, lpp, saisie_assurance, tableaux, verification
from .assurances import MOIS

CADENAS = 17                 # valeur fixe : hauteur du cadenas dans une ligne, à 100 %
FOND_ORANGE = "#ffe2b8"      # les mois ne sont pas tous pareils
LIGNE = 2                    # valeur fixe : blanc au-dessus et au-dessous d'un texte ; les douze mois et leur total se voient ensemble
CREUX = "#98a2b3"            # un mois sans montant


class VueLpp:
    """`o` : la page Assurances, qui garde la saisie (`o.saisie`) et l'enregistre."""

    def __init__(self, o, parent) -> None:
        """`parent` : une page qui défile. La ligne du total reste visible dans une petite fenêtre."""
        self.o, self.parent = o, ttk.Frame(parent)
        self.reglage = tableaux.ReglageGrille(self.parent, total_en_bas=True, total_a_droite=False)
        self.employe = ""                      # vide : la liste
        self.fond = ttk.Style(parent).lookup("TFrame", "background") or parent.winfo_toplevel().cget("background")
        self.vars: dict[str, StringVar] = {}
        self.entrees: dict[str, tk.Entry] = {}

    # ------------------------------------------------------------ outils

    def _texte(self, r: int, c: int, texte: str, fond: str = "", gras: bool = False, couleur: str = "", colle: str = "e") -> tk.Label:
        etiquette = tk.Label(self.parent, text=texte, font=tableaux.GRAS if gras else tableaux.NORMAL, anchor=colle, padx=px(6), pady=px(LIGNE))
        etiquette.configure(background=fond or self.fond)
        if couleur:
            etiquette.configure(foreground=couleur)
        etiquette.grid(row=r, column=c, sticky="ew", padx=1, pady=(0, 1))
        return etiquette

    @staticmethod
    def _chf(v: float | None) -> str:
        return "–" if v is None else f"{v:,.2f}".replace(",", "'")

    def _nombres(self, nom: str) -> list[tuple]:
        """Les douze mois en nombres ; une case qui n'est pas un nombre compte comme vide."""
        def lu(t):
            try:
                return assurances.nombre(t or "", "CHF")
            except assurances.SaisieInvalide:
                return None
        mois = [tuple(lu(t) for t in paire) for paire in lpp.douze(self.o.saisie, nom)]
        for m, _nom in enumerate(MOIS, 1):   # un mois verrouillé montre sa copie
            e = self.fermes.get(lpp.page(nom, self.o.annee, m))
            if e and e.verifiee and e.intacte:
                mois[m - 1] = (e.evenement["contenu"]["sal"], e.evenement["contenu"]["emp"])
        return mois

    def connus(self) -> list[int]:
        """Les mois remplis de l'employé ouvert."""
        return lpp.resumer(self._nombres(self.employe)).connus

    def cacher(self) -> None:
        for w in self.parent.winfo_children():
            w.destroy()
        self.parent.pack_forget()

    def montrer(self) -> None:
        self.cacher()
        self.parent.pack(anchor="nw")
        self.vars, self.entrees = {}, {}
        self.fermes, self.etats = {} if self.o.verrouillee else lpp.verrous(self.o.annee), chaine.Chaine()
        if self.employe not in lpp.noms(self.o.saisie):
            self.employe = ""
        self.o.montrer_liste_lpp(not self.employe)
        self._detail() if self.employe else self._liste()

    def ouvrir(self, nom: str) -> None:
        self.employe = nom
        self.o._montrer_serie(self.o.serie)

    # ------------------------------------------------------------ la liste

    def _liste(self) -> None:
        for c, t in enumerate(["", "Employé", "Employeur", "Total, CHF", "Mois connus", ""]):
            self._texte(0, c, t, couleur=bandeau_verification.GRIS, colle="w" if c > 3 else "e")
        self.lbl_annee = ttk.Label(self.parent, text=str(self.o.annee), style="Titre.TLabel")
        self.lbl_annee.grid(row=0, column=0, sticky="w", padx=(px(6), 0))
        sommes, r = [0.0, 0.0], 0
        for r, nom in enumerate(lpp.noms(self.o.saisie), 1):
            x = lpp.resumer(self._nombres(nom))
            fond = FOND_ORANGE if x.differe else ""
            total = None if x.sal is None else x.sal + x.emp
            ligne = [self._texte(r, 0, nom, couleur=bandeau_verification.BLEU, colle="w"),
                     *(self._texte(r, c, self._chf(v), fond) for c, v in enumerate((x.sal, x.emp, total), 1)),
                     self._texte(r, 4, lpp.periode(x.connus), couleur=bandeau_verification.GRIS if len(x.connus) == len(MOIS) else bandeau_verification.ORANGE, colle="w")]
            pages = [lpp.page(nom, self.o.annee, m) for m, _t in enumerate(MOIS, 1)]
            n = sum(p in self.fermes for p in pages)
            if n:
                tons = {self._ton(nom, m) for m, p in enumerate(pages, 1) if p in self.fermes}
                ton = bandeau_verification.ORANGE if bandeau_verification.ORANGE in tons else tons.pop() if n == len(pages) else bandeau_verification.GRIS
                verrou = self._texte(r, 5, f" {n}/{len(MOIS)}", couleur=ton, colle="w")
                verrou.configure(image=cadenas.image(verrou, True, ton, CADENAS), compound="left")
                ligne.append(verrou)
            for w in ligne:
                w.configure(cursor="hand2")
                w.bind("<Button-1>", lambda _e, n=nom: self.ouvrir(n))
            for i, v in enumerate((x.sal, x.emp)):
                sommes[i] += v or 0
        self._texte(r + 1, 0, "Total", gras=True, colle="w")
        for c, v in enumerate((*sommes, sum(sommes)), 1):
            self._texte(r + 1, c, self._chf(v), gras=True)
        self._finir(r + 1)

    def _finir(self, r: int) -> None:
        """La ligne du total va jusqu'au bord : dans une petite fenêtre, sa copie cache la ligne qui passe dessous."""
        for c in (4, 5):   # le cadenas et « recopier »
            self._texte(r, c, "", gras=True)

    # ------------------------------------------------------------ un employé

    def _ton(self, nom: str, m: int) -> str:
        """La couleur du cadenas fermé d'un mois, d'après la chaîne : orange s'il n'est plus comme sa copie."""
        return bandeau_verification.couleur(lpp.page(nom, self.o.annee, m), bandeau_verification.ORANGE, self.etats)

    def _detail(self) -> None:
        nom, annee = self.employe, self.o.annee
        haut = ttk.Frame(self.parent)
        haut.grid(row=0, column=0, columnspan=6, sticky="ew", pady=(0, 2))
        ttk.Button(haut, text="←  Tous les employés", command=lambda: self.ouvrir("")).pack(side="left")
        ttk.Label(haut, text=f"{nom}, {annee}", style="ListeBanque.TLabel").pack(side="left", padx=(12, 0))
        for c, t in enumerate(["", "Employé", "Employeur", "Total, CHF"]):
            self._texte(1, c, t, couleur=bandeau_verification.GRIS)
        nombres, codes = self._nombres(nom), assurances.codes_lpp(nom)
        recent = lpp.resumer(nombres)
        self.totaux, self.libelles = {}, {}
        for m, paire in enumerate(nombres, 1):
            r, nom_page = m + 1, lpp.page(nom, annee, m)
            ferme = nom_page in self.fermes
            self.libelles[m] = self._texte(r, 0, MOIS[m - 1].capitalize(), colle="w")
            for c, code in enumerate(codes, 1):
                if ferme or self.o.verrouillee:   # rien à écrire : le montant, sans case
                    self._texte(r, c, self._chf(paire[c - 1]))
                    continue
                v = StringVar(master=self.o.f.tk, value=lpp.douze(self.o.saisie, nom)[m - 1][c - 1] or "")
                e = tk.Entry(self.parent, textvariable=v, width=9, justify="right", font=tableaux.NORMAL, relief="flat", background="#ffffff",
                             highlightthickness=1, highlightbackground=CREUX, highlightcolor=bandeau_verification.BLEU)
                e.grid(row=r, column=c, sticky="e", padx=px(3))
                v.trace_add("write", lambda *_a, m=m, code=code, v=v: self._ecrire(m, code, v.get()))
                self.vars[f"{m}|{code}"], self.entrees[f"{m}|{code}"] = v, e
            self.totaux[m] = self._texte(r, 3, "")
            if not self.o.verrouillee:
                self._cadenas(r, m, ferme)
            if not (ferme or self.o.verrouillee) and m < len(MOIS):
                fleche = self._texte(r, 5, "↓ recopier", couleur=bandeau_verification.BLEU, colle="w")
                fleche.configure(cursor="hand2")
                fleche.bind("<Button-1>", lambda _e, m=m: self._recopier(m))
        r = len(MOIS) + 2
        self._texte(r, 0, "Année", gras=True, colle="w")
        self.annuels = [self._texte(r, c, "", gras=True) for c in (1, 2, 3)]
        self._finir(r)
        if not self.o.verrouillee:
            ouverts = [m for m in recent.connus if lpp.page(nom, annee, m) not in self.fermes]
            tous = ttk.Button(haut, text=f"Verrouiller ses {len(ouverts)} mois" if len(ouverts) > 1 else "Verrouiller son mois", style="Verrou.TButton", compound="left",
                              command=lambda: self._verrouiller(ouverts))
            tous.configure(image=(cadenas.image(tous, True, bandeau_verification.GRIS), "disabled", cadenas.image(tous, True, bandeau_verification.INACTIF)))
            tous.state(["!disabled" if ouverts else "disabled"])
            tous.pack(side="right", padx=(12, 0))
            if not any(lpp.page(nom, annee, m) in self.fermes for m, _t in enumerate(MOIS, 1)):
                ttk.Button(self.parent, text="Retirer cet employé", command=lambda: self.o._retirer_employe(nom)).grid(
                    row=1, column=4, columnspan=2, sticky="e")
        self._peindre()

    def _cadenas(self, r: int, m: int, ferme: bool) -> None:
        ton = self._ton(self.employe, m) if ferme else CREUX
        texte = "" if not ferme else " À revoir" if ton == bandeau_verification.ORANGE else " Verrouillé"
        b = tk.Label(self.parent, image=cadenas.image(self.parent, ferme, ton, CADENAS), compound="left", cursor="hand2", foreground=ton, background=self.fond,
                     font=tableaux.NORMAL, text=texte)
        b.grid(row=r, column=4, sticky="w", padx=(6, 0))
        b.bind("<Button-1>", lambda _e: self._deverrouiller(m) if ferme else self._verrouiller([m]))

    def _peindre(self) -> None:
        """Les totaux, et en orange les mois qui ne sont pas comme le plus récent."""
        nombres = self._nombres(self.employe)
        recent = lpp.resumer(nombres)
        for m, (sal, emp) in enumerate(nombres, 1):
            total = None if None in (sal, emp) else sal + emp
            autre = total is not None and (sal, emp) != (recent.sal, recent.emp)
            self.totaux[m].configure(text=self._chf(total))
            fond = FOND_ORANGE if autre else self.fond
            for w in (self.totaux[m], self.libelles[m]):
                w.configure(background=fond)
        for etiquette, v in zip(self.annuels, (sum(p[0] or 0 for p in nombres), sum(p[1] or 0 for p in nombres), sum((p[0] or 0) + (p[1] or 0) for p in nombres))):
            etiquette.configure(text=self._chf(v))
        self.reglage.prevoir()   # la copie du total, en bas d'une petite fenêtre

    # ------------------------------------------------------------ gestes

    def _ecrire(self, m: int, code: str, texte: str) -> None:
        self.o.saisie = lpp.poser(self.o.saisie, m, {code: texte})
        self.o._saisie_changee()
        self._peindre()

    def _recopier(self, m: int) -> None:
        """Ce mois est recopié sur les suivants qui sont vides. Un autre montant n'est remplacé que si V le dit ; un mois verrouillé, jamais."""
        textes, nombres = lpp.douze(self.o.saisie, self.employe), self._nombres(self.employe)
        if None in nombres[m - 1]:
            return
        ouverts = [s for s in range(m + 1, len(MOIS) + 1) if lpp.page(self.employe, self.o.annee, s) not in self.fermes]
        autres = [s for s in ouverts if any(textes[s - 1]) and nombres[s - 1] != nombres[m - 1]]
        if autres:
            reponse = messagebox.askyesnocancel("Assurances", f"Il y a déjà un autre montant en {', '.join(MOIS[s - 1] for s in autres)}.\n\n"
                                                "Oui : le remplacer aussi.\nNon : remplir seulement les mois vides.", parent=self.o.f.tk)
            if reponse is None:
                return
            if not reponse:
                ouverts = [s for s in ouverts if s not in autres]
        for s in ouverts:
            self.o.saisie = lpp.poser(self.o.saisie, s, dict(zip(assurances.codes_lpp(self.employe), textes[m - 1])))
        self.o._montrer_serie(self.o.serie)

    def _verrouiller(self, les_mois: list[int]) -> None:
        """Ce qui est à l'écran est enregistré, puis verrouillé : un seul clic."""
        if not self.o.enregistre or self.o._modifie():
            if not self.o._enregistrer():
                return
        try:
            lpp.verrouiller(self.o.annee, self.employe, les_mois)
        except (assurances.SaisieInvalide, verification.PageVerrouillee, OSError) as e:
            messagebox.showwarning("Assurances", str(e), parent=self.o.f.tk)
        self.o._apres_verification()

    def _deverrouiller(self, m: int) -> None:
        try:
            verification.revoquer(lpp.page(self.employe, self.o.annee, m))
        except ValueError:
            pass   # déjà déverrouillé sur un autre PC : la page se relit
        except OSError as e:
            messagebox.showerror("Assurances", str(e), parent=self.o.f.tk)
        self.o._apres_verification()
