"""Le badge « Vérifié » en haut d'une page : son état, « Vérifier et verrouiller » ou « Déverrouiller », et le journal de la page.

Le même bandeau sert à tous les onglets : chacun dit comment relire, comparer et exporter sa page (classe Page).
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

from .affichage import px, taille
from . import cadenas, chaine, copies, installation, onglet_etapes, tableaux, verification

TITRE = "Vérification"
# Le vert veut dire « vérifié par V », et rien d'autre. Les autres modules passent par `signe` ou `couleur` : le contrôle le vérifie.
VERT, GRIS, ROUGE, ORANGE = "#1f8a4c", "#667085", "#b42318", "#b35900"
BLEU = "#1d4ed8"        # égal, mais pas encore vérifié
INACTIF = "#b4bac4"   # le cadenas d'un bouton gris
ACTIONS = {verification.VERIFICATION: "Vérifiée", verification.REVOCATION: "Déverrouillée", verification.REFUS: "Modification refusée"}


def dire_action(evenement: dict) -> str:
    """Ce que montre le journal. Un verrou posé par Claude ne se lit jamais comme un clic de V."""
    par = f" par {evenement['par']}" if evenement.get("par") else ""
    return ACTIONS[evenement["action"]] + par


@dataclass
class Page:
    relire: Callable[[], dict | None]          # le contenu actuel, lu dans les fichiers d'origine
    valeurs: Callable[[dict], dict]            # contenu → {libellé: valeur}, pour comparer deux versions
    actualiser: Callable[[], None]             # réafficher l'onglet
    exporter: Callable[[dict], Path]           # écrire en Excel la copie d'une vérification
    cause: str = "Le fichier d'origine a changé"       # pourquoi la page peut différer de sa copie


def poser_badge(etiquette: tk.Label, texte: str, couleur: str) -> None:
    etiquette.configure(text=texte, background=couleur, font=("Segoe UI", 11, "bold"), foreground="#ffffff", padx=12, pady=5)


def signe(nom: str, etats: chaine.Chaine | None = None) -> tuple[str, str]:
    """(texte, couleur) d'une page d'après la chaîne : verte si sa copie est intacte, ses chiffres inchangés et ses sources vérifiées."""
    statut = (etats or chaine.Chaine()).etat_page(nom).statut
    return {chaine.VERIFIEE: ("✔ Vérifié", VERT), chaine.A_REVOIR: ("À revoir", ORANGE)}.get(statut, ("À vérifier", GRIS))


def signe_etat(etat: chaine.Etat) -> str:
    """Le signe d'une valeur qui vient d'une page, écrit à côté d'elle."""
    return {chaine.VERIFIEE: "✔ Vérifié", chaine.A_REVOIR: "À revoir"}.get(etat.statut, "À vérifier")


def case(etat: chaine.Etat) -> tuple[str, str]:
    """(fond, texte) d'une case de la ligne du bas : grise sans données, verte si la page et tout ce qui y entre sont vérifiés, sinon orange."""
    return {chaine.VIDE: ("#d0d5dd", "#475467"), chaine.VERIFIEE: (VERT, "#ffffff")}.get(etat.statut, (ORANGE, "#ffffff"))


def badge_ensemble(etat: chaine.Etat, detail: str) -> tuple[str, str]:
    """Le badge d'une page dont chaque ligne se vérifie seule. `detail` : combien le sont."""
    if etat.statut == chaine.VERIFIEE:
        return "✔ VÉRIFIÉ", VERT
    return (f"À REVOIR : {detail}", ORANGE) if etat.statut == chaine.A_REVOIR else (f"À VÉRIFIER : {detail}", GRIS)


def couleur(nom: str, sinon: str = GRIS, etats: chaine.Chaine | None = None) -> str:
    """Le vert si la page est vérifiée, sinon la couleur `sinon`."""
    return VERT if signe(nom, etats)[1] == VERT else sinon


def egal(pages: list[str], etats: chaine.Chaine | None = None) -> tuple[str, str]:
    """Deux pages disent la même chose : bleu, et vert avec la coche seulement si V a vérifié les deux."""
    return ("✔ égal", VERT) if all(signe(p, etats)[1] == VERT for p in pages) else ("égal", BLEU)


