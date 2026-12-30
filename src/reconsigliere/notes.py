"""Les notes de V, et ce qui est à corriger : un texte attaché à un employé, à une page, ou aux deux, pour une année ou pour toutes.

Un fichier par note, à part des pages : écrire une note ne touche ni aux chiffres, ni aux pages verrouillées. Une note modifiée garde ses textes
d'avant, une note effacée garde son fichier.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from . import config, nuage
from .contrats import CONTRATS, PAGE

CHAMPS = ("texte", "etat", "employe", "page", "annee")   # employe : sa clé ; page : la clé de son contrat ; annee : None pour toutes
NOTE, A_FAIRE, FAIT = ETATS = ("note", "a_faire", "fait")
V, CLAUDE = "V", "Claude"
_NUMERO = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9]{6}")


class NoteInvalide(Exception):
    """La note ne peut pas être écrite. Le message est montré à V, ou donné à Claude."""


def _chemin(ident: str) -> Path:
    if not _NUMERO.fullmatch(ident):
        raise NoteInvalide(f"« {ident} » n'est pas le numéro d'une note.")
    return config.DOSSIER_NOTES / f"{ident}.json"


def _lue(f: Path) -> dict | None:
    """Vide si le fichier est abîmé, ou pas encore entièrement copié par OneDrive."""
    try:
        n = json.loads(nuage.lire_texte(f))
        bon = n["id"] == f.stem and isinstance(n["texte"], str) and isinstance(n["versions"], list) and all(
            isinstance(n[c], str) for c in ("employe", "page", "le", "par", "effacee")) and n["etat"] in ETATS and (
                n["annee"] is None or type(n["annee"]) is int)
        datetime.fromisoformat(n["le"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return n if bon else None


def lister() -> tuple[list[dict], list[str]]:
    """(les notes, dans l'ordre où elles ont été écrites ; les fichiers illisibles). Les notes effacées n'y sont pas."""
    lues = {f.name: _lue(f) for f in config.DOSSIER_NOTES.glob("*.json") if not f.name.startswith("~$")}
    bonnes = [n for n in lues.values() if n and not n["effacee"]]
    return sorted(bonnes, key=lambda n: n["id"]), sorted(nom for nom, n in lues.items() if n is None)


def lire(ident: str) -> dict:
    n = _lue(_chemin(ident))
    if n is None or n["effacee"]:
        raise NoteInvalide("Cette note n'existe plus, ou son fichier est illisible.")
    return n


def meme_personne(a: str, b: str) -> bool:
    """La banque écrit le prénom avant le nom : l'ordre ne compte pas."""
    return sorted(a.split("-")) == sorted(b.split("-"))


def ici(notes: list[dict], page: str, employe: str, annee: int | None) -> list[dict]:
    """Les notes à montrer à cet endroit : celles de l'employé ouvert, et celles de la page si elle ne montre pas un autre employé.
    La dernière changée en premier. Ce qui est fait reste seulement dans la liste."""
    def visible(n: dict) -> bool:
        if n["etat"] == FAIT:
            return False
        if None not in (n["annee"], annee) and n["annee"] != annee:
            return False
        if employe and n["employe"]:
            return meme_personne(n["employe"], employe)
        return bool(n["page"]) and n["page"] == page
    return sorted(filter(visible, notes), key=lambda n: n["le"], reverse=True)


def _controler(valeurs: dict) -> dict:
    v = {**valeurs, "texte": valeurs["texte"].strip()}
    if not v["texte"]:
        raise NoteInvalide("La note est vide.")
    if v["etat"] not in ETATS:
        raise NoteInvalide(f"« {v['etat']} » n'est pas possible. « etat » vaut : {', '.join(ETATS)}.")
    if v["page"] and (v["page"] not in CONTRATS or CONTRATS[v["page"]].genre != PAGE):
        raise NoteInvalide(f"La page « {v['page']} » n'existe pas.")
    return v


def _ecrire(n: dict) -> dict:
    nuage.ecrire_fichier(_chemin(n["id"]), json.dumps(n, ensure_ascii=False, indent=1).encode("utf-8"))
    return n


def _maintenant() -> datetime:
    return datetime.now().astimezone()


def creer(texte: str, employe: str = "", page: str = "", annee: int | None = None, par: str = V, etat: str = NOTE) -> dict:
    v, le = _controler({"texte": texte, "etat": etat, "employe": employe, "page": page, "annee": annee}), _maintenant()
    return _ecrire({"id": f"{le:%Y%m%d-%H%M%S-%f}", **v, "le": le.isoformat(), "par": par, "effacee": "", "versions": []})


def _changer(ident: str, vue_le: str, par: str, **nouveau) -> dict:
    """`vue_le` : la date de la note telle qu'elle était à l'écran. Changée depuis, sur un autre PC ou par Claude, elle n'est pas remplacée."""
    n = _lue(_chemin(ident))
    if n is None:
        raise NoteInvalide("Cette note n'existe plus, ou son fichier est illisible.")
    if n["le"] != vue_le:
        raise NoteInvalide("Cette note a changé entre-temps. Rouvre-la pour voir le nouveau texte.")
    avant = {c: n[c] for c in (*CHAMPS, "le", "par", "effacee")}
    return _ecrire({**n, **nouveau, "le": _maintenant().isoformat(), "par": par, "versions": [*n["versions"], avant]})


def modifier(ident: str, vue_le: str, par: str = V, **changes) -> dict:
    n = lire(ident)
    return _changer(ident, vue_le, par, **_controler({**{c: n[c] for c in CHAMPS}, **changes}))


def effacer(ident: str, vue_le: str, par: str = V) -> dict:
    return _changer(ident, vue_le, par, effacee=_maintenant().isoformat())


def annuler(ident: str, vue_le: str, par: str = V) -> dict:
    """Remet la note comme avant son dernier changement ; une note qui vient d'être écrite est effacée."""
    n = _lue(_chemin(ident))
    if n is None or not n["versions"]:
        return effacer(ident, vue_le, par)
    return _changer(ident, vue_le, par, **{c: n["versions"][-1][c] for c in (*CHAMPS, "effacee")})
