"""Les étapes calculées de l'onglet Salaires : fiches Odoo, payé par la banque, calcul, réconciliation.

À partir de la dernière lecture du classeur de paie et des fiches : écarts et résultat par employé, puis les vues que la fenêtre
et l'Excel affichent telles quelles.
"""

from __future__ import annotations

from datetime import datetime

from .. import config
from . import calcul, fiches_odoo, paiements, reconciliation
from .lecture_etapes import somme
from .lecture_paie import MOIS, trouver_classeur

SEUIL = config.SEUIL_EN_ORDRE
# Clé (nom dans l'historique des vérifications, ne jamais la changer) → titre. 2 et 3 sont Assurances et Impôt à la source : onglet_salaires.
TITRES = {"employes": "1. Employés", "odoo": "4. Fiches Odoo", "payes": "5. Payé par la banque", "calcul": "6. Calcul",
          "reconciliation": "7. Réconciliation", "points": "À vérifier", "historique": "Historique", "fiduciaire": "Excel fiduciaire"}
A_PAYER, A_RECUPERER, EN_ORDRE, INCOMPLET = "à payer", "à récupérer", "en ordre", "incomplet"
PAIEMENTS_NON_LUS = "paiements pas encore lus"

# Organisme → codes de l'onglet DEFINITIVE (salarié + employeur ; pour l'impôt à la source, la retenue seule)
ORGANISMES = [
    ("Caisse AVS (AVS, AC, PC familles, allocations familiales)", ("AVS TOT", "AC TOT", "FCF TOT", "AF TOT")),
    ("LPP", ("LPP TOT",)),
    ("LAA", ("LAA TOT",)),
    ("LAA complémentaire", ("LAAC TOT",)),
    ("Impôt à la source", ("IS SAL",)),
]


def _r(x: float) -> float:
    return round(x + 0.0, 2) + 0.0


def _f(x: float) -> str:
    return f"{x:,.2f}".replace(",", "'")


def _lignes(lecture: dict | None, onglet: str, employe: str) -> list[dict]:
    return lecture["valeurs"]["lignes"].get(onglet, {}).get(employe, []) if lecture else []


def _mois(lecture: dict | None, onglet: str, employe: str, codes: tuple) -> list | None:
    """Somme par mois des lignes portant ces codes ; None si elles sont absentes ou ne contiennent aucun montant."""
    lignes = [x["mois"] for x in _lignes(lecture, onglet, employe) if x["code"] in codes]
    if not any(v for mois in lignes for v in mois):
        return None
    return [None if all(v is None for v in col) else _r(sum(v or 0 for v in col)) for col in zip(*lignes)]


def _annuel(lecture: dict | None, onglet: str, employe: str, codes: tuple) -> float | None:
    """Total de l'année, additionné avant d'arrondir pour retomber sur le total du classeur."""
    lignes = [x["mois"] for x in _lignes(lecture, onglet, employe) if x["code"] in codes]
    if not any(v for mois in lignes for v in mois):
        return None
    return _r(sum(somme(mois) for mois in lignes))


def _est_pret(v: dict) -> bool:
    return (v.get("type") or "").strip().lower().startswith(("prêt", "pret"))


def _virements(fiches: dict) -> list[dict]:
    return fiches["n"]["virements"] if fiches["n"] else []


def _frais_payes(fiches: dict, employe: str) -> float:
    return _r(sum(v["montant"] - (v["part_salaire"] or 0) for v in _virements(fiches)
                  if v["employe"] == employe and not _est_pret(v)))


def _employes(lecture: dict | None, fiches: dict) -> list[str]:
    noms = [e["nom"] for e in lecture["valeurs"]["employes"]] if lecture else []
    return noms + sorted({v["employe"] for v in _virements(fiches)} - set(noms))


def etat_de(x: float) -> str:
    if round(abs(x), 2) < SEUIL:
        return EN_ORDRE
    return A_PAYER if x > 0 else A_RECUPERER


