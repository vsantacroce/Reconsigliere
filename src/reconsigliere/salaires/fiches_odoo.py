"""Les fiches de salaire sorties d'Odoo, dans entrees/14_fiches_odoo/AAAA : un relevé Excel de toutes les fiches (un onglet par mois), ou
des PDF rangés par employé (Nom de l'employé/AAAA-MM.pdf, une fiche par fichier). Pour un mois présent dans les deux, le relevé Excel compte
et le PDF sert à comparer.

Les montants sont lus dans le PDF à chaque affichage, jamais recopiés à la main. Le mois vient du nom du fichier, parce que certaines
fiches ont un titre que l'ordinateur ne peut pas lire ; quand il est lisible, il doit dire la même chose.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

import openpyxl

from .. import config, employes, nuage
from . import calcul
from .lecture_paie import MOIS, FormatInconnu

BRUT, NET = "5000", "6500"
# Les fiches sont en français ou en anglais selon l'employé : la page est toujours en français.
LIBELLES = {"1000": "Salaire mensuel", "3000": "Allocations enfants", BRUT: "Salaire brut", "5010": "AVS / AI / APG", "5020": "AC", "5040": "AANP",
            "5041": "Perte de gain maladie", "5050": "LPP", "5060": "Impôt à la source", "5070": "PC Familles", "6000": "Notes de frais"}
# Les rubriques du relevé Excel qui font le net, sous le numéro des fiches PDF. Les bases, plafonds et parts de l'employeur n'en font pas partie.
RUBRIQUES = {"GROSS_SALARY": BRUT, "AVS": "5010", "AC": "5020", "AANP": "5040", "LAAC1": "5041", "LPP": "5050", "IS": "5060",
             "IS_MANUAL_CORR": "5061", "CAF": "5070", "EXPENSES": "6000", "EXP6000": "6001", "NET": NET}
TOTAL_FICHE = "Total de la fiche"
LIBELLES_RELEVE = {"1001": "Correction de salaire", "1130": "Prime d'engagement", "1204": "Bonus", "1210": "Bonus", "1301": "Salaire en cas de maladie",
                   "5041": "LAA complémentaire", "5061": "Correction impôt source", "6001": "Arriérés nets"}
MEME_POSTE = {"1210": "1204"}   # deux codes d'Odoo pour un bonus
# Les postes toujours montrés, dans cet ordre, pour chaque employé. Un poste nouveau dans Odoo s'y ajoute de lui-même.
POSTES = ("1000", "1001", "1130", "1204", "1301", "3000", BRUT, "5010", "5020", "5040", "5041", "5050", "5060", "5061", "5070", "ODOO NET",
          "6000", "6001", "VERSE")
COLONNES = ("Employé", "Fiche n°", "Ligne", "Code Odoo", "Total (CHF)")
_MOIS_ECRITS = [("jan",), ("fev", "feb"), ("mar",), ("avr", "apr"), ("mai", "may"), ("juin", "jun"), ("juil", "jul"), ("aou", "aug"), ("sep",),
                ("oct",), ("nov",), ("dec",)]
_MONTANT = re.compile(r"CHF\s*(-?\s*[\d'’,]*\d\.\d{2})")
_FICHIER = re.compile(r"(\d{4})-(\d{2})(?:_(\d+))?\.pdf", re.IGNORECASE)


def _f(x: float) -> str:
    return f"{x:,.2f}".replace(",", "'")


def _r(x: float) -> float:
    return round(x, 2) + 0.0


def _sans_accent(texte: str) -> str:
    return unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()


# ------------------------------------------------------------ lire une fiche

def _mois_du_titre(texte: str) -> tuple[int, int] | None:
    """(année, mois) écrits dans le titre, qui est avant le nom ; None s'il est illisible."""
    titre = _sans_accent(re.split(r"^\s*(?:Name|Nom)\s*:", texte, maxsplit=1, flags=re.MULTILINE)[0])
    for mot, annee in re.findall(r"([a-z]{3,})\s+(20\d\d)", titre):
        for m, debuts in enumerate(_MOIS_ECRITS, 1):
            if mot.startswith(debuts):
                return int(annee), m
    return None


