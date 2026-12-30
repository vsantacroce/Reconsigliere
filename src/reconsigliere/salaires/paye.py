"""Fiches et payé : chaque versement de la banque face à la fiche de salaire d'Odoo, au mois de la fiche, avec l'écart et son explication.

La banque dit ce qui a été payé ; la fiche explique. Un versement sans nom reste montré à part, pour que le total soit celui de la banque.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from .. import config
from ..banques import etiquettes
from . import fiches_odoo
from .lecture_paie import MOIS

SANS_NOM, AUTRE_ANNEE = "Sans nom", "Autre année"
BANQUE, JOUR, ETIQUETTE, FICHE, AUTRES, ECART, POURQUOI = "BANQUE", "JOUR", "ETIQUETTE", "FICHE", "AUTRES", "ECART", "POURQUOI"
# Les lignes toujours en tête du tableau d'un employé.
TETE = ((BANQUE, "Payé par la banque"), (JOUR, "Date de la banque"), (ETIQUETTE, "Étiquette de Travail"), (FICHE, "Fiche Odoo"), (AUTRES, "Hors fiche : frais, prêts"), (ECART, "Écart"), (POURQUOI, "Explication"))
# Ce qui, dans une fiche, explique un montant différent du salaire habituel.
_RAISONS = (("1130", "prime"), ("1204", "bonus"), ("1210", "bonus"), ("1001", "correction"), ("6000", "frais"), ("6001", "arriérés"), ("5061", "impôt"))
_ENTIERS = {"prime": "prime d'engagement", "correction": "correction de salaire", "frais": "notes de frais", "arriérés": "arriérés nets",
            "impôt": "correction de l'impôt à la source"}
_DE_LA_BANQUE = {"Bonus": "bonus", "Remboursement": "frais", "Allocations": "allocations", "Prêt": "prêt"}
LETTRES = 12   # valeur fixe : ce qui tient dans la colonne d'un mois
# Ce que dit une étiquette, et les postes qui le disent dans une fiche.
_COMPARES = (("Bonus", "bonus", ("1130", "1204", "1210")), ("Remboursement", "frais", ("6000",)))
COLONNES = [("Mois", "texte"), ("Fiche n°", "texte"), ("Payé par la banque", "chf"), ("Date de la banque", "texte"), ("Étiquette", "texte"), ("Fiche Odoo", "chf"),
            ("Hors fiche : frais, prêts", "chf"), ("Écart", "chf"), ("Explication", "texte")]


def _f(x: float) -> str:
    return f"{x:,.2f}".replace(",", "'")


def _r(x: float) -> float:
    return round(x, 2) + 0.0


def _le(v: dict) -> date | None:
    return v["date"].date() if isinstance(v["date"], datetime) else None


def _mois_dit(v: dict, annee: int) -> tuple[int | None, bool]:
    """(mois du salaire, écrit quelque part) d'après l'étiquette du versement, sinon d'après sa date."""
    for texte, sure in v.get("etiquettes") or []:
        if texte.startswith((etiquettes.SALAIRE, etiquettes.CORRECTION)) and not re.search(r"20\d\d", texte) and (m := etiquettes.mois_ecrit(texte)):
            return m, sure
    le = _le(v)
    if le is None:
        return None, False
    m = etiquettes.mois_de_la_date(le) or le.month
    return (12 if le.year > annee else 1) if m > le.month or le.year != annee else m, False


def _entrees(douze: list[list[dict]] | None, nets: list | None) -> list[dict]:
    """Une entrée par fiche : {mois, rang dans le mois, numero, net, fiche}. Sans fiche d'Odoo, le net de l'Excel de paie."""
    if douze:
        return [{"mois": m, "rang": i, "numero": str(x.get("numero") or ""), "net": fiches_odoo.total(x), "fiche": x}
                for m, fiches in enumerate(douze, 1) for i, x in enumerate(fiches)]
    return [{"mois": m, "rang": 0, "numero": "", "net": _r(v), "fiche": None} for m, v in enumerate(nets or [], 1) if v]


