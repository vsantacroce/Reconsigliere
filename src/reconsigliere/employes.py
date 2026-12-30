"""Données de l'employé : contrats, impôt à la source, famille et primes, et ce qu'il faut lui payer chaque mois.

Un fichier par employé, où chaque information a ses dates. Une page = un employé et une année : elle montre ce qui touche cette année, et
ce qui arrive après n'y change rien. La nouvelle année reprend donc d'elle-même ce qui est encore valable.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from . import config, copies, nuage, verification

ONGLET = "employes"
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
ABSENT, COMPLET, CHANGEMENT, A_VENIR = "absent", "complet", "changement", "à venir"
ETATS_CIVILS = ["célibataire", "marié(e)", "partenariat enregistré", "séparé(e)", "divorcé(e)", "veuf ou veuve"]
MONTANTS = {"salaire": "Salaire brut", "allocations": "Allocations enfants", "primes": "Primes"}


class FormatInconnu(Exception):
    """Le fichier de l'employé ou le PDF n'est pas lisible."""


class SaisieInvalide(Exception):
    """Une case ne contient pas ce qui est attendu."""


@dataclass(frozen=True)
class Colonne:
    champ: str
    titre: str
    genre: str              # date, mois, chf, taux, semaines ou texte
    vide: bool = False      # la case peut rester vide


@dataclass(frozen=True)
class Section:
    titre: str
    colonnes: tuple[Colonne, ...]
    un: str                 # « + Contrat ou modification »
    exclusives: bool = False   # deux lignes ne peuvent pas se chevaucher


_DEBUT, _FIN = Colonne("debut", "Du", "date"), Colonne("fin", "Au", "date", True)
SECTIONS = {
    "contrats": Section("Contrats et modifications", (
        Colonne("debut", "Début", "date"), Colonne("fin", "Fin", "date", True), Colonne("salaire", "Salaire annuel à 100 %", "chf"),
        Colonne("taux", "Taux, %", "taux"), Colonne("vacances", "Vacances, semaines par an", "semaines", True)), "Contrat ou modification", True),
    "impot": Section("Impôt à la source", (_DEBUT, _FIN, Colonne("raison", "Raison de la fin", "texte", True)), "Période d'impôt à la source", True),
    "etat_civil": Section("État civil", (Colonne("debut", "Depuis le", "date"), Colonne("etat", "État civil", "texte")), "État civil"),
    "enfants": Section("Enfants", (
        Colonne("nom", "Prénom", "texte"), Colonne("naissance", "Né(e) le", "date", True), Colonne("allocation", "Allocation par mois", "chf"),
        _DEBUT, _FIN), "Enfant"),
    "primes": Section("Primes", (Colonne("mois", "Mois payé", "mois"), Colonne("montant", "Montant brut", "chf"),
                                 Colonne("motif", "Motif", "texte", True)), "Prime"),
}


# ------------------------------------------------------------ noms et fichiers

def cle(nom: str) -> str:
    """La même clé pour « Élodie Durand », « elodie durand » et « Élodie Durand (inactif) »."""
    sans_accent = unicodedata.normalize("NFKD", re.sub(r"\(.*?\)", " ", nom)).encode("ascii", "ignore").decode()
    return "-".join(re.findall(r"[a-z0-9]+", sans_accent.lower()))


def page(employe: str, annee: int) -> str:
    """Le nom de la page dans l'historique des vérifications."""
    return f"{ONGLET}/{employe}/{annee}"


def titre(nom: str, annee: int) -> str:
    return f"{nom}, {annee}"


def chemin(employe: str) -> Path:
    return config.DOSSIER_EMPLOYES / f"{employe}.json"


def liste() -> list[str]:
    """Les clés de tous les employés."""
    d = config.DOSSIER_EMPLOYES
    return sorted(f.stem for f in d.glob("*.json") if not f.name.startswith("~$")) if d.is_dir() else []


