# ligne_chaine

## À quoi il sert

La ligne de cases en bas de chaque page. Une case par page, dans l'ordre des données : tout ce qui mène à la page affichée, elle-même (contour bleu), puis les pages qui l'utilisent
directement. Tu vois d'un coup d'œil où la chaîne s'arrête :

- **grise** : aucune donnée cette année-là ;
- **orange** : au moins une donnée n'est pas vérifiée, dans la page ou dans ce qui y entre ;
- **verte** : tout est vérifié.

Un clic sur une case ouvre la chaîne ([vue_chaine](vue_chaine.md)) avec cette case au milieu. « Revenir à… » rouvre la page de départ.

## Ce qu'il lit

Rien directement : les cases et leur état viennent de [chaine](chaine.md), les couleurs de [bandeau_verification](bandeau_verification.md), la page et l'année affichées de la fenêtre.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- **Les couleurs** ne se décident pas ici : la même règle sert au badge et à la chaîne. Une autre règle montrerait du vert sur une page qui attend.
- **Quand elle se recalcule** : après un changement de page, d'année ou de badge (`rafraichir`), et après un geste seulement si la page ou l'année a changé (`suivre`). Recalculer à chaque
  geste relirait les dossiers sans raison.
- Elle est cachée quand la chaîne est ouverte.
- **Toujours une seule ligne** (décision D99) : dans une fenêtre étroite, le texte rétrécit, puis les noms sont coupés. La version du programme passe en dessous si elle gêne, sur deux lignes si une seule serait coupée.
- Les documents extérieurs n'y sont pas, sauf les transactions bancaires et les fiches de paie Odoo de 4. Fiches et payé (décision D129) : tous les montrer ne tiendrait plus sur une ligne.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/ligne_chaine.py` (140 lignes)
- **Dépend de :** [affichage](affichage.md), [bandeau_verification](bandeau_verification.md), [chaine](chaine.md), [contrats](contrats.md), [vue_chaine](vue_chaine.md)
- **Utilisé par :** [fenetre](fenetre.md), [onglet_salaires](onglet_salaires.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `titre_court`
- `court`
- `LigneChaine`
- `construire`
<!-- fin-auto -->
