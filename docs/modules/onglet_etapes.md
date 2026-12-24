# onglet_etapes

## À quoi il sert

Affiche une étape de l'onglet Salaires : la liste des employés, puis, quand tu cliques sur un employé, son détail à la même place. « ←  Tous les employés » revient à la liste. La page Employés a aussi un bouton pour voir les taux et plafonds.

Son tableau à deux défilements sert aussi aux onglets [Banques](onglet_banques.md) et [Impôt à la source](onglet_impot_source.md).

## Ce qu'il lit

Une vue préparée par [salaires.etapes](salaires/etapes.md).

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- Les couleurs suivent l'état : orange « à payer », bleu « à récupérer », gris « incomplet ».
- Le nombre et l'ordre des colonnes viennent de la vue, pas de ce module.
- Les nombres marqués « valeur fixe » dans le code sont des réglages internes avec leur raison ; aucun n'est un taux ni un montant comptable.
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_etapes.py` (116 lignes)
- **Dépend de :** [affichage](affichage.md)
- **Utilisé par :** [bandeau_verification](bandeau_verification.md), [onglet_banques](onglet_banques.md), [onglet_employes](onglet_employes.md), [onglet_impot_source](onglet_impot_source.md), [onglet_salaires](onglet_salaires.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `lisible`
- `tableau` : Tableau avec défilement dans les deux sens.
- `colonnes`
- `VueEtape` : Deux pages au même endroit : la liste des employés, puis le détail de celui sur lequel on clique.
<!-- fin-auto -->