def lire(employe: str) -> dict:
    """{nom, contrats, impot, etat_civil, enfants, primes, choix} : toutes les années. Les dates sont écrites AAAA-MM-JJ.
    `choix` : {« 2026-03 » : début du contrat que V a choisi pour ce mois}. Un fichier d'avant la version 0.26.0 n'a ni choix ni vacances."""
    f = chemin(employe)
    try:
        return _lue(brute(employe))
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise FormatInconnu(f"{f.name} est illisible : {e}. OneDrive n'a peut-être pas fini de copier.") from e


def brute(employe: str) -> dict:
    """La fiche telle qu'elle est écrite dans le fichier, pour la remettre à l'identique."""
    return json.loads(nuage.reessayer(lambda: nuage.lire_texte(chemin(employe))))


def _lue(lu: dict) -> dict:
    donnees = {"nom": str(lu["nom"]), **{s: [dict(x) for x in lu[s]] for s in SECTIONS}, "choix": dict(lu.get("choix") or {})}
    for x in donnees["contrats"]:
        x.setdefault("vacances", None)
    for s, section in SECTIONS.items():
        for ligne in donnees[s]:
            for c in section.colonnes:
                if ligne[c.champ] is None:
                    if not c.vide:
                        raise ValueError(f"{c.titre} manque")
                elif c.genre == "date":
                    date.fromisoformat(ligne[c.champ])
                elif c.genre in ("chf", "taux", "semaines"):
                    ligne[c.champ] = float(ligne[c.champ])
    for mois in donnees["choix"]:
        date.fromisoformat(f"{mois}-01")
    if not set(donnees["choix"].values()) <= {x["debut"] for x in donnees["contrats"]}:
        raise ValueError("un mois est rattaché à un contrat qui n'existe pas")
    return donnees


def _ecrire(employe: str, donnees: dict) -> None:
    nuage.ecrire_fichier(chemin(employe), json.dumps(donnees, ensure_ascii=False, indent=1).encode("utf-8"))


def creer(nom: str) -> str:
    """Ajoute un employé sans contrat. Rend sa clé."""
    nom = " ".join(nom.split())
    employe = cle(nom)
    if not employe:
        raise SaisieInvalide("Écris le nom de l'employé.")
    if chemin(employe).exists():
        raise SaisieInvalide(f"{nom} est déjà dans la liste.")
    _ecrire(employe, {"nom": nom, **{s: [] for s in SECTIONS}, "choix": {}})
    return employe


def retirer(employe: str) -> Path:
    """Sort l'employé de la liste ; son fichier est gardé dans « retires ». Refusé si une de ses années est vérifiée."""
    for p in verification.pages(f"{ONGLET}/{employe}"):
        verification.exiger_modifiable(p, "Retrait de l'employé", titre(employe, int(p.rsplit("/", 1)[1])))
    source, dossier = chemin(employe), config.DOSSIER_EMPLOYES / "retires"
    contenu, n = source.read_bytes(), 1
    while (cible := dossier / f"{employe}_{n}.json").exists():
        n += 1
    nuage.ecrire_fichier(cible, contenu)
    nuage.reessayer(source.unlink)
    return cible


# ------------------------------------------------------------ ce qu'une année montre

def _jour(texte: str | None) -> date | None:
    return date.fromisoformat(texte) if texte else None


def _touche(section: str, ligne: dict, annee: int, suivante: dict | None = None) -> bool:
    """La ligne concerne l'année. `suivante` : l'état civil qui remplace celui-ci."""
    if section == "primes":
        return ligne["mois"].startswith(f"{annee}-")
    fin = _jour(ligne.get("fin")) or (_jour(suivante["debut"]) - timedelta(days=1) if suivante else None)
    return _jour(ligne["debut"]) <= date(annee, 12, 31) and (fin is None or fin >= date(annee, 1, 1))