def _egal(a: float, b: float) -> bool:
    return abs(a - b) < config.SEUIL_EN_ORDRE


def _ranger(versements: list[dict], entrees: list[dict], annee: int) -> list[int | None]:
    """Pour chaque versement, le rang de sa fiche, ou None. D'abord le net exact du même mois, puis le mois écrit par la banque, puis le mois de la
    date s'il attend un paiement, puis le net exact d'un autre mois resté sans paiement."""
    dits = [_mois_dit(v, annee) for v in versements]
    choix: list[int | None] = [None] * len(versements)
    pris: set[int] = set()

    def donner(i: int, possibles: list[int]) -> None:
        if possibles:
            choix[i] = min(possibles, key=lambda e: (abs(entrees[e]["net"] - versements[i]["montant"]), e))
            pris.add(choix[i])

    def du_mois(m: int | None) -> list[int]:
        return [e for e, x in enumerate(entrees) if x["mois"] == m]
    reste = lambda: [i for i, c in enumerate(choix) if c is None]  # noqa: E731
    for i in reste():
        donner(i, [e for e in du_mois(dits[i][0]) if e not in pris and _egal(entrees[e]["net"], versements[i]["montant"])])
    for i in reste():
        if dits[i][1]:
            donner(i, [e for e in du_mois(dits[i][0]) if e not in pris] or du_mois(dits[i][0]))
    for i in reste():
        donner(i, [e for e in du_mois(dits[i][0]) if e not in pris])
    for i in reste():
        exacts = [e for e, x in enumerate(entrees) if e not in pris and _egal(x["net"], versements[i]["montant"])]
        donner(i, sorted(exacts, key=lambda e: abs(entrees[e]["mois"] - (dits[i][0] or 0)))[:1])
    for i in reste():
        donner(i, du_mois(dits[i][0]))
    return choix


def _hors_fiche(entree: dict | None, versements: list[dict]) -> float:
    """Les frais et prêts versés sans être dans la fiche. Une fiche d'Odoo contient ses frais ; l'Excel de paie ne donne que le salaire."""
    if entree and entree["fiche"]:
        return 0.0
    return _r(sum(v["montant"] - (v["part_salaire"] or 0) for v in versements if v.get("part_salaire") is not None))


def _etiquettes(versements: list[dict], mois: int | None) -> list[str]:
    """Les étiquettes données dans Banques : Travail, « ? » si elles sont déduites. « Salaire » sans son mois quand c'est celui de la colonne."""
    trouvees = []
    for v in versements:
        for texte, sure in v.get("etiquettes") or []:
            if texte.startswith(etiquettes.SALAIRE) and not re.search(r"20\d\d", texte) and etiquettes.mois_ecrit(texte) == mois:
                texte = etiquettes.SALAIRE
            trouvees.append(etiquettes.texte([(texte, sure)]))
    return list(dict.fromkeys(trouvees))


def _desaccords(mois: int, fiche: dict, versements: list[dict]) -> list[str]:
    """Ce que l'étiquette et la fiche ne disent pas de la même façon : le mois, un bonus, des frais, un prêt."""
    donnees = [(t, sure) for v in versements for t, sure in v.get("etiquettes") or []]
    if not donnees:
        return []
    trouves = [f"étiquette « {t} », fiche de {etiquettes.MOIS[mois - 1].lower()}" for t, sure in donnees
               if sure and t.startswith(etiquettes.SALAIRE) and (dit := etiquettes.mois_ecrit(t)) and dit != mois]
    for etiquette, mot, codes in _COMPARES:
        montant = _r(sum(x["montant"] for x in fiche["lignes"] if x["code"] in codes))
        dite = any(t.startswith(etiquette) for t, _sure in donnees)
        if dite and not montant:
            trouves.append(f"étiquette « {etiquette} », la fiche n'en a pas")
        elif montant and not dite:
            trouves.append(f"{mot} de {_f(montant)} dans la fiche, pas dans l'étiquette")
    if any(t.startswith("Prêt") for t, _sure in donnees):
        trouves.append("étiquette « Prêt », la fiche n'en a pas")
    return list(dict.fromkeys(trouves))


