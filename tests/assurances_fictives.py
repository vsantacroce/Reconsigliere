"""Taux d'assurances fictifs pour les tests, et leur vérification comme V la ferait dans la fenêtre."""

import paie_fictive
from reconsigliere import assurances, verification

TAUX = {
    "avs": {"AVS SAL": 4.35, "AVS EMP": 4.35, "AI SAL": 0.7, "AI EMP": 0.7, "APG SAL": 0.25, "APG EMP": 0.25, "SEUIL": 2300.0},
    "ac": {"AC SAL": 1.1, "AC EMP": 1.1, "PLAFOND": 120000.0},
    "fcf": {"FCF SAL": 0.06, "FCF EMP": 0.06},
    "af": {"AF EMP": 2.2, "AF-FP EMP": 0.1, "AF-AJ EMP": 0.1, "AF-ADM EMP": 0.1},
    "laa": {"AANP SAL": 1.5, "AAP EMP": 0.2, "PLAFOND": 120000.0},
    "pgm": {"LAAC SAL": 0.0, "LAAC EMP": 0.0, "PLAFOND": 120000.0},
    "lpp": {f"{nom}|{part}": x[2]["LPP SAL"] for nom, x in paie_fictive.CALCUL.items() for part in ("SAL", "EMP")},
}


def verifier(annee: int, sauf: tuple = (), **periodes) -> None:
    """Enregistre et vérifie les assurances de l'année. `periodes` : {assurance: séries} à la place des taux ci-dessus."""
    for cle, valeurs in TAUX.items():
        assurances.enregistrer(cle, annee, periodes.get(cle, [{"des": 1, "valeurs": valeurs}]))
        if cle not in sauf:
            verification.verifier(assurances.page(cle, annee), assurances.lire(cle, annee))
