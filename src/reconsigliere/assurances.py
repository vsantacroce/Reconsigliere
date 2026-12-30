"""Assurances sociales : les taux de chaque assurance et de chaque année, avec le PDF de la caisse qui les prouve.

Une page = une assurance et une année. Les taux sont en pour cent, par part (employé, employeur) ; la LPP est en CHF par mois et par
employé. Un taux qui change en cours d'année donne une deuxième série, valable dès un autre mois. Une case vide n'est pas un zéro.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import config, copies, nuage, verification

ONGLET = "assurances"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
TAUX_MAX = 10.0   # valeur fixe : au-delà de 10 %, c'est un pour mille recopié tel quel
PLAFOND = ("Salaire maximum assuré (CHF par an)", "PLAFOND")
SEUIL = ("Aucune cotisation sous (CHF par an)", "SEUIL")


class FormatInconnu(Exception):
    """Le fichier des taux ou le PDF n'est pas lisible."""


class SaisieInvalide(Exception):
    """Une case ne contient pas un nombre acceptable."""


@dataclass(frozen=True)
class Assurance:
    cle: str
    titre: str
    lignes: tuple = ()      # (libellé, code de la part employé, code de la part employeur) ; None : cette part n'existe pas
    limites: tuple = ()     # (libellé, code), en CHF par an
    caisse_avs: bool = False   # ses taux sont dans la notice de la caisse AVS : le même PDF sert aux quatre
    unite: str = "%"
    aide: str = ""


ASSURANCES = {a.cle: a for a in [
    Assurance("avs", "AVS / AI / APG", (("AVS", "AVS SAL", "AVS EMP"), ("AI", "AI SAL", "AI EMP"), ("APG", "APG SAL", "APG EMP")),
              (SEUIL,), True),
    Assurance("ac", "Chômage (AC)", (("AC", "AC SAL", "AC EMP"),), (PLAFOND,), True),
    Assurance("fcf", "PC Familles", (("PC Familles", "FCF SAL", "FCF EMP"),), (), True),
    Assurance("af", "Allocations familiales", (
        ("Allocations familiales", None, "AF EMP"), ("Formation professionnelle", None, "AF-FP EMP"),
        ("Accueil de jour des enfants", None, "AF-AJ EMP"), ("Frais d'administration", None, "AF-ADM EMP")), (), True),
    Assurance("laa", "Accidents (LAA)", (("Accidents non professionnels", "AANP SAL", None), ("Accidents professionnels", None, "AAP EMP")),
              (PLAFOND,), aide="La police donne souvent des pour mille : 14.09 ‰ s'écrit 1.409."),
    Assurance("pgm", "Perte de gain maladie (PGM)", (("Perte de gain maladie", "LAAC SAL", "LAAC EMP"),), (PLAFOND,),
              aide="Écris 0 si cette assurance n'existait pas cette année-là."),
    Assurance("lpp", "LPP", unite="CHF"),
]}


def page(cle: str, annee: int) -> str:
    """Le nom de la page dans l'historique des vérifications."""
    return f"{ONGLET}/{cle}/{annee}"


def titre(cle: str, annee: int) -> str:
    return f"{ASSURANCES[cle].titre}, {annee}"


def chemin(cle: str, annee: int) -> Path:
    return config.DOSSIER_ASSURANCES / str(annee) / f"{cle}.json"


def _dossier_documents() -> Path:
    return config.DOSSIER_ASSURANCES / "documents"


def annees() -> set[int]:
    """Années qui ont des taux enregistrés ou un historique de vérification."""
    dossiers = [d.name for d in config.DOSSIER_ASSURANCES.iterdir()] if config.DOSSIER_ASSURANCES.is_dir() else []
    return ({int(n) for n in dossiers if re.fullmatch(r"\d{4}", n)}
            | {int(p.rsplit("/", 1)[1]) for p in verification.pages(ONGLET)})


# ------------------------------------------------------------ lire et enregistrer

def _fichier(cle: str, annee: int) -> dict:
    f = chemin(cle, annee)
    if not f.exists():
        return {}
    try:
        lu = json.loads(nuage.reessayer(lambda: f.read_text(encoding="utf-8")))
        return {"periodes": [{"des": int(p["des"]), "valeurs": dict(p["valeurs"])} for p in lu["periodes"]],
                "document": lu["document"]}
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise FormatInconnu(f"{f.name} de {annee} est illisible : {e}. OneDrive n'a peut-être pas fini de copier.") from e


