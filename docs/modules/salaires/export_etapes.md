# salaires.export_etapes

## À quoi il sert

Écrit l'Excel des étapes : une feuille par étape, avec le détail de chaque employé en dessous, puis « À vérifier » et « Historique ». La réconciliation est la première feuille ; ses écarts, résultats et totaux sont des formules. L'Excel de la fiduciaire est un autre fichier ([salaires.reconciliation](reconciliation.md)).

Écrit aussi le document de « Fiches et payé » : un total par employé, une ligne par mois avec l'explication, et tous les versements.

Une page vérifiée est écrite d'après sa copie, comme à l'écran, et la feuille le dit.

## Ce qu'il lit

Les bruts des contrats ([salaires.bruts](bruts.md)), les mêmes vues que l'écran, donc les mêmes sources ([salaires.etapes](etapes.md)), et l'historique de [salaires.lectures](lectures.md).

## Ce qu'il écrit

`sorties/salaires/Etapes_salaires_AAAA.xlsx` et `sorties/salaires/Fiches_et_paye_AAAA.xlsx`, remplacés à chaque export. S'il est ouvert dans Excel, le programme demande de le fermer.

## Ce qui casse si on le change

- Les formules de « 6 Réconciliation » visent les colonnes B (calculé), C (Odoo) et D (payé) : changer leur ordre casse les écarts.
- Le total général additionne les totaux des blocs ; les employés incomplets n'y sont pas et une ligne le dit.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/export_etapes.py` (215 lignes)
- **Dépend de :** [config](../config.md), [copies](../copies.md), [nuage](../nuage.md), [salaires.bruts](bruts.md), [salaires.etapes](etapes.md), [salaires.fiche](fiche.md), [salaires.paye](paye.md), [salaires.reconciliation](reconciliation.md)
- **Utilisé par :** aucun module (point d'entrée)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `chemin_sortie`
- `chemin_paye`
- `ecrire_paye` : Le document de « Fiches et payé » : ce qui a été payé, avec les explications. `contenu` : ce que montre la page.
- `ecrire` : `verifiees` : {étape: vérification en cours}. Une page vérifiée est écrite d'après sa copie, comme à l'écran.
<!-- fin-auto -->
