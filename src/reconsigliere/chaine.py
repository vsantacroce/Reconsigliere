"""La chaîne : l'état de chaque page d'une année, ce qu'il faut vérifier avant elle, et la place de chaque case dans l'image.

Les liens viennent des contrats (contrats.py), l'état vient des badges et des fichiers. Aucun tkinter ici.
"""

from __future__ import annotations

import re
import stat
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import config, verification
from .contrats import CONTRATS, EXTERIEUR, apres, avant, niveau

VERIFIEE, A_VERIFIER, ATTEND, A_REVOIR, VIDE, HORS = "vérifié", "à vérifier", "attend", "à revoir", "rien à vérifier", "extérieur"
# demandé par V le 30.12.2026 : les documents de départ montrés avec une page, même loin avant elle. Toujours des liens de contrats.py
DEPARTS = {"salaires/paye": ("ext/releves", "ext/fiches_odoo")}
SAUTS = 2   # nombre de colonnes de chaque côté de la page choisie


@dataclass
class Etat:
    statut: str
    detail: str = ""
    attend: list[str] = field(default_factory=list)   # titres des pages à vérifier avant


@dataclass
class Case:
    cle: str
    titre: str
    etat: Etat
    colonne: int
    ligne: float = 0.0
    note: str = ""   # ce que contient un document de départ


@dataclass
class Vue:
    cases: list[Case]
    liens: list[tuple[str, str]]


# ---------------------------------------------------------------- contenu du jour de chaque page

_lus: dict[tuple, tuple] = {}   # (dossier de travail, partie, année) → (état des fichiers, contenu) : relire Excel est lent


_vus: dict[Path, tuple] | None = None   # pendant un moment : ce que contient chaque dossier déjà parcouru


@contextmanager
def moment(vus: dict[Path, tuple] | None = None):
    """Le temps d'un affichage : chaque dossier n'est parcouru qu'une fois. Rien ne doit être écrit pendant ce temps, l'état serait ancien."""
    global _vus
    avant, _vus = _vus, _vus if _vus is not None else {} if vus is None else vus
    try:
        yield
    finally:
        _vus = avant


def _parcourir(dossier: Path) -> tuple:
    if _vus is not None and dossier in _vus:
        return _vus[dossier]
    trouves = []
    for f in [dossier] if dossier.is_file() else dossier.rglob("*"):
        s = f.stat()
        if stat.S_ISREG(s.st_mode) and not f.name.startswith("~$"):
            trouves.append((str(f), s.st_mtime_ns, s.st_size))
    if _vus is not None:
        _vus[dossier] = tuple(trouves)
    return tuple(trouves)


def _signature(dossiers: list[Path]) -> tuple:
    return date.today(), tuple(sorted(x for d in dossiers for x in _parcourir(d)))


def _relire(partie: str, annee: int | None, dossiers: list[Path], lire):
    cle, signature = (str(config.RACINE), partie, annee), _signature(dossiers)
    if cle not in _lus or _lus[cle][0] != signature:
        _lus[cle] = signature, lire()
    return _lus[cle][1]


def _tableaux(contenu: dict | None) -> dict | None:
    from . import copies
    return copies.valeurs(contenu["tableaux"]) if contenu else None


def _lire_salaires(annee: int) -> dict[str, dict | None]:
    from . import salaires
    from .salaires import copie
    return {f"salaires/{cle}": copie.valeurs(c) if copie.a_verifier(c) else None for cle, c in salaires.contenus(annee).items()}


def _lire_bruts(annee: int) -> dict[str, dict | None]:
    """Une page par employé. Une ligne vérifiée dont l'employé n'a plus de contrat reste, vide : elle est à revoir."""
    from .salaires import bruts, copie
    return {bruts.page(e, annee): copie.valeurs(c) if c else None for e, c in (dict.fromkeys(bruts.verifiees(annee)) | bruts.du_jour(annee)).items()}


def _lire_assurances(annee: int) -> dict[str, dict | None]:
    from . import assurances
    lus = {cle: assurances.a_verifier(assurances.lire(cle, annee)) for cle in assurances.ASSURANCES}
    return {assurances.page(cle, annee): assurances.valeurs(c) if c else None for cle, c in lus.items()}