def _ligne(lecture: dict | None, employe: str, paye: float | None) -> dict:
    calcule = _annuel(lecture, "DEFINITIVE", employe, ("NET",))
    odoo = _annuel(lecture, "ODOO", employe, ("ODOO NET",))
    manque = [nom for nom, v in (("calcul", calcule), ("fiches Odoo", odoo), ("virements", paye)) if v is None]
    vide = [None] * 12
    par_mois = [_mois(lecture, o, employe, c) or vide
                for o, c in (("DEFINITIVE", ("NET",)), ("ODOO", ("ODOO NET",)), ("PAYé", ("V1", "V2", "V3")))]
    resultat = None if manque else _r(calcule - paye)
    return {"employe": employe, "calcule": calcule, "odoo": odoo, "paye": paye,
            "ecart_calcul": None if calcule is None or odoo is None else _r(calcule - odoo),
            "ecart_paiement": None if odoo is None or paye is None else _r(odoo - paye),
            "resultat": resultat, "etat": INCOMPLET if manque else etat_de(resultat), "manque": manque,
            "mois": [dict(zip(("calcule", "odoo", "paye"), x)) for x in zip(*par_mois)]}


def _blocs(annee: int, resume: dict | None) -> list[dict]:
    """Restes des années précédentes et bonus : toujours séparés de l'année choisie."""
    if resume is None:
        return []
    blocs = []
    for titre, lignes, cle_du in [(f"Salaires {annee - 2} encore dus", resume["restes_prec2"], "reste"),
                                  (f"Salaires {annee - 1} encore dus", resume["restes_prec"], "reporte"),
                                  (f"Bonus {annee - 1}", resume["bonus_prec"], "net_a_payer")]:
        if lignes:
            blocs.append({"titre": titre, "total": _r(sum(x["ecart"] for x in lignes)),
                          "lignes": [{"employe": x["employe"], "du": x[cle_du], "paye": x["paye"], "ecart": x["ecart"]}
                                     for x in lignes]})
    return blocs


def _organismes(lecture: dict | None) -> list[dict]:
    trouves = []
    for nom, codes in ORGANISMES:
        montants = [_annuel(lecture, "DEFINITIVE", e, codes)
                    for e in (lecture["valeurs"]["lignes"].get("DEFINITIVE", {}) if lecture else {})]
        montants = [m for m in montants if m is not None]
        if montants:
            trouves.append({"organisme": nom, "du": _r(abs(sum(montants))), "paye": None, "etat": PAIEMENTS_NON_LUS})
    return trouves


def _points(annee: int, lecture: dict | None, fiches: dict, lignes: list[dict], resume: dict | None) -> list[dict]:
    points = []
    if lecture:
        v = lecture["valeurs"]
        points += _calcul(lecture).get("points", [])
        points += lecture.get("points_fiches", [])
        if lecture.get("sans_classeur"):
            manquent = "les notes de frais manquent" if lecture.get("fiches") else "les fiches Odoo et les notes de frais manquent"
            points.append({"employe": "", "point": f"Aucun classeur de paie {annee} lu : {manquent}."})
        for o in v["manquants"] if not lecture.get("sans_classeur") else []:
            points.append({"employe": "", "point": f"Onglet {o} absent du classeur de paie : l'étape correspondante est incomplète."})
        points += [dict(a) for a in v["alertes"]]
        for c in v["controles"]:
            ecart = f" (écart {_f(c['ecart'])})" if c["ecart"] is not None else ""
            points.append({"employe": "", "point": f"Contrôle de ton classeur en écart, onglet CONTROLES : {c['domaine']}, "
                                                   f"« {c['controle']} »{ecart}."})
    for x in lignes:
        if x["manque"]:
            points.append({"employe": x["employe"], "point": f"Résultat incomplet : il manque {', '.join(x['manque'])}."})
        if x["ecart_calcul"] is not None and etat_de(x["ecart_calcul"]) != EN_ORDRE:
            points.append({"employe": x["employe"], "point": (
                f"Le net calculé est {_f(x['calcule'])}, les fiches Odoo donnent {_f(x['odoo'])} : écart de calcul "
                f"{_f(x['ecart_calcul'])}.")})
        if x["ecart_paiement"] is not None and etat_de(x["ecart_paiement"]) != EN_ORDRE:
            points.append({"employe": x["employe"], "point": (
                f"Les fiches Odoo donnent {_f(x['odoo'])}, la banque a payé {_f(x['paye'])} : écart de paiement "
                f"{_f(x['ecart_paiement'])}.")})
        if fiches["n"] and x["calcule"] is not None:
            net = [d["net_du"] for d in fiches["n"]["du"] if d["employe"] == x["employe"]]
            if net and abs(sum(net) - x["calcule"]) >= SEUIL:
                points.append({"employe": x["employe"], "point": (
                    f"Le net dû de la fiche {annee} est {_f(sum(net))}, le calcul donne {_f(x['calcule'])}. "
                    f"Les étapes utilisent ce calcul, l'Excel de la fiduciaire utilise la fiche. "
                    f"« Lire les documents » met la fiche à jour, sauf un net que tu as corrigé toi-même.")})
    if resume:
        # Les restes et les paiements de l'année sont déjà expliqués ci-dessus, avec leur cause.
        debuts = ("Reste à payer", "Payé en trop", f"Aucune fiche {annee + 1}")
        points += [p for p in resume["points"] if not p["point"].startswith(debuts)]
    if fiches["prec"] is None and any((v["exercice"] or annee) < annee for v in _virements(fiches)):
        points.append({"employe": "", "point": f"Des virements de {annee} règlent une année précédente, mais il n'y a pas de fiche "
                                               f"{annee - 1} : le reste de cette année n'est pas calculé."})
    return points


