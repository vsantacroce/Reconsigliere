"""Le cadenas ouvert ou fermé, dessiné point par point : net à tous les agrandissements de Windows, sans dépendre d'une police."""

from __future__ import annotations

import base64
import struct
import tkinter as tk
import zlib

from .affichage import px

CASES = 24                            # valeur fixe : le dessin est pensé sur une grille de 24 cases
FINESSE = 4                           # valeur fixe : essais par point et par sens, pour des bords lisses
CORPS = (4, 11, 20, 22, 2)            # valeur fixe : gauche, haut, droite, bas et arrondi, en cases
ANSE = (9, 5.5, 3.2)                  # valeur fixe : hauteur du centre, rayon dehors et rayon dedans
FERME, OUVERT = 12, 18.5              # valeur fixe : centre de l'anse ; ouverte, elle ne tient plus que par un côté
SERRURE = (12, 16, 1.8)               # valeur fixe : centre et rayon du trou


def _plein(x: float, y: float, ferme: bool) -> bool:
    """Le point (x, y) du dessin est coloré."""
    gauche, haut, droite, bas, rond = CORPS
    dx, dy = max(gauche + rond - x, 0, x - droite + rond), max(haut + rond - y, 0, y - bas + rond)
    if gauche <= x <= droite and haut <= y <= bas and dx * dx + dy * dy <= rond * rond:
        cx, cy, trou = SERRURE
        return (x - cx) ** 2 + (y - cy) ** 2 > trou * trou
    centre, (hauteur, dehors, dedans) = FERME if ferme else OUVERT, ANSE
    if y > haut or (y > hauteur and not ferme and x > centre):
        return False
    ecart = (x - centre) ** 2 + min(y - hauteur, 0) ** 2
    return dedans * dedans <= ecart <= dehors * dehors


def png(ferme: bool, couleur: str, cote: int) -> bytes:
    """L'image, sur fond transparent. `couleur` : « #rrggbb »."""
    rvb, lignes = bytes.fromhex(couleur[1:]), []
    essais = [(i + 0.5) / FINESSE for i in range(FINESSE)]  # valeur fixe : milieu de chaque essai
    for y in range(cote):
        ligne = b"\0"
        for x in range(cote):
            n = sum(_plein((x + i) * CASES / cote, (y + j) * CASES / cote, ferme) for i in essais for j in essais)
            ligne += rvb + bytes([255 * n // FINESSE ** 2])  # valeur fixe : opacité d'un point
        lignes.append(ligne)

    def bloc(nom: bytes, contenu: bytes) -> bytes:
        return struct.pack(">I", len(contenu)) + nom + contenu + struct.pack(">I", zlib.crc32(nom + contenu))

    entete = struct.pack(">IIBBBBB", cote, cote, 8, 6, 0, 0, 0)  # valeur fixe : couleur et transparence sur 8 bits
    return b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", entete) + bloc(b"IDAT", zlib.compress(b"".join(lignes))) + bloc(b"IEND", b"")


def image(widget: tk.Misc, ferme: bool, couleur: str, taille: int = 20) -> tk.PhotoImage:  # valeur fixe : taille à 100 %
    """L'image prête à poser sur un bouton ou un texte. Elle est gardée avec la fenêtre : Tk l'effacerait sinon."""
    racine, cote = widget.winfo_toplevel()._root(), px(taille)
    gardees = racine.__dict__.setdefault("cadenas", {})
    cle = (ferme, couleur, cote)
    if cle not in gardees:
        gardees[cle] = tk.PhotoImage(master=racine, data=base64.b64encode(png(ferme, couleur, cote)))
    return gardees[cle]