def badge_verifie(le: datetime, a_revoir: bool = False) -> tuple[str, str]:
    """Le badge d'une page vérifiée : vert, ou orange si ses fichiers ou ses sources ont bougé depuis."""
    return (f"VÉRIFIÉ le {le:%d.%m.%Y à %H:%M}, À REVOIR", ORANGE) if a_revoir else (f"✔ VÉRIFIÉ le {le:%d.%m.%Y à %H:%M}", VERT)


def poser_bouton(bouton: ttk.Button, verifiee: bool, couleur: str) -> None:
    """Le même bouton sur toutes les pages, Année comptable comprise. `couleur` : celle du badge, donc verte seulement si la page est vérifiée.
    Bouton gris : une image à lui, sinon Windows pointille le cadenas."""
    bouton.configure(text="Déverrouiller" if verifiee else "Vérifier et verrouiller…", compound="left",
                     image=(cadenas.image(bouton, verifiee, couleur), "disabled", cadenas.image(bouton, verifiee, INACTIF)))


def _dire_avant(pages: list[str]) -> str:
    return f"Cette page est calculée depuis d'autres. Vérifie d'abord : {', '.join(pages)}." if pages else ""


def _raison_avant(avant: list[str]) -> str:
    """Écrite à côté du bouton gris. Quand seuls des écarts restent, il n'y a plus de page à vérifier, mais un salaire à corriger."""
    if all(x.startswith("l'écart entre l'impôt") for x in avant):
        return "Des données du canton ne sont pas celles des contrats."
    return "Vérifie d'abord les pages d'avant."


def page_tableaux(nom: Callable[[], str], titre: Callable[[], str], relire: Callable[[], dict | None], actualiser: Callable[[], None],
                  cause: str = Page.cause) -> Page:
    """Une page dont le contenu a ses tableaux sous « tableaux » (voir copies) : comparaison et Excel sont les mêmes pour toutes."""
    return Page(relire=relire, valeurs=lambda c: copies.valeurs(c["tableaux"]), actualiser=actualiser, cause=cause,
                exporter=lambda evenement: copies.exporter(nom(), titre(), evenement["contenu"]["tableaux"], evenement))


