"""Impôt à la source : le tableau d'une année, un fichier Excel par année, de la même forme que le tableau du programme de paie.

Le tableau est une source : il se vérifie contre la page du canton, sans attendre une autre page. Ses salaires et ses primes sont comparés à ceux
des contrats (employes.py) ; un écart se voit sur la page et bloque seulement la vérification du calcul.
Quatre montants par employé et par mois (PBI, PNR, IS, Cor) et le barème. Une case vide veut dire « rien ce mois-là », pas zéro.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

from . import config, employes, verification

FEUILLE = "tableau"
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
MOIS_ENTIERS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MONTANTS = ["PBI", "PNR", "IS", "Cor"]
BAREME = "Barème"
RUBRIQUES = ["PBI", "PNR", "IS", BAREME, "Cor"]
ENTETES = ["Employé", "Rubrique", *MOIS, "Année"]
TOTAL = "Total"
TOLERANCE = config.CENTIME
ONGLET = "impot_source"
PREFIXE = "mois_"


class FormatInconnu(Exception):
    """Le fichier de l'année n'a pas la forme attendue."""


class FichierOuvert(Exception):
    """Le fichier de l'année est ouvert dans Excel."""


def chemin(annee: int) -> Path:
    return config.DOSSIER_IMPOT_SOURCE / f"impot_source_{annee}.xlsx"


def page(annee: int) -> str:
    """Le nom de la page dans l'historique des vérifications."""
    return f"{ONGLET}/{annee}"


def annees() -> list[int]:
    """Années qui ont un tableau ou un historique de vérification : une page vérifiée reste visible sans son fichier."""
    noms = [f.name for f in config.DOSSIER_IMPOT_SOURCE.iterdir()] if config.DOSSIER_IMPOT_SOURCE.is_dir() else []
    trouvees = {int(m.group(1)) for m in (re.fullmatch(r"impot_source_(\d{4})\.xlsx", n) for n in noms) if m}
    return sorted(trouvees | {int(p.rsplit("/", 1)[1]) for p in verification.pages(ONGLET)})


def somme(mois: list) -> float:
    return round(sum(v for v in mois if v is not None), 2)


def _f(x: float) -> str:
    return f"{x:,.2f}".replace(",", "'")


def _montant(valeur, cellule: str) -> float | None:
    if valeur is None or str(valeur).strip() in ("", "-"):
        return None
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise FormatInconnu(f"La case {cellule} contient « {valeur} » : un montant est attendu.")
    return round(float(valeur), 2)


def _classeur(employes: list[dict]) -> openpyxl.Workbook:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = FEUILLE
    ws.append(ENTETES)
    for e in employes:
        for rubrique in RUBRIQUES:
            ws.append([e["nom"], rubrique, *e[rubrique], e["annee"].get(rubrique)])
    for cellule in ws[1]:
        cellule.font = Font(bold=True)
    for ligne in ws.iter_rows(min_row=2, min_col=3):
        for cellule in ligne:
            cellule.number_format = "#,##0.00"
    ws.column_dimensions["A"].width = 32
    for colonne in "CDEFGHIJKLMNO":
        ws.column_dimensions[colonne].width = 12
    ws.freeze_panes = "C2"
    return wb


def _enregistrer(wb: openpyxl.Workbook, cible: Path) -> Path:
    cible.parent.mkdir(parents=True, exist_ok=True)
    try:
        wb.save(cible)
    except PermissionError as e:
        raise FichierOuvert(f"Ferme {cible.name} dans Excel, puis recommence.") from e
    return cible


def ecrire(annee: int, employes: list[dict]) -> Path:
    """Écrit le tableau de l'année. `employes` : [{nom, PBI, PNR, IS, Cor, Barème : 12 valeurs chacun, annee : {rubrique: total}}].
    Refusé si la page de l'année est vérifiée, ou si un mois verrouillé n'y est plus comme sa copie ; le refus est noté dans son journal."""
    demande = f"Dépôt d'un nouveau tableau {annee}"
    verification.exiger_modifiable(page(annee), demande)
    for m, e in verrous(annee).items():
        if not e.verifiee or valeurs_du_mois(contenu_du_mois(employes, annee, m)) != valeurs_du_mois(e.evenement["contenu"]):
            verification.exiger_modifiable(page_du_mois(annee, m), demande, f"Impôt à la source, {MOIS_ENTIERS[m - 1]} {annee}")
    return _enregistrer(_classeur(employes), chemin(annee))


