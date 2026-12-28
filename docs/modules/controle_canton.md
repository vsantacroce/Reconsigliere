# controle_canton.py : les contrats et la fiche du canton, identiques ou non

## À quoi il sert

Pour une année, compare par employé ce que disent ses contrats et ce que donne la fiche du canton (IS-P2) : le salaire avec les allocations, le bonus, le mois de début et
le mois de fin. Chaque case dit « égal », « différent », ou reste vide s'il n'y a rien à comparer. Les mois qui diffèrent sont gardés avec les deux montants.

- **Qui est comparé** : une personne qui a un montant au canton, ou qui est soumise à l'impôt à la source selon ses contrats. Si elle n'est que d'un côté : « pas au canton »,
  « pas soumis » ou « pas de contrat ».
- **Salaire et bonus** : les totaux de janvier au dernier mois comparé, comme les carrés d'Impôt à la source. Une erreur corrigée le mois suivant donne « égal », mais se lit dans le détail.
- **Début et fin** : la fiche du canton n'a que des mois. C'est le premier et le dernier mois avec un salaire qui sont comparés, pas le jour.

## Ce qu'il lit

- Le tableau du canton et sa comparaison avec les contrats, par [impot_source](impot_source.md). Une page source vérifiée est lue dans sa copie, sinon c'est le fichier du jour.
- Le bonus du contrat est la partie « Primes » de [Données de l'employé](employes.md). Un bonus au canton sans prime notée est un écart.

## Ce qu'il écrit

Rien. La page vérifiée est gardée par la [vérification](verification.md), sous `controle_canton/AAAA`.

## Ce qui casse si on le change

- **`ecarts`** bloque la vérification de cette page et de 6. Calcul ([chaine](chaine.md)). Une case qui n'y serait plus laisserait passer un impôt calculé sur un mauvais salaire.
- **Un mois à 0.00** ne compte pas comme un mois payé : le canton l'écrit aussi après un départ. Le compter déplacerait la fin. Au milieu de l'année, il reste un écart de salaire.
- **« Égal »** ne veut pas dire vérifié : le vert est décidé par [onglet_controle](onglet_controle.md).
- **Le dernier mois comparé** vient d'[impot_source](impot_source.md) : sans lui, chaque employé serait différent jusqu'en décembre.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/controle_canton.py` (83 lignes)
- **Dépend de :** [config](config.md), [copies](copies.md), [impot_source](impot_source.md)
- **Utilisé par :** [chaine](chaine.md), [onglet_controle](onglet_controle.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `page` : Le nom de la page dans l'historique des vérifications.
- `contenu` : La page de l'année, ou None sans fiche du canton. Une page source vérifiée est lue dans sa copie.
- `differe` : Les cases de l'employé qui ne sont pas égales.
- `ecarts` : Ce qui empêche de vérifier cette page et le calcul : un texte par employé.
<!-- fin-auto -->
