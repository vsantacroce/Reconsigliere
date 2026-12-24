"""Calcul des salaires de l'année avec les taux d'assurances vérifiés.

Refait l'onglet DEFINITIVE d'une lecture du classeur de paie, avec les mêmes règles et les mêmes codes, pour que toutes les étapes s'en
servent telles quelles. Tant que toutes les assurances de l'année ne sont pas vérifiées, la lecture garde le calcul du classeur.
Les salaires viennent de « 1. Employés » et l'impôt de « 3. Impôt à la source » quand ces deux pages sont vérifiées ; avant, du classeur.
"""

from __future__ import annotations

import math

from .. import assurances, config, employes, impot_source
from . import bruts as page_bruts
from .lecture_etapes import ONGLETS, somme

BRUTS = ("SAL1", "SAL2", "SAL3", "AF SAL", "BONUS")
# (assurance, code de la retenue salariée, code de la charge employeur, code du total, soumise au seuil de minime importance)
COTISATIONS = [("avs", "AVS SAL", "AVS EMP", "AVS TOT", True), ("ac", "AC SAL", "AC EMP", "AC TOT", True),
               ("laa", "AANP SAL", "AAP EMP", "LAA TOT", False), ("pgm", "LAAC SAL", "LAAC EMP", "LAAC TOT", False),
               ("fcf", "FCF SAL", "FCF EMP", "FCF TOT", True), ("af", None, "AF EMP", "AF TOT", True)]
ECART = config.SEUIL_EN_ORDRE


def arrondir(x: float) -> float:
    """Aux 5 centimes les plus proches, comme l'ARRONDI.AU.MULTIPLE du classeur."""
    pas = config.ARRONDI_SALAIRES
    entier = math.floor(round(abs(x) / pas, 6) + 0.5)  # valeur fixe : 0.5 arrondit au plus proche
    return math.copysign(entier * round(pas * 100), x) / 100 + 0.0


def _r(x: float) -> float:
    return round(x, 2) + 0.0


def _mois(lecture: dict, onglet: str, employe: str, codes: tuple) -> list:
    lignes = [x["mois"] for x in lecture["valeurs"]["lignes"].get(onglet, {}).get(employe, []) if x["code"] in codes]
    return [None if all(v is None for v in col) else sum(v or 0 for v in col) for col in zip(*lignes)] or [None] * 12


def _taux(contenu: dict, mois: int, part: int) -> float:
    """Somme des taux d'une part (1 : employé, 2 : employeur), en fraction."""
    valeurs = assurances.valeurs_du_mois(contenu, mois)
    return sum(valeurs[ligne[part]] for ligne in contenu["lignes"] if ligne[part]) / 100


def _base_assuree(contenu: dict, mois: int, base: float) -> float:
    plafond = assurances.valeurs_du_mois(contenu, mois).get("PLAFOND")
    return base if plafond is None else min(base, round(plafond / 12, 2))


def _base_du_classeur(lecture: dict, nom: str) -> dict:
    return {"bruts": _mois(lecture, "BRUT", nom, BRUTS), "familiales": _mois(lecture, "BRUT", nom, ("AF SAL",)), "impots": _mois(lecture, "IS", nom, ("IS",))}


def _additionner(series: list[list]) -> list:
    return [None if all(v is None for v in col) else _r(sum(v or 0 for v in col)) for col in zip(*series)] or [None] * 12


def _bases_des_pages(annee: int) -> tuple[dict[str, dict] | None, list[str]]:
    """({employé : nom, bruts, familiales, impots}, pages à vérifier). Les deux pages ensemble, ou aucune : jamais de mélange."""
    salaires, impot = page_bruts.verifies(annee), impot_source.verifiee(annee)
    attend = [titre for titre, lu in (("1. Employés", salaires), ("3. Impôt à la source", impot)) if lu is None]
    if attend:
        return None, attend
    par_employe: dict[str, list[dict]] = {}
    for e in impot["employes"]:   # la même personne peut apparaître deux fois, dont une « (inactif) »
        par_employe.setdefault(employes.cle(e["nom"]), []).append(e)
    bases = {}
    for x in salaires:
        lignes = par_employe.pop(x["employe"], [])
        bases[x["employe"]] = {"nom": x["nom"], "bruts": _additionner(list(x["mois"].values())), "familiales": x["mois"]["allocations"],
                               "impots": _additionner([e["IS"] for e in lignes]), "corrections": any(v for e in lignes for v in e["Cor"])}
    for cle, lignes in par_employe.items():   # un impôt sans salaire se voit au lieu de disparaître
        if any(v for e in lignes for v in e["IS"]):
            bases[cle] = {"nom": lignes[0]["nom"], "bruts": [None] * 12, "familiales": [None] * 12,
                          "impots": _additionner([e["IS"] for e in lignes]), "corrections": False}
    return bases, []