class Bandeau:
    def __init__(self, parent, fenetre, page: Page) -> None:
        self.f, self.p = fenetre, page
        fenetre.bandeaux.append(self)   # la télécommande retrouve ainsi le cadenas de la page affichée
        self.nom, self.titre = "", ""
        self.affiche: dict | None = None
        self.etat = verification.Etat()
        self.place = ttk.Frame(parent)          # garde la place du bandeau quand il est caché
        self.place.pack(fill="x")
        self.lbl_absent = ttk.Label(self.place, style="Doux.TLabel", text="")
        self.cadre = ttk.Frame(self.place)
        ligne = ttk.Frame(self.cadre)
        ligne.pack(fill="x")
        self.badge = tk.Label(ligne)
        self.badge.pack(side="left")
        self.btn_action = ttk.Button(ligne, text="", style="Verrou.TButton", command=self._agir)
        self.btn_action.pack(side="left", padx=(12, 0))
        self.empeche = ""   # pourquoi la page ne peut pas être verrouillée, quelle que soit la saisie
        self.lbl_raison = ttk.Label(ligne, foreground=ORANGE, text="")
        self.lbl_raison.pack(side="left", padx=(8, 0))
        self.btn_journal = ttk.Button(ligne, text="Journal de la page", command=self._journal)
        self.btn_journal.pack(side="left", padx=(8, 0))
        self.lbl_detail = ttk.Label(self.cadre, style="Doux.TLabel", text="", wraplength=px(960), justify="left")
        self.lbl_alerte = ttk.Label(self.cadre, foreground=ROUGE, text="", wraplength=px(960), justify="left")

    def cacher(self, raison: str = "") -> None:
        """Pas de page à vérifier ici. `raison` le dit, quand un choix suffit pour en avoir une."""
        self.f.rafraichir_chaine()
        self.cadre.pack_forget()
        self.lbl_absent.configure(text=raison)
        if raison:
            self.lbl_absent.pack(anchor="w", pady=(0, 8))
        else:
            self.lbl_absent.pack_forget()
            self.place.configure(height=1)

    def montrer(self, nom: str, titre: str, actuel: dict | None, erreur: str = "") -> dict | None:
        """Met le badge à jour et rend le contenu à afficher : la copie vérifiée, sinon le contenu actuel."""
        self.f.rafraichir_chaine()
        self.nom, self.titre, self.etat = nom, titre, verification.etat(nom)
        e = self.etat
        certifiee = e.verifiee and e.intacte
        self.affiche = e.evenement["contenu"] if certifiee else actuel
        detail, alerte = "", ""
        avant = self._avant() if self.affiche is not None else []
        if certifiee:
            commentaire = e.evenement["explication"]
            detail = commentaire if e.evenement.get("par") or not commentaire else f"Commentaire : {commentaire}"
            alerte = self._ecart(actuel, erreur)
            if avant:
                alerte = " ".join(filter(None, [alerte, f"Cette page est calculée depuis des pages qui ne sont plus vérifiées : {', '.join(avant)}."]))
            texte, couleur = badge_verifie(e.evenement["le"], bool(alerte))
        elif e.verifiee:
            texte, couleur = "COPIE VÉRIFIÉE MODIFIÉE", ROUGE
            alerte = ("La copie gardée par la vérification a été modifiée en dehors de Reconsigliere. La page montre le fichier actuel. "
                      "Déverrouille la page, contrôle la page, puis vérifie-la de nouveau.")
        else:
            texte, couleur = "À VÉRIFIER", GRIS   # les pages qui manquent sont nommées dans la chaîne, pas ici
        if e.illisibles:
            alerte = " ".join(filter(None, [alerte, "L'historique de la page n'est pas encore entièrement lisible : OneDrive n'a "
                                                    "peut-être pas fini de copier. Reviens sur cet onglet dans un instant."]))
        poser_badge(self.badge, texte, couleur)
        poser_bouton(self.btn_action, e.verifiee, couleur)
        self.empeche = ("" if e.verifiee else "L'historique n'est pas encore lisible." if e.illisibles else
                        "Rien à verrouiller ici pour l'instant." if self.affiche is None else _raison_avant(avant) if avant else "")
        self.bloquer("")
        for etiquette, contenu in ((self.lbl_detail, detail), (self.lbl_alerte, alerte)):
            etiquette.configure(text=contenu)
            etiquette.pack_forget()
            if contenu:
                etiquette.pack(anchor="w", pady=(4, 0))
        self.lbl_absent.pack_forget()
        self.cadre.pack(fill="x", pady=(0, 8))
        return self.affiche

    def bloquer(self, raison: str) -> None:
        """`raison` : ce que la page attend avant d'être verrouillée, écrit à côté du bouton gris. Vide : rien de plus à faire."""
        raison = "" if self.etat.verifiee else raison or self.empeche
        self.lbl_raison.configure(text=raison)
        self.btn_action.state(["disabled" if raison else "!disabled"])

    def nommer(self, texte: str, cacher: bool = False) -> None:
        """Après `montrer` : ce que verrouille ce bouton, quand la page a aussi d'autres cadenas. `cacher` : seulement les autres."""
        if texte:
            self.btn_action.configure(text=texte)
        for w in (self.btn_action, self.lbl_raison):
            w.pack_forget()
        if not cacher:
            self.btn_action.pack(side="left", padx=(12, 0), before=self.btn_journal)
            self.lbl_raison.pack(side="left", padx=(8, 0), before=self.btn_journal)

    def _avant(self) -> list[str]:
        """Les pages à vérifier avant celle-ci, d'après les contrats."""
        try:
            return chaine.a_verifier_avant(self.nom)
        except Exception as e:  # noqa: BLE001 - une source illisible bloque la vérification, pas l'onglet
            return [f"une page avant celle-ci, illisible ({e})"]

    def _ecart(self, actuel: dict | None, erreur: str) -> str:
        """Ce qui sépare la copie vérifiée du fichier d'origine."""
        fin = " La page garde les chiffres vérifiés."
        if erreur:
            return f"Le fichier d'origine ne peut pas être lu : {erreur}{fin}"
        if actuel is None:
            return f"Le fichier d'origine n'est plus là ou ne contient plus rien.{fin}"
        ecarts = verification.differences(self.p.valeurs(self.affiche), self.p.valeurs(actuel))
        if not ecarts:
            return ""
        libelle, avant, apres = ecarts[0]
        return (f"{self.p.cause} depuis la vérification : {len(ecarts)} valeur(s) différente(s), par exemple "
                f"{libelle} : {onglet_etapes.lisible(avant) or 'vide'} → {onglet_etapes.lisible(apres) or 'vide'}.{fin}")

    # ------------------------------------------------------------ boutons

    def _agir(self, deja_demande: bool = False) -> None:
        """`deja_demande` : V vient de répondre à la question dans la bande de la télécommande, elle n'est pas posée une deuxième fois."""
        try:
            verification.revoquer(self.nom) if self.etat.verifiee else self._verifier(deja_demande)
        except (verification.PageVerrouillee, ValueError) as e:   # l'état a changé sur un autre PC
            messagebox.showwarning(TITRE, str(e), parent=self.f.tk)
        except OSError as e:
            messagebox.showerror(TITRE, f"Enregistrement impossible : {e}", parent=self.f.tk)
        self.p.actualiser()

    def _verifier(self, deja_demande: bool = False) -> None:
        vu = self.affiche   # la page peut se réafficher derrière la question : seul ce qui était à l'écran au clic compte
        alertes = vu.get("alertes") or []
        if alertes and not deja_demande and not messagebox.askyesno(TITRE, f"Cette page a {len(alertes)} point(s) à vérifier :\n\n" + "\n".join(alertes[:5])
                                               + "\n\nLa marquer quand même comme vérifiée ?", parent=self.f.tk):
            return
        commentaire = "" if deja_demande else simpledialog.askstring(TITRE, f"Vérifier et verrouiller « {self.titre} ».\n"
                                                                                "Commentaire pour le journal (facultatif) :", parent=self.f.tk)
        if commentaire is None:
            return
        try:
            actuel = self.p.relire()
        except Exception as e:  # noqa: BLE001 - fichier ouvert ou abîmé entre-temps : chaque onglet a ses erreurs
            messagebox.showwarning(TITRE, f"La page n'a pas été vérifiée : {e}", parent=self.f.tk)
            return
        if actuel != vu:
            messagebox.showwarning(TITRE, "Le fichier d'origine vient de changer : la page n'a pas été vérifiée. "
                                          "Contrôle les nouveaux chiffres, puis recommence.", parent=self.f.tk)
            return
        if avant := self._avant():
            messagebox.showwarning(TITRE, f"La page n'a pas été vérifiée. {_dire_avant(avant)}", parent=self.f.tk)
            return
        verification.verifier(self.nom, actuel, commentaire)

    def _journal(self) -> "Journal":
        return Journal(self)


