"""La télécommande : ce que V demande dans la discussion, Claude le dépose ici, et le programme ouvert le fait devant V.

Une demande est un petit fichier. Le programme y répond, et garde une trace de ce qui modifie quelque chose. Ici, aucune fenêtre : voir `pilote`.
La liste des demandes est fermée ; aucune ne lance une commande sur le PC.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from . import config, nuage
from .contrats import CONTRATS, PAGE

DOSSIER = "telecommande"
FAITE, REFUSEE, ABANDONNEE, INTERROMPUE = "faite", "refusée", "abandonnée", "interrompue"
COMMENCEE, ATTENTE = "commencée", "en attente"   # pas encore finies

MONTRER, LIRE, MODIFIER, NOUVEAU, RETIRER, ANNULER, VERROUILLER, DEVERROUILLER = (
    "montrer", "lire", "modifier_employe", "nouvel_employe", "retirer_employe", "annuler", "verrouiller", "deverrouiller")
CORRIGER, RELEVE, ASSURANCE = "corriger_banque", "ajouter_releve", "modifier_assurance"
LANCER, OUVRIR, JOURNAL, ANNEE, REGLE = "lancer", "ouvrir", "ajouter_journal", "changer_annee_comptable", "changer_regle"
NOTER, MODIFIER_NOTE, EFFACER_NOTE = "noter", "modifier_note", "effacer_note"
SANS_TRACE = (MONTRER, LIRE, OUVRIR)   # ne modifient rien
_ENDROIT = {"annee": int, "employe": str, "compte": str, "assurance": str, "mois": int}
# Pour chaque demande : (ce qu'elle doit contenir, ce qu'elle peut contenir). Toute autre information la fait refuser.
ACTIONS = {
    MONTRER: ({"page": str}, {**_ENDROIT, "ligne": str, "date": str, "vue": str}),
    LIRE: ({}, {}),
    MODIFIER: ({"employe": str, "annee": int, "changements": list, "mots": str}, {}),
    NOUVEAU: ({"nom": str, "annee": int, "mots": str}, {}),
    CORRIGER: ({"compte": str, "annee": int, "changements": list, "mots": str}, {}),
    RELEVE: ({"fichier": str, "mots": str}, {"compte": str}),
    ASSURANCE: ({"assurance": str, "annee": int, "changements": list, "mots": str}, {}),
    LANCER: ({"quoi": str, "mots": str}, {"annee": int, "compte": str, "types": dict, "effacer_changements": bool}),
    OUVRIR: ({"quoi": str}, {"annee": int, "employe": str, "ligne": str, "assurance": str, "document": str}),
    JOURNAL: ({"date": str, "evenement": str, "mots": str}, {"categorie": str, "lien": str, "montant": str}),
    ANNEE: ({"annee": int, "changements": list, "mots": str}, {"date": str}),
    REGLE: ({"faire": str, "partenaire": str, "compte": str, "mots": str}, {}),
    RETIRER: ({"employe": str, "mots": str}, {}),
    NOTER: ({"texte": str, "mots": str}, {"etat": str, "employe": str, "page": str, "annee": int}),
    MODIFIER_NOTE: ({"note": str, "mots": str}, {"texte": str, "etat": str, "employe": str, "page": str, "annee": int}),
    EFFACER_NOTE: ({"note": str, "mots": str}, {}),
    ANNULER: ({"demande": str, "mots": str}, {}),
    VERROUILLER: ({"page": str, "mots": str, "ordre_le": str}, _ENDROIT),   # « mots » : la phrase où V l'ordonne ; « ordre_le » : quand V l'a écrite
    DEVERROUILLER: ({"page": str, "mots": str}, _ENDROIT),
}
_COMMUN = {"id": str, "pc": str, "le": str, "action": str}
_NUMERO = re.compile(r"[A-Za-z0-9_-]{4,60}")
_GARDER = timedelta(days=1)   # valeur fixe : une réponse ne sert qu'à la discussion en cours, la trace reste dans « journal »


class Refus(Exception):
    """La demande ne peut pas être faite. Le message est la réponse donnée à Claude."""


def _dossier(nom: str) -> Path:
    return config.RACINE / DOSSIER / nom


def preparer() -> None:
    for nom in ("demandes", "reponses", "journal", "fichiers"):
        _dossier(nom).mkdir(parents=True, exist_ok=True)


def _fichiers(nom: str) -> list[Path]:
    return sorted(f for f in _dossier(nom).glob("*.json") if not f.name.startswith("~$"))


def _lire(f: Path) -> dict | None:
    """Vide si OneDrive n'a pas fini de copier le fichier."""
    try:
        lu = json.loads(f.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return lu if isinstance(lu, dict) else None


def _ecrire(f: Path, contenu: dict) -> None:
    nuage.ecrire_fichier(f, json.dumps(contenu, ensure_ascii=False, indent=1).encode("utf-8"))


# ---------------------------------------------------------------- les demandes

def controler(demande: dict) -> None:
    """Refuse en entier une demande qui contient autre chose que ce qui est prévu."""
    action = demande.get("action")
    if not isinstance(action, str) or action not in ACTIONS:
        raise Refus(f"« {action} » n'est pas une demande connue. Demandes possibles : {', '.join(ACTIONS)}.")
    obligatoires, facultatifs = ACTIONS[action]
    connus = {**_COMMUN, **obligatoires, **facultatifs}
    if inconnus := [c for c in demande if c not in connus]:
        raise Refus(f"Information non prévue pour « {action} » : {', '.join(inconnus)}.")
    for champ, genre in connus.items():
        if champ not in demande:
            if champ in facultatifs:
                continue
            raise Refus(f"Il manque « {champ} ».")
        if type(demande[champ]) is not genre or (genre in (str, list) and not (demande[champ].strip() if genre is str else demande[champ])):
            raise Refus(f"« {champ} » est vide ou mal écrit.")
    page = demande.get("page")
    if page is not None and (page not in CONTRATS or CONTRATS[page].genre != PAGE):
        raise Refus(f"La page « {page} » n'existe pas. Pages : {', '.join(c for c, x in CONTRATS.items() if x.genre == PAGE)}.")


def _age(demande: dict, maintenant: datetime) -> float:
    try:
        return (maintenant - datetime.fromisoformat(demande["le"]).astimezone()).total_seconds()
    except (KeyError, TypeError, ValueError):
        raise Refus("La date « le » manque ou n'est pas lisible.") from None


def date_de_l_ordre(demande: dict, maintenant: datetime | None = None) -> datetime:
    """Quand V a ordonné ce verrou. Refuse une date illisible, à venir, ou trop ancienne pour valoir encore."""
    maintenant = maintenant or datetime.now().astimezone()
    try:
        le = datetime.fromisoformat(demande["ordre_le"]).astimezone()
    except (KeyError, TypeError, ValueError):
        raise Refus("« ordre_le » doit dire quand V a donné l'ordre, par exemple 2026-12-30T14:51:00+01:00.") from None
    if le > maintenant + timedelta(seconds=config.TELECOMMANDE_VALABLE):
        raise Refus("« ordre_le » est dans le futur.")
    if maintenant - le > timedelta(hours=config.TELECOMMANDE_ORDRE):
        raise Refus(f"L'ordre de V date de plus de {config.TELECOMMANDE_ORDRE} heures : V doit le redonner.")
    return le


def a_faire(pc: str, maintenant: datetime | None = None) -> list[dict]:
    """Les demandes pour ce PC, de la plus ancienne à la plus récente. Celles qui ne peuvent pas être acceptées reçoivent tout de suite leur réponse."""
    maintenant, bonnes = maintenant or datetime.now().astimezone(), []
    for f in _fichiers("demandes"):
        demande = _lire(f)
        if demande is None or demande.get("pc") != pc:
            continue
        if (_dossier("reponses") / f.name).exists():   # déjà prise : OneDrive a remis le fichier, ou elle est en cours
            if (_lire(_dossier("reponses") / f.name) or {}).get("etat") not in (None, COMMENCEE, ATTENTE):
                nuage.reessayer(lambda: f.unlink(missing_ok=True))
            continue
        try:
            if not _NUMERO.fullmatch(f.stem) or demande.get("id") != f.stem:
                raise Refus("Le numéro « id » doit être le nom du fichier : lettres, chiffres et tirets.")
            age = _age(demande, maintenant)
            controler(demande)
            if demande["action"] == VERROUILLER:
                date_de_l_ordre(demande, maintenant)
            if abs(age) > config.TELECOMMANDE_VALABLE:
                raise Refus(f"Demande trop vieille ou mal datée ({age:.0f} secondes d'écart avec l'heure du PC). Dépose-la de nouveau.")
        except Refus as e:
            repondre(f.stem, pc, REFUSEE, str(e))
            continue
        bonnes.append((age, demande))
    return [d for _a, d in sorted(bonnes, key=lambda x: -x[0])]


def fichier(nom: str) -> Path:
    """Un PDF ou un relevé déposé avec une demande, dans « fichiers » et nulle part ailleurs."""
    f = _dossier("fichiers") / nom
    if f.name != nom or "\\" in nom or ":" in nom or not f.is_file():
        raise Refus(f"« {nom} » n'est pas dans le dossier « {DOSSIER}/fichiers », ou OneDrive n'a pas fini de copier.")
    return f


# ---------------------------------------------------------------- les réponses

def repondre(ident: str, pc: str, etat: str, message: str = "", **suite) -> None:
    """`suite` : ce que la fenêtre montre vraiment. Une demande finie est retirée du dossier."""
    _ecrire(_dossier("reponses") / f"{ident}.json",
            {"id": ident, "pc": pc, "le": datetime.now().astimezone().isoformat(), "etat": etat, "message": message, **suite})
    if etat not in (COMMENCEE, ATTENTE):
        nuage.reessayer(lambda: (_dossier("demandes") / f"{ident}.json").unlink(missing_ok=True))


def fermer_les_interrompues(pc: str, maintenant: datetime | None = None) -> None:
    """À l'ouverture : ce qui était en cours quand le programme s'est arrêté n'est jamais refait."""
    maintenant = maintenant or datetime.now().astimezone()
    for f in _fichiers("reponses"):
        lu = _lire(f)
        if lu is None:
            continue
        if lu.get("etat") in (COMMENCEE, ATTENTE):
            if lu.get("pc") != pc:
                continue
            etat, message = ((INTERROMPUE, "Le programme s'est arrêté pendant la demande : elle est peut-être faite à moitié. Lis la page avant de recommencer.")
                             if lu["etat"] == COMMENCEE else (ABANDONNEE, "Le programme a été fermé avant que la demande commence."))
            demande = _lire(_dossier("demandes") / f.name)
            if demande and demande.get("action") not in SANS_TRACE:
                noter(demande, pc, etat, message)
            repondre(f.stem, pc, etat, message)
        elif maintenant - datetime.fromisoformat(lu["le"]) > _GARDER:
            nuage.reessayer(lambda: f.unlink(missing_ok=True))


# ---------------------------------------------------------------- la trace

def noter(demande: dict, pc: str, etat: str, message: str = "", changements: list[dict] = (), donnees: dict | None = None, annule: str = "") -> None:
    """Un fichier par demande, jamais modifié. `changements` : ce que V lit, {quoi, avant, apres}. `donnees` : de quoi revenir en arrière."""
    maintenant = datetime.now().astimezone()
    _ecrire(_dossier("journal") / f"{maintenant:%Y%m%d-%H%M%S-%f}_{demande['id']}.json",
            {"id": demande["id"], "le": maintenant.isoformat(), "pc": pc, "etat": etat, "message": message, "demande": demande,
             "changements": list(changements), "donnees": donnees, "annule": annule})


def lire_journal() -> list[dict]:
    """De la plus récente à la plus ancienne."""
    return [x for f in reversed(_fichiers("journal")) if (x := _lire(f)) is not None]


def annulable(ident: str) -> dict | None:
    """De quoi revenir en arrière, si la demande a été faite et pas déjà annulée."""
    journal = lire_journal()
    if any(x["annule"] == ident and x["etat"] == FAITE for x in journal):
        return None
    return next((x["donnees"] for x in journal if x["id"] == ident and x["etat"] == FAITE), None)