def _explique(annee: int, mois: int, entree: dict | None, versements: list[dict], lus: bool) -> tuple[list[str], str]:
    """(un mot par raison pour la case, tout en une phrase pour le détail et le document)."""
    courts, longs = [], []

    def dire(court: str, long: str = "") -> None:
        if court not in courts:
            courts.append(court)
            longs.append(long or court)
    fiche = entree and entree["fiche"]
    if fiche:
        for code, mot in _RAISONS:
            if montant := _r(sum(x["montant"] for x in fiche["lignes"] if x["code"] == code)):
                dire(mot, f"{_ENTIERS.get(mot, mot)} {_f(montant)}")
    else:
        for v in versements:
            for texte, _sure in v.get("etiquettes") or []:
                if texte in _DE_LA_BANQUE:
                    dire(_DE_LA_BANQUE[texte])
        for v in versements:
            if hors := _hors_fiche(entree, [v]):
                mot = "prêt" if (v.get("type") or "").lower().startswith(("prêt", "pret")) else "frais"
                dire(mot, f"{mot} {_f(hors)}")
    jours = [le for v in versements if (le := _le(v))]
    if entree and jours:
        fin = date(annee + mois // 12, mois % 12 + 1, 1)
        if max(jours) > fin - timedelta(days=1) + timedelta(days=config.SALAIRE_DU_MOIS_PRECEDENT_JUSQU_AU):
            dire("en retard", f"payé en retard, le {max(jours):%d.%m.%Y}")
        elif min(jours) < date(annee, mois, 1):
            dire("en avance", f"payé avant le mois de la fiche, le {min(jours):%d.%m.%Y}")
    paye = _r(sum(v["montant"] for v in versements) - _hors_fiche(entree, versements))
    if entree and not versements and lus:
        dire("pas payé", "aucun versement trouvé à la banque")
    elif not entree:
        dire("pas de fiche", "aucune fiche Odoo pour ce mois")
    elif versements and not _egal(paye, entree["net"]):
        ecart = paye - entree["net"]
        dire("payé en plus" if ecart > 0 else "payé en moins", f"{_f(abs(ecart))} payé en {'plus' if ecart > 0 else 'moins'} que la fiche")
    if not courts or fiche and any(x["code"] == "1000" and x["montant"] for x in fiche["lignes"]):
        longs.insert(0, "salaire")
    if len(versements) > 1:
        longs.append(f"en {len(versements)} versements")
    long = ", ".join(longs)
    return [x[0].upper() + x[1:] for x in courts or ([] if _etiquettes(versements, mois) else ["salaire"])], long[0].upper() + long[1:]


def _case(annee: int, mois: int | None, titre: str, entree: dict | None, versements: list[dict], seule: bool = False,
          lus: bool = True) -> dict:
    paye = _r(sum(v["montant"] for v in versements)) if versements else 0.0 if entree and lus else None
    if mois is None:
        exercices = sorted({str(v.get("exercice") or "") for v in versements} - {""})
        courts, long = [AUTRE_ANNEE], f"Versé en {annee} pour {', '.join(exercices)}"
    elif entree is None and not versements:
        courts, long = [], ""
    elif seule:
        courts, long = ["Nom à trouver"], "Nom à trouver"
    else:
        courts, long = _explique(annee, mois, entree, versements, lus)
    net, hors = entree["net"] if entree else None, _hors_fiche(entree, versements) if mois and not seule else 0.0
    desaccords = _desaccords(mois, entree["fiche"], versements) if entree and entree["fiche"] else []
    if desaccords:
        courts = [*courts, "À comparer"]
    return {"mois": mois, "titre": titre, "numero": entree["numero"] if entree else "", "rang": entree["rang"] if entree else 0, "paye": paye, "net": net,
            "ecart": None if paye is None or mois is None or seule else _r(paye - (net or 0) - hors),
            "hors": hors,
            "fiche": entree["fiche"] if entree else None, "courts": courts, "long": long, "desaccords": desaccords, "etiquettes": _etiquettes(versements, mois), "versements": [
                {"date": v["date"], "banque": v["banque"], "numero": v.get("numero", ""), "montant": v["montant"], "part_salaire": v.get("part_salaire"), "exercice": v.get("exercice"),
                 "libelle": v.get("libelle") or "", "etiquette": etiquettes.texte(v.get("etiquettes") or []),
                 "propose": bool(v.get("propose")), "type": v.get("type") or "", "imputation": v.get("imputation") or ""} for v in versements]}


def cases(annee: int, versements: list[dict], douze: list[list[dict]] | None, nets: list | None = None, seule: bool = False,
          lus: bool = True) -> list[dict]:
    """`lus` : des versements de l'année sont connus, sinon une fiche n'est pas dite impayée. Les cases d'un employé : une par mois, ou une par fiche quand un mois en a plusieurs, plus ce qui règle une autre année."""
    ailleurs = [v for v in versements if v.get("exercice") not in (None, "", annee)]
    ici = sorted((v for v in versements if v not in ailleurs), key=lambda v: (v["date"] or datetime.max, str(v.get("numero"))))
    entrees = _entrees(douze, nets)
    choix = _ranger(ici, entrees, annee)
    trouvees = []
    for m, nom in enumerate(MOIS, 1):
        du_mois = [e for e, x in enumerate(entrees) if x["mois"] == m]
        sans_fiche = [v for v, c in zip(ici, choix) if c is None and (_mois_dit(v, annee)[0] or 12) == m]
        for e in du_mois:
            titre = nom if len(du_mois) < 2 else f"{nom} n° {entrees[e]['numero']}" if entrees[e]["numero"] else f"{nom} ({entrees[e]['rang'] + 1})"
            trouvees.append(_case(annee, m, titre, entrees[e], [v for v, c in zip(ici, choix) if c == e], lus=lus))
        if not du_mois:
            trouvees.append(_case(annee, m, nom, None, sans_fiche, seule))
    if ailleurs:
        trouvees.append(_case(annee, None, AUTRE_ANNEE, None, ailleurs))
    return trouvees


def jours(case: dict) -> str:
    return " / ".join(dict.fromkeys(f"{v['date']:%d.%m}" for v in case["versements"] if isinstance(v["date"], datetime)))


def dates(case: dict) -> str:
    return ", ".join(dict.fromkeys(f"{v['date']:%d.%m.%Y}" for v in case["versements"] if isinstance(v["date"], datetime)))


def lignes_detail(les_cases: list[dict]) -> list[list]:
    """Une ligne par case qui a quelque chose, dans l'ordre de COLONNES."""
    return [[c["titre"], c["numero"], c["paye"], dates(c), " / ".join(c["etiquettes"]), c["net"], c["hors"], c["ecart"], " ; ".join([c["long"], *c["desaccords"]])] for c in les_cases if c["long"]]


def _serrer(mots: list[str]) -> list[str]:
    """Les mots courts à deux par ligne : « Bonus, frais ». La colonne d'un mois reste étroite et le tableau garde moins de lignes."""
    lignes: list[str] = []
    for mot in mots:
        ensemble = f"{lignes[-1]}, {mot[0].lower()}{mot[1:]}" if lignes else ""
        if lignes and len(ensemble) <= LETTRES:
            lignes[-1] = ensemble
        else:
            lignes.append(mot)
    return lignes


def explication_courte(case: dict) -> list[str]:
    """Deux lignes au plus : s'il y en a davantage, « 3 raisons » puis la dernière. Le clic les donne toutes."""
    lignes = _serrer(case["courts"])
    return lignes if len(lignes) <= 2 else [f"{len(case['courts']) - 1} raisons", case["courts"][-1]]


def etiquette_courte(case: dict) -> str:
    """Les étiquettes d'une case sur une seule ligne. « À préciser » passe avant l'étiquette déduite qu'il met en doute ; le clic les donne toutes."""
    toutes = case["etiquettes"]
    if etiquettes.A_PRECISER in toutes:
        toutes = [t for t in toutes if not t.endswith(" ?")]
    lignes = _serrer(toutes)
    return lignes[0] if len(lignes) == 1 else f"{len(toutes)} étiquettes" if lignes else ""


def tableau(vue: dict, employe: str) -> tuple[list[str], list[dict]]:
    """(titres des colonnes, [{code, libelle, mois}]) : la banque, la fiche, l'écart et l'explication en tête, puis les postes de la fiche."""
    les_cases = vue["cases"][employe]
    valeurs = {BANQUE: [c["paye"] for c in les_cases], JOUR: [jours(c) for c in les_cases], ETIQUETTE: [etiquette_courte(c) for c in les_cases], FICHE: [c["net"] for c in les_cases], AUTRES: [c["hors"] for c in les_cases],
               ECART: [c["ecart"] for c in les_cases]}
    lignes = [{"code": code, "libelle": libelle, "mois": valeurs[code]} for code, libelle in TETE
              if code in valeurs and (code != AUTRES or any(valeurs[AUTRES]))   # ne sert que sans fiche d'Odoo
              and (code != ETIQUETTE or any(c["etiquettes"] for siennes in vue["cases"].values() for c in siennes))]
    raisons = [explication_courte(c) for c in les_cases]
    # Autant de lignes pour tous les employés, le tableau ne bouge pas de l'un à l'autre.
    for i in range(max((len(explication_courte(c)) for siennes in vue["cases"].values() for c in siennes), default=1)):
        lignes.append({"code": POURQUOI if i == 0 else f"{POURQUOI}{i + 1}", "libelle": dict(TETE)[POURQUOI] if i == 0 else "",
                       "mois": [x[i] if i < len(x) else "" for x in raisons]})
    if employe in vue["postes"]:   # une année de l'Excel de paie
        manque = len(les_cases) - 12   # valeur fixe : les mois
        lignes += [{**x, "mois": [*x["mois"], *[None] * manque]} for x in vue["postes"][employe]]
    elif vue["fiches"]:
        vides = {employe: [[] for _ in range(12)]}
        _titres, postes = fiches_odoo.par_poste({**vides, **vue["fiches"]}, employe)
        manque = len(les_cases) - len(_titres)   # la colonne « Autre année » n'a pas de fiche
        lignes += [{**x, "mois": [*x["mois"], *[None] * manque]} for x in postes]
    return [c["titre"] for c in les_cases], lignes


def versements(vue: dict) -> list[list]:
    """Tous les versements de l'année, avec le mois de la fiche qu'ils règlent."""
    return [[nom, v["date"], v["banque"], str(v["numero"]), v["montant"], c["titre"], c["numero"], v["part_salaire"], str(v["exercice"] or ""),
             "proposé" if v["propose"] else "", v["etiquette"], v["type"], v["imputation"], v["libelle"]]
            for nom, siennes in vue["cases"].items() for c in siennes for v in c["versements"]]


COLONNES_VERSEMENTS = [("Employé", "texte"), ("Date", "date"), ("Compte", "texte"), ("N°", "texte"), ("Montant", "chf"), ("Mois réglé", "texte"),
                       ("Fiche n°", "texte"), ("Part salaire", "chf"), ("Année", "texte"), ("Nom", "texte"), ("Étiquette", "texte"), ("Type", "texte"),
                       ("Imputation", "texte"), ("Libellé de la banque", "texte")]


def postes(vue: dict) -> list[list]:
    """[employé, mois, poste, montant] de toutes les fiches montrées."""
    trouves = []
    for nom in vue["cases"]:
        titres, lignes = tableau(vue, nom)
        trouves += [[nom, t, x["libelle"], v] for x in lignes if not x["code"].startswith(tuple(c for c, _l in TETE))
                    for t, v in zip(titres, x["mois"]) if v]
    return trouves


def detail(case: dict) -> list[dict]:
    """Les lignes de la petite fenêtre d'une case : les versements, la fiche, l'écart."""
    ligne = lambda *valeurs, gras=False, trait=False: {"valeurs": list(valeurs), "gras": gras, "trait": trait}  # noqa: E731
    lignes = [ligne(f"{v['banque']}, n° {v['numero']}" + (f", {v['etiquette']}" if v["etiquette"] else "") + (", nom proposé" if v["propose"] else ""), v["date"], v["montant"]) for v in case["versements"]]
    lignes.append(ligne("Payé par la banque", "", case["paye"], gras=True, trait=bool(lignes)))
    if case["fiche"]:
        lues = [x for x in case["fiche"]["lignes"] if x["code"] not in (fiches_odoo.BRUT, fiches_odoo.NET) and x["montant"]]
        lignes += [ligne(fiches_odoo.libelle(case["fiche"], x), "", x["montant"], trait=i == 0) for i, x in enumerate(lues)]
    if case["net"] is not None:
        lignes.append(ligne("Fiche Odoo" + (f" n° {case['numero']}" if case["numero"] else ""), "", case["net"], gras=True, trait=True))
    if case["hors"]:
        lignes.append(ligne("Hors fiche : frais, prêts", "", case["hors"]))
    if case["ecart"] is not None:
        lignes.append(ligne("Écart", "", case["ecart"], gras=True, trait=True))
    lignes += [ligne(x[0].upper() + x[1:], "", None, trait=i == 0) for i, x in enumerate(case["desaccords"])]
    return lignes


COLONNES_LISTE = [("Employé", "texte"), ("Payé par la banque", "chf"), ("Fiches Odoo", "chf"), ("Hors fiche : frais, prêts", "chf"),
                  ("Autre année", "chf"), ("Écart", "chf"), ("Versements", "texte"), ("Fiches", "texte"), ("Noms à confirmer", "texte")]


def liste(les_cases: dict[str, list[dict]]) -> tuple[list, list[list]]:
    """(colonnes, une ligne par employé). « Hors fiche » et « Autre année » ne sont là que si l'année en a."""
    lignes = []
    for nom, siennes in les_cases.items():
        somme = lambda cle, siennes=siennes: _r(sum(c[cle] or 0 for c in siennes))  # noqa: E731
        tous = [v for c in siennes for v in c["versements"]]
        ailleurs = _r(sum(c["paye"] or 0 for c in siennes if c["mois"] is None))
        fiches = sum(c["net"] is not None for c in siennes)
        lignes.append([nom, somme("paye") if any(c["paye"] is not None for c in siennes) else None, somme("net") if fiches else None, somme("hors"),
                       ailleurs, somme("ecart") if any(c["ecart"] is not None for c in siennes) else None, str(len(tous) or ""),
                       "" if not fiches else str(fiches) if any(c["fiche"] for c in siennes) else "Excel de paie", str(sum(v["propose"] for v in tous) or "")])
    garder = [i for i, (titre, _g) in enumerate(COLONNES_LISTE) if titre not in ("Hors fiche : frais, prêts", AUTRE_ANNEE) or any(x[i] for x in lignes)]
    return [COLONNES_LISTE[i] for i in garder], [[x[i] for i in garder] for x in lignes]
