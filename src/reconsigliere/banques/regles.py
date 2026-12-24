"""Propositions sans IA : ce qui a déjà été validé pour le même IBAN, puis pour le même nom ou libellé."""

from __future__ import annotations

import re

from .. import verification
from . import journal, officiel, travail
from .lecteurs import normaliser

_APPRIS = ("partenaire", "categorie", "sous_categorie")


def _cles(l: dict) -> list[str]:
    """Du plus sûr au moins sûr. Les chiffres du libellé (numéros, dates) changent à chaque paiement."""
    nom = " ".join(re.sub(r"\d+", " ", normaliser(l["contrepartie"] or l["libelle"])).split())
    return [c for c in (f"iban {l['iban'].replace(' ', '')}" if l["iban"] else "", f"nom {nom}" if nom else "") if c]


def _connues() -> dict[tuple[str, str], set[str]]:
    """{(clé, champ): valeurs validées}, tous comptes et toutes années."""
    vues: dict[tuple[str, str], set[str]] = {}
    for compte, annees in officiel.comptes().items():
        for annee in annees:
            for l in travail.construire(compte, annee)["lignes"]:
                for champ in _APPRIS:
                    if l["etats"][champ] == travail.VALIDE:
                        for cle in _cles(l):
                            vues.setdefault((cle, champ), set()).add(l[champ])
    return vues


def proposer(compte: str, annee: int) -> int:
    """Dépose un lot de propositions pour les champs jamais touchés. Rend leur nombre.
    Rien n'est proposé si le même nom a reçu deux valeurs différentes, ni sur une page vérifiée."""
    if verification.etat(officiel.page(compte, annee)).verrouillee:
        return 0
    vue, connues = travail.construire(compte, annee), _connues()
    touches = {(h["numero"], h["champ"]) for h in vue["historique"] if h["resultat"] == "appliqué"}
    changements = []
    for l in vue["lignes"]:
        if not l["compte"]:
            continue
        for champ in _APPRIS:
            if (l["numero"], champ) in touches:
                continue
            for cle in _cles(l):
                valeurs = connues.get((cle, champ), set())
                if len(valeurs) == 1:
                    motif = "Même IBAN" if cle.startswith("iban") else "Même nom"
                    changements.append({"numero": l["numero"], "champ": champ, "ancienne": "", "nouvelle": next(iter(valeurs)),
                                        "etat": travail.PROPOSE, "motif": f"{motif} qu'une ligne déjà validée"})
                if valeurs:
                    break
    if changements:
        journal.ecrire(compte, annee, changements, "regle", "Règles après l'ajout d'un relevé")
    return len(changements)