def _ecrire(cle: str, annee: int, periodes: list[dict], document: dict | None) -> None:
    contenu = {"assurance": cle, "annee": annee, "periodes": periodes, "document": document}
    nuage.ecrire_fichier(chemin(cle, annee), json.dumps(contenu, ensure_ascii=False, indent=1).encode("utf-8"))


def lignes(cle: str, periodes: list[dict]) -> list[list]:
    """[libellé, code employé, code employeur] ; pour la LPP, une ligne par employé."""
    if cle != "lpp":
        return [list(x) for x in ASSURANCES[cle].lignes]
    noms = dict.fromkeys(code.rsplit("|", 1)[0] for p in periodes for code in p["valeurs"])
    return [[nom, *codes_lpp(nom)] for nom in noms]


def codes_lpp(employe: str) -> tuple[str, str]:
    return f"{employe}|SAL", f"{employe}|EMP"


def _codes(cle: str, periodes: list[dict]) -> list[tuple[str, str]]:
    """[(code, libellé complet)] de toutes les cases de la page."""
    codes = [(code, f"{libelle}, {part}") for libelle, *parts in lignes(cle, periodes)
             for code, part in zip(parts, ("employé", "employeur")) if code]
    return codes + [(code, libelle) for libelle, code in ASSURANCES[cle].limites]


def libelles(cle: str, periodes: list[dict]) -> dict[str, str]:
    """{code : libellé complet} de toutes les cases de la page."""
    return dict(_codes(cle, periodes))


def lire(cle: str, annee: int) -> dict | None:
    """Tout ce que la page montre, ou None si rien n'est enregistré pour cette année."""
    lu = _fichier(cle, annee)
    if not lu:
        return None
    return {"assurance": cle, "annee": annee, "unite": ASSURANCES[cle].unite, "lignes": lignes(cle, lu["periodes"]),
            "limites": [list(x) for x in ASSURANCES[cle].limites], "periodes": lu["periodes"], "document": lu["document"],
            "alertes": [] if lu["document"] else ["Aucun PDF n'est gardé avec ces taux."]}


def manquants(contenu: dict) -> list[str]:
    """Les cases vides : une page qui en a ne peut pas être vérifiée."""
    if not contenu["periodes"] or not contenu["lignes"]:
        return ["tous les montants" if contenu["unite"] == "CHF" else "tous les taux"]
    return [libelle if len(contenu["periodes"]) == 1 else f"{libelle} (dès {MOIS[p['des'] - 1]})"
            for p in contenu["periodes"] for code, libelle in _codes(contenu["assurance"], contenu["periodes"])
            if p["valeurs"].get(code) is None]


def a_verifier(contenu: dict | None) -> dict | None:
    """Le contenu si toutes ses cases sont remplies."""
    return contenu if contenu and not manquants(contenu) else None


def nombre(texte: str, unite: str) -> float | None:
    """« 4.35 », « 4,35 % » ou « 148'200 » → nombre ; case vide → None."""
    propre = re.sub(r"[\s'’%]", "", texte).replace(",", ".")
    if not propre:
        return None
    if not re.fullmatch(r"\d+(\.\d+)?", propre):
        raise SaisieInvalide(f"« {texte.strip()} » n'est pas un nombre positif.")
    valeur = float(propre)
    if unite == "%" and valeur > TAUX_MAX:
        raise SaisieInvalide(f"{valeur:g} % est trop élevé pour un taux d'assurance. Si la police donne des pour mille (‰), divise par 10.")
    return valeur


def enregistrer(cle: str, annee: int, periodes: list[dict]) -> None:
    """Remplace les séries de taux de la page. Refusé si elle est vérifiée."""
    mois = [p["des"] for p in periodes]
    if not mois or min(mois) != 1 or len(set(mois)) != len(mois):
        raise SaisieInvalide("Il faut une série de taux valable dès janvier, et une seule par mois de départ.")
    verification.exiger_modifiable(page(cle, annee), "Enregistrement de nouveaux taux", titre(cle, annee))
    ancien, series = _fichier(cle, annee), sorted(periodes, key=lambda p: p["des"])
    if cle == "lpp":
        from . import lpp
        lpp.exiger_ouverts(annee, ancien.get("periodes", []), series)
    _ecrire(cle, annee, series, ancien.get("document"))


