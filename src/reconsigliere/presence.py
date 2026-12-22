"""Quels PC ont Reconsigliere ouvert sur ce dossier de travail. Un avertissement, pas un verrou."""

from __future__ import annotations

import json
import platform
from datetime import datetime, timedelta, timezone
from pathlib import Path

DOSSIER = "presence"
RAFRAICHIR_MINUTES = 5
PERIME_MINUTES = 15


def nom_pc() -> str:
    nom = "".join(c if c.isalnum() or c in "-_" else "_" for c in platform.node())
    return nom or "PC"


def _maintenant() -> datetime:
    return datetime.now(timezone.utc)


def _fichier(racine: Path, pc: str) -> Path:
    return Path(racine) / DOSSIER / f"{pc}.json"


def signaler(racine: Path, pc: str | None = None, quand: datetime | None = None) -> None:
    """Note que ce PC utilise le dossier. À rappeler toutes les RAFRAICHIR_MINUTES."""
    pc = pc or nom_pc()
    try:
        fichier = _fichier(racine, pc)
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(json.dumps({"pc": pc, "vu": (quand or _maintenant()).isoformat()}), encoding="utf-8")
    except OSError:
        pass  # OneDrive occupé : le prochain rafraîchissement suffira


def autres(racine: Path, pc: str | None = None, quand: datetime | None = None) -> list[str]:
    """Les autres PC vus depuis moins de PERIME_MINUTES."""
    pc, quand = pc or nom_pc(), quand or _maintenant()
    vus = []
    for fichier in sorted((Path(racine) / DOSSIER).glob("*.json")):
        try:
            note = json.loads(fichier.read_text(encoding="utf-8"))
            recent = quand - datetime.fromisoformat(note["vu"]) < timedelta(minutes=PERIME_MINUTES)
            nom = str(note["pc"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if recent and nom != pc and nom not in vus:
            vus.append(nom)
    return vus


def retirer(racine: Path, pc: str | None = None) -> None:
    try:
        _fichier(racine, pc or nom_pc()).unlink(missing_ok=True)
    except OSError:
        pass
