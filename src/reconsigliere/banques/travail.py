"""Liste de travail : la liste officielle, complétée par les corrections du journal. Recalculée à chaque affichage."""

from __future__ import annotations

from .. import config, verification
from . import journal, officiel
from .lecteurs import lire_montant, normaliser

CHAMPS = {"libelle_corrige": "Libellé corrigé", "partenaire": "Partenaire", "categorie": "Catégorie", "sous_categorie": "Sous-catégorie",
          "employe": "Employé", "periode": "Mois concerné", "note": "Note"}
VALIDE, PROPOSE, A_COMPLETER = "validé", "proposé", "à compléter"
PENDANT_VERIFICATION = "La page était vérifiée : déverrouille la page, puis demande de nouveau cette correction."


class AnnulationImpossible(Exception):
    """Le changement a été refusé, ou un autre l'a remplacé depuis."""


def _texte(valeur) -> str:
    return "" if valeur is None else str(valeur).strip()


def _raison_du_refus(x: dict, lignes: dict, valeurs: dict, derniers: dict) -> str | None:
    """Pourquoi le changement ne peut pas être appliqué, ou None."""
    numero, champ = x["numero"], x["champ"]
    if numero not in lignes:
        return f"Le numéro « {numero} » n'existe pas dans la liste officielle."
    if champ not in CHAMPS:
        return f"Le champ « {champ} » ne peut pas être modifié."
    if lignes[numero]["groupe"]:
        details = [n for n, l in lignes.items() if l["parent"] == numero]
        return f"Le paiement {numero} est détaillé : la correction doit porter sur {', '.join(details)}."
    actuelle, etat = valeurs.get((numero, champ), ("", ""))
    if x["ancienne"] != actuelle:
        return f"La valeur actuelle est « {actuelle} » et non « {x['ancienne']} » : elle a changé entre-temps."
    if x["annule"]:
        vise = derniers.get((numero, champ))
        if vise is None or [vise["lot"], vise["rang"]] != x["annule"]:
            return "Le changement à annuler a déjà été remplacé."
        return None
    if x["etat"] not in (VALIDE, PROPOSE):
        return f"L'état « {x['etat']} » est inconnu : validé ou proposé attendu."
    if x["etat"] == PROPOSE and etat == VALIDE:
        return "Une proposition ne remplace pas une valeur validée."
    return None


def _lire_changement(brut) -> dict:
    brut = brut if isinstance(brut, dict) else {}
    numero, annule = brut.get("numero"), brut.get("annule")
    return {"numero": _texte(numero) if isinstance(numero, (str, int)) else "", "champ": _texte(brut.get("champ")),
            "ancienne": _texte(brut.get("ancienne")), "nouvelle": _texte(brut.get("nouvelle")),
            "etat": _texte(brut.get("etat")), "motif": _texte(brut.get("motif")),
            "annule": annule if isinstance(annule, list) else None}


def _verifiee_alors(quand, periodes: list[tuple]) -> bool:
    return any(debut <= quand and (fin is None or quand < fin) for debut, fin in periodes)


def _rejouer(lots: list[dict], lignes: dict, periodes: list[tuple]) -> tuple[dict, list[dict]]:
    """({(numero, champ): (valeur, état)}, historique). Un lot déposé pendant que la page était vérifiée est refusé, même après révocation."""
    valeurs: dict[tuple, tuple] = {}
    derniers: dict[tuple, dict] = {}
    historique = []
    for lot in lots:
        verrou = PENDANT_VERIFICATION if _verifiee_alors(lot["le"], periodes) else None
        for rang, brut in enumerate(lot["changements"]):
            x = _lire_changement(brut)
            cle = (x["numero"], x["champ"])
            raison = verrou or _raison_du_refus(x, lignes, valeurs, derniers)
            h = {**x, "lot": lot["lot"], "rang": rang, "le": lot["le"], "auteur": lot["auteur"], "demande": lot["demande"],
                 "resultat": "refusé" if raison else "appliqué", "raison": raison or "", "annulable": False,
                 "etat_avant": valeurs.get(cle, ("", ""))[1]}
            if raison is None:
                valeurs[cle] = (x["nouvelle"], x["etat"] if x["nouvelle"] else "")
                derniers[cle] = h
            historique.append(h)
    for h in derniers.values():
        h["annulable"] = True
    return valeurs, historique


def _etat_ligne(l: dict) -> str:
    if l["groupe"]:
        return ""
    if not l["categorie"] or not l["partenaire"]:
        return A_COMPLETER
    return PROPOSE if PROPOSE in l["etats"].values() else VALIDE


