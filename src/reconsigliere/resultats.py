"""Le résultat de la dernière réconciliation, relu depuis sorties/reconciliation.xlsx, comme page que l'on peut vérifier."""

from __future__ import annotations

from pathlib import Path

import openpyxl

from . import config, copies, nuage

PAGE = "reconciliation"
TITRE = "Réconciliation"
# feuille du classeur → (titre lisible, nombre de colonnes qui nomment la ligne)
FEUILLES = {"reconciliation": ("Transactions", 1), "pdf_sans_transaction": ("PDF sans transaction", 1), "resume": ("Résumé", 1)}
_MONTANTS = {"montant"}
_lu: tuple[tuple, dict] | None = None   # (chemin, date et taille du fichier), contenu : le classeur peut être long à lire


def chemin() -> Path:
    return config.DOSSIER_SORTIES / "reconciliation.xlsx"


def lire() -> dict | None:
    """{tableaux, phrase} du dernier lancement, ou None s'il n'y en a pas."""
    global _lu
    f = chemin()
    if not f.exists():
        return None
    etat = f.stat()
    marque = (f, etat.st_mtime_ns, etat.st_size)
    if _lu is None or _lu[0] != marque:
        _lu = marque, _lire(f)
    return _lu[1]


def _lire(f: Path) -> dict:
    wb = nuage.reessayer(lambda: openpyxl.load_workbook(f, read_only=True, data_only=True))
    try:
        tableaux = []
        for feuille, (titre, cle) in FEUILLES.items():
            if feuille not in wb.sheetnames:
                raise ValueError(f"la feuille « {feuille} » manque dans {f.name}")
            rangs = [list(x) for x in wb[feuille].iter_rows(values_only=True)]
            entetes = [str(x or "") for x in rangs[0]] if rangs else []
            tableaux.append(copies.tableau(titre, [(e, "chf" if e in _MONTANTS else "texte") for e in entetes], rangs[1:], cle))
    finally:
        wb.close()
    statuts = dict((x[0], int(x[1] or 0)) for x in tableaux[2]["lignes"])
    return {"tableaux": tableaux, "phrase": phrase(statuts, len(tableaux[1]["lignes"]))}


def phrase(statuts: dict[str, int], orphelins: int) -> str:
    details = " · ".join(f"{s} : {n}" for s, n in sorted(statuts.items(), key=lambda x: -x[1]))
    return f"{sum(statuts.values())} transaction(s). {details}. PDF sans transaction : {orphelins}."