def lire_texte(texte: str) -> dict:
    """{nom, periode, lignes: [{code, libelle, montant}]} du texte d'une fiche."""
    texte = re.sub("[\u200b\ufeff\u00ad]", "", texte).replace("\u2212", "-").replace("\u00a0", " ").replace("\u202f", " ")
    nom = re.search(r"^\s*(?:Name|Nom)\s*:\s*(.+)$", texte, re.MULTILINE)
    lignes, en_attente = [], ""
    for ligne in texte.splitlines():
        nouvelle = re.match(r"\s*\d{4}\s", ligne)   # « 1015 Lausanne » dans l'adresse n'est pas le début du libellé suivant
        ligne = " ".join((ligne if nouvelle else f"{en_attente} {ligne}").split())
        code = re.match(r"(\d{4}) (\D.*)", ligne)
        montants = _MONTANT.findall(ligne)
        en_attente = ""
        if not code:
            continue
        if not montants:   # un libellé long continue à la ligne suivante
            en_attente = ligne if not any(x["code"] == NET for x in lignes) and ligne.count(" ") < 20 else ""   # valeur fixe : longueur d'un libellé
            continue
        lignes.append({"code": code.group(1), "libelle": code.group(2).split(" CHF")[0].strip(),
                       "montant": float(re.sub(r"[\s'’,]", "", montants[-1])) + 0.0})
    codes = [x["code"] for x in lignes]
    if nom is None or codes.count(BRUT) != 1 or codes.count(NET) != 1:
        raise FormatInconnu("ce n'est pas une fiche de salaire Odoo, ou son texte est illisible")
    return {"nom": " ".join(nom.group(1).replace(",", " ").split()), "periode": _mois_du_titre(texte), "lignes": lignes}


def textes(contenu: bytes) -> list[str]:
    """Le texte de chaque page d'un PDF."""
    try:
        import pypdfium2
    except ImportError as e:
        raise FormatInconnu("la lecture des PDF n'est pas encore installée sur ce PC") from e
    try:
        document = pypdfium2.PdfDocument(contenu)
    except pypdfium2.PdfiumError as e:
        raise FormatInconnu(f"le PDF est abîmé ({e})") from e
    try:
        return [page.get_textpage().get_text_range() for page in document]
    finally:
        document.close()


@lru_cache(maxsize=2000)   # valeur fixe : plus que toutes les fiches de plusieurs années
def _lire(chemin: Path, _taille: int, _modifie: int) -> dict:
    pages = textes(nuage.reessayer(chemin.read_bytes))
    return lire_texte("\n".join(pages))


def _mois_de_l_onglet(nom: str) -> int | None:
    return next((m for m, debuts in enumerate(_MOIS_ECRITS, 1) if _sans_accent(nom.strip()).startswith(debuts)), None)


@lru_cache(maxsize=20)   # valeur fixe : un relevé par année
def _lire_releve(chemin: Path, _taille: int, _modifie: int) -> list[dict]:
    """Les fiches du relevé Excel : [{mois, nom, numero, lignes}], dans l'ordre du fichier."""
    try:
        classeur = openpyxl.load_workbook(BytesIO(nuage.reessayer(chemin.read_bytes)), data_only=True, read_only=True)
    except (BadZipFile, KeyError, ValueError) as e:
        raise FormatInconnu(f"le classeur est abîmé ({e})") from e
    trouvees: dict[tuple, dict] = {}
    for onglet in classeur.worksheets:
        mois, rangees = _mois_de_l_onglet(onglet.title), onglet.iter_rows(values_only=True)
        entete = next(rangees, ()) if mois else ()
        if not all(c in entete for c in COLONNES):
            continue
        rang = [entete.index(c) for c in COLONNES]
        for rangee in rangees:
            nom, numero, libelle, code, total = (rangee[i] if i < len(rangee) else None for i in rang)
            if not nom or not code:
                continue
            fiche = trouvees.setdefault((mois, nom, numero), {"mois": mois, "nom": " ".join(str(nom).split()), "numero": numero, "lignes": []})
            numero_odoo = code[3:] if re.fullmatch(r"WT_\d{4}", code) else RUBRIQUES.get(code)
            if numero_odoo and (total or numero_odoo in (BRUT, NET)):
                fiche["lignes"].append({"code": numero_odoo, "libelle": str(libelle or code), "montant": float(total or 0) + 0.0})
    classeur.close()
    if not trouvees:
        raise FormatInconnu("aucun onglet de mois avec les colonnes " + ", ".join(COLONNES))
    for fiche in trouvees.values():
        fiche["lignes"].sort(key=lambda x: x["code"])
    return list(trouvees.values())


def frais(fiche: dict) -> float:
    """Les notes de frais versées avec le salaire : elles sont dans le total de la fiche, pas dans le net du salaire."""
    return _r(sum(x["montant"] for x in fiche["lignes"] if BRUT < x["code"] < NET and x["code"] >= "6000"))


