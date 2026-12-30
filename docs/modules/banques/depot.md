# banques.depot

## À quoi il sert

Reçoit les fichiers choisis avec « Ajouter un relevé ». Il reconnaît les relevés et les listes annotées, traite les relevés d'abord, puis lance les règles, et prépare un message par fichier : lignes ajoutées, déjà connues, complétées.

## Ce qu'il lit

Les fichiers choisis dans la fenêtre.

## Ce qu'il écrit

Rien lui-même : il appelle [banques.officiel](officiel.md), [banques.reprise](reprise.md) et [banques.regles](regles.md).

## Ce qui casse si on le change

- **Ordre** : une liste annotée traitée avant son relevé ne trouverait aucune ligne.
- Un relevé qui ajouterait des lignes à une page vérifiée est refusé, avec la page en cause.
- Un fichier refusé n'arrête pas les autres ; sa raison est dans le message.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/depot.py` (76 lignes)
- **Dépend de :** [banques.lecteurs](lecteurs.md), [banques.officiel](officiel.md), [banques.regles](regles.md), [banques.reprise](reprise.md), [verification](../verification.md)
- **Utilisé par :** [onglet_banques](../onglet_banques.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `ajouter` : Un message par fichier. Un fichier refusé n'arrête pas les autres. demander_compte(nom) rend « BCV-CHF » ou None.
<!-- fin-auto -->
