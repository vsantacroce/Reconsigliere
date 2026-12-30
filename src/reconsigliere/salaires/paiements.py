"""Les virements aux employés pris dans Banques, vérifiés ou non : la page dit lesquels le sont. Sans compte pour l'année, ceux du classeur de paie.

La fiche garde les corrections (année, part de salaire, imputation) : chaque ligne de la banque retrouve la sienne par l'employé, le montant et la
date. Rien n'est deviné : ce qui n'est pas certain n'est pas compté et devient un point à vérifier.
"""

from __future__ import annotations

import re
from datetime import datetime

from .. import config, employes
from ..banques import copie as banques
from ..banques import etiquettes, par_employe
from ..banques.lecteurs import normaliser
from . import fiche, fiches_odoo

_GENRES = (("bonus", r"\bbonus"), ("prêt", r"\bpret"), ("remboursement", r"\bfrais|\brembours"))


def _f(x: float) -> str:
    return f"{x:,.2f}".replace(",", "'")


def _mots(texte: str) -> set[str]:
    return set(employes.cle(texte).split("-")) - {""}


def _est_salaire(l: dict) -> bool:
    return bool(l["compte"]) and (bool(l["employe"]) or normaliser(l["categorie"]).startswith(config.CATEGORIE_SALAIRES))


def _nommes(l: dict, noms: list[str]) -> set[str]:
    """Les employés dont le nom entier est dans le partenaire, ou dans le bénéficiaire écrit par la banque."""
    return {n for n in noms if any(_mots(n) <= _mots(l[c]) for c in ("partenaire", "contrepartie"))}


def _qui(l: dict, noms: list[str]) -> str:
    """L'employé d'une ligne : celui que Banques nomme, sinon celui de la sous-catégorie ou du bénéficiaire s'il est seul possible."""
    if l["employe"]:
        possibles = [n for n in noms if _mots(l["employe"]) <= _mots(n)]
        return possibles[0] if len(possibles) == 1 else "" if possibles else l["employe"]
    par_nom = {n for n in noms if _mots(l["sous_categorie"]) & _mots(n)}
    entier = _nommes(l, noms)
    certains = par_nom & entier if par_nom and entier else par_nom or entier
    return certains.pop() if len(certains) == 1 else ""


def _personnes(annee: int, noms: list[str], ecrits: list[str]):
    """nom écrit par la banque ou dans Travail → le nom de l'employé dans le programme, « » s'il peut désigner deux personnes, lui-même s'il est
    inconnu. « Durand » ne dit pas lequel quand la banque paie aussi « Durand, Zoé Martin » et qu'un autre employé s'appelle Durand."""
    alias: dict[str, set[str]] = {}
    pareil = lambda a, b: bool(_mots(a)) and bool(_mots(b)) and (_mots(a) <= _mots(b) or _mots(b) <= _mots(a))  # noqa: E731
    for n in [*noms, *fiches_odoo.noms_des_pages().values(), *fiches_odoo.lire(annee)[0]]:
        if not any(pareil(n, connu) for connu in alias):
            alias[n] = {n}
        else:
            next(noms_connus for connu, noms_connus in alias.items() if pareil(n, connu)).add(n)
    for n in sorted(ecrits, key=lambda n: -len(_mots(n))):
        trouves = [p for p, siens in alias.items() if any(pareil(n, a) for a in siens)]
        if len(trouves) == 1:
            alias[trouves[0]].add(n)

    def qui(nom: str) -> str:
        if nom in alias or not nom:
            return nom
        trouves = [p for p, siens in alias.items() if any(pareil(nom, a) for a in siens)]
        return trouves[0] if len(trouves) == 1 else "" if trouves else nom
    return qui


def _genre(texte: str) -> str:
    return next((g for g, motif in _GENRES if re.search(motif, normaliser(texte))), "")


def _corrige(v: dict, auto: dict, champ: str) -> bool:
    """Vrai si V a changé cette valeur dans la fiche, ou ajouté le virement elle-même."""
    return v["id"] not in auto or not fiche._egal(v.get(champ), auto[v["id"]].get(champ))


