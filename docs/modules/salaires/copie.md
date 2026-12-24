# salaires.copie

## À quoi il sert

Fait de chaque page de l'onglet Salaires (une étape et une année) une page que tu peux vérifier : son contenu complet, la comparaison
avec les documents du jour et l'Excel d'une copie. Il tient aussi la règle des pages calculées :

- **5. Réconciliation** et **À vérifier** demandent que 2. Payé par la banque, 3. Fiches Odoo et 4. Calcul soient vérifiés ;
- **4. Calcul** demande que les sept assurances de l'année soient vérifiées ([assurances](../assurances.md)) ;
- **Excel fiduciaire** demande que 2. Payé par la banque soit vérifié.

Une source vérifiée dont le document a changé depuis ne compte pas : les chiffres calculés ne viendraient plus de la copie vérifiée.

## Ce qu'il lit

Les vues de [salaires.etapes](etapes.md), le résumé de [salaires.reconciliation](reconciliation.md) et l'historique des pages vérifiées
([verification](../verification.md)).

## Ce qu'il écrit

Rien lui-même : l'Excel d'une copie passe par [copies](../copies.md), les refus par [verification](../verification.md).

## Ce qui casse si on le change

- **Les refus** : la fiche n'est pas réécrite si cela change une page vérifiée (Payé par la banque, Excel fiduciaire), et l'Excel de la
  fiduciaire n'est pas généré s'il contredit sa page vérifiée. Relire un classeur inchangé reste possible.
- **Les noms des étapes** sont ceux des dossiers de l'historique : les changer fait perdre les badges.
- **La forme de la copie** : les copies déjà gardées doivent rester affichables par [onglet_salaires](../onglet_salaires.md).

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/copie.py` (153 lignes)
- **Dépend de :** [assurances](../assurances.md), [copies](../copies.md), [salaires.etapes](etapes.md), [salaires.reconciliation](reconciliation.md), [verification](../verification.md)
- **Utilisé par :** [onglet_salaires](../onglet_salaires.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `page`
- `titre`
- `annees_verifiees` : Années qui ont un historique de vérification : elles restent visibles sans leur classeur.
- `contenus`
- `a_verifier` : Le contenu si la page a quelque chose à vérifier.
- `tableaux`
- `valeurs`
- `exporter`
- `verifiees` : {étape: vérification en cours} pour les copies intactes.
- `a_verifier_avant` : Les pages dont celle-ci est calculée et sur lesquelles on ne peut pas s'appuyer : pas vérifiées, ou changées depuis.
- `exiger_fiche_modifiable` : Refuse de réécrire la fiche quand cela changerait une page vérifiée. Relire un classeur inchangé reste possible.
- `exiger_excel_fidele` : L'Excel de la fiduciaire ne peut pas dire autre chose que la page vérifiée.
<!-- fin-auto -->
