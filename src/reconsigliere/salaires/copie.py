"""Les pages de l'onglet Salaires sous une forme que l'on peut vérifier : une page par étape et par année.

Le contenu d'une page a tout ce que l'onglet montre et tout ce que l'Excel des étapes écrit. « vide » : il n'y a encore rien à vérifier.
"""

from __future__ import annotations

from .. import assurances, copies, verification
from . import etapes, reconciliation

ONGLET = "salaires"
TITRES = {"employes": "1. Employés", "payes": "2. Payé par la banque", "odoo": "3. Fiches Odoo", "calcul": "4. Calcul",
          "reconciliation": "5. Réconciliation", "points": "À vérifier", "historique": "Historique", "fiduciaire": "Excel fiduciaire"}
# Une page calculée depuis d'autres ne peut être vérifiée que si celles-ci le sont. Le calcul attend les assurances de l'année.
SOURCES = {"reconciliation": ["payes", "odoo", "calcul"], "points": ["payes", "odoo", "calcul"], "fiduciaire": ["payes"]}
_MOIS = [("Employé", "texte")]


def page(cle: str, annee: int) -> str:
    return f"{ONGLET}/{cle}/{annee}"


def titre(cle: str, annee: int) -> str:
    return f"Salaires {annee}, {TITRES[cle]}"


def annees_verifiees() -> set[int]:
    """Années qui ont un historique de vérification : elles restent visibles sans leur classeur."""
    return {int(p.rsplit("/", 1)[1]) for p in verification.pages(ONGLET)}


# ------------------------------------------------------------ contenu du jour

def _resume(annee: int, fiches: dict) -> dict | None:
    return reconciliation.resume(annee, fiches["n"], fiches["prec"], fiches["suiv"], fiches["prec2"]) if fiches["n"] else None


def contenus(annee: int, lecture: dict | None, fiches: dict, changements: list[dict]) -> dict[str, dict]:
    r = etapes.reconcilier(annee, lecture, fiches)
    pages = {v["cle"]: {"vue": v, "vide": not v["lignes"]} for v in etapes.vues(annee, lecture, fiches, r)}
    pages["employes"]["taux"] = etapes.taux_affiches(lecture) if lecture else []
    pages["reconciliation"].update(r=r, alertes=[f"{p['employe'] or 'Général'} : {p['point']}" for p in r["points"]])
    pages["points"] = {"points": r["points"], "vide": lecture is None}
    pages["historique"] = {"changements": changements, "vide": lecture is None}
    resume = _resume(annee, fiches)
    pages["fiduciaire"] = {"resume": resume, "fiche_vide": bool(fiches["n"] and fiches["n"].get("vide")), "vide": resume is None}
    return {cle: copies.figer(c) for cle, c in pages.items()}


def a_verifier(contenu: dict | None) -> dict | None:
    """Le contenu si la page a quelque chose à vérifier."""
    return contenu if contenu and not contenu["vide"] else None


# ------------------------------------------------------------ comparer et rouvrir

def tableaux(contenu: dict) -> list[dict]:
    if "vue" in contenu:
        return _tableaux_etape(contenu)
    if "points" in contenu:
        return [copies.tableau("À vérifier", [("Employé", "texte"), ("Point", "texte")],
                               [[p["employe"], p["point"]] for p in contenu["points"]], None)]
    if "changements" in contenu:
        return [copies.tableau("Historique", [("Lu le", "texte"), ("Onglet", "texte"), ("Employé", "texte"), ("Rubrique", "texte"),
                                              ("Mois", "texte"), ("Avant", "chf"), ("Après", "chf")],
                               [[x[c] for c in ("le", "onglet", "employe", "libelle", "mois", "avant", "apres")]
                                for x in contenu["changements"]], None)]
    return _tableaux_fiduciaire(contenu["resume"])


def _tableaux_etape(contenu: dict) -> list[dict]:
    vue = contenu["vue"]
    detail = [[employe, *ligne] for employe, lignes in vue["detail"].items() if employe for ligne in lignes]
    trouves = [copies.tableau(vue["titre"], vue["colonnes"], [x["valeurs"] for x in vue["lignes"]]),
               # Des virements n'ont pas de nom : la ligne entière est comparée. Ailleurs, l'employé et la rubrique nomment la ligne.
               copies.tableau("Détail", [*_MOIS, *vue["colonnes_detail"]], detail, None if vue["cle"] == "payes" else 2)]
    if contenu.get("taux"):
        trouves.append(copies.tableau("Taux et plafonds", [("Rubrique", "texte"), *[(m, "texte") for m in etapes.MOIS]],
                                      [[t["libelle"], *t["mois"]] for t in contenu["taux"]]))
    if "r" in contenu:
        r = contenu["r"]
        autres = [[f"Frais remboursés en {r['annee']}", x["employe"], x["du"], x["paye"], x["ecart"], ""] for x in r["frais"]]
        autres += [[b["titre"], x["employe"], x["du"], x["paye"], x["ecart"], ""] for b in r["blocs"] for x in b["lignes"]]
        autres += [["Dû aux organismes", o["organisme"], o["du"], o["paye"], None, o["etat"]] for o in r["organismes"]]
        trouves.append(copies.tableau("Autres montants", [("Rubrique", "texte"), ("Nom", "texte"), ("Dû", "chf"), ("Payé", "chf"),
                                                          ("Écart", "chf"), ("État", "texte")], autres, 2))
        trouves.append(copies.tableau("Totaux", [("Total", "texte"), ("Montant", "chf")],
                                      [["Salaires", r["total"]["salaires"]], ["Frais", r["total"]["frais"]],
                                       ["Années précédentes et bonus", r["total"]["blocs"]], ["Total général", r["total"]["general"]]]))
    return trouves