def _lire_documents(annee: int) -> dict[str, dict | None]:
    from .importation import catalogue
    imports = catalogue.charger(config.RACINE)
    return {f"documents/{t}": _tableaux(catalogue.contenu_ensemble(imports, annee) if t == catalogue.ENSEMBLE
                                        else catalogue.contenu(imports, t, annee)) for t in (catalogue.ENSEMBLE, *catalogue.TABLES)}


def _lire_banques(annee: int) -> dict[str, dict | None]:
    from .banques import copie
    lus = {compte: copie.relire(compte, annee) for compte, annees in copie.comptes().items() if annee in annees}
    return {f"banques/{compte}/{annee}": copie.valeurs(c) if c else None for compte, c in lus.items()}


def _lire_releves(annee: int) -> dict[str, dict | None]:
    from .banques import releve
    return releve.pages(annee)


def _lire_employes(annee: int) -> dict[str, dict | None]:
    from . import employes
    return {employes.page(e, annee): employes.valeurs(c) for e, c in employes.du_jour(annee).items()}


def _lire_impot(annee: int) -> dict | None:
    from . import impot_source
    tableau = impot_source.contenu(annee)
    return impot_source.valeurs(tableau) if tableau else None


def _controle(annee: int) -> tuple[dict | None, list[str]]:
    """(valeurs de la page Contrôle canton, écarts entre les contrats et le canton)."""
    from . import controle_canton
    dossiers = [config.DOSSIER_IMPOT_SOURCE, config.DOSSIER_EMPLOYES, *(config.DOSSIER_VERIFICATIONS / v for v in ("employes", "impot_source"))]
    contenu = _relire("controle_canton", annee, dossiers, lambda: controle_canton.contenu(annee))
    return (_tableaux(contenu), controle_canton.ecarts(contenu)) if contenu else (None, [])


def _ecarts_controle(annee: int) -> list[str]:
    """Un fichier illisible ne donne pas d'écart : sa page le dit déjà."""
    from . import employes, impot_source
    try:
        return _controle(annee)[1]
    except (impot_source.FormatInconnu, impot_source.FichierOuvert, employes.FormatInconnu, OSError):
        return []


def _lire_societe(cle: str, annee: int | None) -> dict | None:
    from . import onglets_societe
    return _tableaux(onglets_societe.contenu_brevets() if cle == "brevets" else onglets_societe.contenu_liste(cle, annee))


def pages_du_jour(cle: str, annee: int | None) -> dict[str, dict | None]:
    """{nom de la page dans l'historique : valeurs du jour, ou None si elle est vide}.

    Banques a une page par compte, Assurances une par assurance, Données de l'employé une par employé."""
    c, r = CONTRATS[cle], config.RACINE / "entrees"
    if "{annee}" in c.page and annee is None:
        return {}
    if cle == "salaires/assurances":
        return _relire(cle, annee, [config.DOSSIER_ASSURANCES], lambda: _lire_assurances(annee))
    if cle == "salaires/employes":
        dossiers = [config.DOSSIER_EMPLOYES, *(config.DOSSIER_VERIFICATIONS / v for v in ("employes", "salaires/employes"))]
        return _relire(cle, annee, dossiers, lambda: _lire_bruts(annee))
    if c.groupe == "salaires":   # une vérification d'une page avant elle change aussi les chiffres
        dossiers = [r / "08_salaires", r / "09_banques", config.DOSSIER_ASSURANCES, config.DOSSIER_EMPLOYES, config.DOSSIER_IMPOT_SOURCE, config.DOSSIER_FICHES_ODOO,
                    *(config.DOSSIER_VERIFICATIONS / v for v in ("assurances", "employes", "banques", "impot_source", "salaires/employes"))]
        contenu = _relire("salaires", annee, dossiers, lambda: _lire_salaires(annee))[cle]
    elif c.groupe == "documents":
        contenu = _relire("documents", annee, [r / "06_societe" / "imports"], lambda: _lire_documents(annee))[cle]
    elif cle == "releve_bancaire":
        return _relire(cle, annee, [r / "09_banques", config.DOSSIER_VERIFICATIONS / cle], lambda: _lire_releves(annee))
    elif cle == "banques":
        return _relire(cle, annee, [r / "09_banques", config.DOSSIER_VERIFICATIONS / cle], lambda: _lire_banques(annee))
    elif cle == "impot_source":
        return {c.page.format(annee=annee): _relire(cle, annee, [config.DOSSIER_IMPOT_SOURCE], lambda: _lire_impot(annee))}
    elif cle == "controle_canton":
        contenu = _controle(annee)[0]
    elif cle == "employes":
        return _relire(cle, annee, [config.DOSSIER_EMPLOYES], lambda: _lire_employes(annee))
    elif cle == "reconciliation":
        from . import resultats
        contenu = _tableaux(resultats.lire())
    elif cle == "apprentissage":
        from . import apprentissage
        contenu = _relire(cle, None, [apprentissage.fichier_sortie()], lambda: _tableaux(apprentissage.contenu()))
    else:
        contenu = _relire(cle, annee, [r / "06_societe"], lambda: _lire_societe(cle, annee))
    return {c.page.format(annee=annee): contenu}