def _choisis(donnees: dict, annee: int) -> list[str | None]:
    """Pour chaque mois, le début du contrat choisi par V, ou None : le mois suit les dates des contrats. Un choix vaut aussi pour les mois
    suivants, d'une année à l'autre, jusqu'au prochain contrat ou jusqu'au départ."""
    contrats, choix, tenu = donnees["contrats"], donnees["choix"], None
    r: list[str | None] = []
    for a in range(min([annee, *(int(k[:4]) for k in choix)]), annee + 1):
        r = []
        for m in range(1, 13):
            mois = f"{a}-{m:02d}"
            present = any(_jours_du_mois(c, a, m) for c in contrats)
            if mois in choix:
                tenu = choix[mois]
            elif not present or any(c["debut"].startswith(mois) for c in contrats):
                tenu = None
            r.append(tenu)
    return r


def choix_de(donnees: dict, annee: int) -> dict[str, str]:
    """{« 3 » : début du contrat choisi pour mars} : les choix faits dans l'année, sans ceux qui en découlent."""
    return {str(int(k[5:])): d for k, d in donnees["choix"].items() if k.startswith(f"{annee}-")}


def _separer(donnees: dict, annee: int) -> tuple[dict, dict]:
    """(lignes qui touchent l'année, les autres), par section. Un contrat fini mais encore choisi pour un mois touche l'année."""
    dedans, dehors, choisis = {}, {}, _choisis(donnees, annee)
    for s in SECTIONS:
        lignes = donnees[s]
        choix = [s == "contrats" and x["debut"] in choisis or _touche(s, x, annee, lignes[i + 1] if s == "etat_civil" and i + 1 < len(lignes) else None) for i, x in enumerate(lignes)]
        dedans[s] = [x for x, oui in zip(lignes, choix) if oui]
        dehors[s] = [x for x, oui in zip(lignes, choix) if not oui]
    return dedans, dehors


def commence_apres(section: str, ligne: dict, annee: int) -> bool:
    """La ligne ne compte que pour une année suivante."""
    return ligne["mois" if section == "primes" else "debut"][:4] > str(annee)


def lignes_de(donnees: dict, annee: int) -> dict[str, list[dict]]:
    """Ce que l'on modifie sur la page de l'année, avec les vraies dates de fin : les lignes de l'année, puis celles des années suivantes."""
    dedans, dehors = _separer(donnees, annee)
    return {s: [*dedans[s], *(x for x in dehors[s] if commence_apres(s, x, annee))] for s in SECTIONS}


def present(donnees: dict, annee: int) -> bool:
    """L'employé a un contrat dans l'année."""
    return bool(_separer(donnees, annee)[0]["contrats"])


def avec_les_fins(contrats: list[dict], donnees: dict | None) -> list[dict]:
    """Les contrats d'une page vérifiée, avec la fin écrite dans le fichier quand la page n'en a pas (31 décembre ou plus tard)."""
    fins = {x["debut"]: x["fin"] for x in donnees["contrats"]} if donnees else {}
    return [{**x, "fin": x["fin"] or fins.get(x["debut"])} for x in contrats]


def _jours_du_mois(ligne: dict, annee: int, mois: int) -> int:
    """Combien de jours du mois la ligne couvre."""
    premier, dernier = date(annee, mois, 1), date(annee, mois, monthrange(annee, mois)[1])
    return max(0, (min(_jour(ligne["fin"]) or dernier, dernier) - max(_jour(ligne["debut"]), premier)).days + 1)


def _arrondi(x: float) -> float:
    return round(round(x / config.ARRONDI_SALAIRES) * config.ARRONDI_SALAIRES, 2)


def _somme(montants: list) -> float | None:
    return round(sum(montants), 2) if montants else None