def construire(compte: str, annee: int) -> dict:
    """Liste de travail, historique, totaux par catégorie et nombre de lignes par état.
    Le partenaire donné par la banque est montré tant qu'aucun autre n'a été choisi."""
    off = officiel.lire(compte, annee)
    lots, illisibles = journal.lire(compte, annee)
    par_numero = {l["numero"]: l for l in off["lignes"]}
    valeurs, historique = _rejouer(lots, par_numero, verification.periodes(officiel.page(compte, annee)))
    lignes, categories, comptage = [], {}, {VALIDE: 0, PROPOSE: 0, A_COMPLETER: 0}
    for o in off["lignes"]:
        l = {**o, "etats": {}}
        for champ in CHAMPS:
            l[champ], l["etats"][champ] = valeurs.get((o["numero"], champ), ("", ""))
        l["partenaire"] = l["partenaire"] or ("" if o["groupe"] else o["contrepartie"])
        # Un groupe juste compte par ses détails ; un groupe faux compte par son total, ses détails étant douteux.
        l["compte"] = not o["groupe"] if not o["parent"] else par_numero[o["parent"]]["groupe"]
        l["etat"] = _etat_ligne(l) if l["compte"] else ""
        lignes.append(l)
        if l["compte"]:
            comptage[l["etat"]] += 1
            categories[l["categorie"]] = round(categories.get(l["categorie"], 0) + (l["montant"] or 0), 2)
    return {"officiel": off, "lignes": lignes, "historique": historique, "illisibles": illisibles,
            "categories": dict(sorted(categories.items(), key=lambda c: normaliser(c[0]))), "comptage": comptage}


def annuler(compte: str, annee: int, lot: str, rang: int) -> None:
    """Dépose le changement inverse. Rien n'est effacé ; l'état d'avant (validé ou proposé) est rétabli aussi."""
    h = next((h for h in construire(compte, annee)["historique"] if (h["lot"], h["rang"]) == (lot, rang)), None)
    if h is None or not h["annulable"]:
        raise AnnulationImpossible("Ce changement a été refusé, ou un autre l'a remplacé depuis : il ne peut pas être annulé.")
    inverse = {"numero": h["numero"], "champ": h["champ"], "ancienne": h["nouvelle"], "nouvelle": h["ancienne"],
               "etat": h["etat_avant"], "motif": f"Annulation du changement du {h['le']:%d.%m.%Y à %H:%M}", "annule": [lot, rang]}
    journal.ecrire(compte, annee, [inverse], "V", "Annulation depuis la fenêtre")


def versements_employes(lignes: list[dict]) -> set[str]:
    """Les numéros des versements envoyés aux employés : classés en salaires, ou avec un employé, ou pas encore classés mais nommés « salary »
    par la banque. Le total d'un paiement groupé en fait partie si tous ses détails en sont."""
    totaux, details = {l["numero"]: l for l in lignes}, {}
    for l in lignes:
        if l["parent"]:
            details.setdefault(l["parent"], []).append(l["numero"])

    def verse(l: dict) -> bool:
        if (l["montant"] or 0) >= 0:
            return False
        if l["employe"] or l["categorie"]:
            return bool(l["employe"]) or normaliser(l["categorie"]).startswith(config.CATEGORIE_SALAIRES)
        return normaliser(totaux.get(l["parent"], l)["libelle"]).startswith(config.LIBELLE_SALAIRE)

    trouves = {l["numero"] for l in lignes if l["numero"] not in details and verse(l)}
    return trouves | {total for total, siens in details.items() if trouves.issuperset(siens)}


def filtrer(lignes: list[dict], etat: str = "", recherche: str = "") -> list[dict]:
    """Lignes dans l'état demandé et contenant le texte, le montant ou le numéro cherché.
    Le total d'un paiement groupé reste affiché au-dessus de ses détails trouvés."""
    texte, montant = normaliser(recherche), lire_montant(recherche)

    def convient(l: dict) -> bool:
        if etat and l["etat"] != etat:
            return False
        if not texte or l["numero"] == texte or (montant is not None and abs(l["montant"] or 0) == abs(montant)):
            return True
        return texte in normaliser(" ".join(l[c] for c in ("libelle", "contrepartie", "reference", *CHAMPS)))

    gardees = {l["numero"] for l in lignes if convient(l)}
    gardees |= {l["parent"] for l in lignes if l["numero"] in gardees and l["parent"]}
    return [l for l in lignes if l["numero"] in gardees]