def _tableau(parent, hauteur: int, definition: list) -> ttk.Treeview:
    t = onglet_etapes.tableau(parent, hauteur)
    t.configure(columns=[str(i) for i in range(len(definition))])
    for i, (titre, largeur) in enumerate(definition):
        t.heading(str(i), text=titre)
        t.column(str(i), width=px(largeur), anchor="w", stretch=titre in ("Explication", "Valeur"))
    tableaux.regler(t)
    return t


class JournalSimple:
    """Le journal d'une page qui a son propre verrou (Année comptable) : [(quand, action, explication)]."""

    def __init__(self, parent, titre: str, lignes: list[tuple]) -> None:
        self.fenetre = tk.Toplevel(parent)
        self.fenetre.title(f"Journal : {titre}")
        self.fenetre.geometry(taille(self.fenetre, 820, 420))
        corps = ttk.Frame(self.fenetre, padding=12)
        corps.pack(fill="both", expand=True)
        ttk.Button(corps, text="Fermer", command=self.fenetre.destroy).pack(side="bottom", anchor="e", pady=(8, 0))
        self.arbre = _tableau(corps, 12, [("Quand", 140), ("Action", 260), ("Explication", 380)])
        for le, action, explication in lignes:
            self.arbre.insert("", "end", values=[f"{le:%d.%m.%Y %H:%M}", action, explication])