def exporter_copie(annee: int, evenement: dict) -> Path:
    """Écrit en Excel la copie gardée par une vérification, pour la rouvrir sans toucher au tableau de l'année."""
    cible = config.DOSSIER_SORTIES_VERIFICATIONS / f"impot_source_{annee}_verifie_{evenement['le']:%Y%m%d-%H%M%S}.xlsx"
    return _enregistrer(_classeur(evenement["contenu"]["employes"]), cible)


def _lire_lignes(source: Path) -> list[tuple]:
    try:
        wb = openpyxl.load_workbook(source, data_only=True)
    except PermissionError as e:
        raise FichierOuvert(f"Ferme {source.name} dans Excel, puis recommence.") from e
    except Exception as e:  # noqa: BLE001 - fichier abîmé
        raise FormatInconnu(f"{source.name} est illisible : {e}") from e
    if FEUILLE not in wb.sheetnames:
        raise FormatInconnu(f"L'onglet « {FEUILLE} » manque dans {source.name}.")
    lignes = [tuple(r[:len(ENTETES)]) for r in wb[FEUILLE].iter_rows(values_only=True, max_col=len(ENTETES))]
    if not lignes or list(lignes[0]) != ENTETES:
        raise FormatInconnu(f"La première ligne de {source.name} doit être : {', '.join(ENTETES)}.")
    return lignes[1:]


def lire(annee: int) -> dict | None:
    """{employes, total, alertes} de l'année, ou None si le fichier n'existe pas.
    Les totaux sont recalculés ; un total « Année » différent dans le fichier devient une alerte."""
    source = chemin(annee)
    if not source.exists():
        return None
    employes: dict[str, dict] = {}
    alertes = []
    for n, (nom, rubrique, *valeurs) in enumerate(_lire_lignes(source), start=2):
        nom, rubrique = str(nom or "").strip(), str(rubrique or "").strip()
        if not nom and not rubrique:
            continue
        if not nom or rubrique not in RUBRIQUES:
            raise FormatInconnu(f"Ligne {n} de {source.name} : un employé et une rubrique ({', '.join(RUBRIQUES)}) sont attendus.")
        e = employes.setdefault(nom, {"nom": nom, **{r: [None] * 12 for r in RUBRIQUES}, "annee": {}})
        if rubrique in e["annee"]:
            raise FormatInconnu(f"Ligne {n} de {source.name} : {rubrique} apparaît deux fois pour {nom}.")
        if rubrique == BAREME:
            e[BAREME] = [str(v).strip() if v is not None else None for v in valeurs[:12]]
            e["annee"][BAREME] = None
            continue
        lettres = "CDEFGHIJKLMNO"
        montants = [_montant(v, f"{lettres[i]}{n}") for i, v in enumerate(valeurs)]
        e[rubrique], donne = montants[:12], montants[12]
        e["annee"][rubrique] = somme(e[rubrique])
        if donne is not None and abs(donne - e["annee"][rubrique]) > TOLERANCE:
            alertes.append(f"{nom}, {rubrique} : la colonne Année donne {_f(donne)}, la somme des mois donne "
                           f"{_f(e['annee'][rubrique])}.")
    return {"employes": list(employes.values()), "total": _total(list(employes.values())), "alertes": alertes}


def _total(employes: list[dict]) -> dict[str, list[float]]:
    return {r: [somme([e[r][m] for e in employes]) for m in range(12)] for r in MONTANTS}


# ------------------------------------------------------------ verrou d'un mois, pour tous les employés

class MoisChange(Exception):
    """Le tableau n'est plus celui que V a sous les yeux : aucun mois n'a été verrouillé."""


def page_du_mois(annee: int, mois: int) -> str:
    """Le nom d'un mois (1 à 12) dans l'historique des vérifications."""
    return f"{ONGLET}/{PREFIXE}{mois:02d}/{annee}"


def mois_de(nom_page: str) -> int | None:
    """« impot_source/mois_03/2026 » → 3. None pour la page de l'année."""
    m = re.fullmatch(rf"{ONGLET}/{PREFIXE}(\d\d)/\d{{4}}", nom_page)
    return int(m[1]) if m else None


