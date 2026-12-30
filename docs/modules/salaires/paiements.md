# salaires.paiements

## À quoi il sert

Prend les virements aux employés dans Banques, vérifiés ou non ; la page « 4. Fiches et payé » nomme les comptes pas encore vérifiés. Ceux du classeur de paie
restent seulement si l'année n'a aucun compte dans Banques, si aucun salaire n'y est encore classé, ou si Banques ne peut pas être lu ; la page dit lequel.

Chaque ligne de Banques retrouve sa ligne dans la fiche par l'employé, le montant et la date. La fiche garde donc tes corrections : année, part de salaire, imputation.

**Rien n'est deviné.** Le nom vient de Travail, sinon de la banque s'il ne peut désigner qu'une personne connue (Données de l'employé, fiches d'Odoo). Ces cas deviennent un point « À vérifier » :

- l'employé d'une ligne n'est pas certain : le virement n'est compté pour personne, et reste montré sous « Sans nom » ;
- un virement est dans Banques, mais pas dans le classeur de paie de l'année, s'il y en a un : il est compté ;
- un virement est dans le classeur, mais pas dans Banques : il n'est pas compté, et le programme dit où il est peut-être ;
- un paiement en monnaie étrangère n'a pas de montant en francs dans la fiche : il n'est pas compté.

## Ce qu'il lit

Les comptes de Banques, copie vérifiée ou liste du jour ([banques.copie](../banques/copie.md)) : date, compte, montant, partenaire, catégorie, sous-catégorie, employé, mois. La fiche de l'année
([salaires.fiche](fiche.md)), avec tes corrections.

## Ce qu'il écrit

Rien. La fiche sur le disque n'est pas modifiée : elle est complétée à l'affichage et à l'export.

## Ce qui casse si on le change

- **Tous les comptes ensemble** : prendre un compte dans Banques et laisser les autres au classeur compterait des virements deux fois, ou les oublierait.
- **La catégorie** : une ligne est un salaire si Banques donne un employé, ou si la catégorie commence par `CATEGORIE_SALAIRES` de [config](../config.md). Les lignes « salary » de la
  banque pas encore classées comptent aussi, comme sur fond vert dans Travail. Renommer la
  catégorie dans Banques viderait la page. Un paiement classé ailleurs est gardé seulement si la fiche le connaît aussi.
- **La date** : l'écart accepté est `TOLERANCE_JOURS_INFOS` (3 jours). Plus large, deux paiements du même montant pourraient être confondus.
- **Bonus, prêt et frais** sont reconnus dans la sous-catégorie de Banques. Une correction faite dans la fiche passe toujours avant.
- `SALAIRES_DEPUIS_LES_PAGES = False` dans [config](../config.md) rend les virements du classeur.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/paiements.py` (196 lignes)
- **Dépend de :** [banques.copie](../banques/copie.md), [banques.etiquettes](../banques/etiquettes.md), [banques.lecteurs](../banques/lecteurs.md), [banques.par_employe](../banques/par_employe.md), [config](../config.md), [employes](../employes.md), [salaires.fiche](fiche.md), [salaires.fiches_odoo](fiches_odoo.md)
- **Utilisé par :** [salaires.etapes](etapes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `appliquer` : La fiche avec les virements de Banques, et « paiements » : {comptes, attend, erreur}. `attend` : comptes pas encore vérifiés. Tant qu'aucun
- `source` : D'où viennent les virements affichés, en une phrase.
<!-- fin-auto -->
