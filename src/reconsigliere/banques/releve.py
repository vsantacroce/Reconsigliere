"""Relevé bancaire : les écritures d'un compte telles que la banque les donne, mois par mois. V verrouille un mois quand il est complet.

Un mois verrouillé montre sa copie. Rien ne se corrige ici : libellés, partenaires et catégories se travaillent dans la liste de travail.
"""

from __future__ import annotations

from datetime import date

from .. import verification
from . import officiel
from .lecteurs import CENTIME, chf, jour

ONGLET = "releve_bancaire"
MOIS = ("Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre")
# Prouvé par une écriture plus récente ; arrêté dans un mois passé, V juge ; arrêté dans le mois d'aujourd'hui ; pas commencé ; soldes qui ne se suivent pas.
COMPLET, NON_PROUVE, EN_COURS, A_VENIR, MANQUE = "complet", "non prouvé", "en cours", "à venir", "écritures manquantes"
_GARDES = ("compte", "annee", "mois", "devise", "solde_debut", "entrees", "sorties", "solde_fin", "ecritures")


class VerrouImpossible(Exception):
    """Un des mois demandés ne peut pas être verrouillé : aucun ne l'a été."""


def page(compte: str, annee: int, mois_: int) -> str:
    """Le nom d'un mois dans l'historique des vérifications."""
    return f"{ONGLET}/{compte}_{mois_:02d}/{annee}"


def nom_mois(nom_page: str) -> str:
    """« releve_bancaire/BCV-CHF_03/2026 » → « BCV-CHF, mars »."""
    compte, _, m = nom_page.split("/")[1].rpartition("_")
    return f"{compte}, {MOIS[int(m) - 1].lower()}"


def _depuis(l: dict) -> dict:
    return {c: l[c] for c in ("numero", "parent", "date", "libelle", "contrepartie", "reference", "montant", "solde")}


def _alertes(off: dict, suivante: dict | None) -> dict[int, list[str]]:
    """{mois : pourquoi il manque des écritures}."""
    trouvees: dict[int, list[str]] = {}
    for r in off["ruptures"]:
        trouvees.setdefault(int(r["date"][5:7]), []).append(
            f"Le {jour(r['date'])}, ligne {r['numero']} : le solde attendu est {chf(r['attendu'])}, le relevé donne {chf(r['trouve'])}.")
    for voisine, m, avant, apres in ((_vue(off["compte"], off["annee"] - 1), 1, "solde_final", "solde_initial"),
                                     (suivante, len(MOIS), "solde_initial", "solde_final")):
        if voisine and None not in (voisine[avant], off[apres]) and abs(voisine[avant] - off[apres]) >= CENTIME:
            trouvees.setdefault(m, []).append(f"Le solde d'une année à l'autre ne se suit pas : {chf(off[apres])} en {off['annee']}, "
                                              f"{chf(voisine[avant])} en {voisine['annee']}.")
    return trouvees


def _vue(compte: str, annee: int) -> dict | None:
    v = officiel.lire(compte, annee)
    return v if v["lignes"] else None


def du_jour(compte: str, annee: int, aujourdhui: date | None = None) -> list[dict]:
    """Les douze mois lus dans la liste officielle, ou une liste vide si le compte n'a rien pour cette année."""
    off = _vue(compte, annee)
    if off is None:
        return []
    aujourdhui, suivante = aujourdhui or date.today(), _vue(compte, annee + 1)
    alertes, dernier = _alertes(off, suivante), off["lignes"][-1]["date"]
    sans_solde = any(l["solde"] is None for l in off["lignes"] if not l["parent"])
    solde, trouves = off["solde_initial"], []
    for m, _nom in enumerate(MOIS, 1):
        lignes = [_depuis(l) for l in off["lignes"] if int(l["date"][5:7]) == m]
        principales = [l for l in lignes if not l["parent"]]
        montants, debut = [l["montant"] or 0 for l in principales], solde
        solde = principales[-1]["solde"] if principales else solde
        ce_mois, le_jour = (annee, m), (aujourdhui.year, aujourdhui.month)
        prouve = not sans_solde and (suivante is not None or int(dernier[5:7]) > m)
        etat = (MANQUE if m in alertes else COMPLET if prouve else A_VENIR if ce_mois > le_jour and not lignes else
                EN_COURS if ce_mois >= le_jour else NON_PROUVE)
        trouves.append({"compte": compte, "annee": annee, "mois": m, "devise": off["devise"], "solde_debut": debut,
                        "entrees": round(sum(x for x in montants if x > 0), 2), "sorties": round(sum(x for x in montants if x < 0), 2),
                        "solde_fin": solde, "ecritures": lignes, "etat": etat, "alertes": alertes.get(m, []), "dernier": dernier,
                        "intact": off["intact"]})
    return trouves


