"""Étiquettes d'un versement à un employé : « Salaire janvier », « Bonus », « Remboursement », « Prêt ». Le mois est celui du salaire, pas du paiement."""

from __future__ import annotations

import re
import unicodedata
from datetime import date

from .. import config
from .releve import MOIS
from .travail import PROPOSE

SALAIRE, CORRECTION, A_PRECISER = "Salaire", "Correction", "À préciser"
HORS_TRAVAIL = "Non classé"   # versé à un employé d'après l'Excel de paie, mais pas classé comme tel dans Travail
_GENRES = (("Bonus", r"\bbonus|\bprime"), ("Remboursement", r"\brmb|reimb|rembours"), ("Allocations", r"allocation|allowance"),
           ("Prêt", r"\bloan|\bpret\b|\bavance|\badvance"))
_NOMS_MOIS = ("janvier|january|jan", "fevrier|february|feb|fev", "mars|march|mar", "avril|april|apr|avr", "mai|may", "juin|june|jun",
              "juillet|july|juil|jul", "aout|august|aug|aou", "septembre|september|sept|sep", "octobre|october|oct", "novembre|november|nov",
              "decembre|december|dec")


_DICTEES = re.compile(r"étiquettes?\s*:\s*([^.;\n]+)", re.IGNORECASE)


def _simple(texte: str) -> str:
    return unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()


def _mois(texte: str) -> int | None:
    """« Month : 02feb » d'abord, sinon le premier mois nommé, sinon « 01.2025 »."""
    if m := re.search(r"month\s*:?\s*(0?[1-9]|1[0-2])(?!\d)", texte):
        return int(m.group(1))
    nommes = [(m.start(), i) for i, noms in enumerate(_NOMS_MOIS, 1) if (m := re.search(rf"(?<![a-z])(?:{noms})(?![a-z])", texte))]
    if nommes:
        return min(nommes)[1]
    m = re.search(r"(?<!\d)(0[1-9]|1[0-2])\.20\d\d", texte)
    return int(m.group(1)) if m else None


def mois_ecrit(texte: str) -> int | None:
    """Le mois nommé dans une étiquette : « Salaire février » → 2."""
    return _mois(_simple(texte))


def _piece(note: str) -> str:
    """Dans la note, le nom de la fiche de paie jointe : « [Salary-02FEB.2025… »."""
    m = re.search(r"\[(salary[^\]]*)", note)
    return m.group(1) if m else ""


def _du_mois(mot: str, mois: int, le: date) -> str:
    """« Salaire décembre 2025 » si le mois est de l'année d'avant le paiement."""
    return f"{mot} {MOIS[mois - 1].lower()}" + (f" {le.year - 1}" if mois > le.month else "")


def mois_de_la_date(le: date) -> int | None:
    """Un salaire part en fin de mois, ou au début du mois suivant. Entre les deux, rien n'est deviné."""
    if le.day <= config.SALAIRE_DU_MOIS_PRECEDENT_JUSQU_AU:
        return le.month - 1 or 12
    return le.month if le.day >= config.SALAIRE_DU_MOIS_DEPUIS_LE else None


