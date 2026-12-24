# salaires.calcul

## À quoi il sert

Refait le calcul des salaires nets avec les taux vérifiés de l'onglet Assurances, dès que les sept assurances de l'année sont vérifiées. Avant, le calcul
du classeur de paie reste affiché et la page Calcul dit ce qui manque.

Pour chaque employé et chaque mois :

- cotisation = salaire soumis × taux du mois, arrondie à 5 centimes, part employé et part employeur séparées ;
- chômage, accidents et perte de gain : le salaire soumis s'arrête au maximum assuré, compté depuis janvier ;
- un salaire annuel sous le seuil « Aucune cotisation sous » ne paie ni AVS, ni chômage, ni PC Familles, ni allocations familiales ;
- net = brut − cotisations − LPP − impôt à la source, avec les autres rubriques du classeur.

Ces règles sont celles du classeur 2025. Chaque différence avec le classeur devient un point « À vérifier ».

## Ce qu'il lit

Les bruts, l'impôt à la source et les autres rubriques de la dernière lecture du classeur ([salaires.lectures](lectures.md)) ; les taux de `assurances.verifiees`
([assurances](../assurances.md)). Aucun taux ni maximum n'est écrit dans ce module.

## Ce qu'il écrit

Rien : il rend la lecture avec son calcul remplacé. Le calcul, la réconciliation, les organismes et le net dû de la fiche partent de là.

## Ce qui casse si on le change

- **L'arrondi à 5 centimes** et le maximum compté depuis janvier : les changer déplace les nets de quelques centimes et fait apparaître des écarts partout.
- **Révoquer une seule assurance** rend aussitôt le calcul au classeur : on ne mélange jamais des taux vérifiés et des taux qui ne le sont pas.
- Un employé sans brut dans le classeur garde le calcul du classeur vide ; un employé absent de la page LPP est signalé.
- Les tolérances (`SEUIL_EN_ORDRE`, `ARRONDI_SALAIRES`) viennent de [config](../config.md) : elles sont les mêmes dans tout le programme et ne se changent que là.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/calcul.py` (146 lignes)
- **Dépend de :** [assurances](../assurances.md), [config](../config.md), [salaires.lecture_etapes](lecture_etapes.md)
- **Utilisé par :** aucun module (point d'entrée)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `arrondir` : Aux 5 centimes les plus proches, comme l'ARRONDI.AU.MULTIPLE du classeur.
- `appliquer` : La lecture avec le calcul refait, et « calcul » : {fait, a_verifier, raison, points}. La lecture d'origine n'est pas modifiée.
- `nets` : {employé: net de l'année} si le calcul a été refait avec les taux vérifiés, sinon rien.
<!-- fin-auto -->
