# salaires.paiements

## À quoi il sert

Prend les virements aux employés dans Banques, dès que tous les comptes de l'année y sont vérifiés. Avant, ceux du classeur de paie restent, et la page
« 5. Payé par la banque » nomme les comptes à vérifier.

Chaque ligne de Banques retrouve sa ligne dans la fiche par l'employé, le montant et la date. La fiche garde donc tes corrections : année, part de salaire, imputation.

**Rien n'est deviné.** Ces cas deviennent un point « À vérifier » :

- l'employé d'une ligne n'est pas certain : le virement n'est pas compté ;
- un virement est dans Banques, mais pas dans le classeur de paie : il est compté ;
- un virement est dans le classeur, mais pas dans Banques : il n'est pas compté, et le programme dit où il est peut-être ;
- un paiement en monnaie étrangère n'a pas de montant en francs dans la fiche : il n'est pas compté.

## Ce qu'il lit

Les copies vérifiées de Banques ([banques.copie](../banques/copie.md)) : date, compte, montant, partenaire, catégorie, sous-catégorie, employé, mois. La fiche de l'année
([salaires.fiche](fiche.md)), avec tes corrections.

## Ce qu'il écrit

Rien. La fiche sur le disque n'est pas modifiée : elle est complétée à l'affichage et à l'export.

## Ce qui casse si on le change

- **Tous les comptes ou aucun** : prendre un compte vérifié et laisser les autres au classeur compterait des virements deux fois, ou les oublierait.
- **La catégorie** : une ligne est un salaire si Banques donne un employé, ou si la catégorie commence par `CATEGORIE_SALAIRES` de [config](../config.md). Renommer la
  catégorie dans Banques viderait la page. Un paiement classé ailleurs est gardé seulement si la fiche le connaît aussi.
- **La date** : l'écart accepté est `TOLERANCE_JOURS_INFOS` (3 jours). Plus large, deux paiements du même montant pourraient être confondus.
- **Bonus, prêt et frais** sont reconnus dans la sous-catégorie de Banques. Une correction faite dans la fiche passe toujours avant.
- `SALAIRES_DEPUIS_LES_PAGES = False` dans [config](../config.md) rend les virements du classeur.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/paiements.py` (153 lignes)
- **Dépend de :** [banques.copie](../banques/copie.md), [banques.lecteurs](../banques/lecteurs.md), [config](../config.md), [employes](../employes.md), [salaires.fiche](fiche.md)
- **Utilisé par :** [salaires.etapes](etapes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `appliquer` : La fiche avec les virements de Banques si tous les comptes de l'année sont vérifiés, et « paiements » : {comptes, attend}.
- `source` : D'où viennent les virements affichés, en une phrase.
<!-- fin-auto -->