def contenu_du_mois(lignes_: list[dict], annee: int, mois: int) -> dict:
    """Ce que garde la copie d'un mois : les cinq valeurs de chaque employé qui en a une ce mois-là."""
    du_mois = [{"nom": e["nom"], **{r: e[r][mois - 1] for r in RUBRIQUES}} for e in lignes_]
    return {"annee": annee, "mois": mois, "employes": [e for e in du_mois if any(e[r] is not None for r in RUBRIQUES)]}


def _par_personne(cases: list[tuple]) -> dict:
    """{« employé, rubrique, mois » : ses valeurs}. Un nom qui reçoit « (inactif) » reste la même personne."""
    trouvees: dict[str, list] = {}
    for nom, rubrique, m, v in cases:
        if v is not None:
            trouvees.setdefault(f"{employes.cle(nom)}, {rubrique}, {m}", []).append(v)
    return {cle: sorted(v, key=str) for cle, v in trouvees.items()}


def valeurs_du_mois(c: dict) -> dict:
    return _par_personne([(e["nom"], r, MOIS[c["mois"] - 1], e[r]) for e in c["employes"] for r in RUBRIQUES])


def extraire_mois(valeurs_annee: dict, mois: int) -> dict:
    """Les valeurs d'un seul mois, prises dans celles de l'année (voir `valeurs`)."""
    cases = [(*cle.rsplit(", ", 2), v) for cle, v in valeurs_annee.items()]  # valeur fixe : la rubrique et le mois sont à la fin
    return _par_personne([c for c in cases if c[2] == MOIS[mois - 1]])


def verrous(annee: int) -> dict[int, verification.Etat]:
    """{mois : état} des mois verrouillés de l'année."""
    etats_ = {m: verification.etat(page_du_mois(annee, m)) for m, _nom in enumerate(MOIS, 1)}
    return {m: e for m, e in etats_.items() if e.verrouillee}


def avancement(annee: int, valeurs_annee: dict | None) -> tuple[int, bool]:
    """(mois verrouillés, un mois verrouillé n'est plus comme sa copie)."""
    fermes = verrous(annee)
    change = any(not (e.verifiee and e.intacte) or valeurs_du_mois(e.evenement["contenu"]) != extraire_mois(valeurs_annee or {}, m) for m, e in fermes.items())
    return len(fermes), change


def tenir(tableau: dict | None, annee: int) -> dict | None:
    """Le tableau, avec la copie de chaque mois verrouillé à la place du fichier. Sans fichier, il reste les mois verrouillés."""
    copies = {m: e.evenement["contenu"]["employes"] for m, e in verrous(annee).items() if e.verifiee and e.intacte}
    if not copies:
        return tableau
    tenus = [{**e, **{r: list(e[r]) for r in RUBRIQUES}} for e in (tableau["employes"] if tableau else [])]
    for m, lignes_ in copies.items():
        restent = list(lignes_)
        prises = {}
        for meme in (lambda a, b: a == b, lambda a, b: employes.cle(a) == employes.cle(b)):   # le même nom d'abord, puis la même personne
            for i, e in enumerate(tenus):
                if i not in prises and (x := next((x for x in restent if meme(x["nom"], e["nom"])), None)):
                    prises[i] = x
                    restent.remove(x)
        for i, e in enumerate(tenus):
            for r in RUBRIQUES:
                e[r][m - 1] = prises[i][r] if i in prises else None
        for x in restent:
            tenus.append({"nom": x["nom"], **{r: [x[r] if n == m else None for n, _nom in enumerate(MOIS, 1)] for r in RUBRIQUES}})
    for e in tenus:
        e["annee"] = {r: None if r == BAREME else somme(e[r]) for r in RUBRIQUES}
    return {**(tableau or {"alertes": []}), "employes": tenus, "total": _total(tenus)}


def dernier_mois_fini(annee: int, aujourdhui: date | None = None) -> int:
    """12 pour une année passée, le mois d'avant pour l'année en cours, 0 pour une année à venir."""
    jour = aujourdhui or date.today()
    return len(MOIS) if annee < jour.year else jour.month - 1 if annee == jour.year else 0


