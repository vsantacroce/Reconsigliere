"""Les changements que V demande dans la discussion pour un employé, écrits dans les cases de sa page. Aucun fichier : voir OngletEmployes.modifier.

Une ligne porte son numéro à l'écran, compté depuis 1, tel qu'il était avant la demande.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from . import employes, telecommande
from .employes import SECTIONS, Colonne, SaisieInvalide

NOMS_MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")
# Pour chaque sorte de changement : ce qu'il doit contenir, et rien d'autre.
FORMES = {"changer": {"section": str, "ligne": int, "champ": str, "avant": str, "apres": str}, "ajouter": {"section": str, "valeurs": dict},
          "retirer": {"section": str, "ligne": int, "avant": str}, "mois": {"mois": int, "avant": int, "apres": int}, "pdf": {"ligne": int, "fichier": str}}


@dataclass
class Faits:
    notes: list[dict] = field(default_factory=list)                    # [{quoi, avant, apres}], ce que V lit
    cases: list[tuple[str, str, str]] = field(default_factory=list)    # (section, début de la ligne, champ) : à montrer à l'écran

    def noter(self, quoi: str, avant: str, apres: str) -> None:
        self.notes.append({"quoi": quoi, "avant": avant, "apres": apres})


def pareil(a: str, b: str, c: Colonne) -> bool:
    """« 60'000 » et « 60000 » sont la même valeur."""
    def lu(texte: str):
        try:
            return employes.depuis_texte(texte, c, "")
        except SaisieInvalide:
            return " ".join(texte.split())
    return lu(a) == lu(b)


def _lisible(texte: str, c: Colonne) -> str:
    """Ce qui est dans une case, avec les milliers séparés."""
    if c.genre != "chf" or not texte.strip():
        return texte.strip()
    return f"{employes.depuis_texte(texte, c, ''):,.2f}".replace(",", "'").removesuffix(".00")


def _court(c: Colonne) -> str:
    """« Taux, % » → « taux »."""
    return c.titre.split(",")[0].lower()


def dire(x: dict) -> str:
    """Un changement en une phrase : la valeur d'avant et la nouvelle, sauf pour ce qui est ajouté ou retiré."""
    if not x["avant"] and x["quoi"].endswith(("ajoutée", "ajouté", "écrite par le programme")):
        return f"{x['quoi']} : {x['apres']}"
    if not x["apres"] and x["quoi"].endswith(("retirée", "retiré")):
        return f"{x['quoi']} : {x['avant']}"
    return f"{x['quoi']} : {x['avant'] or 'vide'} → {x['apres'] or 'vide'}"


def _controler(x) -> None:
    forme = FORMES.get(x.get("faire")) if isinstance(x, dict) and isinstance(x.get("faire"), str) else None
    if forme is None:
        raise SaisieInvalide(f"Un changement doit dire quoi « faire » : {', '.join(FORMES)}.")
    if set(x) != {"faire", *forme} or any(type(x[k]) is not genre for k, genre in forme.items()):
        raise SaisieInvalide(f"« {x['faire']} » doit contenir seulement : {', '.join(f'{k} ({g.__name__})' for k, g in forme.items())}.")
    if "section" in forme and x["section"] not in SECTIONS:
        raise SaisieInvalide(f"La section « {x['section']} » n'existe pas. Sections : {', '.join(SECTIONS)}.")


def _nom(s: str, ligne: int) -> str:
    return f"{SECTIONS[s].un.split(' ou ')[0] if s == 'contrats' else SECTIONS[s].titre} {ligne}"


def _ligne(saisie: dict, s: str, n: int) -> dict:
    if not 1 <= n <= len(saisie[s]):
        raise SaisieInvalide(f"{SECTIONS[s].titre} : pas de ligne {n}, la page en a {len(saisie[s])}.")
    return saisie[s][n - 1]


def _exiger(actuel: str, attendu: str, c: Colonne, ou: str) -> None:
    if not pareil(actuel, attendu, c):
        raise SaisieInvalide(f"{ou} : la case contient « {_lisible(actuel, c)} » et non « {attendu} ». Rien n'a été changé.")


def _changer(saisie: dict, x: dict, faits: Faits) -> None:
    s, ligne = x["section"], _ligne(saisie, x["section"], x["ligne"])
    c = next((c for c in SECTIONS[s].colonnes if c.champ == x["champ"]), None)
    if c is None:
        raise SaisieInvalide(f"{SECTIONS[s].titre} : la case « {x['champ']} » n'existe pas. Cases : {', '.join(c.champ for c in SECTIONS[s].colonnes)}.")
    ou = f"{_nom(s, x['ligne'])}, {_court(c)}"
    _exiger(ligne[c.champ], x["avant"], c, ou)
    employes.depuis_texte(x["apres"], c, ou)   # refusé ici avec le nom de la case
    faits.noter(ou, _lisible(ligne[c.champ], c), _lisible(x["apres"], c))
    ligne[c.champ] = x["apres"].strip()
    faits.cases.append((s, ligne[SECTIONS[s].colonnes[0].champ], c.champ))


