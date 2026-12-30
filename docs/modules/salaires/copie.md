# salaires.copie

## À quoi il sert

Fait de chaque page de l'onglet Salaires (une étape et une année) une page que tu peux vérifier : son contenu complet, la comparaison
avec les documents du jour et l'Excel d'une copie. Dans « 1. Employés », c'est chaque employé qui se vérifie : `exporter_ligne` écrit l'Excel de sa ligne.

Ce qu'il faut vérifier avant chaque étape n'est plus ici : c'est dans les contrats ([contrats](../contrats.md)), pour tous les onglets.

## Ce qu'il lit

Les bruts des contrats ([salaires.bruts](bruts.md)), les vues de [salaires.etapes](etapes.md), le résumé de [salaires.reconciliation](reconciliation.md) et l'historique des pages vérifiées
([verification](../verification.md)).

## Ce qu'il écrit

Rien lui-même : l'Excel d'une copie passe par [copies](../copies.md), les refus par [verification](../verification.md).

## Ce qui casse si on le change

- **Un virement changé dans Banques** ne modifie pas une page déjà vérifiée : elle garde sa copie et son badge passe à « À revoir ».
- **Les refus** : la fiche n'est pas réécrite si cela change une page vérifiée (Fiches et payé, Excel fiduciaire), et l'Excel de la
  fiduciaire n'est pas généré s'il contredit sa page vérifiée. Relire un classeur inchangé reste possible.
- **Les noms des étapes** sont ceux des dossiers de l'historique : les changer fait perdre les badges. Leurs titres et numéros, eux, peuvent changer : la
  comparaison prend toujours le titre du jour, donc une page vérifiée sous « 4. Calcul » ne signale pas de changement sous « 5. Calcul ».
- **Fiches et payé** se compare avec tous ses versements et tous les postes des fiches, pas seulement les totaux : une fiche corrigée au même net se voit.
- Les anciennes pages Fiches Odoo et Payé par la banque gardent leur historique sur le disque, mais aucune page ne le montre plus.
- **La forme de la copie** : les copies déjà gardées doivent rester affichables par [onglet_salaires](../onglet_salaires.md).

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/copie.py` (144 lignes)
- **Dépend de :** [copies](../copies.md), [salaires.bruts](bruts.md), [salaires.etapes](etapes.md), [salaires.paye](paye.md), [salaires.reconciliation](reconciliation.md), [verification](../verification.md)
- **Utilisé par :** [chaine](../chaine.md), [onglet_bruts](../onglet_bruts.md), [onglet_salaires](../onglet_salaires.md)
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
- `exporter_ligne` : La copie vérifiée d'un seul employé de 1. Employés.
- `verifiees` : {étape: vérification en cours} pour les copies intactes. 1. Employés se vérifie par employé : voir bruts.
- `exiger_fiche_modifiable` : Refuse de réécrire la fiche quand cela changerait une page vérifiée. Relire un classeur inchangé reste possible.
- `exiger_excel_fidele` : L'Excel de la fiduciaire ne peut pas dire autre chose que la page vérifiée.
<!-- fin-auto -->
