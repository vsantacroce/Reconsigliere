# cadenas

## À quoi il sert

Dessine le cadenas ouvert ou fermé que montrent le bouton du badge de tous les onglets et la liste des employés. Ouvert : la page n'est pas verrouillée. Fermé : elle l'est.

## Ce qu'il lit

Rien. L'état et la couleur lui sont donnés par la page qui le montre.

## Ce qu'il écrit

Rien. L'image est faite en mémoire, à la taille de l'écran, et gardée jusqu'à la fermeture.

## Ce qui casse si on le change

- **La couleur n'est pas choisie ici** : le vert vient du badge ([bandeau_verification](bandeau_verification.md)), donc seulement d'une page que tu as vérifiée.
- L'image est dessinée à la taille exacte de l'écran ([affichage](affichage.md)) : l'agrandir ensuite la rendrait floue à 200 %.
- **Un bouton gris a son image à lui**, plus claire : sans elle, Windows pointille le cadenas.
- Windows efface une image que le programme ne garde pas : le bouton n'aurait plus de cadenas.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/cadenas.py` (59 lignes)
- **Dépend de :** [affichage](affichage.md)
- **Utilisé par :** [bandeau_verification](bandeau_verification.md), [onglet_banques](onglet_banques.md), [onglet_bruts](onglet_bruts.md), [onglet_employes](onglet_employes.md), [onglet_impot_source](onglet_impot_source.md), [vue_lpp](vue_lpp.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `png` : L'image, sur fond transparent. `couleur` : « #rrggbb ».
- `image` : L'image prête à poser sur un bouton ou un texte. Elle est gardée avec la fenêtre : Tk l'effacerait sinon.
<!-- fin-auto -->