def contenu_depart(cle: str, annee: int | None) -> str:
    """Ce que contient un document de départ : « 116 fiches, Fiches_2026.xlsx » ou « 117 versements aux employés ». Vide sans données."""
    if annee is None:
        return ""
    try:
        if cle == "ext/fiches_odoo":
            from .salaires import fiches_odoo
            lues = fiches_odoo.lire(annee)[0]
            n = sum(len(mois) for douze in lues.values() for mois in douze)
            return f"{n} fiche{'s' if n > 1 else ''}, {fiches_odoo.source(annee, lues)}" if n else ""
        if not any(v for v in pages_du_jour("releve_bancaire", annee).values()):
            return ""
        page = pages_du_jour("salaires/paye", annee)[f"salaires/paye/{annee}"]
        n = sum(int(v) for k, v in (page or {}).items() if k.endswith(", Versements") and str(v).isdigit())
        from .banques.etiquettes import HORS_TRAVAIL
        hors = sum(k.startswith("Versements, ") and HORS_TRAVAIL in k for k in page or {})
        return f"{n - hors} versement{'s' if n - hors > 1 else ''}" + (f", {hors} non classé{'s' if hors > 1 else ''}" if hors else " aux employés")
    except Exception as e:  # noqa: BLE001 - fichier ouvert ou abîmé : la chaîne reste lisible et le dit
        return f"lecture impossible : {e}"


# ---------------------------------------------------------------- état d'une page

def _annees_utilisees(cle: str, annee: int | None, decalages: tuple[int, ...]) -> list[int]:
    """Les années d'une source annuelle dont la page a besoin. L'année suivante est montrée, mais elle ne bloque pas."""
    if annee is not None:
        return [annee + d for d in decalages if d <= 0]
    from . import exercices, resultats
    if cle != "reconciliation":
        courant = exercices.exercice_courant()
        return [courant] if courant else []
    lu = resultats.lire()
    lignes = lu["tableaux"][0]["lignes"] if lu else []
    i = next((i for i, (t, _g) in enumerate(lu["tableaux"][0]["colonnes"]) if t == "date"), None) if lu else None
    jours = {_jour(l[i]) for l in lignes} - {None} if i is not None else set()
    return sorted({a for j in jours if (a := exercices.exercice_pour(j))})


def _jour(v) -> date | None:
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", str(v.get("$date") if isinstance(v, dict) else v))
    return date(*map(int, m.groups())) if m else None