# ------------------------------------------------------------ PDF de la caisse

def lire_pdf(source: Path) -> bytes:
    contenu = nuage.reessayer(lambda: Path(source).read_bytes())
    if b"%PDF" not in contenu[:1024]:
        raise FormatInconnu(f"{Path(source).name} n'est pas un PDF.")
    return contenu


def garder_pdf(cle: str, annee: int, source: Path) -> list[str]:
    """Copie le PDF dans le programme et l'attache à la page. La notice de la caisse AVS est aussi attachée aux autres pages de la caisse
    qui n'ont pas encore de PDF. Rend les titres de ces autres pages."""
    verification.exiger_modifiable(page(cle, annee), f"Changement du PDF pour {Path(source).name}", titre(cle, annee))
    contenu = lire_pdf(source)
    empreinte = hashlib.sha256(contenu).hexdigest()
    document = {"nom": Path(source).name, "fichier": f"{empreinte[:12]}.pdf", "empreinte": empreinte}
    cible = _dossier_documents() / document["fichier"]
    if not cible.exists() or cible.read_bytes() != contenu:
        nuage.ecrire_fichier(cible, contenu)
    _ecrire(cle, annee, _fichier(cle, annee).get("periodes", []), document)
    autres = []
    for a in ASSURANCES.values():
        if a.cle == cle or not (a.caisse_avs and ASSURANCES[cle].caisse_avs):
            continue
        lu = _fichier(a.cle, annee)
        if not lu.get("document") and not verification.etat(page(a.cle, annee)).verrouillee:
            _ecrire(a.cle, annee, lu.get("periodes", []), document)
            autres.append(a.titre)
    return autres


def pdf(contenu: dict | None) -> tuple[Path | None, str]:
    """(chemin du PDF de la page, problème). Un PDF modifié en dehors du programme est signalé et n'est pas montré."""
    document = (contenu or {}).get("document")
    if not document:
        return None, "Aucun PDF pour cette page. Clique sur « Choisir le PDF… »."
    f = _dossier_documents() / document["fichier"]
    try:
        intact = hashlib.sha256(f.read_bytes()).hexdigest() == document["empreinte"]
    except OSError:
        return None, f"Le PDF « {document['nom']} » n'est plus dans le dossier. OneDrive n'a peut-être pas fini de copier."
    if not intact:
        return None, f"Le PDF « {document['nom']} » a été modifié en dehors de Reconsigliere."
    return f, ""


# ------------------------------------------------------------ revenir en arrière

def brutes(annee: int) -> dict[str, dict | None]:
    """{assurance : ce qui est écrit dans son fichier, ou None s'il n'existe pas}, pour le remettre à l'identique."""
    return {cle: json.loads(nuage.reessayer(lambda: chemin(cle, annee).read_text(encoding="utf-8"))) if chemin(cle, annee).exists() else None
            for cle in ASSURANCES}


def remettre(annee: int, avant: dict[str, dict | None], apres: dict[str, dict | None]) -> None:
    """Annule une modification : remet `avant`, seulement si ces pages sont encore telles que la modification les a laissées (`apres`)."""
    actuelles = brutes(annee)
    for cle in avant:
        if actuelles[cle] != apres[cle]:
            raise SaisieInvalide(f"{titre(cle, annee)} a encore changé depuis : annuler effacerait aussi ce changement.")
    for cle in avant:
        verification.exiger_modifiable(page(cle, annee), "Annulation d'une modification", titre(cle, annee))
        if cle == "lpp":
            from . import lpp
            lpp.exiger_ouverts(annee, *((x or {}).get("periodes", []) for x in (apres[cle], avant[cle])))
    for cle, contenu in avant.items():
        if contenu is None:
            nuage.reessayer(lambda: chemin(cle, annee).unlink(missing_ok=True))
        else:
            nuage.ecrire_fichier(chemin(cle, annee), json.dumps(contenu, ensure_ascii=False, indent=1).encode("utf-8"))


# ------------------------------------------------------------ première proposition

