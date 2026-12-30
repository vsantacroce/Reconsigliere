# presence.py : quel PC a Reconsigliere ouvert

## À quoi il sert

Prévient quand Reconsigliere est ouvert sur deux PC avec le même dossier. Si les deux enregistrent le même fichier, OneDrive en garde
deux copies. C'est un avertissement, pas un blocage : OneDrive met un moment à transmettre l'information.

## Ce qu'il lit

Les fichiers `presence/<PC>.json` du dossier de travail. Un PC vu il y a plus de 15 minutes est considéré comme fermé.

## Ce qu'il écrit

`presence/<PC>.json` pour ce PC : son nom et l'heure, toutes les 5 minutes. Le fichier est effacé à la fermeture de la fenêtre.

## Ce qui casse si on le change

- **Un fichier par PC** : un fichier commun serait lui-même écrit par deux PC et créerait des copies en double.
- **Les durées** : le délai de 15 minutes doit rester plus long que le rafraîchissement de 5 minutes, sinon un PC ouvert passe pour fermé.
- **L'heure** est notée en temps universel : deux PC réglés sur des fuseaux différents se comprennent.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/presence.py` (59 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** [fenetre](fenetre.md), [pilote](pilote.md), [verification](verification.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `nom_pc`
- `signaler` : Note que ce PC utilise le dossier. À rappeler toutes les RAFRAICHIR_MINUTES.
- `autres` : Les autres PC vus depuis moins de PERIME_MINUTES.
- `retirer`
<!-- fin-auto -->