class Journal:
    """Tous les événements de la page, le plus récent en haut ; en dessous, ce qui a changé depuis la copie précédente."""

    def __init__(self, bandeau: Bandeau) -> None:
        self.b = bandeau
        evenements, illisibles = verification.journal(bandeau.nom)
        self.evenements = evenements[::-1]
        self.fenetre = tk.Toplevel(bandeau.f.tk)
        self.fenetre.title(f"Journal : {bandeau.titre}")
        self.fenetre.geometry(taille(self.fenetre, 940, 560))
        corps = ttk.Frame(self.fenetre, padding=12)
        corps.pack(fill="both", expand=True)
        ttk.Label(corps, style="Chemin.TLabel", text=bandeau.titre).pack(anchor="w", pady=(0, 6))
        if illisibles:
            ttk.Label(corps, foreground=ROUGE, text=f"{len(illisibles)} fichier(s) de l'historique pas encore lisible(s).").pack(anchor="w")
        bas = ttk.Frame(corps)
        bas.pack(side="bottom", fill="x", pady=(8, 0))
        self.btn_copie = ttk.Button(bas, text="Ouvrir cette copie (Excel)", command=self._ouvrir_copie)
        self.btn_copie.pack(side="left")
        ttk.Button(bas, text="Fermer", command=self.fenetre.destroy).pack(side="right")

        self.arbre = _tableau(corps, 7, [("Quand", 140), ("Action", 220), ("PC", 150), ("Explication", 440)])
        self.lbl = ttk.Label(corps, text="", wraplength=px(900), justify="left")
        self.lbl.pack(anchor="w", pady=(8, 4))
        self.changements = _tableau(corps, 8, [("Valeur", 460), ("Avant", 210), ("Après", 210)])
        for i, x in enumerate(self.evenements):
            self.arbre.insert("", "end", iid=str(i), tags=(x["action"],), values=[
                f"{x['le']:%d.%m.%Y %H:%M}", dire_action(x), x["pc"], x["explication"]])
        self.arbre.tag_configure(verification.VERIFICATION, foreground=VERT)
        self.arbre.tag_configure(verification.REFUS, foreground=ROUGE)
        self.arbre.bind("<<TreeviewSelect>>", lambda _e: self._choisir())
        self.btn_copie.state(["disabled"])
        if self.evenements:
            self.arbre.selection_set("0")
            self._choisir()
        else:
            self.lbl.configure(text="Cette page n'a encore jamais été vérifiée.")

    def _choisi(self) -> int | None:
        choix = self.arbre.selection()
        return int(choix[0]) if choix else None

    def _choisir(self) -> None:
        self.changements.delete(*self.changements.get_children())
        i = self._choisi()
        if i is None:
            return
        x = self.evenements[i]
        copie = x["action"] == verification.VERIFICATION
        self.btn_copie.state(["!disabled" if copie else "disabled"])
        explication = f"Explication : {x['explication']}" if x["explication"] else "Pas d'explication."
        if not copie:
            self.lbl.configure(text=explication)
            return
        if not verification.est_intacte(x):
            explication += " Attention : cette copie a été modifiée en dehors de Reconsigliere."
        precedente = next((y for y in self.evenements[i + 1:] if y["action"] == verification.VERIFICATION), None)
        if precedente is None:
            self.lbl.configure(text=f"{explication} C'est la première copie de cette page.")
            return
        ecarts = verification.differences(self.b.p.valeurs(precedente["contenu"]), self.b.p.valeurs(x["contenu"]))
        self.lbl.configure(text=f"{explication} Changements depuis la copie du {precedente['le']:%d.%m.%Y à %H:%M} : {len(ecarts) or 'aucun'}.")
        for libelle, avant, apres in ecarts:
            self.changements.insert("", "end", values=[libelle, onglet_etapes.lisible(avant), onglet_etapes.lisible(apres)])

    def _ouvrir_copie(self) -> None:
        i = self._choisi()
        if i is None:
            return
        try:
            installation.ouvrir(self.b.p.exporter(self.evenements[i]))
        except Exception as e:  # noqa: BLE001 - copie ouverte dans Excel ou disque plein : l'historique reste utilisable
            messagebox.showerror(TITRE, f"Ouverture impossible : {e}", parent=self.fenetre)