def _employe(base: dict, taux: dict, nom: str) -> list[dict]:
    """Les lignes de DEFINITIVE d'un employé. Un mois sans brut, sans LPP et sans impôt reste vide."""
    bruts, familiales, impots = base["bruts"], base["familiales"], base["impots"]
    if not any(bruts):   # classeur pas encore rempli : pas de salaire négatif à cause de la seule LPP
        return []
    base_annee = somme(bruts) - somme(familiales)
    colonnes = []
    for m in range(1, 13):
        brut, af, impot = bruts[m - 1], familiales[m - 1] or 0, impots[m - 1]
        lpp = assurances.valeurs_du_mois(taux["lpp"], m)
        lpp_sal, lpp_emp = (lpp.get(c) or 0 for c in assurances.codes_lpp(nom))
        if brut is None and not impot:
            colonnes.append({})
            continue
        base = (brut or 0) - af
        c = {"BRUT": _r(brut or 0), "AF SAL": _r(af), "BASE": _r(base)}
        exempte = base_annee < assurances.valeurs_du_mois(taux["avs"], m)["SEUIL"]
        for cle, sal, emp, tot, seuil in COTISATIONS:
            assuree = 0.0 if seuil and exempte else _base_assuree(taux[cle], m, base)
            part_sal = arrondir(assuree * _taux(taux[cle], m, 1)) if sal else 0.0
            c[emp] = arrondir(assuree * _taux(taux[cle], m, 2))
            c[tot] = _r(part_sal + c[emp])
            if sal:
                c[sal] = _r(-part_sal)
        c.update({"LPP SAL": _r(-lpp_sal), "LPP EMP": _r(lpp_emp), "LPP TOT": _r(lpp_sal + lpp_emp), "IS SAL": _r(-(impot or 0))})
        c["CHARGE SAL"] = _r(sum(c[x] for x in RETENUES))
        c["CHARGE EMP"] = _r(sum(c[x] for x in CHARGES))
        c["NET"] = _r(c["BRUT"] + c["CHARGE SAL"])
        colonnes.append(c)
    return [{"code": code, "libelle": libelle, "ligne": None, "mois": [c.get(code) for c in colonnes]} for code, libelle in LIBELLES]


RETENUES = ["AVS SAL", "AC SAL", "AANP SAL", "LAAC SAL", "LPP SAL", "IS SAL", "FCF SAL"]
CHARGES = ["AVS EMP", "AC EMP", "AAP EMP", "LAAC EMP", "LPP EMP", "FCF EMP", "AF EMP"]
LIBELLES = [("BRUT", "Salaire brut"), ("AF SAL", "Allocations familiales"), ("BASE", "Base cotisable"),
            ("AVS SAL", "AVS / AI / APG"), ("AC SAL", "AC"), ("AANP SAL", "AANP"), ("LAAC SAL", "Perte de gain maladie"), ("LPP SAL", "LPP"),
            ("IS SAL", "Impôt à la source"), ("FCF SAL", "PC Familles"), ("CHARGE SAL", "TOTAL déductions salarié"), ("NET", "NET DÉFINITIF"),
            ("AVS EMP", "AVS / AI / APG, employeur"), ("AC EMP", "AC, employeur"), ("AAP EMP", "AAP, employeur"),
            ("LAAC EMP", "Perte de gain maladie, employeur"), ("LPP EMP", "LPP, employeur"), ("FCF EMP", "PC Familles, employeur"),
            ("AF EMP", "Allocations familiales, employeur"), ("CHARGE EMP", "TOTAL charges employeur"),
            ("AVS TOT", "TOTAL AVS / AI / APG"), ("AC TOT", "TOTAL AC"), ("LAA TOT", "TOTAL LAA"), ("LAAC TOT", "TOTAL perte de gain maladie"),
            ("LPP TOT", "TOTAL LPP"), ("FCF TOT", "TOTAL PC Familles"), ("AF TOT", "TOTAL allocations familiales")]


def _f(x: float) -> str:
    return f"{x:,.2f}".replace(",", "'")


def _net(lignes: list[dict]) -> float | None:
    mois = [v for x in lignes if x["code"] == "NET" for v in x["mois"] if v is not None]
    return _r(sum(mois)) if any(mois) else None


def _points(avant: dict, apres: dict, taux: dict) -> list[dict]:
    points = []
    assures = {ligne[0] for ligne in taux["lpp"]["lignes"]}
    for nom, lignes in apres.items():
        calcule, classeur = _net(lignes), _net(avant.get(nom, []))
        if calcule is not None and nom not in assures:
            points.append({"employe": nom, "point": "Cet employé est absent de la page LPP des assurances : aucune LPP n'est comptée pour lui."})
        negatifs = [assurances.MOIS[m] for x in lignes if x["code"] == "NET" for m, v in enumerate(x["mois"]) if (v or 0) < 0]
        if negatifs:
            points.append({"employe": nom, "point": f"Le net calculé est négatif en {', '.join(negatifs)} : contrôle ses montants sur la page "
                                                    f"LPP et son impôt à la source pour ces mois."})
        if calcule is not None and classeur is not None and abs(calcule - classeur) >= ECART:
            points.append({"employe": nom, "point": f"Avec tes pages vérifiées, le net de l'année est {_f(calcule)} ; ton classeur de paie "
                                                    f"donne {_f(classeur)}. Les étapes utilisent tes pages vérifiées."})
    return points