def _tableaux_fiduciaire(r: dict) -> list[dict]:
    annee, trouves = r["annee"], []
    for nom, lignes, colonnes in [
            (f"Synthèse {annee}", r["lignes"], [("du", "Dû"), ("paye", f"Payé en {annee}"), ("reporte", "Reporté"),
                                               ("paye_suivant", f"Payé en {annee + 1}"), ("ecart", "Écart")]),
            (f"Restes {annee - 1}", r["restes_prec"], [("reporte", "Reporté"), ("selon_classeur", "Selon le classeur (FRAIS)"),
                                                       ("paye", "Payé"), ("ecart", "Écart")]),
            (f"Restes {annee - 2}", r["restes_prec2"], [("reste", "Reste"), ("paye", "Payé"), ("ecart", "Écart")]),
            (f"Bonus {annee - 1}", r["bonus_prec"], [("net_a_payer", "Net à payer"), ("paye", "Payé"), ("ecart", "Écart")])]:
        if lignes:
            trouves.append(copies.tableau(nom, [*_MOIS, *[(t, "chf") for _c, t in colonnes]],
                                          [[x["employe"], *[x[c] for c, _t in colonnes]] for x in lignes]))
    return [*trouves, copies.tableau("Points à vérifier", [("Employé", "texte"), ("Point", "texte")],
                                     [[p["employe"], p["point"]] for p in r["points"]], None)]


def valeurs(contenu: dict) -> dict:
    return copies.valeurs(tableaux(contenu))


def exporter(cle: str, annee: int, evenement: dict):
    return copies.exporter(page(cle, annee), titre(cle, annee), tableaux(evenement["contenu"]), evenement)


# ------------------------------------------------------------ pages vérifiées

def verifiees(annee: int) -> dict[str, dict]:
    """{étape: vérification en cours} pour les copies intactes."""
    etats = {cle: verification.etat(page(cle, annee)) for cle in TITRES}
    return {cle: e.evenement for cle, e in etats.items() if e.verifiee and e.intacte}


def a_verifier_avant(cle: str, annee: int, actuels: dict[str, dict]) -> list[str]:
    """Les pages dont celle-ci est calculée et sur lesquelles on ne peut pas s'appuyer : pas vérifiées, ou changées depuis."""
    if cle == "calcul":
        taux = assurances.verifiees(annee)
        return [f"{a.titre} (Assurances)" for a in assurances.ASSURANCES.values() if a.cle not in taux]
    manquent, tenues = [], verifiees(annee) if cle in SOURCES else {}
    for source in SOURCES.get(cle, []):
        actuel = a_verifier(actuels.get(source))
        if source not in tenues:
            manquent.append(TITRES[source])
        elif actuel is None or valeurs(actuel) != valeurs(tenues[source]["contenu"]):
            manquent.append(f"{TITRES[source]} (son fichier a changé depuis)")
    return manquent


def exiger_fiche_modifiable(annee: int, fiches: dict, nouvelle: dict) -> None:
    """Refuse de réécrire la fiche quand cela changerait une page vérifiée. Relire un classeur inchangé reste possible."""
    avant, apres = fiches, {**fiches, "n": nouvelle}
    for cle, montre in (("payes", lambda f: etapes._vue_payes(annee, f)), ("fiduciaire", lambda f: _resume(annee, f))):
        if copies.figer(montre(avant)) != copies.figer(montre(apres)):
            verification.exiger_modifiable(page(cle, annee), "Mise à jour de la fiche depuis le classeur de paie", titre(cle, annee))


def exiger_excel_fidele(annee: int, fiches: dict) -> None:
    """L'Excel de la fiduciaire ne peut pas dire autre chose que la page vérifiée."""
    tenue = verifiees(annee).get("fiduciaire")
    if tenue and copies.figer(_resume(annee, fiches)) != tenue["contenu"]["resume"]:
        verification.exiger_modifiable(page("fiduciaire", annee), "Excel de la fiduciaire avec d'autres chiffres que la page vérifiée",
                                       titre("fiduciaire", annee))