def _vigueur(contrats: list[dict], choisis: list[str | None], annee: int) -> list[dict | None]:
    """Le contrat de chaque mois : {choisi, contrats : [{debut, fin, salaire, taux, vacances, jours}], vacances : jours du mois}, ou None.

    Sans choix de V, chaque contrat compte ses jours civils : un mois où le contrat change en a deux. Un contrat choisi par V compte seul,
    pour tous les jours sous contrat du mois, ou pour le mois entier s'il n'y en a aucun."""
    r: list[dict | None] = []
    for m, choisi in enumerate(choisis, 1):
        total = monthrange(annee, m)[1]
        jours = [(c, j) for c in contrats if (j := _jours_du_mois(c, annee, m))]
        if choisi:
            jours = [(next(c for c in contrats if c["debut"] == choisi), sum(j for _c, j in jours) or total)]
        parts = [{**{k: c.get(k) for k in ("debut", "fin", "salaire", "taux", "vacances")}, "jours": j} for c, j in jours]
        vacances = _vacances(parts, total)
        r.append({"choisi": bool(choisi), "vacances": None if vacances is None else round(vacances, 2), "contrats": parts} if parts else None)
    return r


def _vacances(contrats: list[dict], jours_du_mois: int) -> float | None:
    """Les jours de vacances d'un mois, sans arrondi. None s'il manque les semaines d'un contrat."""
    if any(c["vacances"] is None for c in contrats):
        return None
    return sum(c["vacances"] * config.JOURS_PAR_SEMAINE * c["taux"] / 100 / 12 * c["jours"] / jours_du_mois for c in contrats)


def vacances_de_l_annee(c: dict) -> float | None:
    """Les jours de vacances de l'année, arrondis une seule fois : additionner des mois arrondis donnerait 20.04 au lieu de 20."""
    mois = [_vacances(v["contrats"], monthrange(c["annee"], m)[1]) for m, v in enumerate(vigueur(c), 1) if v]
    return None if not mois or None in mois else round(sum(mois), 2)


def vigueur(c: dict) -> list[dict | None]:
    """Le contrat de chaque mois d'une page. Une page vérifiée avant la version 0.26.0 n'en a pas la liste : elle suit les dates."""
    return c["vigueur"] if "vigueur" in c else _vigueur(c["contrats"], [None] * 12, c["annee"])


def en_vigueur(mois: dict, champ: str) -> str:
    """Le texte d'un mois pour `champ` : « 80 », ou « 80 → 100 » quand deux contrats se partagent le mois.
    La page ne garde pas une fin au 31 décembre ou plus tard (voir `contenu`) : elle ne peut pas dire « sans fin »."""
    genre = next(c.genre for c in SECTIONS["contrats"].colonnes if c.champ == champ)
    textes = [en_texte(x[champ], genre) or ("pas avant le 31.12" if champ == "fin" else "") for x in mois["contrats"]]
    return " → ".join(dict.fromkeys(textes))


def _mois(vues: dict, vigueur: list[dict | None], annee: int) -> dict[str, list]:
    """Douze valeurs par rubrique. None : rien ce mois-là, ce qui n'est pas zéro."""
    r: dict[str, list] = {"salaire": [], "allocations": [], "primes": [], "soumis": []}
    for m, v in enumerate(vigueur, 1):
        jours = v["contrats"] if v else []
        r["salaire"].append(_somme([_arrondi(c["salaire"] * c["taux"] / 100 / 12 * c["jours"] / monthrange(annee, m)[1]) for c in jours]))
        r["allocations"].append(_somme([e["allocation"] for e in vues["enfants"] if jours and _jours_du_mois(e, annee, m)]))
        r["primes"].append(_somme([p["montant"] for p in vues["primes"] if p["mois"] == f"{annee}-{m:02d}"]))
        r["soumis"].append(any(_jours_du_mois(p, annee, m) for p in vues["impot"]))
    return r


def _fr(jour: str) -> str:
    return f"{date.fromisoformat(jour):%d.%m.%Y}"