def _comparer(lecture: dict, bases: dict[str, dict]) -> list[dict]:
    """Où le classeur de paie ne dit pas la même chose que les contrats et que le tableau de l'impôt."""
    points = []
    for e in lecture["valeurs"]["employes"]:
        du_classeur, base = _base_du_classeur(lecture, e["nom"]), bases.get(employes.cle(e["nom"]))
        if base is None:
            if any(du_classeur["bruts"]):
                points.append({"employe": e["nom"], "point": f"Il a un salaire de {_f(somme(du_classeur['bruts']))} dans ton classeur de paie, mais pas dans "
                                                             f"1. Employés : son net n'est pas calculé."})
            continue
        for champ, quoi, page in (("bruts", "le brut", "1. Employés"), ("impots", "l'impôt à la source", "3. Impôt à la source")):
            if any(du_classeur[champ]) and any(round(abs((a or 0) - (b or 0)), 2) >= ECART for a, b in zip(base[champ], du_classeur[champ])):
                points.append({"employe": e["nom"], "point": f"{quoi.capitalize()} de l'année est {_f(somme(base[champ]))} dans {page} ; ton classeur de "
                                                             f"paie donne {_f(somme(du_classeur[champ]))}. Le calcul utilise {page}."})
    for base in bases.values():
        if not any(base["bruts"]):
            points.append({"employe": base["nom"], "point": f"Il a un impôt à la source de {_f(somme(base['impots']))}, mais aucun salaire dans 1. Employés."})
        if base["corrections"]:
            points.append({"employe": base["nom"], "point": "La ligne « Cor » du tableau de l'impôt n'est pas vide : elle n'est pas comptée dans son net."})
    return points


def _sans_classeur(annee: int) -> dict:
    """Une année sans classeur de paie : le calcul part des pages vérifiées, le reste manque."""
    return {"sans_classeur": True, "valeurs": {"annee": annee, "employes": [], "lignes": {}, "taux": [], "manquants": list(ONGLETS), "alertes": [],
                                               "controles": []}}


def appliquer(annee: int, lecture: dict | None) -> dict | None:
    """La lecture avec le calcul refait, et « calcul » : {fait, a_verifier, raison, points, pages, attend}. `pages` : vrai si les salaires et l'impôt
    viennent des pages vérifiées, faux s'ils viennent du classeur. La lecture d'origine n'est pas modifiée."""
    taux = assurances.verifiees(annee)
    a_verifier = [a.titre for a in assurances.ASSURANCES.values() if a.cle not in taux]
    bases, attend = _bases_des_pages(annee) if config.SALAIRES_DEPUIS_LES_PAGES else (None, [])
    if lecture is None:
        if a_verifier or not bases:
            return None
        lecture = _sans_classeur(annee)
    etat = {"fait": False, "a_verifier": a_verifier, "raison": "", "points": [], "pages": bases is not None, "attend": attend}
    valeurs = lecture["valeurs"]
    absents = [o for o in ("BRUT", "IS") if o in valeurs["manquants"]] if bases is None else []
    if etat["a_verifier"]:
        etat["raison"] = f"Assurances {annee} encore à vérifier : {', '.join(etat['a_verifier'])}"
    elif absents:
        etat["raison"] = f"Onglet {', '.join(absents)} absent du classeur de paie"
    if etat["raison"]:
        return {**lecture, "calcul": etat}
    avant = valeurs["lignes"].get("DEFINITIVE", {})
    personnes, ecarts = valeurs["employes"], []
    if bases is None:
        apres = {e["nom"]: _employe(_base_du_classeur(lecture, e["nom"]), taux, e["nom"]) for e in personnes}
    else:
        connus = {employes.cle(e["nom"]) for e in personnes}
        personnes = [*personnes, *({"nom": b["nom"], "actif": "", "remarque": ""} for cle, b in bases.items() if cle not in connus)]
        rien = {"bruts": [], "familiales": [], "impots": []}
        apres = {e["nom"]: _employe(bases.get(employes.cle(e["nom"]), rien), taux, e["nom"]) for e in personnes}
        ecarts = _comparer(lecture, bases)
    etat.update(fait=True, points=ecarts + _points(avant, apres, taux))
    return {**lecture, "calcul": etat, "valeurs": {**valeurs, "employes": personnes, "lignes": {**valeurs["lignes"], "DEFINITIVE": apres},
                                                   "manquants": [o for o in valeurs["manquants"] if o != "DEFINITIVE"]}}


def nets(lecture: dict | None) -> dict[str, float]:
    """{employé: net de l'année} si le calcul a été refait avec les taux vérifiés, sinon rien."""
    if not lecture or not lecture["calcul"]["fait"]:
        return {}
    trouves = {nom: _net(lignes) for nom, lignes in lecture["valeurs"]["lignes"]["DEFINITIVE"].items()}
    return {nom: net for nom, net in trouves.items() if net is not None}