def _classer(v: dict, l: dict, annee: int, auto: dict | None) -> None:
    """Année et part de salaire d'après Banques. `auto` : ce que le lecteur avait proposé, si la fiche connaît déjà ce virement."""
    libre = lambda champ: auto is None or not _corrige(v, auto, champ)  # noqa: E731
    genre, mois = _genre(l["sous_categorie"] or l["categorie"]), re.search(r"\b(20\d\d)\b", l["periode"])
    if genre and genre != _genre(v["type"]) and libre("part_salaire") and libre("exercice"):
        v["type"] = f"{genre.capitalize()} ({l['sous_categorie'] or l['categorie']})"
        v["part_salaire"] = v["montant"] if genre == "bonus" else 0.0
        v["exercice"] = annee - 1 if genre == "bonus" else annee
        v["imputation"] = "Classé d'après Banques."
    if mois and libre("exercice"):
        v["exercice"] = int(mois.group(1))


def _ecart_jours(a, b) -> int:
    return abs((a.date() - b.date()).days) if isinstance(a, datetime) and isinstance(b, datetime) else config.TOLERANCE_JOURS_INFOS + 1


def _trouver(restants: list[dict], nom: str, le: datetime, montant: float | None) -> dict | None:
    """Le virement de la fiche du même employé et du même montant, le plus proche en date. Sans montant (autre monnaie) : il doit être
    seul ce jour-là, ou seul ces jours-là."""
    proches = [v for v in restants if employes.cle(v["employe"]) == employes.cle(nom)
               and _ecart_jours(v["date"], le) <= config.TOLERANCE_JOURS_INFOS and (montant is None or fiche._egal(v["montant"], montant))]
    if montant is None:
        proches = [v for v in proches if _ecart_jours(v["date"], le) == 0] or proches
        if len(proches) != 1:
            return None
    return min(proches, key=lambda v: _ecart_jours(v["date"], le), default=None)


