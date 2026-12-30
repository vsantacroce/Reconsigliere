"""Réconciliation des salaires par exercice et par employé (voir docs/modules/salaires).

Classeur de paie (entrees/08_salaires) → fiche de l'exercice (entrees/08_salaires/fiches) → Excel de réconciliation
(sorties/salaires).
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from .. import config, employes
from . import calcul, copie, etapes, export_etapes, fiche, fiches_odoo, lecture_etapes, lecture_paie, lectures, paiements, reconciliation
from .fiche import FichierOuvert  # noqa: F401 - réexporté pour la fenêtre
from .lecture_paie import FormatInconnu  # noqa: F401 - réexporté pour la fenêtre
from ..verification import PageVerrouillee  # noqa: F401 - réexporté pour la fenêtre


class ClasseurAbsent(Exception):
    """Ni classeur de paie ni fiche pour l'exercice demandé."""


def lecture_calculee(annee: int) -> dict | None:
    """La dernière lecture, avec le calcul refait si les pages dont il a besoin sont remplies, et les fiches Odoo déposées en PDF."""
    return fiches_odoo.appliquer(annee, calcul.appliquer(annee, lectures.derniere(annee)))


def lire_classeur(annee: int, lu_etapes: dict | None = None) -> dict:
    """Lit le classeur de paie de l'exercice et met la fiche à jour. Rend le bilan de la fusion.
    Le net dû est celui du calcul fait par le programme, sinon celui du classeur."""
    chemin = lecture_paie.trouver_classeur(annee)
    if chemin is None:
        raise ClasseurAbsent(f"Aucun classeur de paie {annee} dans le dossier « {config.DOSSIER_SALAIRES.name} » "
                             f"(l'exercice est lu dans la cellule B1 de l'onglet ANNEE).")
    lu = lecture_paie.lire(chemin)
    nets = calcul.nets(calcul.appliquer(annee, {"valeurs": lu_etapes or lecture_etapes.lire(chemin)}))
    for d in lu["du"]:
        if d["employe"] in nets:
            d.update(net_du=nets.pop(d["employe"]), source=f"Calcul de Reconsigliere {annee}")
    # Un employé qui a un contrat, mais que le classeur ne connaît pas.
    lu["du"] += [{"employe": nom, "net_du": net, "source": f"Calcul de Reconsigliere {annee}", "remarque": "",
                  "reste_prec_classeur": None, "note_classeur": ""} for nom, net in nets.items()]
    nouvelle = {"du": lu["du"], "virements": lu["virements"], "points": []}
    nouvelle["auto"] = fiche.valeurs_auto(nouvelle)
    resultat, bilan = fiche.fusionner(fiche.lire(annee), nouvelle)
    copie.exiger_fiche_modifiable(annee, fiches(annee), paiements.appliquer(annee, resultat))
    fiche.ecrire(annee, resultat)
    bilan.update({"classeur": chemin, "fiche": fiche.chemin_fiche(annee), "controles": lu["controles"]})
    return bilan


def lire_documents(annee: int) -> dict:
    """Lit le classeur de paie pour les cinq étapes et la fiche. Des virements illisibles n'empêchent pas de lire les étapes."""
    chemin = lecture_paie.trouver_classeur(annee)
    if chemin is None:
        raise ClasseurAbsent(f"Aucun classeur de paie {annee} dans le dossier « {config.DOSSIER_SALAIRES.name} » "
                             f"(l'exercice est lu dans la cellule B1 de l'onglet ANNEE).")
    lu = lecture_etapes.lire(chemin)
    try:
        bilan = {**lire_classeur(annee, lu), "virements_illisibles": ""}
    except (FormatInconnu, PageVerrouillee) as e:
        bilan = {"classeur": chemin, "virements_illisibles": str(e)}
    lectures.enregistrer(annee, lu, chemin, datetime.now())
    return bilan


