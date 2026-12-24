# vue_chaine

## À quoi il sert

La vue qui dessine d'où vient chaque information et où elle va, avec l'état de chaque case (vérifié, à vérifier, en attente, à revoir).

Ce n'est pas un onglet : le bouton **Voir la chaîne**, en haut de chaque onglet, l'ouvre à la place de la page, qui se met au milieu, encadrée en bleu : à gauche ce qui entre, à droite où
ça va. Un clic sur une autre case la place au milieu. **Voir toute la chaîne** montre toutes les pages ; **Revenir à…** rouvre la page de départ,
comme un clic sur l'onglet resté surligné ;
**Ouvrir cette page** va à la page du milieu.

En bas, le contrat de la page du milieu : ce qui entre, ce qui sort et où, et tout ce qui changera si tu modifies cette page.

## Ce qu'il lit

Rien directement : les cases, les liens et les états viennent de [chaine](chaine.md) et de [contrats](contrats.md).

## Ce qu'il écrit

Rien. Les mêmes couleurs servent à l'[encart](encart_chaine.md) en haut de chaque page. On ne vérifie rien dans cette vue : la vérification se fait dans chaque page.

## Ce qui casse si on le change

- **L'image n'est jamais dessinée à la main** : un lien absent de l'image est un lien absent des contrats.
- **`page_affichee`** dit quelle page est à l'écran dans chaque onglet (étape de Salaires, type de document), et `montrer_page` y retourne. Un onglet qui
  gagne des sous-onglets doit y être ajouté, sinon le bouton ouvrirait la mauvaise case. Un test passe par tous les onglets. Impôt à la source est une page de Salaires avec son propre contrat et ses propres années.
- Les liens qui sautent par-dessus la page du milieu ne sont pas dessinés : ils ne la concernent pas. Ils sont dans « Voir toute la chaîne ».
- **Taille des cases** : elle vient de l'échelle commune d'[affichage](affichage.md), comme le texte.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/vue_chaine.py` (278 lignes)
- **Dépend de :** [affichage](affichage.md), [bandeau_verification](bandeau_verification.md), [chaine](chaine.md), [contrats](contrats.md)
- **Utilisé par :** [encart_chaine](encart_chaine.md), [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `page_affichee` : (contrat, année) de ce que montre l'onglet : l'étape de Salaires, le type de document, sinon l'onglet lui-même.
- `montrer_page` : Va à la page d'un contrat : son onglet, son année, son étape ou son type de document.
- `VueChaine`
- `phrase` : L'état d'une page en une phrase.
- `construire`
<!-- fin-auto -->
