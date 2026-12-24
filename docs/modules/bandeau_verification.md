# bandeau_verification.py : le badge en haut d'une page

## À quoi il sert

Montre l'état de la page et les deux boutons qui vont avec :

- **À VÉRIFIER** (gris) : « Vérifier cette page… » demande un commentaire facultatif.
- **✔ VÉRIFIÉ le…** (vert) : la page montre la copie gardée. « Révoquer la vérification… » demande un motif obligatoire.
- **COPIE VÉRIFIÉE MODIFIÉE** (rouge) : la copie a été retouchée hors du programme. La page montre le fichier actuel.

« Journal de la page » ouvre la liste des vérifications, révocations et modifications refusées, avec les explications. En choisissant une
copie, tu vois ce qui a changé depuis la copie précédente et tu peux l'ouvrir en Excel. Le même bandeau sert aux onglets Impôt à la source et Banques.

## Ce qu'il lit

L'historique tenu par [verification](verification.md) et le contenu que l'onglet lui donne.

## Ce qu'il écrit

Rien directement : les vérifications passent par [verification](verification.md), les copies Excel par le module de la page.

## Ce qui casse si on le change

- **La relecture juste avant de vérifier** : si le fichier a changé depuis l'affichage, rien n'est vérifié. La retirer permettrait de certifier
  des chiffres jamais vus. La comparaison porte sur ce qui était affiché au moment du clic, même si la page se recharge pendant la question.
- **`montrer` rend le contenu à afficher** : un onglet qui afficherait autre chose montrerait un badge sur des chiffres non vérifiés.
- Une page qui a des points à vérifier (total faux) demande une confirmation avant d'être certifiée.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/bandeau_verification.py` (224 lignes)
- **Dépend de :** [installation](installation.md), [onglet_etapes](onglet_etapes.md), [verification](verification.md)
- **Utilisé par :** [onglet_banques](onglet_banques.md), [onglet_impot_source](onglet_impot_source.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Page`
- `Bandeau`
- `Journal` : Tous les événements de la page, le plus récent en haut ; en dessous, ce qui a changé depuis la copie précédente.
<!-- fin-auto -->
