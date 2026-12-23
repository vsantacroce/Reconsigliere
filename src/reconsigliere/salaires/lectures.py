"""Trace des lectures du classeur de paie : une copie des valeurs lues à chaque fois que le classeur a changé."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from .. import config, nuage
from .lecture_paie import MOIS


def _dossier(annee: int) -> Path:
    return config.DOSSIER_LECTURES_SALAIRES / str(annee)


def empreinte(chemin: Path) -> str:
    return hashlib.sha256(nuage.reessayer(lambda: Path(chemin).read_bytes())).hexdigest()


def _toutes(annee: int) -> list[dict]:
    """Lectures de l'année, de la plus ancienne à la plus récente. Un fichier abîmé ou à moitié synchronisé est ignoré."""
    lues = []
    if _dossier(annee).is_dir():
        for f in sorted(_dossier(annee).glob("lecture_*.json")):
            try:
                contenu = json.loads(f.read_text(encoding="utf-8"))
                if contenu["valeurs"]["annee"] == annee and contenu["le"]:
                    lues.append(contenu)
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return sorted(lues, key=lambda x: x["le"])


def derniere(annee: int) -> dict | None:
    """{le, classeur, empreinte, valeurs} de la dernière lecture, ou None."""
    toutes = _toutes(annee)
    return toutes[-1] if toutes else None


def enregistrer(annee: int, lu: dict, chemin: Path, le: datetime) -> Path | None:
    """Garde la lecture. Rend None si le classeur est identique à celui de la dernière lecture et donne les mêmes valeurs."""
    marque, avant = empreinte(chemin), derniere(annee)
    if avant and avant["empreinte"] == marque and avant["valeurs"] == lu:
        return None
    dossier = _dossier(annee)
    dossier.mkdir(parents=True, exist_ok=True)
    sortie = dossier / f"lecture_{le:%Y%m%d-%H%M%S}_{marque[:8]}.json"
    contenu = {"le": le.isoformat(timespec="seconds"), "classeur": Path(chemin).name, "empreinte": marque, "valeurs": lu}
    texte = json.dumps(contenu, ensure_ascii=False, indent=1)
    nuage.reessayer(lambda: sortie.write_text(texte, encoding="utf-8"))
    return sortie


def classeur_change(annee: int) -> bool:
    """Vrai si le classeur lu en dernier a été modifié ou retiré depuis."""
    lecture = derniere(annee)
    if lecture is None:
        return False
    chemin = config.DOSSIER_SALAIRES / lecture["classeur"]
    try:
        return empreinte(chemin) != lecture["empreinte"]
    except OSError:
        return True


def _valeurs(lu: dict) -> dict:
    """{(onglet, employé, code, rang, mois): (libellé, montant)} ; le rang distingue deux lignes de même code."""
    plates = {}

    def ajouter(onglet, employe, lignes):
        rangs: dict[str, int] = {}
        for x in lignes:
            rangs[x["code"]] = rangs.get(x["code"], 0) + 1
            for m, v in zip(MOIS, x["mois"]):
                plates[(onglet, employe, x["code"], rangs[x["code"]], m)] = (x["libelle"], v)

    ajouter("TAUX", "", lu["taux"])
    for onglet, employes in lu["lignes"].items():
        for employe, lignes in employes.items():
            ajouter(onglet, employe, lignes)
    return plates


def historique(annee: int) -> list[dict]:
    """Valeurs changées entre deux lectures successives, la lecture la plus récente d'abord."""
    changements = []
    toutes = _toutes(annee)
    for avant, apres in reversed(list(zip(toutes, toutes[1:]))):
        a, b = _valeurs(avant["valeurs"]), _valeurs(apres["valeurs"])
        for cle in [*b, *(k for k in a if k not in b)]:
            va, vb = a.get(cle, ("", None))[1], b.get(cle, ("", None))[1]
            if (va or 0) == (vb or 0):
                continue
            onglet, employe, _code, _rang, mois = cle
            changements.append({"le": apres["le"], "onglet": onglet, "employe": employe, "libelle": (b.get(cle) or a[cle])[0],
                                "mois": mois, "avant": va, "apres": vb})
    return changements
