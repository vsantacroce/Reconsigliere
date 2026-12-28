"""Dossier de travail sur le OneDrive de l'entreprise : le trouver, y copier l'ancien dossier, éviter les blocages."""

from __future__ import annotations

import filecmp
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

NOM_DOSSIER = "Reconsigliere"
DOSSIER_VERSIONS = "versions_ancien_pc"

# Recréés à chaque réconciliation : inutile de les copier.
SORTIES_RECREEES = ("sorties/pdf_renommes", "sorties/a_comptabiliser")
ANNEES_COMPTABLES = Path("entrees/06_societe/exercices")


# ---------------------------------------------------------------- trouver OneDrive

def dossier_onedrive(env=None, maison: Path | None = None) -> Path | None:
    """Le OneDrive professionnel synchronisé sur ce PC, ou None. Jamais le OneDrive personnel."""
    env = os.environ if env is None else env
    maison = Path(maison or Path.home())
    candidats = [Path(env["OneDriveCommercial"])] if env.get("OneDriveCommercial") else []
    try:
        candidats += sorted(maison.glob("OneDrive - *"))
    except OSError:
        pass
    candidats = [c for c in candidats if c.is_dir()]
    avec_dossier = [c for c in candidats if (c / NOM_DOSSIER).is_dir()]
    return (avec_dossier or candidats or [None])[0]


def est_dans(chemin: Path, parent: Path) -> bool:
    return Path(chemin).resolve().is_relative_to(Path(parent).resolve())


# ---------------------------------------------------------------- fichiers bloqués ou absents du PC

def reessayer(action, essais: int = 5, pause: float = 0.5):  # valeur fixe : pause en secondes
    """Exécute action() et recommence si Windows répond que le fichier est occupé (OneDrive l'envoie).
    Après le dernier essai, l'erreur est rendue telle quelle : le fichier est sans doute ouvert dans Excel."""
    for essai in range(essais):
        try:
            return action()
        except PermissionError:
            if essai == essais - 1:
                raise
            time.sleep(pause)


_lus: dict[str, tuple] = {}   # chemin → (date et taille du fichier, texte)


def lire_texte(f: Path) -> str:
    """Le texte d'un petit fichier. Il n'est ouvert de nouveau que si sa date ou sa taille a changé : ouvrir est lent sous Windows."""
    s = f.stat()
    etat = s.st_mtime_ns, s.st_size
    if str(f) not in _lus or _lus[str(f)][0] != etat:
        _lus[str(f)] = etat, f.read_text(encoding="utf-8")
    return _lus[str(f)][1]


def ecrire_fichier(chemin: Path, contenu: bytes) -> None:
    """Écrit à côté puis remplace : une écriture interrompue ne laisse pas de fichier tronqué."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    provisoire = chemin.with_name(f"~${chemin.name}")
    try:
        reessayer(lambda: provisoire.write_bytes(contenu))
        reessayer(lambda: os.replace(provisoire, chemin))
    finally:
        provisoire.unlink(missing_ok=True)


def garder_sur_pc(dossier: Path) -> None:
    """Équivaut à « Toujours conserver sur cet appareil » : les fichiers restent lisibles sans connexion."""
    if not sys.platform.startswith("win"):
        return
    for cible in ([str(dossier)], [str(Path(dossier) / "*"), "/S", "/D"]):
        try:
            subprocess.run(["attrib", "+P", "-U", *cible], capture_output=True, check=False,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError:
            return


# ---------------------------------------------------------------- reprise de l'ancien dossier

@dataclass
class Bilan:
    copies: list[Path] = field(default_factory=list)
    de_cote: list[Path] = field(default_factory=list)
    echecs: list[Path] = field(default_factory=list)


def _fichiers(source: Path) -> list[Path]:
    trouves = [p.relative_to(source) for partie in ("entrees", "sorties")
               for p in sorted((source / partie).rglob("*")) if p.is_file()]
    return [r for r in trouves if r.name != "LISEZMOI.md" and not r.name.startswith("~$")
            and not any(r.is_relative_to(s) for s in SORTIES_RECREEES)]


def _groupe(rel: Path) -> Path:
    """Une année comptable forme un bloc : son empreinte ne vaut que pour l'ensemble de ses fichiers."""
    if rel.is_relative_to(ANNEES_COMPTABLES):
        return Path(*rel.parts[:len(ANNEES_COMPTABLES.parts) + 1])
    return rel


def _identiques(a: Path, b: Path) -> bool:
    return filecmp.cmp(a, b, shallow=False)


def _copier(source: Path, cible: Path) -> None:
    """Copie sous un nom provisoire puis renomme : une copie interrompue ne laisse pas de fichier tronqué."""
    cible.parent.mkdir(parents=True, exist_ok=True)
    provisoire = cible.with_name(f"~${cible.name}.copie")
    try:
        shutil.copy2(source, provisoire)
        os.replace(provisoire, cible)
    finally:
        provisoire.unlink(missing_ok=True)


def _mettre_de_cote(source: Path, cible: Path) -> None:
    base, n = cible, 2
    while cible.exists():
        if _identiques(source, cible):
            return
        cible, n = base.with_name(f"{base.stem}_{n}{base.suffix}"), n + 1
    _copier(source, cible)


def copier_manquants(source: Path, cible: Path, pc: str) -> Bilan:
    """Copie dans cible les fichiers de source qui n'y sont pas. N'écrase rien et ne modifie pas source.
    Un fichier différent va dans versions_ancien_pc/<pc>, que le programme ne lit pas."""
    source, cible = Path(source), Path(cible)
    bilan = Bilan()
    groupes: dict[Path, list[Path]] = {}
    for rel in _fichiers(source):
        groupes.setdefault(_groupe(rel), []).append(rel)
    for fichiers in groupes.values():
        try:
            differents = [r for r in fichiers if (cible / r).exists()
                          and not reessayer(lambda: _identiques(source / r, cible / r))]
        except OSError:
            bilan.echecs += fichiers
            continue
        for rel in fichiers:
            if (cible / rel).exists() and rel not in differents:
                continue
            try:
                if differents:
                    reessayer(lambda: _mettre_de_cote(source / rel, cible / DOSSIER_VERSIONS / pc / rel))
                    bilan.de_cote.append(rel)
                else:
                    reessayer(lambda: _copier(source / rel, cible / rel))
                    bilan.copies.append(rel)
            except OSError:
                bilan.echecs.append(rel)
    return bilan
