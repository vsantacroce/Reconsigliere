"""Liste officielle d'un compte et d'une année : écrite seulement par l'ajout d'un relevé, jamais corrigée."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import shutil
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from .. import config, nuage, verification
from ..nuage import ecrire_fichier
from . import lecteurs
from .lecteurs import chf, groupe_juste, jour, suit

COLONNES = ["numero", "parent", "date", "date_valeur", "libelle", "contrepartie", "iban", "reference", "montant",
            "solde", "id_banque", "source"]
COMPTE_VALIDE = re.compile(r"[A-Z0-9]{2,12}-[A-Z]{3}")


class CompteInconnu(Exception):
    """Le nom du fichier ne dit pas de quel compte il s'agit."""


class RelevesDifferents(Exception):
    """Le relevé contredit la liste officielle : rien n'a été importé."""


class ListeModifiee(Exception):
    """officiel.csv n'est plus celui que le programme a écrit."""


def dossier(compte: str, annee: int) -> Path:
    return config.DOSSIER_BANQUES / compte / str(annee)


def page(compte: str, annee: int) -> str:
    """Le nom de la page dans l'historique des vérifications."""
    return f"banques/{compte}/{annee}"


def comptes() -> dict[str, list[int]]:
    """{compte: années} pour lesquels une liste officielle existe."""
    trouves: dict[str, list[int]] = {}
    for f in sorted(config.DOSSIER_BANQUES.glob("*/*/officiel.csv")):
        if f.parent.name.isdigit():
            trouves.setdefault(f.parent.parent.name, []).append(int(f.parent.name))
    return trouves


# ---------------------------------------------------------------- fichiers

def _empreinte(contenu: bytes) -> str:
    return hashlib.sha256(contenu).hexdigest()


