"""Affiche un PDF dans la fenêtre, une page à la fois, à la largeur disponible."""

from __future__ import annotations

import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk

ZOOMS = [1.0, 1.25, 1.5, 2.0, 3.0]  # valeur fixe : agrandissements proposés à l'écran


class LecteurAbsent(Exception):
    """La bibliothèque qui dessine les PDF n'est pas installée sur ce PC."""


def dessiner(chemin: Path, numero: int, largeur: int) -> tuple[bytes, int]:
    """(image PPM de la page `numero` à cette largeur, nombre de pages)."""
    try:
        import pypdfium2
    except ImportError as e:
        raise LecteurAbsent("pypdfium2") from e
    # Lu en mémoire : le fichier n'est pas bloqué pour OneDrive.
    document = pypdfium2.PdfDocument(Path(chemin).read_bytes())
    try:
        page = document[numero]
        image = page.render(scale=max(largeur, 50) / page.get_width(), rev_byteorder=True)
        ligne = image.width * image.n_channels
        brut = bytes(image.buffer)
        if image.n_channels != 3:
            raise ValueError(f"image à {image.n_channels} couleurs")
        pixels = b"".join(brut[y * image.stride:y * image.stride + ligne] for y in range(image.height))
        return b"P6 %d %d 255\n" % (image.width, image.height) + pixels, len(document)
    finally:
        document.close()


def _haut_du_texte(ppm: bytes) -> float:
    """La place de la première ligne écrite, en part de la hauteur : 0 en haut de la page, 0 aussi pour une page blanche."""
    entete, pixels = ppm.split(b"\n", 1)
    encre = re.search(rb"[\x00-\xc8]", pixels)
    largeur, hauteur = (int(x) for x in entete.split()[1:3])
    return encre.start() // (3 * largeur) / hauteur if encre else 0.0   # valeur fixe : trois octets par point de l'image


class ApercuPdf:
    def __init__(self, parent, sans_marge: bool = False) -> None:
        """`sans_marge` : la page s'ouvre sur sa première ligne écrite, pas sur le blanc du haut."""
        self.sans_marge = sans_marge
        self.chemin: Path | None = None
        self.numero, self.pages, self.zoom = 0, 0, 0
        self.image: tk.PhotoImage | None = None
        self._attente = None
        self._largeur = 0
        barre = ttk.Frame(parent)
        barre.pack(fill="x", pady=(0, 4))
        self.btn_avant = ttk.Button(barre, text="◀", width=3, command=lambda: self._aller(-1))
        self.btn_apres = ttk.Button(barre, text="▶", width=3, command=lambda: self._aller(1))
        self.lbl_page = ttk.Label(barre, text="")
        self.btn_moins = ttk.Button(barre, text="−", width=3, command=lambda: self._zoomer(-1))
        self.btn_plus = ttk.Button(barre, text="+", width=3, command=lambda: self._zoomer(1))
        for w in (self.btn_avant, self.lbl_page, self.btn_apres):
            w.pack(side="left", padx=(0, 4))
        for w in (self.btn_plus, self.btn_moins):
            w.pack(side="right", padx=(4, 0))
        cadre = ttk.Frame(parent)
        cadre.pack(fill="both", expand=True)
        self.toile = tk.Canvas(cadre, background="#eaecf0", highlightthickness=1, highlightbackground="#98a2b3", width=300, height=300)
        vy = ttk.Scrollbar(cadre, orient="vertical", command=self.toile.yview)
        vx = ttk.Scrollbar(cadre, orient="horizontal", command=self.toile.xview)
        self.toile.configure(yscrollcommand=vy.set, xscrollcommand=vx.set)
        self.toile.grid(row=0, column=0, sticky="nsew")
        vy.grid(row=0, column=1, sticky="ns")
        vx.grid(row=1, column=0, sticky="ew")
        cadre.rowconfigure(0, weight=1)
        cadre.columnconfigure(0, weight=1)
        self.toile.bind("<Configure>", lambda e: self._redimensionner(e.width))
        self.toile.bind("<Enter>", lambda _e: self.toile.bind_all(
            "<MouseWheel>", lambda e: self.toile.yview_scroll(-1 if e.delta > 0 else 1, "units")))
        self.toile.bind("<Leave>", lambda _e: self.toile.unbind_all("<MouseWheel>"))
        self.message = ""

    def montrer(self, chemin: Path | None, message: str = "") -> None:
        """Montre ce PDF depuis sa première page, ou `message` s'il n'y en a pas."""
        if chemin is None or chemin != self.chemin:
            self.numero = 0
        self.chemin, self.message = chemin, message
        self._dessiner()

    def _redimensionner(self, largeur: int) -> None:
        if abs(largeur - self._largeur) < 4:
            return
        self._largeur = largeur
        if self._attente:
            self.toile.after_cancel(self._attente)
        self._attente = self.toile.after(120, self._dessiner)

    def _aller(self, pas: int) -> None:
        self.numero = min(max(self.numero + pas, 0), self.pages - 1)
        self._dessiner()
        self.toile.yview_moveto(0)

    def _zoomer(self, pas: int) -> None:
        self.zoom = min(max(self.zoom + pas, 0), len(ZOOMS) - 1)
        self._dessiner()

    def _dessiner(self) -> None:
        self._attente = None
        self.toile.delete("all")
        self.image, self.pages, message = None, 0, self.message
        if self.chemin is not None:
            try:
                ppm, self.pages = dessiner(self.chemin, self.numero, int((max(self.toile.winfo_width(), 300) - 8) * ZOOMS[self.zoom]))
                self.image = tk.PhotoImage(master=self.toile, data=ppm, format="PPM")
            except LecteurAbsent:
                message = "L'affichage des PDF n'est pas encore installé sur ce PC. Clique sur « Ouvrir le PDF »."
            except Exception as e:  # noqa: BLE001 - PDF protégé ou abîmé : les taux restent utilisables
                message = f"Ce PDF ne peut pas être affiché ici ({e}). Clique sur « Ouvrir le PDF »."
        if self.image is not None:
            self.toile.create_image(4, 4, image=self.image, anchor="nw")
            self.toile.configure(scrollregion=(0, 0, self.image.width() + 8, self.image.height() + 8))
            self.lbl_page.configure(text=f"Page {self.numero + 1} sur {self.pages}")
            if self.sans_marge:
                self.toile.yview_moveto(max(_haut_du_texte(ppm) - 0.02, 0))   # valeur fixe : un peu de blanc au-dessus de la première ligne
        else:
            largeur = max(self.toile.winfo_width(), 300)
            self.toile.create_text(largeur // 2, 60, text=message, width=largeur - 40, justify="center", fill="#475467")
            self.toile.configure(scrollregion=(0, 0, 0, 0))
            self.lbl_page.configure(text="")
        self.btn_avant.state(["!disabled" if self.image is not None and self.numero > 0 else "disabled"])
        self.btn_apres.state(["!disabled" if self.image is not None and self.numero < self.pages - 1 else "disabled"])
        for b in (self.btn_moins, self.btn_plus):
            b.state(["!disabled" if self.image is not None else "disabled"])
