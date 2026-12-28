"""Un compte de banque fictif avec les virements du classeur de paie fictif, et sa vérification comme V la ferait dans la fenêtre."""

import paie_fictive
import releves_fictifs
from reconsigliere import verification
from reconsigliere.banques import copie, journal, officiel, releve

COMPTE = "ZKB-CHF"


def deposer(dossier, virements=None, sauf=(), annee=2025, verifie=True, categorie=lambda _sous: "Salaires & RH"):
    """Importe les virements et les classe en « Salaires & RH ». `virements` : (date, employé, montant, sous-catégorie) ; `sauf` : écritures du
    classeur fictif absentes de la banque."""
    if virements is None:
        virements = [(d, nom, montant, f"Salaire - {nom.split()[0]}") for d, nom, _t, montant, _l, piece in paie_fictive.VIREMENTS if piece not in sauf]
    virements = sorted(virements, key=lambda v: v[0])
    solde, lignes = 200000.0, []
    for i, (jour, nom, montant, _s) in enumerate(virements):
        solde = round(solde - montant, 2)
        a, m, j = jour.split("-")
        lignes.append(f"{j}.{m}.{a};Debit eBanking: {nom};;;Y{i:05d};;{montant:.2f};;{j}.{m}.{a};{solde:.2f};;{nom};")
    officiel.importer(releves_fictifs.zkb(dossier / "salaires.csv", lignes[::-1]))
    par_ref = {l["id_banque"]: l["numero"] for l in copie.relire(COMPTE, annee)["lignes"]}
    corriger([(par_ref[f"Y{i:05d}"], champ, valeur) for i, (_d, _n, _m, sous) in enumerate(virements)
              for champ, valeur in (("categorie", categorie(sous)), ("sous_categorie", sous)) if valeur], annee)
    if verifie:
        verifier(annee)
    return [par_ref[f"Y{i:05d}"] for i in range(len(virements))]


def corriger(changements, annee=2025):
    journal.ecrire(COMPTE, annee, [{"numero": n, "champ": c, "ancienne": "", "nouvelle": v, "etat": "validé", "motif": "essai"} for n, c, v in changements],
                   "V", "essai")


def verifier(annee=2025):
    """Les douze mois du relevé d'abord, puis la page Travail."""
    releve.verrouiller(COMPTE, annee, 12, releve.mois(COMPTE, annee))
    verification.verifier(officiel.page(COMPTE, annee), copie.relire(COMPTE, annee))