def exporter_etapes(annee: int) -> Path:
    """Écrit l'Excel des cinq étapes : la copie des pages vérifiées, la dernière lecture pour les autres."""
    verifiees = copie.verifiees(annee)
    if lecture_calculee(annee) is None and not verifiees:
        lire_documents(annee)
    return export_etapes.ecrire(annee, lecture_calculee(annee), fiches(annee), lectures.historique(annee), verifiees)


def exporter_paye(annee: int) -> Path:
    """Le document de « Fiches et payé », d'après la copie de la page si elle est vérifiée."""
    tenue = copie.verifiees(annee).get("paye")
    return export_etapes.ecrire_paye(annee, tenue["contenu"] if tenue else contenus(annee)["paye"], tenue)


def contenus(annee: int) -> dict[str, dict]:
    """Ce que montre chaque page de l'année, d'après la dernière lecture et la fiche."""
    return copie.contenus(annee, lecture_calculee(annee), fiches(annee), lectures.historique(annee))


def vues(annee: int) -> list[dict]:
    """Les étapes calculées depuis le classeur et la fiche, prêtes à afficher."""
    return etapes.vues(annee, lecture_calculee(annee), fiches(annee))


def fiches(annee: int) -> dict:
    """Fiches N, N−1, N+1 et N−2, avec les virements de Banques pour les années qui y sont. Sans fiche ni classeur N, une fiche vide si la
    fiche N−1 existe (année en cours)."""
    f = {"n": fiche.lire(annee), "prec": fiche.lire(annee - 1), "suiv": fiche.lire(annee + 1),
         "prec2": fiche.lire(annee - 2)}
    if f["n"] is None and f["prec"] is not None and lecture_paie.trouver_classeur(annee) is None:
        f["n"] = fiche.vide()
    # Une autre année sans fiche reste absente : ses virements seuls ne disent pas ce qui était dû.
    return {k: paiements.appliquer(annee + n, f[k]) if f[k] or k == "n" else None for k, n in (("n", 0), ("prec", -1), ("suiv", 1), ("prec2", -2))}


def generer(annee: int) -> tuple[Path, dict]:
    """Écrit l'Excel de réconciliation de l'exercice à partir des fiches N−2, N−1, N et N+1."""
    if fiche.lire(annee) is None and lecture_paie.trouver_classeur(annee) is not None:
        lire_classeur(annee)
    f = fiches(annee)
    if f["n"] is None:
        raise ClasseurAbsent(f"Aucune fiche ni classeur de paie {annee} : dépose ton classeur de paie "
                             f"dans le dossier « {config.DOSSIER_SALAIRES.name} ».")
    copie.exiger_excel_fidele(annee, f)
    chemin = reconciliation.ecrire(annee, f["n"], f["prec"], f["suiv"], f["prec2"])
    return chemin, reconciliation.resume(annee, f["n"], f["prec"], f["suiv"], f["prec2"])


def exercices_disponibles() -> list[int]:
    """Exercices pour lesquels une fiche, un classeur de paie ou une page vérifiée existe, années des contrats, plus l'année qui suit la dernière fiche."""
    annees, fiches_lues = copie.annees_verifiees(), set()
    if config.DOSSIER_FICHES_SALAIRES.is_dir():
        for f in config.DOSSIER_FICHES_SALAIRES.glob("fiche_salaires_*.xlsx"):
            m = re.search(r"(\d{4})", f.stem)
            if m:
                fiches_lues.add(int(m.group(1)))
    annees |= fiches_lues
    if config.DOSSIER_SALAIRES.is_dir():
        for f in config.DOSSIER_SALAIRES.glob("*.xlsx"):
            if not f.name.startswith("~$"):
                a = lecture_paie.exercice_du_classeur(f)
                if a:
                    annees.add(a)
    if fiches_lues:
        annees.add(max(fiches_lues) + 1)
    annees |= fiches_odoo.annees()
    try:   # les salaires viennent des contrats : leurs années se voient sans classeur de paie
        annees |= set(employes.annees() if employes.liste() else [])
    except employes.FormatInconnu:   # la page 1. Employés le dit
        pass
    return sorted(annees)
