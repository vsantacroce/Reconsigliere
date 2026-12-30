# notes

## À quoi il sert

Les notes de V et ce qui est à corriger. Une note est attachée à un employé, à une page ou aux deux, pour une année ou pour toutes. Elle peut être une simple note, une chose à faire,
ou une chose faite.

## Ce qu'il lit

`entrees/15_notes`, un fichier par note (forme dans [donnees.md](../donnees.md)).

## Ce qu'il écrit

Le même dossier. Modifier une note ajoute le texte d'avant dans `versions` ; l'effacer met seulement une date dans `effacee`. Aucun autre dossier n'est touché : une page verrouillée le reste.

## Ce qui casse si on le change

- **Un fichier par note** : avec un seul fichier, deux PC sur le même OneDrive effaceraient les notes l'un de l'autre.
- **La date vue à l'écran est comparée à celle du fichier** avant d'écrire. Sans cela, une note changée entre-temps par Claude ou sur l'autre PC serait remplacée sans que tu le saches.
- **Un fichier illisible est nommé** dans la liste, jamais ignoré.
- **`ici`** décide où une note se voit : chez l'employé ouvert, sinon sur sa page. Le prénom et le nom peuvent être dans l'autre ordre, comme dans Banques.
- **`page`** est le nom d'un contrat ([contrats](contrats.md)). Renommer un contrat cacherait les notes de cette page ; elles restent dans la liste.
- Les vraies notes contiennent des noms et des montants : jamais dans le dépôt.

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
