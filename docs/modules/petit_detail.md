# petit_detail

## À quoi il sert

Petite fenêtre qui s'ouvre à côté d'un chiffre quand tu cliques dessus : elle montre de quoi il est fait. Une seule est ouverte à la fois, et sa case est en jaune (en bleu dans Fiches et payé, où le bleu veut dire choisi).
Elle se ferme d'un clic ailleurs, avec ✕, avec Échap ou en faisant défiler la page. Aujourd'hui dans [Impôt à la source](onglet_impot_source.md) et [Fiches et payé](onglet_fiches.md) ; faite pour servir aux autres pages.

## Ce qu'il lit

Rien. La page lui donne le titre, les lignes et les liens à montrer.

## Ce qu'il écrit

Rien. Elle marche donc aussi sur une page verrouillée.

## Ce qui casse si on le change

- **Elle s'ouvre quand le bouton de la souris est relâché** : l'appui ferme celle qui était ouverte. L'ouvrir à l'appui la refermerait aussitôt.
- **La page la ferme avant de se relire** ou de changer de vue : sinon elle montrerait les chiffres d'avant.
- Elle reste dans la fenêtre du programme : à gauche du chiffre, sinon à droite. Posée sans cette limite, elle serait coupée au bord.
- Le jaune veut dire « détail ouvert » : pas de vert ici, il est réservé à ce que tu as vérifié.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/petit_detail.py` (89 lignes)
- **Dépend de :** [affichage](affichage.md), [onglet_etapes](onglet_etapes.md), [tableaux](tableaux.md)
- **Utilisé par :** [onglet_fiches](onglet_fiches.md), [onglet_impot_source](onglet_impot_source.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `PetitDetail` : Une seule ouverte à la fois par page. `detail` : {titre, colonnes, lignes : [{valeurs, gras, trait}]}.
<!-- fin-auto -->