def _somme(fiche: dict, debut: str, fin: str) -> float:
    return sum(x["montant"] for x in fiche["lignes"] if debut <= x["code"] < fin)


def _valeur(fiche: dict, code: str) -> float:
    return next(x["montant"] for x in fiche["lignes"] if x["code"] == code)


def total(fiche: dict) -> float:
    """Ce que la fiche dit de verser, notes de frais comprises."""
    return _r(_valeur(fiche, NET))


def _meme_personne(a: str, b: str) -> bool:
    x, y = (set(employes.cle(n).split("-")) for n in (a, b))
    return bool(x) and (x <= y or y <= x)


def _mal_rangee(fiche: dict, employe: str, annee: int, mois: int) -> list[str]:
    trouves = []
    if not _meme_personne(fiche["nom"], employe):
        trouves.append(f"elle est au nom de {fiche['nom']}")
    if fiche["periode"] and fiche["periode"] != (annee, mois):
        trouves.append(f"son titre dit {fiche['periode'][1]:02d}.{fiche['periode'][0]}")
    return trouves


def _defauts(fiche: dict) -> list[str]:
    """Ce qui empêche de se fier à la lecture : la somme des lignes ne tombe pas juste."""
    trouves = []
    if any(sum(x["code"] == code for x in fiche["lignes"]) != 1 for code in (BRUT, NET)):
        return ["elle n'a pas un brut et un net"]
    brut, net = _valeur(fiche, BRUT), _valeur(fiche, NET)
    if abs(_somme(fiche, "0000", BRUT) - brut) >= config.SEUIL_EN_ORDRE:
        trouves.append(f"ses lignes de salaire font {_f(_somme(fiche, '0000', BRUT))}, son brut est {_f(brut)}")
    if abs(_somme(fiche, BRUT, NET) - net) >= config.SEUIL_EN_ORDRE:
        trouves.append(f"ses lignes font {_f(_somme(fiche, BRUT, NET))}, son net est {_f(net)}")
    return trouves


# ------------------------------------------------------------ les fiches d'une année

def annees() -> set[int]:
    d = config.DOSSIER_FICHES_ODOO
    return {int(x.name) for x in d.iterdir() if x.is_dir() and re.fullmatch(r"20\d\d", x.name)} if d.is_dir() else set()


def source(annee: int, par_nom: dict[str, list[list[dict]]]) -> str:
    releves = {x["fichier"] for douze in par_nom.values() for mois in douze for x in mois if x["fichier"].endswith(".xlsx")}
    return ", ".join(sorted(x.split("/")[-1] for x in releves)) or f"fiches PDF d'Odoo {annee}"


def _lire_les_pdf(annee: int) -> tuple[dict[str, list[list[dict]]], list[dict]]:
    """({employé : douze mois, chacun une liste de fiches}, points). Une fiche : {fichier, nom, lignes}. Une fiche illisible n'est pas comptée."""
    dossier, trouves, points = config.DOSSIER_FICHES_ODOO / str(annee), {}, []
    for f in sorted(dossier.glob("*/*.pdf")) if dossier.is_dir() else []:
        employe = unicodedata.normalize("NFC", f.parent.name)

        def dire(quoi: str, nom: str = employe, fichier: str = f.name) -> None:
            points.append({"employe": nom, "point": f"Fiche Odoo {fichier} : {quoi}."})
        m = _FICHIER.fullmatch(f.name)
        if not m or int(m.group(1)) != annee or not 1 <= int(m.group(2)) <= 12:
            dire("son nom ne dit pas de quel mois elle est, elle n'est pas comptée")
            continue
        try:
            etat = f.stat()
            lue = _lire(f, etat.st_size, etat.st_mtime_ns)
        except (OSError, FormatInconnu) as e:
            dire(f"illisible, elle n'est pas comptée ({e})")
            continue
        for defaut in _mal_rangee(lue, employe, annee, int(m.group(2))) + _defauts(lue):
            dire(defaut)
        mois = trouves.setdefault(employe, [[] for _ in range(12)])[int(m.group(2)) - 1]
        mois.append({"fichier": f.relative_to(config.DOSSIER_FICHES_ODOO).as_posix(), "nom": lue["nom"], "lignes": lue["lignes"]})
    return trouves, points


