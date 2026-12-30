# place_fenetre

## À quoi il sert

Il rouvre la fenêtre du programme sur le même écran, à la même taille, en plein écran si elle l'était.

## Ce qu'il lit

`fenetre` dans les réglages de ce PC : la place (`1040x900+1920+20`) et si la fenêtre était agrandie.

## Ce qu'il écrit

Le même réglage, une seconde après chaque déplacement et à la fermeture. Rien dans le dossier de travail.

## Ce qui casse si on le change

- Si l'écran a été débranché, la fenêtre s'ouvre à sa taille normale sur l'écran principal. Sans ce contrôle, elle s'ouvrirait hors de vue.
- Une fenêtre réduite dans la barre des tâches garde la place d'avant.
- La taille d'avant l'agrandissement est gardée aussi : le bouton de Windows y revient.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/place_fenetre.py` (88 lignes)
- **Dépend de :** [installation](installation.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `lire` : (largeur, hauteur, gauche, haut). À gauche ou au-dessus de l'écran principal, la place est négative.
- `visible` : Le haut de la fenêtre est sur un écran branché : un deuxième écran a pu être retiré depuis.
- `agrandie`
- `agrandir`
- `Place`
<!-- fin-auto -->