def reconcilier(annee: int, lecture: dict | None, fiches: dict) -> dict:
    """Écarts et résultat par employé, frais, années précédentes, organismes et points à vérifier."""
    n = fiches["n"]
    resume = reconciliation.resume(annee, n, fiches["prec"], fiches["suiv"], fiches["prec2"]) if n else None
    payes = {x["employe"]: x["paye"] for x in resume["lignes"]} if resume else {}
    virements_lus = any(v["exercice"] == annee and not reconciliation._est_bonus(v) for v in _virements(fiches))
    employes = _employes(lecture, fiches)
    lignes = [_ligne(lecture, e, payes.get(e, 0.0) if virements_lus else None) for e in employes]

    frais = []
    frais_lus = bool(lecture) and "FRAIS" not in lecture["valeurs"]["manquants"]
    for e in employes:
        du = (_annuel(lecture, "FRAIS", e, ("NOTE FRAIS",)) or 0.0) if frais_lus else None
        paye = _frais_payes(fiches, e)
        if du or paye:
            frais.append({"employe": e, "du": du, "paye": paye, "ecart": None if du is None else _r(du - paye)})

    blocs = _blocs(annee, resume)
    total = {"salaires": _r(sum(x["resultat"] for x in lignes if x["resultat"] is not None)),
             "frais": _r(sum(x["ecart"] for x in frais if x["ecart"] is not None)),
             "blocs": _r(sum(b["total"] for b in blocs)), "incomplets": sum(1 for x in lignes if x["etat"] == INCOMPLET)}
    total["general"] = _r(total["salaires"] + total["frais"] + total["blocs"])
    return {"annee": annee, "lignes": lignes, "frais": frais, "blocs": blocs, "total": total,
            "organismes": _organismes(lecture), "points": _points(annee, lecture, fiches, lignes, resume)}


# ------------------------------------------------------------------ vues

COLONNES_MOIS = [("Rubrique", "texte"), *[(m, "chf") for m in MOIS], ("Total", "chf")]


def _detail(lecture: dict, onglets: tuple, employe: str) -> list[list]:
    return [[x["libelle"], *x["mois"], _r(somme(x["mois"]))] for o in onglets for x in _lignes(lecture, o, employe)]


def _vue(cle: str, source: str, colonnes: list, colonnes_detail: list) -> dict:
    return {"cle": cle, "titre": TITRES[cle], "source": source, "colonnes": colonnes, "colonnes_detail": colonnes_detail,
            "lignes": [], "detail": {}, "message": ""}


def _pas_lu(annee: int, present: bool) -> str:
    """Le classeur de paie de l'année attend d'être lu, ou il n'est pas dans le dossier : ce n'est pas la même chose à faire."""
    if present:
        return f"Le classeur de paie {annee} est dans le dossier, mais pas encore lu : clique sur « Lire les documents »."
    return f"Aucun classeur de paie {annee} : dépose-le dans entrees › 08_salaires, puis clique sur « Lire les documents »."


def _calcul_vide(annee: int, present: bool) -> str:
    """Le calcul n'a besoin que des pages : dire laquelle remplir, pas de déposer un classeur."""
    if not config.SALAIRES_DEPUIS_LES_PAGES:
        return _pas_lu(annee, present)
    suite = ("En attendant, « Lire les documents » montre le calcul de ton classeur de paie." if present
             else "L'Excel de paie n'est pas obligatoire : il sert à comparer.")
    return f"Pas encore de calcul {annee}. {calcul.ce_qui_manque(annee).rstrip('.')}. {suite}"