def contenu(m: dict) -> dict:
    """Ce que garde la copie d'un mois verrouillé."""
    return {c: m[c] for c in _GARDES}


def valeurs(m: dict) -> dict:
    """{libellé : valeur}, pour comparer un mois à sa copie. Un nom ajouté par un relevé plus détaillé ne compte pas : les écritures sont les mêmes."""
    lues = {"Solde au début": m["solde_debut"], "Solde à la fin": m["solde_fin"]}
    for l in m["ecritures"]:
        if not l["parent"]:
            lues |= {f"N° {l['numero']}, Date": l["date"], f"N° {l['numero']}, Montant": l["montant"], f"N° {l['numero']}, Solde": l["solde"]}
    return lues


def mois(compte: str, annee: int, aujourdhui: date | None = None) -> list[dict]:
    """Les douze mois à montrer : la copie de chaque mois verrouillé, sinon le relevé du jour. « verrouille » : depuis quand."""
    actuels = {m["mois"]: m for m in du_jour(compte, annee, aujourdhui)}
    trouves = []
    for n, _nom in enumerate(MOIS, 1):
        m, e = actuels.get(n), verification.etat(page(compte, annee, n))
        if e.verifiee and e.intacte:
            copie = e.evenement["contenu"]
            m = {"etat": COMPLET, "alertes": [], "dernier": "", "intact": True, **(m or {}), **copie, "verrouille": e.evenement["le"],
                 "a_revoir": m is None or valeurs(copie) != valeurs(m)}
        elif m:
            m = {**m, "verrouille": e.evenement["le"] if e.verifiee else None, "a_revoir": e.verrouillee}
        if m:
            trouves.append(m)
    return trouves


def dernier_complet(les_mois: list[dict]) -> int:
    """Le mois jusqu'où tout est prouvé, 0 si aucun."""
    n = 0
    for m in les_mois:
        if not m["verrouille"] and m["etat"] != COMPLET:
            break
        n = m["mois"]
    return n


def empechement(les_mois: list[dict], jusqua: int) -> str:
    """Pourquoi on ne peut pas verrouiller jusqu'à ce mois. Vide : on peut."""
    for m in les_mois:
        if m["mois"] > jusqua or m["verrouille"]:
            continue
        nom = f"{MOIS[m['mois'] - 1]} {m['annee']}"
        if not m["intact"]:
            return "La liste de la banque a été modifiée en dehors de Reconsigliere."
        if m["a_revoir"]:
            return f"{nom} : l'historique n'est pas encore lisible."
        if m["etat"] == MANQUE:
            return f"{nom} : il manque des écritures."
        if m["etat"] in (EN_COURS, A_VENIR):
            return f"{nom} n'est pas terminé."
    return ""


def verrouiller(compte: str, annee: int, jusqua: int, vus: list[dict], aujourdhui: date | None = None) -> None:
    """Verrouille ce mois et tous les mois ouverts d'avant. `vus` : ce que V a sous les yeux ; si un relevé vient d'arriver, rien n'est verrouillé."""
    actuels = mois(compte, annee, aujourdhui)
    ouverts = [m for m in actuels if m["mois"] <= jusqua and not m["verrouille"]]
    if raison := empechement(actuels, jusqua):
        raise VerrouImpossible(raison)
    a_l_ecran = {m["mois"]: contenu(m) for m in vus}
    if any(a_l_ecran.get(m["mois"]) != contenu(m) for m in ouverts):
        raise VerrouImpossible("Le relevé vient de changer : rien n'a été verrouillé. Regarde les nouveaux chiffres, puis recommence.")
    for m in ouverts:
        verification.verifier(page(compte, annee, m["mois"]), contenu(m))


def comptes() -> dict[str, list[int]]:
    """Les comptes et années à suivre : ceux qui ont une liste officielle, et ceux dont un mois est verrouillé."""
    trouves = {c: set(annees) for c, annees in officiel.comptes().items()}
    for nom in verification.pages(ONGLET):
        _onglet, detail, annee = nom.split("/")
        if verification.etat(nom).verifiee:
            trouves.setdefault(detail.rpartition("_")[0], set()).add(int(annee))
    return {c: sorted(annees) for c, annees in sorted(trouves.items())}


def pages(annee: int) -> dict[str, dict | None]:
    """{nom de chaque mois : valeurs du jour, ou None si la liste n'est plus là}, pour la chaîne."""
    lues: dict[str, dict | None] = {}
    for compte, annees in comptes().items():
        if annee in annees:
            actuels = {m["mois"]: valeurs(m) for m in du_jour(compte, annee)}
            lues |= {page(compte, annee, n): actuels.get(n) for n, _nom in enumerate(MOIS, 1)}
    return lues
