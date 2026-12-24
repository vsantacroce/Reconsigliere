"""Employés fictifs pour les tests, et leur vérification comme V la ferait dans la fenêtre."""

from reconsigliere import employes, verification


def contrat(debut, salaire=60000.0, taux=100.0, fin=None):
    return {"debut": debut, "fin": fin, "salaire": salaire, "taux": taux, "vacances": None, "document": None}


def ajouter(nom, annee, *contrats, impot=(("2025-01-01", None),), enfants=(), primes=(), verifie=True):
    """Crée l'employé et, sauf demande contraire, vérifie son année. `enfants` : (allocation, début) ; `primes` : (mois, montant)."""
    cle = employes.creer(nom)
    employes.enregistrer(cle, annee, {
        "contrats": list(contrats), "impot": [{"debut": d, "fin": f, "raison": None} for d, f in impot],
        "etat_civil": [{"debut": "2020-01-01", "etat": "célibataire"}],
        "enfants": [{"nom": "Enfant", "naissance": None, "allocation": a, "debut": d, "fin": None} for a, d in enfants],
        "primes": [{"mois": m, "montant": x, "motif": None} for m, x in primes]})
    if verifie:
        verifier(cle, annee)
    return cle


def verifier(cle, annee):
    verification.verifier(employes.page(cle, annee), employes.contenu(cle, employes.lire(cle), annee))
