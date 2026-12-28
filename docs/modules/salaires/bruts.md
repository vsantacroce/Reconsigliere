# salaires.bruts

## À quoi il sert

Prépare la page « 1. Employés » de Salaires : le brut, les allocations et les primes de chaque employé par mois, tels que ses contrats les donnent, et les totaux.
Compare aussi ces bruts à ceux du classeur de paie. C'est la base du salaire dans la chaîne : ces chiffres vont à [salaires.calcul](calcul.md), vérifiés ou non.

Chaque employé se vérifie et se verrouille seul, pour une année. Sa ligne garde alors sa copie, même si ses contrats changent. La page est vérifiée quand toutes ses lignes le sont.

## Ce qu'il lit

Les données des employés ([employes](../employes.md)) : la copie vérifiée de chaque employé, sinon ses données actuelles ; et les copies de ses propres lignes
([verification](../verification.md)). Une ligne ne peut être vérifiée que si la page de cet employé l'est ; elle n'attend pas les autres employés.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- **La forme du contenu** est celle des copies vérifiées de cette page : la changer rendrait les anciennes copies illisibles.
- **Le nom d'une ligne** dans l'historique, `salaires/employes/EMPLOYE/AAAA` : le changer ferait perdre les cadenas. Une vérification faite avant la version 0.28.0 valait pour toute la page ; elle reste dans l'historique mais ne compte plus.
- **Un fichier d'employé illisible** vide seulement cette page, avec un message ; les autres pages de Salaires continuent.
- L'écart avec le classeur commence à 5 centimes (`ARRONDI_SALAIRES` de [config](../config.md)) : le classeur ne s'arrondit pas toujours comme les contrats.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/bruts.py` (70 lignes)
- **Dépend de :** [config](../config.md), [copies](../copies.md), [employes](../employes.md), [verification](../verification.md)
- **Utilisé par :** [chaine](../chaine.md), [onglet_bruts](../onglet_bruts.md), [onglet_salaires](../onglet_salaires.md), [salaires.calcul](calcul.md), [salaires.copie](copie.md), [salaires.export_etapes](export_etapes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `somme`
- `page` : Le nom de la ligne d'un employé dans l'historique des vérifications.
- `du_jour` : {employé : le contenu de sa ligne d'après ses contrats}. Chaque ligne se vérifie seule.
- `verifiees` : {employé : copie de sa ligne} pour les copies intactes.
- `contenu` : {bruts : {annee, employes : [{employe, nom, mois : {salaire, allocations, primes}}], erreur}, vide} : la copie de chaque ligne vérifiée,
- `totaux` : {rubrique : le total de l'entreprise, mois par mois}.
- `comparer` : ({employé : {mois : bruts du classeur, ecart : vrai s'ils ne sont pas ceux du contrat}}, noms du classeur sans contrat).
- `tableaux`
<!-- fin-auto -->