def _changements(donnees: dict, annee: int) -> dict[str, str]:
    """{« 9 » : « dès le 01.09.2026 : taux 80 % → 100 % »} : ce qui rend un mois orange."""
    textes: dict[int, list[str]] = {}
    contrats = donnees["contrats"]
    for i, c in enumerate(contrats):
        debut, fin = date.fromisoformat(c["debut"]), _jour(c["fin"])
        avant = contrats[i - 1] if i else None
        suite = avant is not None and avant["fin"] is not None and date.fromisoformat(avant["fin"]) + timedelta(days=1) == debut
        if debut.year == annee:
            if suite:
                quoi = [f"salaire {avant['salaire']:.0f} → {c['salaire']:.0f}"] if avant["salaire"] != c["salaire"] else []
                quoi += [f"taux {avant['taux']:g} % → {c['taux']:g} %"] if avant["taux"] != c["taux"] else []
                textes.setdefault(debut.month, []).append(f"dès le {_fr(c['debut'])} : {', '.join(quoi) or 'nouveau contrat'}")
            elif avant is not None or debut.day != 1:
                textes.setdefault(debut.month, []).append(f"{'retour' if avant else 'arrivée'} le {_fr(c['debut'])}")
        apres = contrats[i + 1] if i + 1 < len(contrats) else None
        continue_ = apres is not None and fin is not None and date.fromisoformat(apres["debut"]) == fin + timedelta(days=1)
        if fin and fin.year == annee and not continue_ and (fin + timedelta(days=1)).month == fin.month:
            textes.setdefault(fin.month, []).append(f"départ le {_fr(c['fin'])}")
    for m, debut in choix_de(donnees, annee).items():
        textes.setdefault(int(m), []).append(f"contrat du {_fr(debut)} choisi par toi")
    return {str(m): " ; ".join(t) for m, t in sorted(textes.items())}


def contenu(employe: str, donnees: dict, annee: int) -> dict | None:
    """La page d'un employé pour une année, ou None s'il n'a pas de contrat cette année-là. Une fin au 31 décembre
    ou plus tard n'est pas montrée : une modification faite l'année suivante ne change pas une année déjà vérifiée."""
    vues = {s: [{**x, "fin": x["fin"] if x["fin"] and x["fin"] < f"{annee}-12-31" else None} if "fin" in x else dict(x) for x in lignes]
            for s, lignes in _separer(donnees, annee)[0].items()}
    for x in vues["impot"]:
        x["raison"] = x["raison"] if x["fin"] else None
    if not vues["contrats"]:
        return None
    alertes = [] if all(c.get("document") for c in vues["contrats"]) else ["Un contrat ou une modification n'a pas de PDF."]
    if not vues["etat_civil"]:
        alertes.append("L'état civil n'est pas indiqué.")
    if any(x["vacances"] is None for x in vues["contrats"]):
        alertes.append("Les semaines de vacances d'un contrat ne sont pas indiquées.")
    vigueur = _vigueur(vues["contrats"], _choisis(donnees, annee), annee)
    mois = _mois(vues, vigueur, annee)
    if any(p is not None and s is None for p, s in zip(mois["primes"], mois["salaire"])):
        alertes.append("Une prime est payée un mois sans contrat.")
    return {"employe": employe, "nom": donnees["nom"], "annee": annee, **vues, "mois": mois, "vigueur": vigueur,
            "changements": _changements(donnees, annee), "alertes": alertes}


def carres(c: dict | None, annee: int, aujourdhui: date | None = None) -> list[str]:
    """L'état de chacun des douze mois."""
    aujourdhui = aujourdhui or date.today()
    if c is None:
        return [ABSENT] * 12
    return [ABSENT if c["mois"]["salaire"][m] is None else CHANGEMENT if str(m + 1) in c["changements"]
            else A_VENIR if date(annee, m + 1, 1) > aujourdhui else COMPLET for m in range(12)]