class Chaine:
    """Les états d'un moment : chaque page n'est lue qu'une fois."""

    def __init__(self) -> None:
        self._etats: dict[tuple[str, int | None], Etat] = {}
        self._avant: dict[tuple[str, int | None, str], list[str]] = {}
        self._pages: dict[tuple[str, int | None], dict[str, Etat]] = {}     # {nom : état} de chaque page d'une case
        self._details: dict[tuple[str, int | None], dict[str, Etat]] = {}   # {titre : état} de chaque page d'une case

    def a_verifier_avant(self, cle: str, annee: int | None, nom: str = "") -> list[str]:
        """Les pages, avant celle-ci, sur lesquelles on ne peut pas s'appuyer. `nom` : une seule page d'une case qui en a plusieurs. Un employé
        n'attend alors que ses propres contrats, pas ceux des autres."""
        if (cle, annee, nom) not in self._avant:
            manquent = []
            for e in CONTRATS[cle].entrees:
                source = CONTRATS[e.de]
                if source.genre == EXTERIEUR or e.comparaison or e.sans_cadenas:
                    continue
                for a in _annees_utilisees(cle, annee, e.annees) if "{annee}" in source.page else [None]:
                    self.etat(e.de, a)
                    a_lui = _meme_detail(source.page, CONTRATS[cle].page, nom, a)
                    siennes = {_titre_detail(n): x for n, x in self._pages.get((e.de, a), {}).items() if a_lui and _est_a_lui(e.de, n, a_lui)}
                    details = siennes or self._details[e.de, a if "{annee}" in source.page else None]
                    for titre, etat in details.items():
                        if etat.statut == VERIFIEE or etat.statut == VIDE and not (e.obligatoire and a == annee):
                            continue
                        ou = titre + (f" {a}" if a is not None and a != annee else "")
                        manquent.append(f"{ou} ({etat.detail})" if etat.statut == A_REVOIR else ou)
            if cle in ("controle_canton", "salaires/calcul"):   # le calcul réunit l'impôt et les contrats : ils doivent dire la même chose
                manquent += _ecarts_controle(annee)
            self._avant[cle, annee, nom] = list(dict.fromkeys(manquent))
        return self._avant[cle, annee, nom]

    def etat(self, cle: str, annee: int | None) -> Etat:
        if "{annee}" not in CONTRATS[cle].page and CONTRATS[cle].genre != EXTERIEUR:
            annee = None
        if (cle, annee) not in self._etats:
            etat = self._exterieur(cle, annee) if CONTRATS[cle].genre == EXTERIEUR else self._page(cle, annee)
            self._etats[cle, annee] = etat
            self._details.setdefault((cle, annee), {CONTRATS[cle].titre: etat})
        return self._etats[cle, annee]

    def etat_page(self, nom: str) -> Etat:
        """L'état d'une page par son nom dans l'historique : une seule assurance, un seul compte, un seul employé."""
        cle, annee = contrat_de(nom)
        if cle == "impot_source" and (mois := _mois_impot(nom)):
            return self._mois_de_l_impot(annee, nom, mois)
        if "{detail}" not in CONTRATS[cle].page:
            return self.etat(cle, annee)
        try:
            if _mois_lpp(nom):
                from . import lpp
                return self._une(cle, annee, nom, lpp.du_fichier(annee, nom))
            return self._une(cle, annee, nom, pages_du_jour(cle, annee).get(nom))
        except Exception as e:  # noqa: BLE001 - fichier ouvert ou abîmé : la page n'est pas sûre, donc pas verte
            return Etat(A_REVOIR, f"lecture impossible : {e}")

    def _mois_de_l_impot(self, annee: int, nom: str, mois: int) -> Etat:
        """Un seul mois de l'impôt à la source, comparé au tableau du jour."""
        from . import impot_source
        try:
            lues = pages_du_jour("impot_source", annee)[impot_source.page(annee)]
            return self._une("impot_source", annee, nom, None if lues is None else impot_source.extraire_mois(lues, mois))
        except Exception as e:  # noqa: BLE001 - fichier ouvert ou abîmé : le mois n'est pas sûr, donc pas vert
            return Etat(A_REVOIR, f"lecture impossible : {e}")

    def _exterieur(self, cle: str, annee: int | None) -> Etat:
        """Un document extérieur est vérifié quand toutes les pages qui le lisent le sont."""
        if annee is not None and cle in DEPARTS["salaires/paye"] and not contenu_depart(cle, annee):
            return Etat(VIDE)
        etats = [e for c in apres(cle) if (e := self.etat(c, annee)).statut != VIDE]
        return Etat(VERIFIEE if etats and all(e.statut == VERIFIEE for e in etats) else HORS)

    def _page(self, cle: str, annee: int | None) -> Etat:
        if cle == "annee":
            return self._annee(annee)
        if cle in ("plan", "partenaires") and self._annee_validee(annee):
            return Etat(VERIFIEE, "avec l'année comptable")
        try:
            lues = {nom: self._une(cle, annee, nom, valeurs) for nom, valeurs in pages_du_jour(cle, annee).items()}
        except Exception as e:  # noqa: BLE001 - fichier ouvert ou abîmé : la chaîne reste lisible et le dit
            return Etat(A_REVOIR, f"lecture impossible : {e}")
        if "{detail}" not in CONTRATS[cle].page:
            return next(iter(lues.values()), Etat(VIDE))
        etats, self._pages[cle, annee] = list(lues.values()), lues
        if all(e.statut == VIDE for e in etats):
            return Etat(VIDE)
        verts = sum(e.statut == VERIFIEE for e in etats)
        if verts:   # une partie est faite : nommer celles qui restent
            self._details[cle, annee] = {_titre_detail(nom): e for nom, e in lues.items()}
        reste = {e.statut for e in etats} - {VERIFIEE}
        statut = VERIFIEE if not reste else A_REVOIR if A_REVOIR in reste else ATTEND if reste == {ATTEND} else A_VERIFIER
        attend = list(dict.fromkeys(a for e in etats for a in e.attend)) if statut == ATTEND else []
        return Etat(statut, f"{verts} page(s) vérifiée(s) sur {len(etats)}", attend)

    def _une(self, cle: str, annee: int | None, nom: str, valeurs: dict | None) -> Etat:
        e = verification.etat(nom)
        if not e.verifiee:
            if e.illisibles:
                return Etat(A_REVOIR, "historique pas encore lisible")
            if nom == f"impot_source/{annee}":   # elle peut aussi être vérifiée mois par mois
                from . import impot_source
                faits, change = impot_source.avancement(annee, valeurs)
                if change or faits == len(impot_source.MOIS):
                    return Etat(A_REVOIR, "un mois verrouillé a changé depuis") if change else Etat(VERIFIEE)
            if valeurs is None:
                return Etat(VIDE)
            if nom == f"assurances/lpp/{annee}":   # elle peut aussi être vérifiée mois par mois, employé par employé
                from . import lpp
                faits, total, change = lpp.avancement(annee)
                if change or faits == total:
                    return Etat(A_REVOIR, "un mois verrouillé a changé depuis") if change else Etat(VERIFIEE)
            attend = self.a_verifier_avant(cle, annee, _seule(cle, nom))
            return Etat(ATTEND, attend=attend) if attend else Etat(A_VERIFIER)
        if not e.intacte:
            return Etat(A_REVOIR, "sa copie vérifiée a été modifiée")
        if valeurs is None:
            return Etat(A_REVOIR, "son fichier n'est plus là")
        attend = self.a_verifier_avant(cle, annee, _seule(cle, nom))
        if _valeurs_verifiees(cle, e.evenement["contenu"]) != valeurs:
            return Etat(A_REVOIR, "ses chiffres ont changé depuis", attend)
        return Etat(A_REVOIR, "une page avant elle n'est plus vérifiée", attend) if attend else Etat(VERIFIEE)

    @staticmethod
    def _annee_validee(annee: int | None) -> bool:
        from . import exercices
        return annee is not None and exercices.est_valide(annee) and not exercices.verifier(annee)

    def _annee(self, annee: int | None) -> Etat:
        from . import exercices
        if annee is None or not exercices.fichier_referentiel(annee).exists():
            return Etat(VIDE)
        if exercices.est_valide(annee):
            return Etat(VERIFIEE) if self._annee_validee(annee) else Etat(A_REVOIR, "son fichier a changé depuis")
        attend = self.a_verifier_avant("annee", annee)
        return Etat(ATTEND, attend=attend) if attend else Etat(A_VERIFIER)


