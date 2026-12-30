"""Pages vérifiées : une copie figée à chaque vérification, et l'historique de la page. Un fichier par événement, jamais modifié.

Une page est un chemin : « impot_source/2026 », « banques/ZKB-CHF/2025 ». Son état vient de la dernière vérification ou révocation.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import config, nuage, presence

VERIFICATION, REVOCATION, REFUS = "verification", "revocation", "refus"
PAR_CLAUDE = "Claude, sur ordre de V"   # sans cette mention, c'est V qui a cliqué


class PageVerrouillee(Exception):
    """La page est vérifiée : il faut révoquer la vérification avant de la modifier."""


@dataclass
class Etat:
    evenement: dict | None = None                          # la vérification en cours, avec la copie de la page
    intacte: bool = True                                   # la copie est bien celle que le programme a écrite
    illisibles: list[str] = field(default_factory=list)    # événements pas encore lisibles : l'état n'est pas sûr

    @property
    def verifiee(self) -> bool:
        return self.evenement is not None

    @property
    def verrouillee(self) -> bool:
        return self.verifiee or bool(self.illisibles)


def _dossier(page: str) -> Path:
    return config.DOSSIER_VERIFICATIONS / page


def _empreinte(contenu) -> str:
    return hashlib.sha256(json.dumps(contenu, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def _noter(page: str, action: str, explication: str, **suite) -> None:
    maintenant = datetime.now().astimezone()
    evenement = {"page": page, "action": action, "le": maintenant.isoformat(), "pc": presence.nom_pc(),
                 "explication": explication.strip(), **suite}
    f = _dossier(page) / f"{maintenant:%Y%m%d-%H%M%S}_{action}_{uuid.uuid4().hex[:8]}.json"
    nuage.ecrire_fichier(f, json.dumps(evenement, ensure_ascii=False, indent=1).encode("utf-8"))


def journal(page: str) -> tuple[list[dict], list[str]]:
    """(événements du plus ancien au plus récent, fichiers pas encore lisibles)."""
    evenements, illisibles = [], []
    for f in sorted(_dossier(page).glob("*.json")):
        if f.name.startswith("~$"):
            continue
        try:
            lu = json.loads(nuage.lire_texte(f))
            lu["le"] = datetime.fromisoformat(lu["le"]).astimezone()
            if lu["action"] not in (VERIFICATION, REVOCATION, REFUS) or (lu["action"] == VERIFICATION and "contenu" not in lu):
                raise ValueError
            lu["explication"], lu["pc"] = str(lu.get("explication") or ""), str(lu.get("pc") or "")
            evenements.append(lu)
        except (OSError, ValueError, KeyError, TypeError):
            illisibles.append(f.name)
    return sorted(evenements, key=lambda x: x["le"]), illisibles


def est_intacte(evenement: dict) -> bool:
    return _empreinte(evenement["contenu"]) == evenement.get("empreinte")


def etat(page: str) -> Etat:
    evenements, illisibles = journal(page)
    dernier = next((x for x in reversed(evenements) if x["action"] != REFUS), None)
    en_cours = dernier if dernier and dernier["action"] == VERIFICATION else None
    return Etat(en_cours, en_cours is None or est_intacte(en_cours), [n for n in illisibles if f"_{REFUS}_" not in n])


def periodes(page: str) -> list[tuple[datetime, datetime | None]]:
    """[(vérifiée le, révoquée le ou None)] : ce qui est daté dans une de ces périodes est arrivé sur une page verrouillée."""
    trouvees: list[tuple[datetime, datetime | None]] = []
    for x in journal(page)[0]:
        ouverte = bool(trouvees) and trouvees[-1][1] is None
        if x["action"] == VERIFICATION and not ouverte:
            trouvees.append((x["le"], None))
        elif x["action"] == REVOCATION and ouverte:
            trouvees[-1] = (trouvees[-1][0], x["le"])
    return trouvees


def pages(onglet: str) -> list[str]:
    """Les pages d'un onglet qui ont un historique."""
    racine = config.DOSSIER_VERIFICATIONS
    return sorted({f.parent.relative_to(racine).as_posix() for f in (racine / onglet).rglob("*.json")})


def _raison(e: Etat) -> str:
    if e.verifiee:
        return (f"Cette page est vérifiée depuis le {e.evenement['le']:%d.%m.%Y à %H:%M}. "
                "Déverrouille la page dans la fenêtre avant de la modifier.")
    return ("L'historique de cette page n'est pas encore entièrement lisible : OneDrive n'a peut-être pas fini de copier. "
            "Réessaie dans un instant.")


_refus_notes = True


@contextmanager
def refus_ailleurs():
    """Pendant une demande de la télécommande : un refus va dans sa trace, rien n'est écrit dans l'historique des vérifications."""
    global _refus_notes
    _refus_notes = False
    try:
        yield
    finally:
        _refus_notes = True


_ordre: dict | None = None


@contextmanager
def sur_ordre(mots: str, le: datetime):
    """Pendant que Claude verrouille ce que V a demandé dans la discussion : l'historique le dit, avec la phrase de V et sa date."""
    global _ordre
    _ordre = {"mots": mots.strip(), "le": le.astimezone().isoformat()}
    try:
        yield
    finally:
        _ordre = None


def explication_de_l_ordre() -> str:
    """Vide quand c'est V qui clique."""
    if _ordre is None:
        return ""
    return f"Verrouillé par Claude, sur ordre de V du {datetime.fromisoformat(_ordre['le']):%d.%m.%Y à %H:%M} : « {_ordre['mots']} »"


def exiger_modifiable(page: str, demande: str, titre: str = "") -> None:
    """À appeler avant toute écriture. Le refus est noté dans le journal de la page. `titre` : la page, si le message ne suffit pas à la dire."""
    e = etat(page)
    if e.verrouillee:
        if _refus_notes:
            _noter(page, REFUS, demande)
        raise PageVerrouillee(f"{titre} : {_raison(e)}" if titre else _raison(e))


def verifier(page: str, contenu, commentaire: str = "") -> None:
    """Fige la page. `contenu` : ce que la personne a sous les yeux, sous une forme que JSON sait garder."""
    e = etat(page)
    if e.verrouillee:
        raise PageVerrouillee(_raison(e))
    suite = {"par": PAR_CLAUDE, "ordre": _ordre} if _ordre else {}
    _noter(page, VERIFICATION, " ".join(filter(None, [explication_de_l_ordre(), commentaire])), empreinte=_empreinte(contenu), contenu=contenu, **suite)


def revoquer(page: str) -> None:
    if not etat(page).verifiee:
        raise ValueError("Cette page n'est pas vérifiée.")
    _noter(page, REVOCATION, "")


def differences(avant: dict, apres: dict) -> list[tuple]:
    """[(libellé, avant, après)] pour deux pages mises à plat."""
    return [(cle, avant.get(cle), apres.get(cle)) for cle in dict.fromkeys([*avant, *apres]) if avant.get(cle) != apres.get(cle)]