def _etat(compte: str, annee: int) -> dict:
    try:
        return json.loads((dossier(compte, annee) / "etat.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _charger(compte: str, annee: int) -> tuple[list[dict], bool]:
    """(lignes principales avec leurs détails, fichier intact)."""
    f = dossier(compte, annee) / "officiel.csv"
    if not f.exists():
        return [], True
    contenu = nuage.reessayer(f.read_bytes)
    intact = _etat(compte, annee).get("empreinte") == _empreinte(contenu)
    lignes: list[dict] = []
    for r in csv.DictReader(io.StringIO(contenu.decode("utf-8-sig", errors="replace")), delimiter=";"):
        x = {c: r.get(c) or "" for c in COLONNES}
        x["montant"], x["solde"] = lecteurs.lire_montant(x["montant"]), lecteurs.lire_montant(x["solde"])
        x["details"] = []
        if x["parent"] and lignes:
            lignes[-1]["details"].append(x)
        else:
            lignes.append(x)
    return lignes, intact


def _texte(lignes: list[dict]) -> bytes:
    flux = io.StringIO()
    w = csv.writer(flux, delimiter=";", lineterminator="\r\n")
    w.writerow(COLONNES)
    for x in a_plat(lignes):
        w.writerow([f"{x[c]:.2f}" if c in ("montant", "solde") and x[c] is not None else x[c] or "" for c in COLONNES])
    return flux.getvalue().encode("utf-8-sig")


def a_plat(lignes: list[dict]) -> list[dict]:
    return [y for x in lignes for y in (x, *x["details"])]


# ---------------------------------------------------------------- comparaison avec la liste existante

def _meme(a: dict, b: dict) -> bool:
    """La même transaction vue dans deux fichiers. Sans référence commune : montant et solde égaux, à un jour près
    (Revolut date en heure universelle dans son CSV et en heure locale ailleurs)."""
    if a["id_banque"] and b["id_banque"]:
        return a["id_banque"] == b["id_banque"]
    if a["montant"] != b["montant"]:
        return False
    if None in (a["solde"], b["solde"]):
        return a["date"] == b["date"] and lecteurs.normaliser(a["libelle"]) == lecteurs.normaliser(b["libelle"])
    ecart = abs(datetime.fromisoformat(a["date"]) - datetime.fromisoformat(b["date"]))
    return a["solde"] == b["solde"] and ecart <= timedelta(days=1)


def _decrire(x: dict) -> str:
    return f"{jour(x['date'])}, {x['libelle']}, montant {chf(x['montant'])}, solde {chf(x['solde'])}"


def _completer(a: dict, x: dict) -> bool:
    """Ajoute à une ligne connue ce qu'un relevé plus détaillé dit de plus : champ vide, texte coupé (« Dupo… ») ou plus court,
    détails absents. Date, montant, solde et numéro ne changent jamais. Rend vrai si la ligne a changé."""
    change = False
    for c in ("libelle", "contrepartie", "iban", "reference", "id_banque"):
        debut = lecteurs.normaliser(a[c].removesuffix("…"))
        nouveau = lecteurs.normaliser(x[c].removesuffix("…"))
        if len(nouveau) > len(debut) and nouveau.startswith(debut):
            a[c], change = x[c], True
    if not a["details"] and groupe_juste(x):
        a["details"] = [dict(d) for d in x["details"]]
        _numeroter_details(a)
        return True
    libres = list(x["details"])
    for d in a["details"]:
        memes = [e for e in libres if e["montant"] == d["montant"]]
        proche = next((e for e in memes if _debut_commun(d, e)), memes[0] if memes and not d["contrepartie"] else None)
        if proche is not None:
            libres.remove(proche)
            change |= _completer(d, proche)
    return change


def _debut_commun(d: dict, e: dict) -> bool:
    a, b = (lecteurs.normaliser(x["contrepartie"].removesuffix("…")) for x in (d, e))
    return bool(a and b) and (a.startswith(b) or b.startswith(a))


def _comparer(anciennes: list[dict], recues: list[dict]) -> tuple[list[dict], list[str], int]:
    """(lignes nouvelles, différences, nombre de lignes connues complétées). Une différence interdit l'ajout."""
    restantes, nouvelles, differences, completees = list(anciennes), [], [], 0
    for x in recues:
        i = next((i for i, a in enumerate(restantes) if _meme(a, x)), None)
        if i is None:
            nouvelles.append(x)
            continue
        a = restantes.pop(i)
        details = Counter(d["montant"] for d in a["details"]) == Counter(d["montant"] for d in x["details"])
        if a["montant"] != x["montant"] or (a["solde"] != x["solde"] and None not in (a["solde"], x["solde"])) \
                or (a["details"] and x["details"] and not details):
            differences.append(f"N° {a['numero']} officiel : {_decrire(a)}. Dans le nouveau relevé : {_decrire(x)}.")
        else:
            completees += _completer(a, x)
    if recues and anciennes:
        debut, fin = recues[0]["date"], recues[-1]["date"]
        differences += [f"N° {a['numero']} officiel absent du nouveau relevé : {_decrire(a)}."
                        for a in restantes if debut < a["date"] < fin]
        if not ruptures(anciennes):
            debut, fin = anciennes[0]["date"], anciennes[-1]["date"]
            differences += [f"Le nouveau relevé ajoute une ligne au milieu d'une liste déjà juste : {_decrire(x)}."
                            for x in nouvelles if debut < x["date"] < fin]
    return nouvelles, differences, completees


# ---------------------------------------------------------------- ordre

def _chemin_des_soldes(lignes: list[dict]) -> list[dict] | None:
    """Range les lignes d'un même jour pour que chaque solde découle du précédent (chemin eulérien), ou None."""
    if any(None in (x["montant"], x["solde"]) for x in lignes):
        return None
    centimes = lambda v: round(v * 100)
    departs: dict[int, list[dict]] = {}
    bilan: dict[int, int] = {}
    for x in reversed(lignes):
        avant, apres = centimes(x["solde"]) - centimes(x["montant"]), centimes(x["solde"])
        departs.setdefault(avant, []).append(x)
        bilan[avant] = bilan.get(avant, 0) + 1
        bilan[apres] = bilan.get(apres, 0) - 1
    debut = next((s for s, n in bilan.items() if n == 1), centimes(lignes[0]["solde"]) - centimes(lignes[0]["montant"]))
    pile, trajet = [(debut, None)], []
    while pile:
        solde, x = pile[-1]
        if departs.get(solde):
            suivante = departs[solde].pop()
            pile.append((centimes(suivante["solde"]), suivante))
        else:
            trajet.append(pile.pop()[1])
    trajet = [x for x in reversed(trajet) if x is not None]
    return trajet if len(trajet) == len(lignes) and all(suit(a, b) for a, b in zip(trajet, trajet[1:])) else None


def _ordonner(lignes: list[dict]) -> list[dict]:
    lignes = sorted(lignes, key=lambda x: x["date"])
    rangees: list[dict] = []
    for quand in dict.fromkeys(x["date"] for x in lignes):
        du_jour = [x for x in lignes if x["date"] == quand]
        if not all(suit(a, b) for a, b in zip(du_jour, du_jour[1:])):
            du_jour = _chemin_des_soldes(du_jour) or du_jour
        rangees += du_jour
    return rangees


def ruptures(lignes: list[dict]) -> list[dict]:
    """Les lignes principales dont le solde ne découle pas de la ligne précédente."""
    return [{"numero": b["numero"], "date": b["date"], "attendu": round(a["solde"] + b["montant"], 2), "trouve": b["solde"]}
            for a, b in zip(lignes, lignes[1:]) if not suit(a, b)]


# ---------------------------------------------------------------- ajout d'un relevé

def _numeroter_details(x: dict) -> None:
    for k, d in enumerate(x["details"], 1):
        d.update(numero=f"{x['numero']}.{k}", parent=x["numero"], source=x["source"], date=x["date"], date_valeur=x["date_valeur"],
                 id_banque=x["id_banque"])


def _ajouter(anciennes: list[dict], nouvelles: list[dict], source: str) -> list[dict]:
    dernier = max((int(x["numero"]) for x in anciennes), default=0)
    for n, x in enumerate(nouvelles, dernier + 1):
        x.update(numero=str(n), parent="", source=source)
        _numeroter_details(x)
    return _ordonner(anciennes + nouvelles)


def _par_annee(releve: lecteurs.Releve) -> dict[int, list[dict]]:
    annees: dict[int, list[dict]] = {}
    for x in releve.lignes:
        annees.setdefault(int(x["date"][:4]), []).append(x)
    return annees


def _enregistrer(compte: str, annee: int, lignes: list[dict], devise: str, imports: list[dict]) -> None:
    contenu = _texte(lignes)
    d = dossier(compte, annee)
    etat = {"compte": compte, "annee": annee, "devise": devise, "empreinte": _empreinte(contenu), "imports": imports}
    ecrire_fichier(d / "officiel.csv", contenu)
    ecrire_fichier(d / "etat.json", json.dumps(etat, ensure_ascii=False, indent=1).encode("utf-8"))


def _compte_final(releve: lecteurs.Releve, compte: str | None) -> str:
    final = releve.compte or (compte or "").strip().upper()
    if not COMPTE_VALIDE.fullmatch(final):
        raise CompteInconnu("Le nom du fichier ne dit pas de quel compte il s'agit. Écris-le sous la forme BCV-CHF.")
    if releve.devise and not final.endswith(f"-{releve.devise}"):
        raise CompteInconnu(f"Ce relevé est en {releve.devise} : il ne peut pas aller dans {final}.")
    return final


def _dans_un_mois_verrouille(compte: str, annee: int, nouvelles: list[dict]) -> list[str]:
    from . import releve   # relevé bancaire lit cette liste : l'import en tête ferait une boucle
    verrouilles = {m for m in {int(x["date"][5:7]) for x in nouvelles} if verification.etat(releve.page(compte, annee, m)).verrouillee}
    return [f"{releve.MOIS[int(x['date'][5:7]) - 1]} {annee} est verrouillé, et cette écriture n'y est pas : {_decrire(x)}."
            for x in nouvelles if int(x["date"][5:7]) in verrouilles]


def importer(chemin: Path, compte: str | None = None) -> list[dict]:
    """Ajoute un relevé. Rend un bilan par compte et par année : ajoutees, connues, completees, alertes, reparations.
    Si une seule ligne contredit une liste officielle, ou si une page à compléter est vérifiée, rien n'est écrit, pour aucun compte."""
    chemin = Path(chemin)
    contenu = nuage.reessayer(chemin.read_bytes)
    marque, maintenant = _empreinte(contenu), datetime.now()
    prevus, differences = [], []
    for releve in lecteurs.lire(chemin):
        nom = _compte_final(releve, compte)
        if not releve.lignes and releve.alertes:
            raise lecteurs.FormatInconnu(f"{nom} : aucune ligne lisible. {releve.alertes[0]}")
        for annee, recues in sorted(_par_annee(releve).items()):
            anciennes, intact = _charger(nom, annee)
            if not intact:
                raise ListeModifiee(f"{nom} {annee} : le relevé bancaire a été modifié en dehors de Reconsigliere. "
                                    "Refais-le depuis les fichiers gardés avant d'en ajouter un.")
            nouvelles, ecarts, completees = _comparer(anciennes, recues)
            ecarts += _dans_un_mois_verrouille(nom, annee, nouvelles)
            differences += [f"{nom} {annee}. {e}" for e in ecarts]
            prevus.append((nom, annee, releve, anciennes, nouvelles, len(recues) - len(nouvelles), completees))
    if differences:
        suite = f"\n… et {len(differences) - 8} autres différences." if len(differences) > 8 else ""
        raise RelevesDifferents("\n".join(differences[:8]) + suite)

    for nom, annee, _releve, _anciennes, nouvelles, _connues, completees in prevus:
        if nouvelles or completees:
            verification.exiger_modifiable(page(nom, annee), f"Ajout du relevé {chemin.name}", f"{nom} {annee}")

    bilans = []
    for nom, annee, releve, anciennes, nouvelles, connues, completees in prevus:
        if nouvelles or completees:
            copie = f"{maintenant:%Y%m%d-%H%M%S}_{marque[:8]}_{chemin.name}"
            cible = dossier(nom, annee) / "releves" / copie
            cible.parent.mkdir(parents=True, exist_ok=True)
            nuage.reessayer(lambda: shutil.copyfile(chemin, cible))
            imports = [*_etat(nom, annee).get("imports", []), _import(releve, chemin.name, copie, marque, maintenant)]
            _enregistrer(nom, annee, _ajouter(anciennes, nouvelles, chemin.name), releve.devise or nom[-3:], imports)
        bilans.append({"compte": nom, "annee": annee, "ajoutees": len(nouvelles), "connues": connues,
                       "completees": completees,
                       "alertes": releve.alertes, "reparations": releve.reparations})
    return bilans


def _import(releve: lecteurs.Releve, nom: str, copie: str, marque: str, le: datetime) -> dict:
    return {"le": le.isoformat(timespec="seconds"), "fichier": nom, "copie": copie, "empreinte": marque,
            "alertes": releve.alertes, "reparations": releve.reparations}


def refaire(compte: str, annee: int) -> None:
    """Récrit la liste officielle en rejouant les relevés gardés, dans l'ordre où ils ont été ajoutés : mêmes numéros.
    Permis sur une page vérifiée : c'est une réparation, et la page montre sa copie."""
    ordre = {x.get("copie"): i for i, x in enumerate(_etat(compte, annee).get("imports", []))}   # deux ajouts dans la même seconde
    copies = sorted((f for f in (dossier(compte, annee) / "releves").glob("*") if not f.name.startswith("~$")),
                    key=lambda f: (f.name[:15], ordre.get(f.name, len(ordre)), f.name))
    if not copies:
        raise ListeModifiee(f"{compte} {annee} : aucun fichier gardé, le relevé bancaire ne peut pas être refait.")
    lignes, imports, devise = [], [], compte[-3:]
    for f in copies:
        moment, _, nom = f.name.split("_", 2)
        for releve in lecteurs.lire(f):
            if (releve.compte or compte) != compte:
                continue
            nouvelles, _, _ = _comparer(lignes, _par_annee(releve).get(annee, []))
            lignes = _ajouter(lignes, nouvelles, nom)
            le = datetime.strptime(moment, "%Y%m%d-%H%M%S")
            imports.append(_import(releve, nom, f.name, _empreinte(nuage.reessayer(f.read_bytes)), le))
    _enregistrer(compte, annee, lignes, devise, imports)


# ---------------------------------------------------------------- lecture

def lire(compte: str, annee: int) -> dict:
    """La liste officielle avec ses totaux et ses contrôles. Les totaux ne comptent que les lignes principales."""
    lignes, intact = _charger(compte, annee)
    etat = _etat(compte, annee)
    soldes = [x["solde"] for x in lignes]
    premier, dernier = (lignes[0], lignes[-1]) if lignes else (None, None)
    initial = round(premier["solde"] - premier["montant"], 2) if lignes and soldes[0] is not None else None
    alertes = [a for i in etat.get("imports", []) for a in i["alertes"]]
    avant, _ = _charger(compte, annee - 1)
    if avant and initial is not None and avant[-1]["solde"] is not None and abs(avant[-1]["solde"] - initial) >= config.CENTIME:
        alertes.append(f"Le solde initial {chf(initial)} n'est pas le solde final {annee - 1} : {chf(avant[-1]['solde'])}.")
    if lignes and None in soldes:
        alertes.append("Certaines lignes n'ont pas de solde : la liste ne peut pas être contrôlée entièrement.")
    montants = [x["montant"] or 0 for x in lignes]
    return {"compte": compte, "annee": annee, "devise": etat.get("devise", compte[-3:]),
            "lignes": [{**x, "groupe": groupe_juste(x)} for x in a_plat(lignes)],
            "solde_initial": initial, "entrees": round(sum(m for m in montants if m > 0), 2),
            "sorties": round(sum(m for m in montants if m < 0), 2), "solde_final": dernier["solde"] if lignes else None,
            "ruptures": ruptures(lignes), "alertes": alertes, "intact": intact,
            "reparations": [r for i in etat.get("imports", []) for r in i["reparations"]],
            "imports": etat.get("imports", [])}
