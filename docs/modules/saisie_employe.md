# saisie_employe

## À quoi il sert

Traduit ce que V demande pour un employé en cases de sa page : changer une case, ajouter ou retirer une ligne, choisir le contrat d'un mois, joindre un PDF. Il dit aussi chaque changement en une phrase, avec la valeur d'avant et la nouvelle, et ce que le programme ferme tout seul (la fin du contrat précédent).

## Ce qu'il lit

Aucun fichier de données : il reçoit les cases de [onglet_employes](onglet_employes.md). Un PDF joint est pris dans `telecommande/fichiers` ([telecommande](telecommande.md)).

## Ce qu'il écrit

Rien. [onglet_employes](onglet_employes.md) enregistre ensuite, comme avec le bouton. Un PDF joint est gardé par [employes](employes.md).

## Ce qui casse si on le change

- **La valeur d'avant est exigée** : si la case contient autre chose que ce que Claude croit remplacer, tout est refusé. Sans cela, une correction faite par V entre-temps serait effacée.
- **Tout ou rien** : une seule case refusée et rien n'est enregistré.
- **Les numéros de ligne** sont ceux de l'écran avant la demande, comptés depuis 1.
- « 60'000 » et « 60000 » sont la même valeur (`pareil`).

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/saisie_employe.py` (170 lignes)
- **Dépend de :** [employes](employes.md), [telecommande](telecommande.md)
- **Utilisé par :** [onglet_employes](onglet_employes.md), [pilote](pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Faits`
- `pareil` : « 60'000 » et « 60000 » sont la même valeur.
- `dire` : Un changement en une phrase : la valeur d'avant et la nouvelle, sauf pour ce qui est ajouté ou retiré.
- `retirer` : Enlève une ligne. Les mois rattachés à un contrat enlevé reprennent celui du mois d'avant.
- `appliquer` : (les cases après la demande, ce qui a été fait). `en_vigueur` : le rang du contrat de chaque mois, avant la demande.
- `fermees` : Les lignes que le programme a fermées la veille d'une nouvelle ligne : V doit le voir aussi.
<!-- fin-auto -->
