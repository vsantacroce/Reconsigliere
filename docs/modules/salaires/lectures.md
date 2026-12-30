# salaires.lectures

## À quoi il sert

Garde la trace de ce qui a été lu dans le classeur de paie. À chaque fois que le classeur a changé, il enregistre une copie des valeurs lues, avec la date et l'empreinte du fichier. En comparant deux copies, il montre ce qui a changé : employé, rubrique, mois, montant avant, montant après (page « Historique »). Il dit aussi si le classeur a été modifié depuis la dernière lecture.

## Ce qu'il lit

Les copies de `entrees/08_salaires/lectures/AAAA/` et le classeur de paie (pour son empreinte).

## Ce qu'il écrit

Un fichier `lecture_DATE-HEURE_EMPREINTE.json` par lecture différente dans `entrees/08_salaires/lectures/AAAA/`. Aucune copie n'est modifiée ni effacée. Relire un classeur identique n'ajoute rien.

## Ce qui casse si on le change

- Tout l'onglet Salaires (employés, fiches Odoo, calcul et réconciliation) s'affiche à partir de la dernière copie : changer sa forme rend les anciennes copies illisibles, et il faut relire le classeur.
- Un fichier abîmé ou à moitié synchronisé par OneDrive est ignoré ; la copie précédente est utilisée.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/lectures.py` (99 lignes)
- **Dépend de :** [config](../config.md), [nuage](../nuage.md), [salaires.lecture_paie](lecture_paie.md)
- **Utilisé par :** [onglet_assurances](../onglet_assurances.md), [onglet_salaires](../onglet_salaires.md), [pilote_actions](../pilote_actions.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `empreinte`
- `derniere` : {le, classeur, empreinte, valeurs} de la dernière lecture, ou None.
- `enregistrer` : Garde la lecture. Rend None si le classeur est identique à celui de la dernière lecture et donne les mêmes valeurs.
- `classeur_change` : Vrai si le classeur lu en dernier a été modifié ou retiré depuis.
- `historique` : Valeurs changées entre deux lectures successives, la lecture la plus récente d'abord.
<!-- fin-auto -->