def verrouiller(annee: int, les_mois: list[int], vu: dict) -> None:
    """Verrouille ces mois pour tous les employés. `vu` : le tableau à l'écran ; si le fichier a changé depuis, rien n'est verrouillé."""
    verification.exiger_modifiable(page(annee), "Verrou d'un mois")
    actuel = lire(annee) or {"employes": []}
    copies = {m: contenu_du_mois(actuel["employes"], annee, m) for m in les_mois}
    if any(c != contenu_du_mois(vu["employes"], annee, m) for m, c in copies.items()):
        raise MoisChange("Le tableau vient de changer : rien n'a été verrouillé. Regarde les nouveaux chiffres, puis recommence.")
    for m, c in copies.items():
        verification.verifier(page_du_mois(annee, m), c)


# ------------------------------------------------------------ comparaison avec les contrats

EGAL, ECART, VIDE = "égal", "écart", ""
COMPARES = (("Salaire et allocations", "du", "impot"), ("Primes", "du_primes", "impot_primes"))   # contrat, puis tableau (PBI, puis PNR)


def _controle(tableau: dict, annee: int) -> list[dict]:
    """Par employé : ce qui est dû selon ses contrats et ce que donne le tableau, pour chaque mois soumis à l'impôt."""
    dus = employes.dus(annee)
    dans_tableau: dict[str, list[dict]] = {}
    for e in tableau["employes"]:   # la même personne peut apparaître deux fois, dont une « (inactif) »
        dans_tableau.setdefault(employes.cle(e["nom"]), []).append(e)
    lignes = []
    for cle in dict.fromkeys([*dans_tableau, *(c for c, x in dus.items() if any(x["mois"]["soumis"]))]):
        sources, fiche = dans_tableau.get(cle, []), dus.get(cle)
        x = {"employe": cle, "nom": sources[0]["nom"] if sources else fiche["nom"], "connu": fiche is not None, "dans_tableau": bool(sources)}
        for champ, rubrique in (("impot", "PBI"), ("impot_primes", "PNR")):
            x[champ] = [somme([e[rubrique][m] for e in sources]) for m in range(12)]
        mois = fiche["mois"] if fiche else {}
        for champ, rubriques in (("du", ("salaire", "allocations")), ("du_primes", ("primes",))):
            x[champ] = [somme([mois[r][m] for r in rubriques]) if fiche and mois["soumis"][m] else 0.0 for m in range(12)]
        lignes.append(x)
    return lignes


def contenu(annee: int) -> dict | None:
    """La page de l'année : le tableau, tel que la source le donne. C'est ce que garde une vérification."""
    tableau = lire(annee)
    return {**tableau, "annee": annee} if tableau else None


def comparer(tableau: dict) -> dict:
    """Le tableau avec sa comparaison aux contrats du jour, même s'il vient d'une copie vérifiée."""
    return {**tableau, "controle": _controle(tableau, tableau["annee"])}


def du_jour(annee: int) -> dict | None:
    """Le tableau qui va dans le calcul des salaires : la copie vérifiée de l'année ou de chaque mois verrouillé, sinon le fichier du jour."""
    e = verification.etat(page(annee))
    return e.evenement["contenu"] if e.verifiee and e.intacte else tenir(lire(annee), annee)


def dernier_mois(tableau: dict, aujourdhui: date | None = None) -> int:
    """Jusqu'où comparer : décembre pour une année finie, sinon le dernier mois rempli dans le tableau."""
    if tableau["annee"] < (aujourdhui or date.today()).year:
        return 12
    return max((m + 1 for e in tableau["employes"] for r in ("PBI", "PNR") for m in range(12) if e[r][m]), default=0)


def cumuls(ligne: dict, champ: str) -> list[float]:
    """Le total de janvier à chaque mois."""
    return [somme(ligne[champ][:m + 1]) for m in range(12)]


def etats(ligne: dict, jusqu_a: int) -> list[str]:
    """Une case par mois : égal si les totaux depuis janvier sont les mêmes, écart sinon, vide s'il n'y a rien ce mois-là ou plus de tableau.

    « Égal » ne veut pas dire vérifié : le vert est décidé par la page, avec le badge de l'employé."""
    paires = [(cumuls(ligne, du), cumuls(ligne, impot)) for _titre, du, impot in COMPARES]

    def etat(m: int) -> str:
        if m >= jusqu_a or not any(d[m] or i[m] for d, i in paires):
            return VIDE
        if any(abs(d[m] - i[m]) >= config.CENTIME for d, i in paires):
            return ECART
        return EGAL if any(ligne[champ][m] for _titre, *champs in COMPARES for champ in champs) else VIDE   # après un départ : rien, pas « égal »
    return [etat(m) for m in range(12)]


