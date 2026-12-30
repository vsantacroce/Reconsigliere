"""Lecture des relevés de banque : CSV ZKB, CSV Revolut, Excel simple (Date, Libellé, Montant ou Débit et Crédit, Solde)."""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import openpyxl

from .. import config, nuage

MOIS_EXCEL = {"janv": 1, "fevr": 2, "mars": 3, "avr": 4, "mai": 5, "juin": 6, "juil": 7, "aout": 8, "sept": 9,
              "oct": 10, "nov": 11, "dec": 12}
BANQUES = {"BCV": "BCV", "ZKB": "ZKB", "REV": "REV", "REVOLUT": "REV"}
DEVISES = ("CHF", "EUR", "USD", "GBP")
CENTIME = config.CENTIME


class FormatInconnu(Exception):
    """Le fichier n'est pas un relevé reconnu."""


@dataclass
class Releve:
    compte: str | None
    devise: str
    lignes: list[dict] = field(default_factory=list)      # de la plus ancienne à la plus récente
    reparations: list[str] = field(default_factory=list)
    alertes: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- textes, dates, montants

def normaliser(texte) -> str:
    sans = "".join(c for c in unicodedata.normalize("NFD", str(texte or "")) if not unicodedata.combining(c))
    return " ".join(sans.lower().split())


def chf(valeur) -> str:
    return "?" if valeur is None else f"{valeur:,.2f}".replace(",", "'")


