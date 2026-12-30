"""La LPP mois par mois : ce que montre la liste des employés, ce qui s'écrit dans un mois, et le verrou d'un employé pour un mois.

Le fichier garde des séries « valable dès tel mois » (voir assurances.py). Ici, on les lit et on les écrit comme douze mois. Un mois vide
n'est pas un zéro. Un mois verrouillé est une page de l'historique, avec la copie de ses deux montants.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass

from . import assurances, config, employes, verification
from .assurances import MOIS

PREFIXE = "lpp_"


@dataclass
class Resume:
    """La ligne d'un employé dans la liste."""
    sal: float | None        # les montants du mois connu le plus récent
    emp: float | None
    connus: list[int]        # les mois (1 à 12) dont les deux montants sont écrits
    differe: bool            # les mois connus n'ont pas tous les mêmes montants


# ------------------------------------------------------------ douze mois ↔ séries

def noms(series: list[dict], champ: str = "textes") -> list[str]:
    return list(dict.fromkeys(code.rsplit("|", 1)[0] for p in series for code in p[champ]))


def du_mois(series: list[dict], mois: int, champ: str = "textes") -> dict:
    return [p for p in series if p["des"] <= mois][-1][champ]


def douze(series: list[dict], nom: str, champ: str = "textes") -> list[tuple]:
    """[(part de l'employé, part de l'employeur)] de janvier à décembre."""
    codes = assurances.codes_lpp(nom)
    return [tuple(du_mois(series, m, champ).get(c) for c in codes) for m, _nom in enumerate(MOIS, 1)]


def _reunir(series: list[dict]) -> list[dict]:
    """Deux séries qui se suivent et disent la même chose n'en font qu'une."""
    gardees: list[dict] = []
    for p in series:
        if not gardees or p["textes"] != gardees[-1]["textes"]:
            gardees.append(p)
    return gardees


def poser(series: list[dict], mois: int, valeurs: dict[str, str]) -> list[dict]:
    """Les séries, avec ces cases changées pour ce mois seulement."""
    par_mois = [copy.deepcopy(du_mois(series, m)) for m, _nom in enumerate(MOIS, 1)]
    par_mois[mois - 1].update(valeurs)
    return _reunir([{"des": m, "textes": t} for m, t in enumerate(par_mois, 1)])


def pareilles(a: list[dict], b: list[dict]) -> bool:
    """Les mêmes montants chaque mois, même si les séries ne sont pas coupées aux mêmes mois."""
    return bool(a) == bool(b) and (not a or all(du_mois(a, m) == du_mois(b, m) for m, _nom in enumerate(MOIS, 1)))


def resumer(mois: list[tuple]) -> Resume:
    connus = [m for m, paire in enumerate(mois, 1) if None not in paire]
    paires = [mois[m - 1] for m in connus]
    sal, emp = paires[-1] if paires else (None, None)
    return Resume(sal, emp, connus, len(set(paires)) > 1)


def periode(connus: list[int]) -> str:
    """« janv. à juin », ou « 4 mois sur 12 » s'il y a un trou. Vide pour une année entière."""
    if len(connus) == len(MOIS):
        return ""
    if not connus:
        return "aucun mois"
    if connus[-1] - connus[0] + 1 != len(connus):
        return f"{len(connus)} mois sur {len(MOIS)}"
    premier, dernier = MOIS[connus[0] - 1], MOIS[connus[-1] - 1]
    return f"{premier} à {dernier}" if premier != dernier else premier


def manquants(contenu: dict) -> list[str]:
    """Ce qui manque, en peu de mots : les mois vides pour tous, puis les employés à qui il manque autre chose."""
    vides = {nom: {m for m, p in enumerate(douze(contenu["periodes"], nom, "valeurs"), 1) if None in p} for nom in noms(contenu["periodes"], "valeurs")}
    if not vides:
        return ["tous les montants"]
    tous = set.intersection(*vides.values())
    return ([periode(sorted(tous)) or "tous les montants"] if tous else []) + [nom for nom, v in vides.items() if v - tous]


# ------------------------------------------------------------ verrou d'un employé pour un mois

def page(nom: str, annee: int, mois: int) -> str:
    """Le nom d'un mois dans l'historique des vérifications."""
    return f"{assurances.ONGLET}/{PREFIXE}{employes.cle(nom)}_{mois:02d}/{annee}"


def contenu(nom: str, annee: int, mois: int, paire: tuple, document: dict | None) -> dict:
    """Ce que garde la copie d'un mois. Le PDF y est noté, mais une facture ajoutée plus tard ne change pas les montants."""
    return {"employe": nom, "annee": annee, "mois": mois, "sal": paire[0], "emp": paire[1], "document": document}


def valeurs(c: dict) -> dict:
    return {f"LPP {MOIS[c['mois'] - 1]}, employé": c["sal"], f"LPP {MOIS[c['mois'] - 1]}, employeur": c["emp"]}