def _ajouter(saisie: dict, x: dict, faits: Faits) -> None:
    s, colonnes = x["section"], SECTIONS[x["section"]].colonnes
    if inconnus := [k for k, v in x["valeurs"].items() if k not in {c.champ for c in colonnes} or not isinstance(v, str)]:
        raise SaisieInvalide(f"{SECTIONS[s].titre} : « {inconnus[0]} » n'est pas une case, ou sa valeur n'est pas un texte.")
    ligne = {c.champ: x["valeurs"].get(c.champ, "").strip() for c in colonnes}
    for c in colonnes:
        employes.depuis_texte(ligne[c.champ], c, SECTIONS[s].titre)
    faits.noter(f"{SECTIONS[s].titre}, ligne ajoutée", "", ", ".join(f"{_court(c)} {_lisible(ligne[c.champ], c)}" for c in colonnes if ligne[c.champ]))
    saisie[s].append({**ligne, **({"document": None} if s == "contrats" else {})})
    faits.cases += [(s, ligne[colonnes[0].champ], c.champ) for c in colonnes if ligne[c.champ]]


def _retirer(saisie: dict, x: dict, faits: Faits) -> None:
    s, i, colonnes = x["section"], x["ligne"] - 1, SECTIONS[x["section"]].colonnes
    ligne = _ligne(saisie, s, x["ligne"])
    _exiger(ligne[colonnes[0].champ], x["avant"], colonnes[0], _nom(s, x["ligne"]))
    faits.noter(f"{SECTIONS[s].titre}, ligne retirée", ", ".join(f"{_court(c)} {_lisible(ligne[c.champ], c)}" for c in colonnes if ligne[c.champ]), "")
    retirer(saisie, s, i)


def retirer(saisie: dict, s: str, i: int) -> None:
    """Enlève une ligne. Les mois rattachés à un contrat enlevé reprennent celui du mois d'avant."""
    del saisie[s][i]
    if s == "contrats":
        saisie["choix"] = {m: j - (j > i) for m, j in saisie["choix"].items() if j != i}


def _choisir_mois(saisie: dict, x: dict, faits: Faits, en_vigueur: list[int | None]) -> None:
    if not 1 <= x["mois"] <= 12:
        raise SaisieInvalide("Le mois va de 1 à 12.")
    _ligne(saisie, "contrats", x["apres"])
    actuel = en_vigueur[x["mois"] - 1]
    if actuel != x["avant"] - 1:
        raise SaisieInvalide(f"{NOMS_MOIS[x['mois'] - 1].capitalize()} : le contrat est « {'aucun' if actuel is None else actuel + 1} » et non « {x['avant']} ».")
    saisie["choix"][str(x["mois"])] = x["apres"] - 1
    faits.noter(f"Contrat de {NOMS_MOIS[x['mois'] - 1]}", f"contrat {x['avant']}", f"contrat {x['apres']}")


def _attacher(saisie: dict, x: dict, faits: Faits) -> None:
    ligne = _ligne(saisie, "contrats", x["ligne"])
    avant = ligne["document"]["nom"] if ligne["document"] else ""
    ligne["document"] = employes.garder_pdf(telecommande.fichier(x["fichier"]))
    faits.noter(f"{_nom('contrats', x['ligne'])}, PDF", avant, ligne["document"]["nom"])


def appliquer(avant: dict, changements: list[dict], en_vigueur: list[int | None]) -> tuple[dict, Faits]:
    """(les cases après la demande, ce qui a été fait). `en_vigueur` : le rang du contrat de chaque mois, avant la demande."""
    saisie, faits = copy.deepcopy(avant), Faits()
    for x in changements:
        _controler(x)
    sortes = {s: [x for x in changements if x["faire"] == s] for s in FORMES}
    for x in sortes["changer"]:
        _changer(saisie, x, faits)
    for x in sortes["mois"]:
        _choisir_mois(saisie, x, faits, en_vigueur)
    for x in sortes["pdf"]:
        _attacher(saisie, x, faits)
    for x in sorted(sortes["retirer"], key=lambda x: -x["ligne"]):   # du bas vers le haut : les numéros d'avant restent justes
        _retirer(saisie, x, faits)
    for x in sortes["ajouter"]:
        _ajouter(saisie, x, faits)
    return saisie, faits


def fermees(avant: dict, apres: dict) -> list[dict]:
    """Les lignes que le programme a fermées la veille d'une nouvelle ligne : V doit le voir aussi."""
    trouvees = []
    for s, section in SECTIONS.items():
        if section.exclusives:
            fins = {x["debut"]: x["fin"] for x in avant[s]}
            trouvees += [{"quoi": f"{_nom(s, n)}, fin écrite par le programme", "avant": "", "apres": x["fin"]}
                         for n, x in enumerate(apres[s], 1) if x["fin"] and fins.get(x["debut"]) == ""]
    return trouvees
