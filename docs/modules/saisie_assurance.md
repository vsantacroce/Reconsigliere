# saisie_assurance

## À quoi il sert

Traduit ce que V demande pour une assurance en cases de sa page : changer un taux, un plafond ou un montant de LPP, ajouter ou retirer une série de taux ou un employé de la LPP, joindre un PDF. Il donne aussi la forme écrite des taux (`en_texte`) à [onglet_assurances](onglet_assurances.md).

## Ce qu'il lit

Aucun fichier : il reçoit les cases de [onglet_assurances](onglet_assurances.md).

## Ce qu'il écrit

Rien. [onglet_assurances](onglet_assurances.md) enregistre ensuite, comme avec le bouton.

## Ce qui casse si on le change

- **La valeur d'avant est exigée** : si la case contient autre chose, tout est refusé. Une correction de V faite entre-temps serait sinon effacée.
- **Tout ou rien** : une seule case refusée et rien n'est enregistré.
- **L'ordre compte** : une série ajoutée peut être remplie par le changement suivant de la même demande.
- Les contrôles d'un taux sont ceux de la page ([assurances](assurances.md)) : un taux en pour mille est refusé ici aussi.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/saisie_assurance.py` (114 lignes)
- **Dépend de :** [assurances](assurances.md), [changements](changements.md)
- **Utilisé par :** [onglet_assurances](onglet_assurances.md), [vue_lpp](vue_lpp.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `unite`
- `en_texte`
- `appliquer` : (les séries après la demande, le nom du PDF à joindre ou rien, ce qui a été fait).
- `ajouter_serie` : Une série dès ce mois, avec les valeurs de celle d'avant.
<!-- fin-auto -->