def _message(lecture: dict | None, onglets: tuple, pas_lu: str) -> str:
    """Pourquoi la page est vide. `pas_lu` : ce qu'elle dit tant que le classeur n'est pas lu."""
    if lecture is None or lecture.get("sans_classeur") and any(o in lecture["valeurs"]["manquants"] for o in onglets):
        return pas_lu
    absents = [o for o in onglets if o in lecture["valeurs"]["manquants"]]
    return f"Onglet {', '.join(absents)} absent du classeur de paie : ajoute-le, puis relis les documents." if absents else ""


def bruts_du_classeur(lecture: dict | None) -> dict[str, list]:
    """{nom : douze bruts} du classeur de paie. Ils ne servent qu'à comparer : les salaires viennent des contrats."""
    lus = {e["nom"]: _mois(lecture, "BRUT", e["nom"], ("SAL1", "SAL2", "SAL3")) for e in lecture["valeurs"]["employes"]} if lecture else {}
    return {nom: mois for nom, mois in lus.items() if mois}


def _vue_payes(annee: int, fiches: dict, pas_lu: str = "") -> dict:
    v = _vue("payes", paiements.source(annee, fiches["n"]),
             [("Employé", "texte"), (f"Salaire {annee}", "chf"), ("Autres années, bonus", "chf"), ("Frais", "chf"),
              ("Prêts", "chf"), ("Total viré", "chf")],
             [("Date", "date"), ("Compte", "texte"), ("Montant", "chf"), ("Part salaire", "chf"), ("Année", "texte"),
              ("Type", "texte"), ("Imputation", "texte")])
    virements = _virements(fiches)
    if not virements:
        v["message"] = pas_lu or (f"Aucun virement {annee} : dépose le classeur de paie avec son onglet Bank Transactions dans "
                                  f"entrees › 08_salaires, puis clique sur « Lire les documents ».")
    noms = [d["employe"] for d in fiches["n"]["du"]] if fiches["n"] else []
    for nom in noms + sorted({x["employe"] for x in virements} - set(noms)):
        miens = sorted((x for x in virements if x["employe"] == nom), key=lambda x: x["date"] or datetime.max)
        if not miens:
            continue
        annee_seule = [x for x in miens if x["exercice"] == annee and not reconciliation._est_bonus(x)]
        salaire = _r(sum(x["part_salaire"] or 0 for x in annee_seule))
        autres = _r(sum(x["part_salaire"] or 0 for x in miens) - salaire)
        prets = _r(sum(x["montant"] - (x["part_salaire"] or 0) for x in miens if _est_pret(x)))
        v["lignes"].append({"valeurs": [nom, salaire, autres, _frais_payes(fiches, nom), prets,
                                        _r(sum(x["montant"] for x in miens))], "etat": ""})
        v["detail"][nom] = [[x["date"], x["banque"], x["montant"], x["part_salaire"], str(x["exercice"] or ""), x["type"],
                             x["imputation"]] for x in miens]
    return v


def _calcul(lecture: dict | None) -> dict:
    """Ce que dit salaires.calcul : calcul refait, ou pourquoi il ne l'est pas."""
    return (lecture or {}).get("calcul") or {}


def _source_du_calcul(annee: int, lecture: dict | None) -> str:
    c = _calcul(lecture)
    if c.get("fait"):
        if c["pages"]:
            return ("calcul de Reconsigliere : salaires de 1. Employés, taux de 2. Assurances, impôt de 3. Impôt à la source"
                    + (f". Pris dans ton Excel de paie : {', '.join(c['remplaces'])}" if c["remplaces"] else ""))
        return f"calcul de Reconsigliere avec les taux vérifiés de {annee} (Assurances), les bruts et l'impôt à la source du classeur"
    return "calcul de ton classeur de paie (DEFINITIVE)" + (f". {c['raison']}" if c.get("raison") else "")


