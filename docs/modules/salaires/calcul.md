# salaires.calcul

## À quoi il sert

Refait le calcul des salaires nets avec les taux de l'onglet Assurances, dès que les sept assurances de l'année sont remplies. Avant, le calcul
du classeur de paie reste affiché et la page Calcul dit ce qui manque.

Les salaires, allocations et primes viennent de « 1. Employés » et l'impôt de « 3. Impôt à la source ». **Ces chiffres passent toujours, vérifiés ou non** : la vérification
change le signe écrit à côté, pas le montant. Le classeur de paie sert à comparer : un brut, un impôt ou un net différent devient un point.

Il ne remplace un chiffre que si la page n'a rien du tout : aucun tableau d'impôt pour l'année, ou un employé sans contrat. La page Calcul dit alors ce qui en vient, et
un point nomme l'employé. Une année sans classeur de paie se calcule aussi.

Quand l'année ne peut pas encore se calculer sans classeur, `ce_qui_manque` le dit à la page « Calcul » : les assurances qui ont une case vide, sinon les contrats.

Pour chaque employé et chaque mois :

- cotisation = salaire soumis × taux du mois, arrondie à 5 centimes, part employé et part employeur séparées ;
- chômage, accidents et perte de gain : le salaire soumis s'arrête au maximum assuré, compté depuis janvier ;
- un salaire annuel sous le seuil « Aucune cotisation sous » ne paie ni AVS, ni chômage, ni PC Familles, ni allocations familiales ;
- net = brut − cotisations − LPP − impôt à la source, avec les autres rubriques du classeur.

Ces règles sont celles du classeur 2025. Chaque différence avec le classeur devient un point « À vérifier ».

## Ce qu'il lit

Les chiffres de 1. Employés ([salaires.bruts](bruts.md)), de l'impôt à la source ([impot_source](../impot_source.md)) et les taux ([assurances](../assurances.md)) : la copie si la page
est vérifiée, sinon ce qu'elle montre aujourd'hui. La dernière lecture du classeur ([salaires.lectures](lectures.md)), pour comparer ou pour ce que les pages n'ont pas. Aucun taux ni maximum n'est écrit dans ce module.

## Ce qu'il écrit

Rien : il rend la lecture avec son calcul remplacé. Le calcul, la réconciliation, les organismes et le net dû de la fiche partent de là.

## Ce qui casse si on le change

- **L'arrondi à 5 centimes** et le maximum compté depuis janvier : les changer déplace les nets de quelques centimes et fait apparaître des écarts partout.
- **Une assurance avec une case vide** rend le calcul au classeur : une case vide n'est pas un zéro.
- **Ce que le classeur remplace est écrit** sur la page et par employé. Le cacher ferait passer un chiffre de l'Excel pour un chiffre des contrats.
- La page ne peut être vérifiée que si les salaires déclarés au canton sont ceux des contrats ([impot_source](../impot_source.md)). Les montants, eux, passent toujours.
- Sans impôt nulle part pour l'année, les nets sont calculés sans impôt et un point le dit.
- Une ligne « Cor » remplie dans le tableau de l'impôt n'est pas comptée dans le net ; un point le dit.
- `SALAIRES_DEPUIS_LES_PAGES = False` dans [config](../config.md) rend les bruts et l'impôt du classeur, et n'accepte que des taux vérifiés.
- Un employé sans brut dans le classeur garde le calcul du classeur vide ; un employé absent de la page LPP est signalé.
- Les tolérances (`SEUIL_EN_ORDRE`, `ARRONDI_SALAIRES`) viennent de [config](../config.md) : elles sont les mêmes dans tout le programme et ne se changent que là.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/calcul.py` (254 lignes)
- **Dépend de :** [assurances](../assurances.md), [config](../config.md), [employes](../employes.md), [impot_source](../impot_source.md), [salaires.bruts](bruts.md), [salaires.lecture_etapes](lecture_etapes.md)
- **Utilisé par :** [salaires.etapes](etapes.md), [salaires.fiches_odoo](fiches_odoo.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `arrondir` : Aux 5 centimes les plus proches, comme l'ARRONDI.AU.MULTIPLE du classeur.
- `sans_classeur` : Une année sans classeur de paie : le calcul part des pages, le reste manque.
- `ce_qui_manque` : Ce qu'il faut remplir pour que l'année se calcule sans classeur de paie.
- `appliquer` : La lecture avec le calcul refait, et « calcul » : {fait, a_completer, raison, points, pages, remplaces}. `pages` : vrai si les chiffres viennent
- `nets` : {employé: net de l'année} si le calcul a été refait, sinon rien.
<!-- fin-auto -->
