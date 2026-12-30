# notes

## À quoi il sert

_À compléter._

## Ce qu'il lit

_À compléter._

## Ce qu'il écrit

_À compléter._

## Ce qui casse si on le change

_À compléter._

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/notes.py` (129 lignes)
- **Dépend de :** [config](config.md), [contrats](contrats.md), [nuage](nuage.md)
- **Utilisé par :** [pilote](pilote.md), [vue_notes](vue_notes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `NoteInvalide` : La note ne peut pas être écrite. Le message est montré à V, ou donné à Claude.
- `lister` : (les notes, dans l'ordre où elles ont été écrites ; les fichiers illisibles). Les notes effacées n'y sont pas.
- `lire`
- `meme_personne` : La banque écrit le prénom avant le nom : l'ordre ne compte pas.
- `ici` : Les notes à montrer à cet endroit : celles de l'employé ouvert, et celles de la page si elle ne montre pas un autre employé.
- `creer`
- `modifier`
- `effacer`
- `annuler` : Remet la note comme avant son dernier changement ; une note qui vient d'être écrite est effacée.
<!-- fin-auto -->