def _une(l: dict, mois_impose: int | None = None) -> dict:
    """{etiquettes: [(texte, sûre)], raison, mois, deduit}."""
    le, note, reference = date.fromisoformat(l["date"]), _simple(l["note"]), _simple(l["reference"])
    if m := _DICTEES.search(l["note"]):
        sure = l["etats"]["note"] != PROPOSE
        return {"etiquettes": [(t.strip(), sure) for t in m.group(1).split(",") if t.strip()], "raison": "dictée dans la note"}
    piece, banque = _piece(note), reference
    if not re.search(r"[a-z]{3}", reference) and not piece and "rmb" not in note:
        banque = _simple(l["libelle"])   # la BCV garde souvent un vieux libellé : il ne sert que si rien d'autre ne parle
    lu = f"{banque} {note}"
    genres = [g for g, motif in _GENRES if re.search(motif, lu) or re.search(motif, _simple(l["sous_categorie"]))]
    periode = _mois(_simple(l["periode"]))
    mois = periode or mois_impose or _mois(banque) or _mois(piece)
    sure = l["etats"]["periode"] != PROPOSE if periode else mois_impose is None
    raison = "mois donné dans Travail" if periode else "la banque écrit deux fois le même mois, celui-ci vient de la fiche de paie jointe" if mois_impose else (
        "écrit par la banque" if _mois(banque) else "mois de la fiche de paie jointe")
    if "correction" in f"{banque} {piece}":
        annee = re.search(r"correction\D*(20\d\d)|(20\d\d) ?correction", f"{banque} {piece}")
        annee = annee and int(annee.group(1) or annee.group(2))
        mot = f"{CORRECTION} {annee}" if annee and annee < le.year else _du_mois(CORRECTION, mois, le) if mois else CORRECTION
        return {"etiquettes": [(mot, sure), *((g, True) for g in genres)], "raison": raison}
    parle_de_salaire = bool(mois or re.search(r"salary|salaire|payslip", f"{reference} {piece}"))
    if genres and not parle_de_salaire:
        return {"etiquettes": [(g, True) for g in genres], "raison": "écrit par la banque ou dans Travail"}
    if mois:
        return {"etiquettes": [(_du_mois(SALAIRE, mois, le), sure), *((g, True) for g in genres)], "raison": raison, "mois": mois}
    if not parle_de_salaire and abs(round(l["montant"] / config.ARRONDI_SALAIRES) * config.ARRONDI_SALAIRES - l["montant"]) > config.CENTIME:
        return {"etiquettes": [(A_PRECISER, True)], "raison": "un salaire est arrondi aux 5 centimes, pas ce montant"}
    mois = mois_de_la_date(le)
    if mois is None:
        return {"etiquettes": [(SALAIRE, False), *((g, True) for g in genres), (A_PRECISER, True)], "raison": "mois écrit nulle part"}
    return {"etiquettes": [(_du_mois(SALAIRE, mois, le), False), *((g, True) for g in genres)], "deduit": not genres,
            "raison": "mois déduit de la date du paiement"}


def de(lignes: list[dict], personne: bool = True) -> list[tuple[list[tuple[str, bool]], str]]:
    """([(étiquette, sûre)], raison) de chaque versement d'une personne, dans l'ordre des dates. `personne` faux : les versements sans nom."""
    resultats = [_une(l) for l in lignes]
    for i, (l, r) in enumerate(zip(lignes, resultats)):
        piece = _mois(_piece(_simple(l["note"])))
        if r.get("mois") and piece and piece != r["mois"] and any(a.get("mois") == r["mois"] for k, a in enumerate(resultats) if k != i):
            resultats[i] = _une(l, piece)
    for i, r in enumerate(resultats):
        if not r.get("deduit"):
            continue
        voisins = [-lignes[k]["montant"] for k in (i - 1, i + 1) if 0 <= k < len(lignes)]
        if not personne:
            r["etiquettes"].append((A_PRECISER, True))
        elif voisins and -lignes[i]["montant"] > max(voisins) * (1 + config.ECART_SALAIRE_HABITUEL):
            r["etiquettes"].append((A_PRECISER, True))
            r["raison"] += " ; montant plus haut que les salaires voisins"
    return [(r["etiquettes"], r["raison"]) for r in resultats]


def dans_la_note(note: str, dictees: str) -> str:
    """La note avec ces étiquettes à la place des anciennes : « Salaire juin, Bonus » ou « Salaire juin + Bonus ». Le reste de la note est gardé.
    Vide : les étiquettes dictées sont retirées, et le programme les déduit de nouveau."""
    voulues = [t for x in re.split(r"[,+]", dictees) if (t := x.strip().removesuffix("?").strip())]
    if any(re.search(r"[.;\n]", t) for t in voulues):
        raise ValueError(f"« {dictees} » : une étiquette ne contient ni point, ni point-virgule.")
    reste = _DICTEES.sub("", note, count=1).strip(" .;\n")
    return "; ".join(x for x in (f"Étiquettes : {', '.join(voulues)}" if voulues else "", reste) if x)


def texte(etiquettes: list[tuple[str, bool]]) -> str:
    """« Salaire mai ? + Remboursement » : le point d'interrogation dit que l'étiquette est proposée."""
    return " + ".join(t if sure else f"{t} ?" for t, sure in etiquettes)
