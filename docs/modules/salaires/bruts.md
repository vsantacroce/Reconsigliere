# salaires.bruts

## À quoi il sert

Prépare la page « 1. Employés » de Salaires : le brut, les allocations et les primes de chaque employé par mois, tels que ses contrats les donnent, et les totaux.
Compare aussi ces bruts à ceux du classeur de paie. C'est la base du salaire dans la chaîne : une fois la page vérifiée, `verifies` donne sa copie à
[salaires.calcul](calcul.md).

## Ce qu'il lit

Les données des employés ([employes](../employes.md)) : la copie vérifiée de chaque employé, sinon ses données actuelles. La page ne peut être vérifiée que si toutes
les pages des employés de l'année le sont.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- **La forme du contenu** est celle des copies vérifiées de cette page : la changer rendrait les anciennes copies illisibles.
- **Un fichier d'employé illisible** vide seulement cette page, avec un message ; les autres pages de Salaires continuent.
- L'écart avec le classeur commence à 5 centimes (`ARRONDI_SALAIRES` de [config](../config.md)) : le classeur ne s'arrondit pas toujours comme les contrats.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/bruts.py` (56 lignes)
- **Dépend de :** [config](../config.md), [copies](../copies.md), [employes](../employes.md), [verification](../verification.md)
- **Utilisé par :** [onglet_bruts](../onglet_bruts.md), [salaires.calcul](calcul.md), [salaires.copie](copie.md), [salaires.export_etapes](export_etapes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `somme`
- `contenu` : {bruts : {annee, employes : [{employe, nom, mois : {salaire, allocations, primes}}], erreur}, vide}. Un fichier d'employé
- `verifies` : Les employés de la page vérifiée et intacte, ou None : les seuls salaires qui servent au calcul.
- `totaux` : {rubrique : le total de l'entreprise, mois par mois}.
- `comparer` : ({employé : {mois : bruts du classeur, ecart : vrai s'ils ne sont pas ceux du contrat}}, noms du classeur sans contrat).
- `tableaux`
<!-- fin-auto -->