def proposer(cle: str, annee: int, lecture: dict | None, employes: list[str] = ()) -> list[dict]:
    """Séries à montrer quand rien n'est enregistré : les taux du classeur de paie de l'année, sinon des cases vides."""
    if cle == "lpp":
        par_mois = {}
        lues = lecture["valeurs"]["lignes"].get("LPP", {}) if lecture else {}
        noms = [e["nom"] for e in lecture["valeurs"]["employes"]] if lecture else list(employes)
        for nom in noms:
            for code, code_classeur in zip(codes_lpp(nom), ("LPP SAL", "LPP EMP")):
                trouves = [x["mois"] for x in lues.get(nom, []) if x["code"] == code_classeur]
                par_mois[code] = [round(sum(v or 0 for v in col), 2) for col in zip(*trouves)] if trouves else [0.0 if lues else None] * 12
    else:
        lus = {t["code"]: t["mois"] for t in lecture["valeurs"]["taux"]} if lecture else {}
        par_mois = {}
        for code, _libelle in _codes(cle, []):
            if code in (PLAFOND[1], SEUIL[1]):   # le classeur donne le montant par mois
                mois = lus.get("CAP" if code == PLAFOND[1] else "AVS-MIN", [None] * 12)
                par_mois[code] = [None if v is None else float(round(v * 12)) for v in mois]
            else:
                par_mois[code] = [None if v is None else round(v * 100, 4) for v in lus.get(code, [None] * 12)]
    series: list[dict] = []
    for m in range(12):
        valeurs_du_mois = {code: v[m] for code, v in par_mois.items()}
        if not series or valeurs_du_mois != series[-1]["valeurs"]:
            series.append({"des": m + 1, "valeurs": valeurs_du_mois})
    return series


# ------------------------------------------------------------ pages vérifiées, comparaison, Excel

def verifiees(annee: int) -> dict[str, dict]:
    """{assurance: contenu vérifié} pour les copies intactes."""
    etats = {cle: verification.etat(page(cle, annee)) for cle in ASSURANCES}
    return {cle: e.evenement["contenu"] for cle, e in etats.items() if e.verifiee and e.intacte}


def du_jour(annee: int) -> dict[str, dict]:
    """{assurance: contenu} des pages remplies : la copie vérifiée, sinon les taux du jour. Une page qui a une case vide n'y est pas."""
    tenues = verifiees(annee)
    lus = {cle: tenues.get(cle) or a_verifier(_du_jour(cle, annee)) for cle in ASSURANCES}
    return {cle: c for cle, c in lus.items() if c}


def _du_jour(cle: str, annee: int) -> dict | None:
    lu = lire(cle, annee)
    if cle != "lpp" or not (lu and lu["periodes"]):
        return lu
    from . import lpp
    return lpp.tenir(lu)


def valeurs_du_mois(contenu: dict, mois: int) -> dict:
    """Les valeurs valables ce mois-là (1 à 12)."""
    return [p for p in contenu["periodes"] if p["des"] <= mois][-1]["valeurs"]


def tableaux(contenu: dict) -> list[dict]:
    genre = "chf" if contenu["unite"] == "CHF" else "texte"
    part = "CHF par mois" if contenu["unite"] == "CHF" else "%"
    trouves = []
    for p in contenu["periodes"]:
        v = p["valeurs"]
        trouves.append(copies.tableau(f"Dès {MOIS[p['des'] - 1]}", [("Rubrique", "texte"), (f"Employé, {part}", genre), (f"Employeur, {part}", genre)],
                                      [[libelle, v.get(sal), v.get(emp)] for libelle, sal, emp in contenu["lignes"]]
                                      + [[libelle, v.get(code), None] for libelle, code in contenu["limites"]]))
    document = contenu["document"] or {"nom": "aucun", "empreinte": ""}
    return [*trouves, copies.tableau("Document", [("Élément", "texte"), ("Valeur", "texte")],
                                     [["Nom du PDF", document["nom"]], ["Empreinte du PDF", document["empreinte"]]])]


def valeurs(contenu: dict) -> dict:
    return copies.valeurs(tableaux(contenu))


def exporter(evenement: dict) -> Path:
    c = evenement["contenu"]
    return copies.exporter(page(c["assurance"], c["annee"]), titre(c["assurance"], c["annee"]), tableaux(c), evenement)