def _depuis_banques(annee: int, f: dict, contenus: dict[str, dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """(virements, points, versements dont l'employé n'est pas certain)."""
    noms = list(dict.fromkeys([*(d["employe"] for d in f["du"]), *(v["employe"] for v in f["virements"])]))
    restants, virements, points, ailleurs, sans_nom = list(f["virements"]), [], [], [], []
    groupes = par_employe.grouper(contenus)
    versements = {(l["banque"], l["numero"]): {**l, "nom": "" if g["nom"] == par_employe.SANS_NOM else g["nom"]} for g in groupes for l in g["lignes"]}
    qui = _personnes(annee, noms, [g["nom"] for g in groupes if g["nom"] != par_employe.SANS_NOM])
    lignes = [(compte, c["officiel"]["devise"], l) for compte, c in contenus.items() for l in c["lignes"] if l["compte"] and l["montant"]]

    def connu_de_la_banque(verse: dict | None) -> str:
        """L'employé d'après le nom écrit par la banque, seulement si le programme le connaît."""
        trouve = qui(verse["nom"]) if verse else ""
        return trouve if trouve and (trouve != verse["nom"] or trouve in noms) else ""
    # Les francs d'abord : une ligne en monnaie étrangère prend ce qui reste. Puis dans l'ordre des dates.
    for compte, devise, l in sorted(lignes, key=lambda x: (x[1] != config.DEVISE, x[2]["date"])):
        le, montant, nom = datetime.fromisoformat(l["date"]), -(l["montant"] or 0) + 0.0, _qui(l, noms)
        verse = versements.get((compte, l["numero"]))
        dit = {"numero": l["numero"], "etiquettes": verse["etiquettes"] if verse else [(etiquettes.HORS_TRAVAIL, True)], "propose": bool(verse) and verse["origine"] == par_employe.PROPOSE}
        nom = qui(nom) if nom else connu_de_la_banque(verse)
        quoi = f"Virement de {_f(montant)} {devise} du {le:%d.%m.%Y} ({compte}, n° {l['numero']})"
        if not _est_salaire(l) and not verse:   # classé ailleurs dans Banques : gardé seulement si c'est un paiement à un employé que la fiche connaît aussi
            nom = next(iter(_nommes(l, noms)), "") if len(_nommes(l, noms)) == 1 else ""
            if not nom or devise != config.DEVISE or not _trouver(restants, nom, le, montant):
                ailleurs.append((le, montant, f"{compte}, n° {l['numero']}, « {l['categorie'] or 'sans catégorie'} »"))
                continue
        if not nom:
            points.append({"employe": "", "point": f"{quoi} : l'employé n'est pas certain. Donne-le dans Banques. Ce virement n'est pas compté."})
            if devise == config.DEVISE:
                sans_nom.append({"employe": "", "date": le, "banque": compte, "montant": montant, "libelle": l["libelle"], **dit})
            continue
        connu = _trouver(restants, nom, le, montant if devise == config.DEVISE else None)
        if connu is None and devise != config.DEVISE:
            points.append({"employe": nom, "point": f"{quoi} : son montant en {config.DEVISE} n'est pas connu. Ce virement n'est pas compté."})
            continue
        if connu:
            restants.remove(connu)
            v = {**connu, "date": le, "banque": compte, "libelle": l["libelle"] or connu["libelle"], **dit}
            _classer(v, l, annee, f.get("auto", {}))
        else:
            v = {**dict.fromkeys(fiche.COLONNES_VIREMENTS, ""), "id": f"{compte}-{annee}-{l['numero']}", "employe": nom, "date": le, "banque": compte,
                 "montant": montant, "exercice": annee, "part_salaire": montant, "type": l["sous_categorie"] or l["categorie"],
                 "libelle": l["libelle"], "imputation": "Classé d'après Banques.", **dit}
            v["type"] = "" if _genre(v["type"]) else v["type"]
            _classer(v, l, annee, None)
            if f["virements"]:   # sans Excel de paie, il n'y a rien à comparer
                points.append({"employe": nom, "point": f"{quoi} : absent de l'Excel de paie. Compté pour {v['exercice']}, dont "
                                                        f"{_f(v['part_salaire'])} de salaire."})
        virements.append(v)
    for v in restants:
        le = f" du {v['date']:%d.%m.%Y}" if isinstance(v["date"], datetime) else ""
        vu = next((ou for jour, montant, ou in ailleurs if fiche._egal(montant, v["montant"])
                   and _ecart_jours(jour, v["date"]) <= config.TOLERANCE_JOURS_INFOS), "")
        points.append({"employe": v["employe"], "point": f"Virement de {_f(v['montant'])}{le} dans l'Excel de paie, mais pas dans les salaires de "
                                                         f"Banques{f' (il est peut-être là : {vu})' if vu else ''}. Il n'est pas compté."})
    rang = {n: i for i, n in enumerate(noms)}
    return sorted(virements, key=lambda v: (rang.get(v["employe"], len(rang)), v["employe"], v["date"])), points, sans_nom


def appliquer(annee: int, f: dict | None) -> dict | None:
    """La fiche avec les virements de Banques, et « paiements » : {comptes, attend, erreur}. `attend` : comptes pas encore vérifiés. Tant qu'aucun
    salaire n'est classé dans des comptes pas encore vérifiés, ceux du classeur restent. La fiche d'origine n'est pas modifiée."""
    if not config.SALAIRES_DEPUIS_LES_PAGES:
        return f
    erreur = ""
    try:
        contenus, attend = banques.du_jour(annee)
    except (OSError, ValueError, KeyError, TypeError) as e:   # un compte pas encore copié par OneDrive ne vide pas la page
        contenus, attend, erreur = {}, [], str(e)
    base = f if f is not None else fiche.vide()
    virements, points, sans_nom = _depuis_banques(annee, base, contenus) if contenus else ([], [], [])
    if not contenus or attend and not virements and (base["virements"] or not sans_nom):
        return f and {**f, "paiements": {"comptes": [], "attend": attend, "erreur": erreur}}
    return {**base, "virements": virements, "points": [*base.get("points", []), *points],
            "paiements": {"comptes": list(contenus), "attend": attend, "erreur": "", "sans_nom": sans_nom}}


def source(annee: int, f: dict | None) -> str:
    """D'où viennent les virements affichés, en une phrase."""
    p = (f or {}).get("paiements")
    if p and p["comptes"]:
        reste = f". Pas encore vérifié : {', '.join(p['attend'])}" if p["attend"] else ""
        return f"Banques {annee} ({', '.join(p['comptes'])}), avec tes corrections de la fiche{reste}"
    if p and p["erreur"]:
        return f"classeur de paie, avec tes corrections de la fiche : Banques {annee} ne peut pas être lu ({p['erreur']})"
    if p and p["attend"]:
        return f"classeur de paie, avec tes corrections de la fiche : aucun salaire n'est encore classé dans Banques {annee}"
    return "classeur de paie (Bank Transactions), avec tes corrections de la fiche"