def _mois_lpp(nom: str) -> bool:
    """Un seul mois d'un employé de la LPP, et non l'année entière."""
    from . import lpp
    return nom.startswith(f"assurances/{lpp.PREFIXE}")


def _mois_impot(nom: str) -> int | None:
    """Le mois, si c'est un seul mois de l'impôt à la source et non l'année entière."""
    from . import impot_source
    return impot_source.mois_de(nom)


def _seule(cle: str, nom: str) -> str:
    """Le nom de la page si sa case en a plusieurs, sinon rien."""
    return nom if "{detail}" in CONTRATS[cle].page else ""


def _meme_detail(source: str, page: str, nom: str, annee: int | None) -> str:
    """La page de la source pour le même employé : « salaires/employes/x/2025 » → « employes/x/2025 ». Rien si l'une des deux n'est pas par élément."""
    if not nom or "{detail}" not in source:
        return ""
    return source.format(detail=nom.split("/")[page.split("/").index("{detail}")], annee=annee)


def _est_a_lui(cle: str, nom: str, a_lui: str) -> bool:
    """La page demandée, ou un des mois du même compte : « releve_bancaire/COMPTE_03/2025 » pour « releve_bancaire/COMPTE/2025 »."""
    if cle != "releve_bancaire":
        return nom == a_lui
    onglet, detail, annee = nom.split("/")
    return f"{onglet}/{detail.rpartition('_')[0]}/{annee}" == a_lui