def verrous(annee: int) -> dict[str, verification.Etat]:
    """{nom de la page : état} des mois verrouillés de l'année."""
    trouves = {f"{assurances.ONGLET}/{d.parent.name}/{annee}" for d in (config.DOSSIER_VERIFICATIONS / assurances.ONGLET).glob(f"{PREFIXE}*/{annee}")}
    return {nom: e for nom in sorted(trouves) if (e := verification.etat(nom)).verrouillee}


def mois_verrouilles(annee: int) -> dict[str, list[int]]:
    """{employé : ses mois verrouillés}, pour la télécommande."""
    trouves: dict[str, list[int]] = {}
    for e in verrous(annee).values():
        if e.verifiee:
            trouves.setdefault(e.evenement["contenu"]["employe"], []).append(e.evenement["contenu"]["mois"])
    return {nom: sorted(mois) for nom, mois in trouves.items()}


def du_fichier(annee: int, nom_page: str) -> dict | None:
    """Les valeurs du jour d'un mois verrouillé, lues dans le fichier de la LPP. None si l'employé ou un montant n'y est plus."""
    e, lu = verification.etat(nom_page), assurances.lire("lpp", annee)
    if not (e.verifiee and lu and lu["periodes"]):
        return None
    c = e.evenement["contenu"]
    paire = douze(lu["periodes"], c["employe"], "valeurs")[c["mois"] - 1]
    return None if None in paire else valeurs({**c, "sal": paire[0], "emp": paire[1]})


def avancement(annee: int) -> tuple[int, int, bool]:
    """(mois verrouillés, mois à verrouiller, un mois verrouillé n'est plus comme sa copie)."""
    lu = assurances.lire("lpp", annee)
    employes_ = noms(lu["periodes"], "valeurs") if lu else []
    attendus = {page(nom, annee, m) for nom in employes_ for m, _nom in enumerate(MOIS, 1)}
    fermes = verrous(annee)
    change = any(not (e.verifiee and e.intacte) or valeurs(e.evenement["contenu"]) != du_fichier(annee, nom) for nom, e in fermes.items())
    return len(attendus & set(fermes)), len(attendus), change


def tenir(contenu_annee: dict) -> dict:
    """La page de l'année, avec les montants de la copie pour chaque mois verrouillé."""
    series = contenu_annee["periodes"]
    copies = [e.evenement["contenu"] for e in verrous(contenu_annee["annee"]).values() if e.verifiee and e.intacte]
    if not copies:
        return contenu_annee
    par_mois = [dict(du_mois(series, m, "valeurs")) for m, _nom in enumerate(MOIS, 1)]
    for c in copies:
        par_mois[c["mois"] - 1].update(zip(assurances.codes_lpp(c["employe"]), (c["sal"], c["emp"])))
    reunies = _reunir([{"des": m, "textes": v} for m, v in enumerate(par_mois, 1)])
    tenues = [{"des": p["des"], "valeurs": p["textes"]} for p in reunies]
    return {**contenu_annee, "periodes": tenues, "lignes": assurances.lignes("lpp", tenues)}


def exiger_ouverts(annee: int, avant: list[dict], apres: list[dict]) -> None:
    """À appeler avant d'écrire : refuse de changer ou de retirer un mois verrouillé."""
    for nom_page, e in verrous(annee).items():
        if not e.verifiee:   # l'historique n'est pas encore lisible
            verification.exiger_modifiable(nom_page, "Changement d'un montant LPP", "LPP")
        c = e.evenement["contenu"]
        m, codes = c["mois"], assurances.codes_lpp(c["employe"])
        paires = [[du_mois(s, m, "valeurs").get(code) for code in codes] if s else None for s in (avant, apres)]
        if paires[0] != paires[1]:
            try:
                verification.exiger_modifiable(nom_page, "Changement d'un montant LPP")   # note le refus dans le journal du mois
            except verification.PageVerrouillee:
                raise verification.PageVerrouillee(f"LPP, {c['employe']}, {MOIS[m - 1]} {annee} : ce mois est verrouillé. Pour le changer, clique d'abord "
                                                   "sur son cadenas vert, sur la ligne du mois.") from None


def verrouiller(annee: int, nom: str, les_mois: list[int]) -> None:
    """Verrouille ces mois d'un employé, tels qu'ils sont enregistrés."""
    lu = assurances.lire("lpp", annee)
    mois = douze(lu["periodes"], nom, "valeurs")
    for m in les_mois:
        if None in mois[m - 1]:
            raise assurances.SaisieInvalide(f"{nom}, {MOIS[m - 1]} : un montant manque.")
    for m in les_mois:
        verification.verifier(page(nom, annee, m), contenu(nom, annee, m, mois[m - 1], lu["document"]))
