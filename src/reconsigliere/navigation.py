"""Les boutons latéraux de la souris : revenir à l'endroit d'avant, ou avancer, comme dans un navigateur."""

from __future__ import annotations

import sys
import tkinter as tk

CHAINE = "chaine"


def sens(bouton: int, systeme: str = sys.platform) -> int:
    """-1 : revenir, 1 : avancer, 0 : un autre bouton. Tk 8.6 sous Windows les nomme 4 et 5, qui sont la molette sous Linux ; Tk 9 les nomme 8 et 9."""
    boutons = {8: -1, 9: 1}  # valeur fixe : numéros des boutons de la souris
    if systeme.startswith("win"):
        boutons |= {4: -1, 5: 1}  # valeur fixe : numéros des boutons de la souris
    return boutons.get(bouton, 0)


def lieu(fenetre) -> tuple[int, str, tuple]:
    """L'endroit affiché : (année du haut, onglet, ce que l'onglet montre). Un onglet qui a des années ou des sous-pages a une méthode `lieu`."""
    ouvert = fenetre.onglets.select()
    if ouvert == str(fenetre.page_chaine):
        return fenetre.choix_annee.valeur, CHAINE, fenetre.chaine.lieu()
    onglet = next(cle for cle, cadre in fenetre.cadres.items() if str(cadre.master) == ouvert)
    porteur = getattr(fenetre, onglet, None)
    return fenetre.choix_annee.valeur, onglet, porteur.lieu() if hasattr(porteur, "lieu") else ()


def aller(fenetre, voulu: tuple[int, str, tuple]) -> bool:
    """Montre un endroit. Faux si des cases ne sont pas enregistrées et que V veut rester : rien n'a bougé."""
    annee, onglet, detail = voulu
    if onglet == CHAINE:
        fenetre.choix_annee.remettre(annee)
        fenetre.chaine.aller(detail)
        return True
    porteur = getattr(fenetre, onglet, None)
    if hasattr(porteur, "laisser") and not porteur.laisser(detail):
        return False
    fenetre.choix_annee.remettre(annee)
    fenetre.montrer_onglet(onglet, suivre=False)   # `aller` remet l'année de l'endroit
    if hasattr(porteur, "aller") and porteur.lieu() != detail:
        porteur.aller(detail)
    fenetre.choix_annee.montrer_bande()
    return True


class Navigation:
    """Retient les endroits visités. Rien n'est écrit sur le disque : le chemin est oublié à la fermeture."""

    def __init__(self, fenetre) -> None:
        self.f = fenetre
        self.attente = ""
        self.vider()
        for geste in ("<ButtonRelease>", "<KeyRelease>", "<<ComboboxSelected>>"):
            fenetre.tk.bind_all(geste, self._geste, add="+")

    def vider(self) -> None:
        self.avant: list[tuple] = []
        self.apres: list[tuple] = []
        self.ici = lieu(self.f)

    def _geste(self, e) -> None:
        pas = sens(e.num) if e.type == tk.EventType.ButtonRelease else 0
        if pas:
            self._bouger(e.widget, pas)
        elif not self.attente:   # après le geste : la page a fini de changer
            self.attente = self.f.tk.after(1, self._apres_geste)

    def _apres_geste(self) -> None:
        self.attente = ""
        self.noter()
        self.f.choix_annee.montrer_bande()   # l'année a pu changer dans l'onglet

    def noter(self) -> None:
        """Après un geste de V : si l'endroit a changé, l'ancien est gardé pour y revenir."""
        maintenant = lieu(self.f)
        if maintenant != self.ici:
            self.avant.append(self.ici)
            self.apres.clear()
            self.ici = maintenant

    def _bouger(self, widget, pas: int) -> None:
        # Une petite fenêtre ouverte (question, choix d'une liste) se ferme d'abord. Un widget sans objet Python arrive en texte.
        if isinstance(widget, str) or widget.winfo_toplevel() is not self.f.tk or self.f.tk.tk.call("grab", "current"):
            return
        self.revenir(pas)

    def revenir(self, pas: int = -1) -> None:
        self.noter()
        pris, rendus = (self.avant, self.apres) if pas < 0 else (self.apres, self.avant)
        while pris:
            if not aller(self.f, pris[-1]):
                return
            pris.pop()
            depart = self.ici
            self.ici = lieu(self.f)
            if self.ici != depart:
                rendus.append(depart)
                return   # sinon l'endroit n'existe plus (un employé retiré) : le suivant