def _ajouter_les_releves(annee: int, trouves: dict[str, list[list[dict]]], points: list[dict]) -> None:
    """Les mois du relevé Excel prennent la place des PDF ; un net différent est signalé, un PDF au même net reste montré."""
    dossier, vus = config.DOSSIER_FICHES_ODOO / str(annee), {}
    for f in sorted(dossier.glob("*.xlsx")) if dossier.is_dir() else []:
        if f.name.startswith("~$"):
            continue
        try:
            etat = f.stat()
            fiches = _lire_releve(f, etat.st_size, etat.st_mtime_ns)
        except (OSError, FormatInconnu) as e:
            points.append({"employe": "", "point": f"Relevé Odoo {f.name} : illisible, il n'est pas compté ({e})."})
            continue
        for x in fiches:
            nom = next((n for n in trouves if _meme_personne(n, x["nom"])), x["nom"])
            dire = lambda quoi, nom=nom, x=x: points.append(  # noqa: E731
                {"employe": nom, "point": f"Fiche Odoo n° {x['numero']} de {MOIS[x['mois'] - 1]} : {quoi}."})
            if (x["mois"], nom, x["numero"]) in vus:
                dire(f"elle est aussi dans {vus[x['mois'], nom, x['numero']]}, elle n'est comptée qu'une fois")
                continue
            vus[x["mois"], nom, x["numero"]] = f.name
            defauts = _defauts(x)
            for defaut in defauts:
                dire(defaut)
            if defauts and "pas un brut" in defauts[0]:
                continue
            mois = trouves.setdefault(nom, [[] for _ in range(12)])[x["mois"] - 1]
            mois.append({"fichier": f.relative_to(config.DOSSIER_FICHES_ODOO).as_posix(), "nom": x["nom"], "numero": x["numero"],
                         "lignes": x["lignes"]})
    for nom, douze in trouves.items():
        for m, mois in enumerate(douze):
            excel, pdf = [x for x in mois if "numero" in x], [x for x in mois if "numero" not in x]
            if not excel or not pdf:
                continue
            restent = list(excel)
            for p in pdf:
                meme = next((x for x in restent if abs(_valeur(x, NET) - _valeur(p, NET)) < config.SEUIL_EN_ORDRE), None)
                if meme:
                    restent.remove(meme)
                    meme["pdf"] = p["fichier"]
                else:
                    points.append({"employe": nom, "point": f"{MOIS[m]} : le PDF {p['fichier'].split('/')[-1]} donne un net de "
                                                            f"{_f(_valeur(p, NET))}, le relevé Odoo {_f(sum(_valeur(x, NET) for x in excel))}. "
                                                            f"Le relevé est utilisé."})
            douze[m] = excel


def lire(annee: int) -> tuple[dict[str, list[list[dict]]], list[dict]]:
    """({employé : douze mois, chacun une liste de fiches}, points). Une fiche : {fichier, nom, lignes}, plus {numero, pdf} si elle vient du
    relevé Excel. Une fiche illisible n'est pas comptée."""
    trouves, points = _lire_les_pdf(annee)
    _ajouter_les_releves(annee, trouves, points)
    for employe, douze in trouves.items():
        for nom_mois, fiches in zip(MOIS, douze):
            if len(fiches) > 1:
                points.append({"employe": employe, "point": f"{len(fiches)} fiches Odoo en {nom_mois} : elles sont additionnées."})
    return trouves, points


def libelle(fiche: dict, x: dict) -> str:
    return (LIBELLES_RELEVE if "numero" in fiche else {}).get(x["code"]) or LIBELLES.get(x["code"], x["libelle"])


def _rang(code: str) -> tuple:
    return (0, code) if code < "6000" else (2, code) if code.isdigit() else (1 if code == "ODOO NET" else 3, code)


def par_poste(par_nom: dict[str, list[list[dict]]], employe: str) -> tuple[list[str], list[dict]]:
    """(titres des mois, [{code, libelle, mois}]) : les mêmes postes pour tous les employés de l'année. 0 : la fiche n'a pas ce poste.
    None : il n'y a pas de fiche ce mois-là."""
    mois = colonnes(par_nom[employe])
    lues = {x["code"]: x for x in lignes([fiches for _t, fiches in mois], toujours_le_total=True)}
    toutes = {x["code"]: x["libelle"] for douze in par_nom.values() for x in lignes(douze)}
    noms = {**LIBELLES, **LIBELLES_RELEVE, "ODOO NET": "Salaire net", "VERSE": TOTAL_FICHE, **toutes}
    return [t for t, _f in mois], [
        {"code": c, "libelle": noms[c], "mois": [(lues[c]["mois"][i] if c in lues else None) or 0.0 if fiches else None
                                                 for i, (_t, fiches) in enumerate(mois)]}
        for c in sorted({*POSTES, *toutes}, key=_rang)]