def debut_ecart(cases: list[str], jusqu_a: int) -> str:
    """Le mois à partir duquel les totaux sont différents jusqu'au dernier mois comparé, ou vide s'ils y sont égaux."""
    if not jusqu_a or cases[jusqu_a - 1] != ECART:
        return ""
    return MOIS_ENTIERS[max((m for m in range(jusqu_a) if cases[m] != ECART), default=-1) + 1]


# ------------------------------------------------------------ le détail d'un montant


def _ligne_detail(*valeurs, gras: bool = False, trait: bool = False) -> dict:
    return {"valeurs": list(valeurs), "gras": gras, "trait": trait}


def detail(tableau: dict, employe: str, mois: int | None) -> dict:
    """De quoi est fait un montant de la page. `employe` vide : le total de tous ; `mois` : 0 pour janvier, None pour l'année."""
    voulus = range(12) if mois is None else [mois]
    quand = f"{'année' if mois is None else MOIS_ENTIERS[mois]} {tableau['annee']}"
    lignes_de = [e for e in tableau["employes"] if not employe or employes.cle(e["nom"]) == employe]

    def du_tableau(rubrique: str, sources: list[dict]) -> float:
        return somme([e[rubrique][m] for e in sources for m in voulus])

    if not employe:
        lignes = []
        for cle in dict.fromkeys(employes.cle(e["nom"]) for e in lignes_de):
            siennes = [e for e in lignes_de if employes.cle(e["nom"]) == cle]
            salaire, impot = somme([du_tableau(r, siennes) for r in ("PBI", "PNR")]), du_tableau("IS", siennes)
            if salaire or impot:
                lignes.append(_ligne_detail(siennes[0]["nom"], salaire, impot))
        total = [somme([x["valeurs"][c] for x in lignes]) for c in (1, 2)]
        return {"titre": f"Total, {quand}", "colonnes": ["", "Salaire", "Impôt"], "lignes": [*lignes, _ligne_detail("Total", *total, gras=True, trait=True)]}

    x = next(x for x in tableau["controle"] if x["employe"] == employe)

    def du_contrat(*champs: str) -> float | None:
        return somme([x[c][m] for c in champs for m in voulus]) if x["connu"] else None

    baremes = dict.fromkeys(b for e in lignes_de for m in voulus if (b := e[BAREME][m]))
    return {"titre": f"{x['nom']}, {quand}", "colonnes": ["", "Tableau", "Contrat"], "lignes": [
        _ligne_detail("Salaire et allocations", du_tableau("PBI", lignes_de), du_contrat("du")),
        _ligne_detail("Prestation spéciale (bonus)", du_tableau("PNR", lignes_de), du_contrat("du_primes")),
        _ligne_detail("Total", somme([du_tableau(r, lignes_de) for r in ("PBI", "PNR")]), du_contrat("du", "du_primes"), gras=True, trait=True),
        _ligne_detail("Barème", ", ".join(baremes), None, trait=True),
        _ligne_detail("Impôt", du_tableau("IS", lignes_de), None, gras=True),
        _ligne_detail("Corrections", du_tableau("Cor", lignes_de), None)]}


# ------------------------------------------------------------ affichage et comparaison de deux versions

def lignes(tableau: dict) -> list[dict]:
    """Lignes à afficher : le nom sur la première ligne de chaque employé, puis le total de tous les employés."""
    resultat = []
    for i, e in enumerate(tableau["employes"]):
        for r in RUBRIQUES:
            resultat.append({"valeurs": [e["nom"] if r == RUBRIQUES[0] else "", r, *e[r], e["annee"].get(r)],
                             "rubrique": r, "bloc": i})
    for r in MONTANTS:
        mois = tableau["total"][r]
        resultat.append({"valeurs": [TOTAL if r == MONTANTS[0] else "", r, *mois, somme(mois)], "rubrique": TOTAL,
                         "bloc": len(tableau["employes"])})
    return resultat


def valeurs(tableau: dict) -> dict:
    """{« employé, rubrique, mois » : valeur}, pour comparer deux versions du tableau."""
    # Une copie vérifiée de la version 0.21.0 à la 0.28.4 garde aussi les contrats : ils ne sont pas les chiffres de la page.
    return {f"{e['nom']}, {r}, {m}": v for e in tableau["employes"] for r in RUBRIQUES for m, v in zip(MOIS, e[r])}