def jour(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%d.%m.%Y") if iso else ""


def lire_date(valeur) -> str | None:
    if isinstance(valeur, (datetime, date)):
        return f"{valeur:%Y-%m-%d}"
    texte = str(valeur or "").strip()
    for longueur, forme in ((10, "%d.%m.%Y"), (10, "%Y-%m-%d"), (10, "%d/%m/%Y")):
        try:
            return f"{datetime.strptime(texte[:longueur], forme):%Y-%m-%d}"
        except ValueError:
            continue
    return None


def lire_montant(valeur) -> float | None:
    if isinstance(valeur, bool) or valeur is None:
        return None
    if isinstance(valeur, (int, float)):
        return round(float(valeur), 2)
    texte = re.sub(r"['’\s\u00a0\u202f]", "", str(valeur))
    if re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+(\.\d+)?", texte):
        texte = texte.replace(",", "")
    texte = texte.replace(",", ".")
    return round(float(texte), 2) if re.fullmatch(r"[-+]?\d+(\.\d+)?", texte) else None


def montant_abime(valeur) -> float | None:
    """Le montant qu'Excel a pris pour une date : « 26.oct » était 26.10, « août.70 » était 8.70."""
    gauche, _, droite = normaliser(valeur).partition(".")
    if gauche.isdigit() and droite in MOIS_EXCEL:
        return round(int(gauche) + MOIS_EXCEL[droite] / 100, 2)
    if gauche in MOIS_EXCEL and re.fullmatch(r"\d{2}", droite):
        return round(MOIS_EXCEL[gauche] + int(droite) / 100, 2)
    return None


def _nombre(brut) -> tuple[float | None, bool]:
    """(montant, abîmé). Un montant abîmé n'est qu'une hypothèse tant qu'un total ou un solde ne la confirme pas."""
    valeur = lire_montant(brut)
    if valeur is not None or not str(brut or "").strip():
        return valeur, False
    return montant_abime(brut), True


def ligne(**valeurs) -> dict:
    base = {"date": "", "date_valeur": "", "libelle": "", "contrepartie": "", "iban": "", "reference": "",
            "montant": None, "solde": None, "id_banque": "", "details": []}
    return {**base, **valeurs}


# ---------------------------------------------------------------- fichier → tableau

def _accents(texte: str) -> str:
    """« Ã€ » redevient « À » : Excel a lu en cp1252 un fichier écrit en UTF-8, puis l'a enregistré."""
    if "Ã" not in texte and "Â" not in texte:
        return texte
    try:
        return texte.encode("cp1252").decode("utf-8")
    except UnicodeError:
        return texte


def tableau(chemin: Path) -> list[tuple[str, list[list]]]:
    """[(nom de la feuille, lignes)]. Un CSV n'a qu'une feuille, sans nom."""
    contenu = nuage.reessayer(lambda: Path(chemin).read_bytes())
    if Path(chemin).suffix.lower() in (".xlsx", ".xlsm"):
        try:
            classeur = openpyxl.load_workbook(io.BytesIO(contenu), data_only=True, read_only=True)
        except Exception as e:  # openpyxl laisse passer des erreurs de zip et de xml très diverses
            raise FormatInconnu("Ce fichier Excel est illisible.") from e
        try:
            return [(f.title, [list(r) for r in f.iter_rows(values_only=True)]) for f in classeur.worksheets]
        finally:
            classeur.close()
    try:
        texte = contenu.decode("utf-8-sig")
    except UnicodeDecodeError:
        texte = contenu.decode("cp1252", errors="replace")
    entete = texte.split("\n", 1)[0]
    separateur = max(";,\t", key=entete.count)
    return [("", [[_accents(c) for c in r] for r in csv.reader(io.StringIO(texte), delimiter=separateur)])]


def _compte_du_nom(*textes) -> str | None:
    mots = [m for t in textes for m in re.split(r"[^A-Z]+", str(t).upper())]
    banque = next((BANQUES[m] for m in mots if m in BANQUES), None)
    devise = next((m for m in mots if m in DEVISES), None)
    return f"{banque}-{devise}" if banque and devise else None


def lire(chemin: Path) -> list[Releve]:
    """Un relevé par compte trouvé dans le fichier."""
    feuilles = tableau(chemin)
    for nom, lignes in feuilles:
        for i, entete in enumerate(lignes[:10]):
            titres = [normaliser(c) for c in entete]
            if "booking text" in titres and "zkb reference" in titres:
                return [_zkb(titres, lignes[i + 1:], i + 2)]
            if "total amount" in titres and "account" in titres and "balance" in titres:
                return _revolut(titres, lignes[i + 1:], i + 2)
            debit_et_credit = _colonne(titres, "debit") is not None and _colonne(titres, "credit") is not None
            if "date" in titres and ("montant" in titres or debit_et_credit) and _colonne(titres, "solde") is not None:
                r = _simple(titres, lignes[i + 1:], i + 2, _compte_du_nom(Path(chemin).stem, nom))
                _groupes(r, feuilles)
                return [r]
    raise FormatInconnu("Ce fichier n'est pas un relevé reconnu. Formats lus : le CSV de la ZKB, le CSV de Revolut, "
                        "et un Excel avec les colonnes Date, Libellé, Partenaire, Montant (ou Débit et Crédit) et Solde.")


# ---------------------------------------------------------------- ordre et contrôle

def suit(avant: dict, apres: dict) -> bool:
    """Vrai si le solde de la deuxième ligne découle de celui de la première. Un solde absent ne prouve rien."""
    if None in (avant["solde"], apres["solde"], apres["montant"]):
        return True
    return abs(avant["solde"] + apres["montant"] - apres["solde"]) < CENTIME


def _anciennes_d_abord(lignes: list) -> list:
    if len(lignes) < 2:
        return lignes
    if lignes[0]["date"] != lignes[-1]["date"]:
        return lignes if lignes[0]["date"] < lignes[-1]["date"] else lignes[::-1]
    juste = lambda ls: sum(suit(a, b) for a, b in zip(ls, ls[1:]))
    return lignes if juste(lignes) >= juste(lignes[::-1]) else lignes[::-1]


def _confirmer(releve: Releve, douteuses: dict[int, str]) -> None:
    """Garde un montant ou un solde rétabli seulement si le solde des lignes voisines tombe juste."""
    gardees = []
    for i, x in enumerate(releve.lignes):
        texte = douteuses.get(id(x))
        if texte is None:
            gardees.append(x)
            continue
        voisins = [(a, b) for a, b in ((i - 1, i), (i, i + 1)) if a >= 0 and b < len(releve.lignes)]
        connu = None not in (x["montant"], x["solde"])
        if connu and voisins and all(suit(releve.lignes[a], releve.lignes[b]) for a, b in voisins):
            releve.reparations.append(f"{jour(x['date'])}, {x['libelle']} : {texte} abîmé par Excel, rétabli "
                                      f"(montant {chf(x['montant'])}, solde {chf(x['solde'])}).")
            gardees.append(x)
        else:
            releve.alertes.append(f"{jour(x['date'])}, {x['libelle']} : {texte} illisible, ligne non reprise. "
                                  "Demande un nouvel export à la banque.")
    releve.lignes = gardees


# ---------------------------------------------------------------- ZKB

def _zkb(titres: list[str], lignes: list[list], premiere: int) -> Releve:
    col = {t: i for i, t in reversed(list(enumerate(titres)))}
    devise = next(t.split()[-1].upper() for t in titres if t.startswith("debit "))
    debit, credit, solde = (col[f"{m} {devise.lower()}"] for m in ("debit", "credit", "balance"))
    r = Releve(f"ZKB-{devise}", devise)
    douteuses, montants = {}, {}

    for no, brute in enumerate(lignes, premiere):
        brute = list(brute) + [""] * (len(titres) - len(brute))
        if not any(str(c or "").strip() for c in brute):
            continue
        lu = lambda nom: str(brute[col[nom]] or "").strip() if nom in col else ""
        if not lu("date"):
            if lu("amount details") and r.lignes:
                detail = ligne(libelle=lu("booking text"), contrepartie=lu("booking text"), reference=lu("payment purpose"))
                montants[id(detail)] = lu("amount details")
                r.lignes[-1]["details"].append(detail)
            else:
                r.alertes.append(f"Fichier de la banque, ligne {no} illisible.")
            continue
        d, da = _nombre(brute[debit])
        c, ca = _nombre(brute[credit])
        s, sa = _nombre(brute[solde])
        quand = lire_date(brute[col["date"]])
        if quand is None or (d is None and c is None and not (da or ca)):
            r.alertes.append(f"Fichier de la banque, ligne {no} illisible.")
            continue
        x = ligne(date=quand, date_valeur=lire_date(lu("value date")) or "", libelle=lu("booking text"),
                  contrepartie=lu("details"), solde=s, id_banque=lu("zkb reference"),
                  reference=lu("payment purpose") or lu("reference number"),
                  montant=None if d is None and c is None else round((c or 0) - (d or 0), 2))
        if da or ca or sa:
            douteuses[id(x)] = " / ".join(f"« {brute[i]} »" for i, a in ((debit, da), (credit, ca), (solde, sa)) if a)
        r.lignes.append(x)

    for x in r.lignes:
        _details(r, x, montants)
    r.lignes = _anciennes_d_abord(r.lignes)
    _confirmer(r, douteuses)
    return r


def _details(r: Releve, x: dict, montants: dict[int, str]) -> None:
    """Donne leur signe aux détails et contrôle leur somme. Un montant abîmé n'est rétabli que si elle est exacte."""
    if not x["details"]:
        return
    signe = -1 if (x["montant"] or 0) < 0 else 1
    abimes = []
    for d in x["details"]:
        valeur, abime = _nombre(montants[id(d)])
        d["montant"] = None if valeur is None else round(signe * valeur, 2)
        if abime:
            abimes.append((d, montants[id(d)]))
    juste = groupe_juste(x)
    ou = f"{jour(x['date'])}, {x['libelle']}"
    for d, texte in abimes:
        if juste:
            r.reparations.append(f"{ou} : « {texte} » abîmé par Excel, rétabli à {chf(d['montant'])}.")
        else:
            d["montant"] = None
    if not juste:
        cause = f" Montant illisible : {', '.join(f'« {t} »' for _, t in abimes)}." if abimes else ""
        r.alertes.append(f"{ou} : la somme des détails n'est pas égale au total {chf(x['montant'])}.{cause}")


def groupe_juste(x: dict) -> bool:
    """Vrai si la ligne a des détails et si leur somme est exactement son montant."""
    parts = [d["montant"] for d in x["details"]]
    return bool(parts) and None not in (*parts, x["montant"]) and abs(sum(parts) - x["montant"]) < CENTIME


# ---------------------------------------------------------------- Revolut

def _revolut(titres: list[str], lignes: list[list], premiere: int) -> list[Releve]:
    col = {}
    for i, t in enumerate(titres):
        col[t] = i   # l'en-tête a deux colonnes ID : la dernière est celle de la transaction
    releves: dict[str, Releve] = {}
    douteuses: dict[int, str] = {}
    for no, brute in enumerate(lignes, premiere):
        brute = list(brute) + [""] * (len(titres) - len(brute))
        if not any(str(c or "").strip() for c in brute):
            continue
        lu = lambda nom: str(brute[col[nom]] or "").strip() if nom in col else ""
        if lu("state") and lu("state").upper() != "COMPLETED":
            continue   # paiement en attente ou annulé : l'argent n'a pas bougé
        devise = lu("account").split()[0].upper() if lu("account") else lu("payment currency").upper()
        r = releves.setdefault(devise, Releve(f"REV-{devise}", devise))
        montant, ma = _nombre(brute[col["total amount"]])
        solde, sa = _nombre(brute[col["balance"]])
        quand = lire_date(brute[col["date completed (utc)"]]) if "date completed (utc)" in col else None
        if quand is None or (montant is None and not ma):
            r.alertes.append(f"Fichier de la banque, ligne {no} illisible.")
            continue
        par = f"payé par {lu('payer')}" if lu("payer") else ""
        x = ligne(date=quand, date_valeur=quand, libelle=lu("description"), contrepartie=lu("description"),
                  iban=lu("beneficiary iban"), reference=" ; ".join(t for t in (lu("reference"), par) if t),
                  montant=montant, solde=solde, id_banque=lu("id"))
        if ma or sa:
            douteuses[id(x)] = " / ".join(f"« {brute[col[c]]} »" for c, a in (("total amount", ma), ("balance", sa)) if a)
        r.lignes.append(x)
    for r in releves.values():
        r.lignes = _anciennes_d_abord(r.lignes)
        _confirmer(r, douteuses)
    return list(releves.values())


# ---------------------------------------------------------------- Excel simple

def _colonne(titres: list[str], mot: str) -> int | None:
    """La première colonne dont le titre commence par ce mot : « Débit CHF », « Solde courant »."""
    return next((i for i, t in enumerate(titres) if t.startswith(mot)), None)


def _simple(titres: list[str], lignes: list[list], premiere: int, compte: str | None) -> Releve:
    """Le montant est dans une colonne Montant signée, ou dans deux colonnes Débit et Crédit."""
    col = {t: i for i, t in reversed(list(enumerate(titres)))}
    solde, debit, credit = (_colonne(titres, m) for m in ("solde", "debit", "credit"))
    chiffres = [col["montant"]] if "montant" in col else [debit, credit]
    devise = next((d for d in DEVISES if d.lower() in titres[solde].split()), "")
    r = Releve(compte, devise or (compte.split("-")[1] if compte else ""))
    for no, brute in enumerate(lignes, premiere):
        brute = list(brute) + [None] * (len(titres) - len(brute))
        lu = lambda nom: str(brute[col[nom]] or "").strip() if nom in col else ""
        if all(brute[i] in (None, "") for i in (col["date"], *chiffres, solde)):
            continue
        quand, valeurs = lire_date(brute[col["date"]]), [lire_montant(brute[i]) for i in chiffres]
        illisible = any(v is None and brute[i] not in (None, "") for i, v in zip(chiffres, valeurs))
        if quand is None or illisible or not any(v is not None for v in valeurs):
            r.alertes.append(f"Fichier de la banque, ligne {no} illisible : ligne non reprise.")
            continue
        montant = valeurs[0] if len(valeurs) == 1 else round((valeurs[1] or 0) - (valeurs[0] or 0), 2)
        valeur = lire_date(brute[col["date de valeur"]]) if "date de valeur" in col else None
        r.lignes.append(ligne(date=quand, date_valeur=valeur or quand, libelle=lu("libelle"), contrepartie=lu("partenaire"),
                              reference=lu("releve"), montant=montant, solde=lire_montant(brute[solde])))
    r.lignes = _anciennes_d_abord(r.lignes)
    return r


def _groupes(r: Releve, feuilles: list[tuple[str, list[list]]]) -> None:
    """Rattache les détails d'une feuille « Date, Groupe, Bénéficiaire, Débit » aux paiements groupés, « Debit salary (2) ».
    Deux groupes de même nom le même jour se suivent dans le même ordre que les transactions."""
    attente: dict[tuple[str, str], list[dict]] = {}
    for _nom, lignes in feuilles:
        titres = [normaliser(c) for c in lignes[0]] if lignes else []
        qui, combien = _colonne(titres, "beneficiaire"), _colonne(titres, "debit")
        if None in (qui, combien) or not {"date", "groupe"} <= set(titres):
            continue
        for brute in lignes[1:]:
            quand, montant = lire_date(brute[titres.index("date")]), lire_montant(brute[combien])
            if quand is None:
                continue
            nom = str(brute[qui] or "").strip()
            cache = normaliser(nom).startswith("non affiche")
            detail = ligne(libelle=nom, contrepartie="" if cache else nom, montant=None if montant is None else -montant)
            attente.setdefault((quand, normaliser(brute[titres.index("groupe")])), []).append(detail)
    if not attente:
        return
    for x in reversed(r.lignes):   # ces feuilles vont de la plus récente à la plus ancienne
        nombre = re.search(r"\((\d+)\)$", x["libelle"])
        restants = attente.get((x["date"], normaliser(x["libelle"])), [])
        if nombre and restants:
            n = int(nombre[1])
            x["details"], restants[:n] = restants[:n], []
            if not groupe_juste(x):
                r.alertes.append(f"{jour(x['date'])}, {x['libelle']} : la somme des détails n'est pas égale au total {chf(x['montant'])}.")
    r.alertes += [f"{jour(quand)}, {groupe} : {len(ds)} détail{'s' if len(ds) > 1 else ''} sans paiement groupé correspondant."
                  for (quand, groupe), ds in attente.items() if ds]