def _vue_nets(lecture: dict | None, cle: str, onglet: str, code_brut: str, code_net: str, employeur: bool,
              pas_lu: str) -> dict:
    colonnes = [("Employé", "texte"), ("Brut", "chf"), ("Retenues", "chf"), ("Net", "chf")]
    v = _vue(cle, onglet, colonnes + ([("Part employeur", "chf")] if employeur else []), COLONNES_MOIS)
    v["message"] = _message(lecture, (onglet,), pas_lu)
    if v["message"]:
        return v
    for e in lecture["valeurs"]["employes"]:
        brut = _annuel(lecture, onglet, e["nom"], (code_brut,))
        net = _annuel(lecture, onglet, e["nom"], (code_net,))
        valeurs = [e["nom"], brut, None if brut is None or net is None else _r(net - brut), net]
        if employeur:
            valeurs.append(_annuel(lecture, onglet, e["nom"], ("CHARGE EMP",)))
        v["lignes"].append({"valeurs": valeurs, "etat": "" if net is not None else INCOMPLET})
        v["detail"][e["nom"]] = _detail(lecture, (onglet,), e["nom"])
    return v


def _vue_odoo(annee: int, lecture: dict | None, pas_lu: str) -> dict:
    """Les fiches d'Odoo. `fiches` : {employé : douze mois de fiches}, pour montrer chacune, avec son PDF s'il existe."""
    v = _vue_nets(lecture, "odoo", "ODOO", "5000", "ODOO NET", False, pas_lu)
    par_employe = (lecture or {}).get("fiches")
    if not par_employe:
        return v
    v["source"], v["fiches"] = fiches_odoo.source(annee, par_employe), par_employe
    v["colonnes"].append(("Fiches", "texte"))
    for x in v["lignes"]:
        nombre = sum(len(mois) for mois in par_employe.get(x["valeurs"][0], []))
        x["valeurs"].append(str(nombre) if nombre else "Excel de paie" if x["valeurs"][3] is not None else "")
    v["lignes"] = [x for x in v["lignes"] if x["valeurs"][3] is not None]   # sans fiche, il n'y a rien à montrer ici
    return v


def _vue_reconciliation(lecture: dict | None, r: dict, pas_lu: str) -> dict:
    v = _vue("reconciliation", "Calcul, fiches Odoo et banque",
             [("Employé", "texte"), ("Net calculé", "chf"), ("Net Odoo", "chf"), ("Payé", "chf"), ("Écart de calcul", "chf"),
              ("Écart de paiement", "chf"), ("Résultat", "chf"), ("État", "texte")],
             [("Mois", "texte"), ("Net calculé", "chf"), ("Net Odoo", "chf"), ("Payé (onglet PAYé)", "chf"),
              ("Écart de calcul", "chf"), ("Écart de paiement", "chf")])
    v["message"] = _message(lecture, (), pas_lu)
    if lecture is None:
        return v
    for x in r["lignes"]:
        etat = x["etat"] + (f" : {', '.join(x['manque'])}" if x["manque"] else "")
        v["lignes"].append({"valeurs": [x["employe"], x["calcule"], x["odoo"], x["paye"], x["ecart_calcul"], x["ecart_paiement"],
                                        x["resultat"], etat], "etat": x["etat"]})
        v["detail"][x["employe"]] = [
            [m, y["calcule"], y["odoo"], y["paye"],
             None if y["calcule"] is None or y["odoo"] is None else _r(y["calcule"] - y["odoo"]),
             None if y["odoo"] is None or y["paye"] is None else _r(y["odoo"] - y["paye"])]
            for m, y in zip(MOIS, x["mois"])]
    return v


def vues(annee: int, lecture: dict | None, fiches: dict, r: dict | None = None) -> list[dict]:
    """Une vue par étape : titre, source, colonnes, lignes par employé, détail d'un employé, message si l'étape est vide."""
    r = r or reconcilier(annee, lecture, fiches)
    sans_lecture = lecture is None or bool(lecture.get("sans_classeur"))
    present = sans_lecture and trouver_classeur(annee) is not None
    pas_lu = _pas_lu(annee, present) if sans_lecture else ""
    nets = _vue_nets(lecture, "calcul", "DEFINITIVE", "BRUT", "NET", True, _calcul_vide(annee, present) if sans_lecture else "")
    nets["source"] = _source_du_calcul(annee, lecture) if lecture else ""
    return [_vue_odoo(annee, lecture, pas_lu),
            _vue_payes(annee, fiches, pas_lu if present else ""), nets, _vue_reconciliation(lecture, r, pas_lu)]
