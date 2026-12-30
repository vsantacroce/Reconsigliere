"""Les fiches de salaire sorties d'Odoo, en PDF : entrees/14_fiches_odoo/AAAA/Nom de l'employé/AAAA-MM.pdf, une fiche par fichier.

Les montants sont lus dans le PDF à chaque affichage, jamais recopiés à la main. Le mois vient du nom du fichier, parce que certaines
fiches ont un titre que l'ordinateur ne peut pas lire ; quand il est lisible, il doit dire la même chose.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from .. import config, employes, nuage
from . import calcul
from .lecture_paie import MOIS, FormatInconnu

BRUT, NET = "5000", "6500"
# Les fiches sont en français ou en anglais selon l'employé : la page est toujours en français.
LIBELLES = {"1000": "Salaire mensuel", "3000": "Allocations enfants", BRUT: "Salaire brut", "5010": "AVS / AI / APG", "5020": "AC", "5040": "AANP",
            "5041": "Perte de gain maladie", "5050": "LPP", "5060": "Impôt à la source", "5070": "PC Familles", "6000": "Notes de frais"}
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


def frais(fiche: dict) -> float:
    """Les notes de frais versées avec le salaire : elles sont dans le total de la fiche, pas dans le net du salaire."""
    return _r(sum(x["montant"] for x in fiche["lignes"] if BRUT < x["code"] < NET and x["code"] >= "6000"))


def _somme(fiche: dict, debut: str, fin: str) -> float:
    return sum(x["montant"] for x in fiche["lignes"] if debut <= x["code"] < fin)


def _valeur(fiche: dict, code: str) -> float:
    return next(x["montant"] for x in fiche["lignes"] if x["code"] == code)


def _meme_personne(a: str, b: str) -> bool:
    x, y = (set(employes.cle(n).split("-")) for n in (a, b))
    return bool(x) and (x <= y or y <= x)


def _defauts(fiche: dict, employe: str, annee: int, mois: int) -> list[str]:
    """Ce qui empêche de se fier à la lecture : la somme des lignes ne tombe pas juste, ou la fiche est mal rangée."""
    trouves = []
    if not _meme_personne(fiche["nom"], employe):
        trouves.append(f"elle est au nom de {fiche['nom']}")
    if fiche["periode"] and fiche["periode"] != (annee, mois):
        trouves.append(f"son titre dit {fiche['periode'][1]:02d}.{fiche['periode'][0]}")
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


def source(annee: int) -> str:
    return f"fiches PDF d'Odoo {annee}"


def lire(annee: int) -> tuple[dict[str, list[list[dict]]], list[dict]]:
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
        for defaut in _defauts(lue, employe, annee, int(m.group(2))):
            dire(defaut)
        mois = trouves.setdefault(employe, [[] for _ in range(12)])[int(m.group(2)) - 1]
        mois.append({"fichier": f.relative_to(config.DOSSIER_FICHES_ODOO).as_posix(), "nom": lue["nom"], "lignes": lue["lignes"]})
    for employe, douze in trouves.items():
        for nom_mois, fiches in zip(MOIS, douze):
            if len(fiches) > 1:
                points.append({"employe": employe, "point": f"{len(fiches)} fiches Odoo en {nom_mois} : elles sont additionnées."})
    return trouves, points


def lignes(douze: list[list[dict]]) -> list[dict]:
    """Les fiches d'un employé sous la forme de l'onglet ODOO du classeur : une ligne par rubrique, douze mois."""
    libelles: dict[str, str] = {}
    montants: dict[str, list] = {}

    def ajouter(code: str, m: int, montant: float) -> None:
        serie = montants.setdefault(code, [None] * 12)
        serie[m] = _r((serie[m] or 0) + montant)
    avec_frais = any(frais(x) for fiches in douze for x in fiches)
    for m, fiches in enumerate(douze):
        for fiche in fiches:
            for x in fiche["lignes"]:
                if x["code"] != NET:
                    libelles[x["code"]] = LIBELLES.get(x["code"], x["libelle"])
                    ajouter(x["code"], m, x["montant"])
            ajouter("ODOO NET", m, _valeur(fiche, NET) - frais(fiche))
            if avec_frais:
                ajouter("VERSE", m, _valeur(fiche, NET))
    libelles |= {"ODOO NET": "Salaire net", "VERSE": "Total de la fiche, frais compris"}
    rang = lambda code: (0, code) if code < "6000" else (2, code) if code.isdigit() else (1 if code == "ODOO NET" else 3, code)  # noqa: E731
    return [{"code": c, "libelle": libelles[c], "ligne": None, "mois": montants[c]} for c in sorted(montants, key=rang)]


def _net(series: list[dict]) -> float | None:
    mois = [v for x in series if x["code"] == "ODOO NET" for v in x["mois"] if v is not None]
    return _r(sum(mois)) if mois else None


def appliquer(annee: int, lecture: dict | None) -> dict | None:
    """La lecture avec les fiches PDF à la place de l'onglet ODOO du classeur, employé par employé. Le classeur ne sert plus qu'à comparer,
    sauf pour un employé qui n'a aucune fiche. La lecture d'origine n'est pas modifiée."""
    par_nom, points = lire(annee)
    if not par_nom and not points:
        return lecture
    lecture = lecture or calcul.sans_classeur(annee)
    valeurs = lecture["valeurs"]
    connus = {employes.cle(e["nom"]): e["nom"] for e in valeurs["employes"]}
    fiches = {connus.get(employes.cle(nom), nom): douze for nom, douze in par_nom.items()}
    personnes = [*valeurs["employes"], *({"nom": nom, "actif": "", "remarque": ""} for nom in fiches if employes.cle(nom) not in connus)]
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
