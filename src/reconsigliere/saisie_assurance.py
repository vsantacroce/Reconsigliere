"""Les changements que V demande dans la discussion pour une assurance, écrits dans les cases de sa page. Aucun fichier : voir OngletAssurances.modifier.

Les changements sont faits dans l'ordre donné. Une série de taux se désigne par son premier mois (`des`, 1 pour janvier).
"""

from __future__ import annotations

import copy

from . import assurances
from .assurances import MOIS, SaisieInvalide
from .changements import Faits

# Pour chaque sorte de changement : ce qu'il doit contenir, et rien d'autre.
FORMES = {"changer": {"des": int, "code": str, "avant": str, "apres": str}, "serie": {"des": int}, "retirer_serie": {"des": int},
          "employe": {"nom": str}, "retirer_employe": {"nom": str}, "pdf": {"fichier": str}}


def _controler(x) -> None:
    forme = FORMES.get(x.get("faire")) if isinstance(x, dict) and isinstance(x.get("faire"), str) else None
    if forme is None:
        raise SaisieInvalide(f"Un changement doit dire quoi « faire » : {', '.join(FORMES)}.")
    if set(x) != {"faire", *forme} or any(type(x[k]) is not genre for k, genre in forme.items()):
        raise SaisieInvalide(f"« {x['faire']} » doit contenir seulement : {', '.join(f'{k} ({g.__name__})' for k, g in forme.items())}.")


def unite(cle: str, code: str) -> str:
    return "CHF" if code in (c for _libelle, c in assurances.ASSURANCES[cle].limites) else assurances.ASSURANCES[cle].unite


def _serie(saisie: list[dict], des: int) -> dict:
    p = next((p for p in saisie if p["des"] == des), None)
    if p is None:
        raise SaisieInvalide(f"Il n'y a pas de série dès le mois {des}. Séries : {', '.join(str(p['des']) for p in saisie)}.")
    return p


def _changer(cle: str, saisie: list[dict], x: dict, faits: Faits) -> None:
    textes, noms = _serie(saisie, x["des"])["textes"], assurances.libelles(cle, [{"valeurs": p["textes"]} for p in saisie])
    if x["code"] not in noms:
        raise SaisieInvalide(f"La case « {x['code']} » n'existe pas. Cases : {', '.join(noms)}.")
    u, actuel = unite(cle, x["code"]), textes.get(x["code"], "")
    ou = noms[x["code"]] + (f" (dès {MOIS[x['des'] - 1]})" if len(saisie) > 1 else "")
    if assurances.nombre(actuel, u) != assurances.nombre(x["avant"], u):
        raise SaisieInvalide(f"{ou} : la case contient « {actuel} » et non « {x['avant']} ». Rien n'a été changé.")
    assurances.nombre(x["apres"], u)   # refusé ici si ce n'est pas un nombre acceptable
    textes[x["code"]] = x["apres"].strip()
    faits.noter(ou, _lisible(actuel, u), _lisible(x["apres"], u))
    faits.cases.append((x["des"], x["code"]))


def en_texte(v: float | None, unite: str) -> str:
    if v is None:
        return ""
    if unite == "%":
        texte = f"{v:.4f}".rstrip("0")
        entier, decimales = texte.split(".")
        return f"{entier}.{decimales.ljust(2, '0')}"
    return f"{v:.2f}" if v % 1 else f"{v:.0f}"


def _lisible(texte: str, u: str) -> str:
    return f"{en_texte(assurances.nombre(texte, u), u)} {u}" if texte.strip() else ""


def appliquer(cle: str, avant: list[dict], changements: list[dict]) -> tuple[list[dict], str, Faits]:
    """(les séries après la demande, le nom du PDF à joindre ou rien, ce qui a été fait)."""
    saisie, faits, pdf = copy.deepcopy(avant), Faits(), ""
    for x in changements:
        _controler(x)
    for x in changements:
        quoi = x["faire"]
        if quoi == "changer":
            _changer(cle, saisie, x, faits)
        elif quoi == "serie":
            if not 2 <= x["des"] <= 12 or any(p["des"] == x["des"] for p in saisie):
                raise SaisieInvalide("Une nouvelle série commence entre février (2) et décembre (12), et une seule fois par mois.")
            ajouter_serie(saisie, x["des"])
            faits.noter("Série de taux ajoutée", "", f"dès {MOIS[x['des'] - 1]}")
        elif quoi == "retirer_serie":
            p = _serie(saisie, x["des"])
            if x["des"] == 1:
                raise SaisieInvalide("La série de janvier ne peut pas être retirée.")
            saisie.remove(p)
            faits.noter("Série de taux retirée", f"dès {MOIS[x['des'] - 1]}", "")
        elif quoi in ("employe", "retirer_employe"):
            _employe(cle, saisie, x, faits)
        else:
            pdf = x["fichier"]
    return saisie, pdf, faits


def ajouter_serie(saisie: list[dict], des: int) -> dict:
    """Une série dès ce mois, avec les valeurs de celle d'avant."""
    nouvelle = {"des": des, "textes": dict([p for p in saisie if p["des"] < des][-1]["textes"])}
    saisie.append(nouvelle)
    saisie.sort(key=lambda p: p["des"])
    return nouvelle


def _employe(cle: str, saisie: list[dict], x: dict, faits: Faits) -> None:
    if cle != "lpp":
        raise SaisieInvalide("Seule la page LPP a une ligne par employé.")
    nom = " ".join(x["nom"].replace("|", " ").split())
    present, codes = assurances.codes_lpp(nom)[0] in saisie[0]["textes"], assurances.codes_lpp(nom)
    if not nom or present == (x["faire"] == "employe"):
        raise SaisieInvalide(f"« {nom} » {'est déjà' if present else 'n’est pas'} dans la page LPP.")
    for p in saisie:
        if present:
            for c in codes:
                p["textes"].pop(c, None)
        else:
            p["textes"].update(dict.fromkeys(codes, ""))
    faits.noter(f"Employé de la LPP {'retiré' if present else 'ajouté'}", nom if present else "", "" if present else nom)