def lignes(douze: list[list[dict]], toujours_le_total: bool = False) -> list[dict]:
    """Les fiches d'un employé sous la forme de l'onglet ODOO du classeur : une ligne par rubrique, une colonne par mois."""
    libelles: dict[str, str] = {}
    montants: dict[str, list] = {}

    def ajouter(code: str, m: int, montant: float) -> None:
        serie = montants.setdefault(code, [None] * len(douze))
        serie[m] = _r((serie[m] or 0) + montant)
    avec_frais = toujours_le_total or any(frais(x) for fiches in douze for x in fiches)
    for m, fiches in enumerate(douze):
        for fiche in fiches:
            for x in fiche["lignes"]:
                if x["code"] != NET:
                    code = MEME_POSTE.get(x["code"], x["code"])
                    libelles[code] = libelle(fiche, x)
                    ajouter(code, m, x["montant"])
            ajouter("ODOO NET", m, _valeur(fiche, NET) - frais(fiche))
            if avec_frais:
                ajouter("VERSE", m, _valeur(fiche, NET))
    libelles |= {"ODOO NET": "Salaire net", "VERSE": TOTAL_FICHE}
    return [{"code": c, "libelle": libelles[c], "ligne": None, "mois": montants[c]} for c in sorted(montants, key=_rang)]


def colonnes(douze: list[list[dict]]) -> list[tuple[str, list[dict]]]:
    """Les colonnes du tableau d'un employé : [(titre, fiches)], une par mois, ou une par fiche quand un mois en a plusieurs."""
    return [(nom if len(fiches) < 2 else f"{nom} n° {x['numero']}" if x.get("numero") else f"{nom} ({i})", [x] if x else [])
            for nom, fiches in zip(MOIS, douze) for i, x in enumerate(fiches or [None], 1)]


def noms_des_pages() -> dict[str, str]:
    """{clé : nom} de Données de l'employé. Une page illisible est signalée là-bas : ici, le nom reste celui d'Odoo."""
    noms = {}
    for c in employes.liste():
        try:
            noms[c] = employes.lire(c)["nom"]
        except FormatInconnu:
            continue
    return noms


def _net(series: list[dict]) -> float | None:
    mois = [v for x in series if x["code"] == "ODOO NET" for v in x["mois"] if v is not None]
    return _r(sum(mois)) if mois else None


def appliquer(annee: int, lecture: dict | None) -> dict | None:
    """La lecture avec les fiches d'Odoo à la place de l'onglet ODOO du classeur, employé par employé. Le classeur ne sert plus qu'à comparer,
    sauf pour un employé qui n'a aucune fiche. La lecture d'origine n'est pas modifiée."""
    par_nom, points = lire(annee)
    if not par_nom and not points:
        return lecture
    lecture = lecture or calcul.sans_classeur(annee)
    valeurs = lecture["valeurs"]
    presents = {employes.cle(e["nom"]): e["nom"] for e in valeurs["employes"]}
    connus = {**noms_des_pages(), **presents}   # Odoo n'écrit pas les noms comme Données de l'employé
    noms = {nom: connus.get(employes.cle(nom)) or next((n for n in connus.values() if _meme_personne(n, nom)), nom) for nom in par_nom}
    fiches = {noms[nom]: douze for nom, douze in par_nom.items()}
    points = [{**p, "employe": noms.get(p["employe"], p["employe"])} for p in points]
    personnes = [*valeurs["employes"], *({"nom": nom, "actif": "", "remarque": ""} for nom in fiches if employes.cle(nom) not in presents)]
    du_classeur = valeurs["lignes"].get("ODOO", {})
    lues = {nom: lignes(douze) for nom, douze in fiches.items()}
    for nom, series in lues.items():
        avant, apres = _net(du_classeur.get(nom, [])), _net(series)
        if avant is not None and apres is not None and abs(avant - apres) >= config.SEUIL_EN_ORDRE:
            points.append({"employe": nom, "point": f"Le net de ses fiches Odoo est {_f(apres)} ; ton classeur de paie donne {_f(avant)}. "
                                                    f"Les étapes utilisent les fiches."})
    return {**lecture, "fiches": fiches, "points_fiches": points,
            "valeurs": {**valeurs, "employes": personnes, "lignes": {**valeurs["lignes"], "ODOO": {**du_classeur, **lues}},
                        "manquants": [o for o in valeurs["manquants"] if o != "ODOO" or not fiches]}}
