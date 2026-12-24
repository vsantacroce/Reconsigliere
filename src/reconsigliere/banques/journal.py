"""Journal des corrections : un petit fichier par lot, jamais modifié ni effacé."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from .. import verification
from ..nuage import ecrire_fichier
from .officiel import dossier, page

AUTEURS = {"V": "Toi", "Claude": "Claude", "regle": "Règle", "reprise": "Liste annotée"}


def _moment(texte) -> datetime:
    """Date du lot, avec son décalage horaire : Claude et le PC n'ont pas forcément la même heure."""
    try:
        return datetime.fromisoformat(str(texte)).astimezone()
    except ValueError:
        return datetime.fromtimestamp(0).astimezone()


def ecrire(compte: str, annee: int, changements: list[dict], auteur: str, demande: str) -> Path:
    """Dépose un lot. Chaque changement : numero, champ, ancienne, nouvelle, etat, motif.
    Refusé si la page est vérifiée."""
    verification.exiger_modifiable(page(compte, annee), demande or "Correction", f"{compte} {annee}")
    maintenant, code = datetime.now().astimezone(), uuid.uuid4().hex[:8]
    f = dossier(compte, annee) / "journal" / f"{maintenant:%Y%m%d-%H%M%S}_{code}.json"
    lot = {"lot": f.stem, "le": maintenant.isoformat(), "auteur": auteur, "demande": demande, "changements": changements}
    ecrire_fichier(f, json.dumps(lot, ensure_ascii=False, indent=1).encode("utf-8"))
    return f


def fichiers(compte: str, annee: int) -> list[Path]:
    return sorted(f for f in (dossier(compte, annee) / "journal").glob("*.json") if not f.name.startswith("~$"))


def lire(compte: str, annee: int) -> tuple[list[dict], list[str]]:
    """(lots du plus ancien au plus récent, fichiers pas encore lisibles). Un fichier à moitié synchronisé par
    OneDrive est seulement mis de côté : il est relu au passage suivant."""
    lots, illisibles = [], []
    for f in fichiers(compte, annee):
        try:
            lu = json.loads(f.read_text(encoding="utf-8-sig"))
            if not isinstance(lu["changements"], list):
                raise ValueError
            lots.append({"lot": f.stem, "le": _moment(lu.get("le")), "auteur": str(lu.get("auteur") or ""),
                         "demande": str(lu.get("demande") or ""), "changements": lu["changements"]})
        except (OSError, ValueError, KeyError, TypeError):
            illisibles.append(f.name)
    return sorted(lots, key=lambda x: (x["le"], x["lot"])), illisibles