def _titre_detail(nom: str) -> str:
    """« assurances/laa/2025 » → « Accidents (LAA) (Assurances) » ; « banques/COMPTE/2025 » → « Banques : Travail COMPTE »."""
    onglet, detail, _annee = nom.rsplit("/", 2)  # valeur fixe : le détail et l'année sont à la fin
    if onglet == "assurances":
        from . import assurances
        return f"{assurances.ASSURANCES[detail].titre} (Assurances)"
    if onglet in ("employes", "salaires/employes"):
        from . import employes
        nom_employe = employes.lire(detail)["nom"] if employes.chemin(detail).exists() else detail
        return f"{nom_employe} ({CONTRATS[onglet].titre})"
    if onglet == "releve_bancaire":
        from .banques import releve
        return f"{CONTRATS[onglet].titre} {releve.nom_mois(nom)}"
    return f"{CONTRATS[onglet].titre} {detail}"


def _valeurs_verifiees(cle: str, contenu: dict) -> dict:
    if cle == "salaires/assurances":
        from . import assurances, lpp
        return lpp.valeurs(contenu) if "mois" in contenu else assurances.valeurs(contenu)
    if cle.startswith("salaires/"):
        from .salaires import copie
        return copie.valeurs(contenu)
    if cle == "releve_bancaire":
        from .banques import releve
        return releve.valeurs(contenu)
    if cle == "banques":
        from .banques import copie
        return copie.valeurs(contenu)
    if cle == "employes":
        from . import employes
        return employes.valeurs(contenu)
    if cle == "impot_source":
        from . import impot_source
        return impot_source.valeurs_du_mois(contenu) if "mois" in contenu else impot_source.valeurs(contenu)
    return _tableaux(contenu)


def contrat_de(page: str) -> tuple[str, int | None]:
    """« salaires/calcul/2025 » → (« salaires/calcul », 2025)."""
    for c in CONTRATS.values():
        motif = re.escape(c.page).replace(r"\{annee\}", r"(?P<annee>\d{4})").replace(r"\{detail\}", "[^/]+")
        if c.page and (m := re.fullmatch(motif, page)):
            return c.cle, int(m["annee"]) if "annee" in m.groupdict() else None
    if _mois_impot(page):
        return "impot_source", int(page.rsplit("/", 1)[1])
    raise KeyError(f"La page « {page} » n'a pas de contrat.")


def a_verifier_avant(page: str) -> list[str]:
    """Pour le badge : les pages à vérifier avant celle-ci."""
    cle, annee = contrat_de(page)
    return Chaine().a_verifier_avant(cle, annee, _seule(cle, page))


# ---------------------------------------------------------------- l'image

def _ranger(colonnes: dict[int, list[str]], liens: list[tuple[str, str]]) -> dict[str, float]:
    """La hauteur de chaque case : près de ses voisines, pour que les traits se croisent peu. Les colonnes sont centrées."""
    ordre = {c: list(cles) for c, cles in colonnes.items()}
    lignes: dict[str, float] = {}

    def placer(c: int) -> None:
        for i, cle in enumerate(ordre[c]):
            lignes[cle] = i - (len(ordre[c]) - 1) / 2

    for c in ordre:
        placer(c)
    voisines = {cle: [b if a == cle else a for a, b in liens if cle in (a, b)] for cle in lignes}
    for passage in range(8):
        for c in sorted(ordre, reverse=passage % 2 == 1):
            ordre[c].sort(key=lambda cle: sum(lignes[v] for v in voisines[cle]) / len(voisines[cle]) if voisines[cle] else lignes[cle])
            placer(c)
    haut = min(lignes.values(), default=0)
    return {cle: l - haut for cle, l in lignes.items()}