# ------------------------------------------------------------ enregistrer

def en_texte(valeur, genre: str) -> str:
    """Une valeur du fichier telle qu'elle s'écrit dans une case."""
    if valeur is None:
        return ""
    if genre == "date":
        return _fr(valeur)
    if genre == "mois":
        return f"{valeur[5:]}.{valeur[:4]}"
    if genre in ("chf", "taux", "semaines"):
        return f"{valeur:.2f}" if round(valeur * 100) % 100 else f"{valeur:.0f}"
    return str(valeur)


def depuis_texte(texte: str, c: Colonne, ou: str):
    """L'inverse : « 16.3.2026 » → « 2026-03-16 », « 96'000 » → 96000.0. Case vide → None si c'est permis."""
    propre = " ".join(texte.split())
    if not propre:
        if c.vide:
            return None
        raise SaisieInvalide(f"{ou} : la case « {c.titre} » est vide.")
    if c.genre == "texte":
        return propre
    if c.genre == "date":
        if m := re.fullmatch(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", propre):
            try:
                return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
            except ValueError:
                pass
        raise SaisieInvalide(f"{ou} : « {propre} » n'est pas une date. Écris par exemple 16.03.2026.")
    if c.genre == "mois":
        m = re.fullmatch(r"(\d{1,2})[./](\d{4})", propre)
        if m and 1 <= int(m[1]) <= 12:
            return f"{m[2]}-{int(m[1]):02d}"
        raise SaisieInvalide(f"{ou} : « {propre} » n'est pas un mois. Écris par exemple 11.2026.")
    nombre = re.sub(r"[\s'’%]", "", propre).replace(",", ".")
    if not re.fullmatch(r"\d+(\.\d+)?", nombre):
        raise SaisieInvalide(f"{ou} : « {propre} » n'est pas un nombre positif.")
    valeur = float(nombre)
    if c.genre == "taux" and not 0 < valeur <= 100:
        raise SaisieInvalide(f"{ou} : le taux d'activité va de 1 à 100 %.")
    if c.genre == "semaines" and valeur > 52:  # valeur fixe : semaines d'une année
        raise SaisieInvalide(f"{ou} : les vacances sont en semaines par an, par exemple 4 ou 5.")
    return valeur


def _ranger(s: str, lignes: list[dict]) -> list[dict]:
    """Trie, ferme la ligne ouverte la veille de la suivante, et refuse les chevauchements."""
    section = SECTIONS[s]
    lignes = sorted((dict(x) for x in lignes), key=lambda x: x["mois"] if s == "primes" else x["debut"])
    for x in lignes:
        if x.get("fin") and x["fin"] < x["debut"]:
            raise SaisieInvalide(f"{section.titre} : la fin ({_fr(x['fin'])}) est avant le début ({_fr(x['debut'])}).")
    for x, suivante in zip(lignes, lignes[1:]) if section.exclusives else ():
        if x["debut"] == suivante["debut"]:
            raise SaisieInvalide(f"{section.titre} : deux lignes commencent le {_fr(x['debut'])}.")
        if x["fin"] is None:
            x["fin"] = (date.fromisoformat(suivante["debut"]) - timedelta(days=1)).isoformat()
        elif x["fin"] >= suivante["debut"]:
            raise SaisieInvalide(f"{section.titre} : la ligne du {_fr(x['debut'])} au {_fr(x['fin'])} chevauche celle qui commence le "
                                 f"{_fr(suivante['debut'])}.")
    return lignes


def _fusionner(avant: dict, annee: int, sections: dict) -> dict:
    """Les données de toutes les années, où `sections` remplace ce que montre la page de `annee` (voir `lignes_de`). Les lignes finies avant
    l'année restent. Une ligne peut avoir une date de n'importe quelle année. Sans « choix », ceux de l'année restent."""
    apres = {"nom": avant["nom"]}
    for s, dehors in _separer(avant, annee)[1].items():
        apres[s] = _ranger(s, [*(x for x in dehors if not commence_apres(s, x, annee)), *sections[s]])
    apres["choix"] = {k: d for k, d in avant["choix"].items() if "choix" not in sections or not k.startswith(f"{annee}-")}
    apres["choix"].update({f"{annee}-{int(m):02d}": d for m, d in sections.get("choix", {}).items()})
    apres["choix"] = dict(sorted(apres["choix"].items()))
    debuts = {x["debut"] for x in apres["contrats"]}
    if perdu := next((k for k, d in apres["choix"].items() if d not in debuts), None):
        raise SaisieInvalide(f"Le contrat du {_fr(apres['choix'][perdu])} est choisi pour le mois {en_texte(perdu, 'mois')}. "
                             "Choisis d'abord un autre contrat pour ce mois.")
    return apres


def essayer(donnees: dict, annee: int, sections: dict) -> dict | None:
    """La page telle qu'elle serait après « Enregistrer », sans rien écrire."""
    return contenu(cle(donnees["nom"]), _fusionner(donnees, annee, sections), annee)


def enregistrer(employe: str, annee: int, sections: dict) -> None:
    """Remplace ce que montre la page de l'année ; le reste ne bouge pas. Refusé si une année vérifiée changerait, celle-ci ou une autre.
    `sections` : les lignes de chaque section et, si V en a changé, « choix » (voir `choix_de`)."""
    avant = lire(employe)
    _remplacer(employe, avant, _fusionner(avant, annee, sections), f"Modification depuis la page {annee}")


def remettre(employe: str, avant: dict, apres: dict) -> None:
    """Annule une modification : remet `avant` (voir `brute`), seulement si l'employé est encore tel que la modification l'a laissé (`apres`)."""
    actuel = lire(employe)
    if actuel != apres:
        raise SaisieInvalide(f"{actuel['nom']} a encore changé depuis : annuler effacerait aussi ce changement.")
    _remplacer(employe, actuel, _lue(avant), "Annulation d'une modification", avant)


def _remplacer(employe: str, avant: dict, apres: dict, demande: str, brut: dict | None = None) -> None:
    """Écrit `apres`, ou `brut` si la forme d'origine est connue. Refusé si une année vérifiée changerait."""
    for p in verification.pages(f"{ONGLET}/{employe}"):
        a = int(p.rsplit("/", 1)[1])
        if contenu(employe, avant, a) != contenu(employe, apres, a):
            verification.exiger_modifiable(p, demande, titre(avant["nom"], a))
    _ecrire(employe, brut or apres)


# ------------------------------------------------------------ PDF du contrat

def garder_pdf(source: Path) -> dict:
    """Copie le PDF dans le programme, sous son empreinte. Rend de quoi l'attacher à un contrat."""
    lu = nuage.reessayer(lambda: Path(source).read_bytes())
    if b"%PDF" not in lu[:1024]:
        raise FormatInconnu(f"{Path(source).name} n'est pas un PDF.")
    empreinte = hashlib.sha256(lu).hexdigest()
    document = {"nom": Path(source).name, "fichier": f"{empreinte[:12]}.pdf", "empreinte": empreinte}
    cible = config.DOSSIER_EMPLOYES / "documents" / document["fichier"]
    if not cible.exists() or cible.read_bytes() != lu:
        nuage.ecrire_fichier(cible, lu)
    return document


def pdf(document: dict | None) -> tuple[Path | None, str]:
    """(chemin du PDF, problème). Un PDF modifié en dehors du programme est signalé et n'est pas montré."""
    if not document:
        return None, "Aucun PDF pour ce contrat. Clique sur « Choisir le PDF… »."
    f = config.DOSSIER_EMPLOYES / "documents" / document["fichier"]
    try:
        intact = hashlib.sha256(f.read_bytes()).hexdigest() == document["empreinte"]
    except OSError:
        return None, f"Le PDF « {document['nom']} » n'est plus dans le dossier. OneDrive n'a peut-être pas fini de copier."
    return (f, "") if intact else (None, f"Le PDF « {document['nom']} » a été modifié en dehors de Reconsigliere.")


# ------------------------------------------------------------ ce que les autres pages utilisent

def du_jour(annee: int) -> dict[str, dict]:
    """{employé : contenu actuel} de ceux qui ont un contrat cette année-là."""
    lus = {e: contenu(e, lire(e), annee) for e in liste()}
    return {e: c for e, c in lus.items() if c}


def verifiees(annee: int) -> dict[str, dict]:
    """{employé : contenu vérifié} pour les copies intactes : les seules données qui servent à calculer un salaire."""
    pages = [p for p in verification.pages(ONGLET) if p.endswith(f"/{annee}")]
    etats = {p.split("/")[1]: verification.etat(p) for p in pages}
    return {e: x.evenement["contenu"] for e, x in etats.items() if x.verifiee and x.intacte}


def dus(annee: int) -> dict[str, dict]:
    """La copie vérifiée de chaque employé, sinon ses données actuelles : de quoi comparer avant que tout soit vérifié."""
    return {**du_jour(annee), **verifiees(annee)}


def annees() -> list[int]:
    """De la première année d'un contrat à l'année en cours, avec les années vérifiées."""
    debuts = [int(c["debut"][:4]) for e in liste() for c in lire(e)["contrats"]]
    return sorted({*range(min(debuts, default=date.today().year), date.today().year + 1), *debuts,
                   *(int(p.rsplit("/", 1)[1]) for p in verification.pages(ONGLET))})


# ------------------------------------------------------------ comparaison et Excel


def tableaux(c: dict) -> list[dict]:
    trouves = []
    for s, section in SECTIONS.items():
        pdfs = [("PDF", "texte"), ("Empreinte du PDF", "texte")] if s == "contrats" else []
        lignes = []
        for x in c[s]:
            documents = [(x.get("document") or {}).get(k) for k in ("nom", "empreinte")] if pdfs else []
            lignes.append([en_texte(x.get(k.champ), k.genre) if k.genre != "chf" else x[k.champ] for k in section.colonnes] + documents)
        trouves.append(copies.tableau(section.titre, [(k.titre, "chf" if k.genre == "chf" else "texte") for k in section.colonnes] + pdfs, lignes))
    par_mois = [[MOIS[m], *(en_vigueur(v, k) for k in ("debut", "fin", "salaire", "taux")), v["vacances"], c["mois"]["salaire"][m],
                 "choisi par toi" if v["choisi"] else ""] for m, v in enumerate(vigueur(c)) if v]
    trouves.append(copies.tableau("Contrat en vigueur par mois", [
        ("Mois", "texte"), ("Début", "texte"), ("Fin", "texte"), ("Salaire annuel à 100 %", "texte"), ("Taux, %", "texte"),
        ("Vacances, jours", "chf"), ("Salaire du mois", "chf"), ("Choix", "texte")], par_mois))
    mois = [[t, *c["mois"][k], _somme([v for v in c["mois"][k] if v is not None])] for k, t in MONTANTS.items()]
    mois.append(["Soumis à l'impôt à la source", *("oui" if x else "non" for x in c["mois"]["soumis"]), None])
    return [*trouves, copies.tableau("À payer par mois", [("Rubrique", "texte"), *((m, "chf") for m in MOIS), ("Année", "chf")], mois)]


def valeurs(c: dict) -> dict:
    return copies.valeurs(tableaux(c))


def exporter(evenement: dict) -> Path:
    c = evenement["contenu"]
    return copies.exporter(page(c["employe"], c["annee"]), titre(c["nom"], c["annee"]), tableaux(c), evenement)
