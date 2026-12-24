# Onglet Assurances : plan

**But :** taux par assurance et par année, vérifiables, repris dans le calcul des salaires.

**Conception :** `docs/superpowers/specs/2026-12-24-assurances-design.md`

**Architecture :** `assurances.py` (sans fenêtre) tient les taux et les PDF ; `salaires/calcul.py` refait l'onglet DEFINITIVE d'une lecture ;
`onglet_assurances.py` montre le tableau croisé et la page ; `apercu_pdf.py` affiche un PDF.

**Contraintes :** textes en français ; données fictives dans les tests ; documentation dans la même modification ; pypdfium2 seule nouvelle bibliothèque.

**Points de revue :** case vide ; taux en pour mille saisi en pour cent ; saisie pas enregistrée au moment de vérifier ; PDF retiré ou modifié
hors du programme ; employé absent de la page LPP ; page révoquée après le calcul ; lecteur PDF absent.

## Tâche 1 : `assurances.py`

- [x] Tests `tests/test_assurances.py`, puis code. `ASSURANCES`, `page(cle, annee)`, `lire(cle, annee) -> dict | None`,
  `enregistrer(cle, annee, periodes)`, `garder_pdf(cle, annee, source)`, `proposer(cle, annee, lecture)`, `manquants(contenu)`,
  `valeurs(contenu)`, `exporter(...)`, `verifiees(annee) -> dict`, `annees()`, `nombre(texte)`.

## Tâche 2 : `salaires/calcul.py`

- [x] Tests `tests/test_calcul_salaires.py`, puis code. `appliquer(annee, lecture) -> lecture` ; `nets(lecture) -> {employé: net}`.
- [x] Étape 4 : source du calcul ; « À vérifier » : écarts avec le classeur ; badge du calcul : attend les sept assurances ; fiche : net dû repris.

## Tâche 3 : fenêtre

- [x] Tests `tests/test_fenetre_assurances.py`, puis `apercu_pdf.py`, `onglet_assurances.py`, bouton « Assurances » dans Salaires. Capture d'écran.

## Tâche 4 : contrôle sur le vrai classeur (hors dépôt), documentation, version 0.19.0, demande de fusion
