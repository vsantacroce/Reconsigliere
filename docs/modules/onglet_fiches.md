# onglet_fiches

## À quoi il sert

Dans « 4. Fiches Odoo », un clic sur un employé montre toute son année : un poste par ligne (salaire, bonus, AVS, LPP, impôt, net…), un mois par colonne, et le total.
Les noms restent à gauche. Un mois qui a deux fiches a deux colonnes. Si un mois a un PDF, un clic dessus montre le PDF à côté de ses montants. C'est là que tu contrôles
que les chiffres sont ceux du document.

## Ce qu'il lit

La vue préparée par [salaires.etapes](salaires/etapes.md), qui porte les fiches de chaque mois, et les PDF de `entrees/14_fiches_odoo` pour les montrer.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- Un employé dont les chiffres viennent encore du classeur de paie n'a pas de boutons de mois : il n'y a pas de fiche à montrer.
- Les libellés de la fiche ouverte sont ceux du PDF, en anglais si la fiche est en anglais. Le tableau des douze mois les donne en français.
- La liste et le tableau des mois viennent de [onglet_etapes](onglet_etapes.md) : un changement là-bas change aussi cette page.
- **Les postes sont fixes** ([salaires.fiches_odoo](salaires/fiches_odoo.md), `POSTES`) : 0 veut dire que la fiche n'a pas ce poste, « – » qu'il n'y a pas de fiche ce mois-là.
- **La case et le mois choisis sont en bleu** par des étiquettes posées sur le tableau. Bleu veut dire choisi, jamais vérifié.
- Colonnes, lignes et texte de ce tableau se resserrent selon la fenêtre, pour que les douze mois, le total et la dernière ligne se voient sans défiler. Une largeur réglée à la souris est gardée.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_fiches.py` (242 lignes)
- **Dépend de :** [affichage](affichage.md), [apercu_pdf](apercu_pdf.md), [config](config.md), [onglet_etapes](onglet_etapes.md), [salaires.fiches_odoo](salaires/fiches_odoo.md), [salaires.lecture_paie](salaires/lecture_paie.md), [tableaux](tableaux.md)
- **Utilisé par :** [onglet_salaires](onglet_salaires.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `VueFiches` : Les noms à gauche, l'année de l'employé à droite. Un mois qui a un PDF s'ouvre à côté de ses montants ; « Tous les mois » revient au tableau.
<!-- fin-auto -->