def _composer(colonnes: dict[int, list[str]], annee: int | None, notes: dict[str, str] = {}) -> Vue:  # noqa: B006 - jamais modifié
    place = {cle: c for c, cles in colonnes.items() for cle in cles}
    liens = [(s, p) for p in place for s in avant(p) if s in place and place[s] < place[p]]
    chaine, lignes = Chaine(), _ranger(colonnes, liens)
    return Vue([Case(cle, CONTRATS[cle].titre, chaine.etat(cle, annee), c, lignes[cle], notes.get(cle, "")) for cle, c in place.items()], liens)


def vue(cle: str, annee: int | None) -> Vue:
    """La chaîne centrée sur une page : colonne 0 au milieu, ce qui entre à gauche, là où ça va à droite."""
    colonnes, vues = {0: [cle]}, {cle}
    for sens, voisines in ((-1, avant), (1, apres)):
        for saut in range(1, SAUTS + 1):
            suivantes = [v for c in colonnes.get(sens * (saut - 1), []) for v in voisines(c)]
            suivantes = [v for v in dict.fromkeys(suivantes) if v not in vues]
            if suivantes:
                colonnes[sens * saut] = suivantes
                vues |= set(suivantes)
    for d in DEPARTS.get(cle, ()):   # une colonne avant la page qui le lit
        if d not in vues:
            colonnes.setdefault(min(n for n, cles in colonnes.items() if set(cles) & set(apres(d))) - 1, []).append(d)
    v = _composer(dict(sorted(colonnes.items())), annee, {d: contenu_depart(d, annee) for d in (*DEPARTS.get(cle, ()), *(d for siens in DEPARTS.values() for d in siens if d == cle))})
    place = {c.cle: c.colonne for c in v.cases}   # un lien qui saute par-dessus la page du milieu ne la concerne pas
    return Vue(v.cases, [(s, p) for s, p in v.liens if place[s] >= 0 or place[p] <= 0])


def etapes(cle: str) -> list[list[str]]:
    """Les pages de la ligne du bas, étape par étape : tout ce qui mène à cette page, elle-même, puis celles qui l'utilisent directement.
    Les documents extérieurs n'y sont pas, sauf ceux de DEPARTS."""
    vues, reste = {cle}, [cle]
    while reste:
        nouvelles = [s for s in avant(reste.pop()) if s not in vues and CONTRATS[s].genre != EXTERIEUR]
        vues |= set(nouvelles)
        reste += nouvelles
    rangs: dict[int, list[str]] = {}
    for c in CONTRATS:
        if c in vues:
            rangs.setdefault(niveau(c), []).append(c)
    for d in DEPARTS.get(cle, ()):
        rangs.setdefault(min(niveau(p) for p in apres(d) if p in vues) - 1, []).append(d)
    suite = [c for c in apres(cle) if c not in vues]
    return [*(rangs[n] for n in sorted(rangs)), *([suite] if suite else [])]


def vue_complete(annee: int | None) -> Vue:
    """Toutes les pages, de l'extérieur jusqu'aux résultats. Une source extérieure est placée juste avant la page qui la lit."""
    colonnes: dict[int, list[str]] = {}
    for cle, c in CONTRATS.items():
        rang = min((niveau(p) for p in apres(cle)), default=1) - 1 if c.genre == EXTERIEUR else niveau(cle)
        colonnes.setdefault(rang, []).append(cle)
    return _composer(dict(sorted(colonnes.items())), annee)


def annees() -> list[int]:
    """Les années qui ont des données dans au moins un onglet."""
    from . import employes, exercices, impot_source, salaires
    from .banques import copie
    from .importation import catalogue
    trouvees: set[int] = set()
    for lire in (salaires.exercices_disponibles, impot_source.annees, lambda: employes.annees() if employes.liste() else [],
                 exercices.lister, catalogue.exercices_verifies,
                 lambda: [a for x in copie.comptes().values() for a in x], lambda: catalogue.exercices(catalogue.charger(config.RACINE))):
        try:
            trouvees |= set(lire())
        except Exception:  # noqa: BLE001 - un onglet illisible ne cache pas les autres années
            continue
    return sorted(trouvees)
