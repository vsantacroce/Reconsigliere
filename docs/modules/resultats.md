# resultats

## À quoi il sert

Relit le résultat de la dernière réconciliation pour en faire une page que tu peux vérifier : les transactions, les pièces sans
transaction, le résumé. La phrase de l'onglet Réconciliation en vient, même après avoir fermé puis rouvert le programme.

## Ce qu'il lit

`sorties/reconciliation.xlsx` : feuilles `reconciliation`, `pdf_sans_transaction` et `resume`. Il n'est relu que s'il a changé.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- Les noms des feuilles sont ceux qu'écrit [sorties](sorties.md) : les deux doivent changer ensemble.
- La première colonne nomme la transaction : changer l'ordre des colonnes ferait paraître toute la page changée.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/resultats.py` (54 lignes)
- **Dépend de :** [config](config.md), [copies](copies.md), [nuage](nuage.md)
- **Utilisé par :** [__main__](__main__.md), [chaine](chaine.md), [fenetre](fenetre.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `chemin`
- `lire` : {tableaux, phrase} du dernier lancement, ou None s'il n'y en a pas.
- `phrase`
<!-- fin-auto -->
