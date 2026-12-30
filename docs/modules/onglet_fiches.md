# onglet_fiches

## À quoi il sert

La page « 4. Fiches et payé ». Un clic sur un employé montre toute son année, un mois par colonne. En haut : ce que la banque a payé, la date, la fiche d'Odoo, l'écart et son
explication (salaire, bonus, frais, en retard, payé en plus…). En dessous : les postes de la fiche (salaire, AVS, LPP, impôt, net…). Les noms restent à gauche.

Un clic sur une case ouvre à côté les versements du mois et le détail de la fiche. Un mois qui a deux fiches a deux colonnes. Si un mois a un PDF, un clic sur son bouton
montre le PDF à côté de ses montants. **Sortir le document** écrit l'Excel de l'année.

## Ce qu'il lit

La vue préparée par [salaires.etapes](salaires/etapes.md) et [salaires.paye](salaires/paye.md), et les PDF de `entrees/14_fiches_odoo` pour les montrer.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- Un employé dont les chiffres viennent encore du classeur de paie n'a pas de boutons de mois : il n'y a pas de fiche à montrer.
- Les libellés de la fiche ouverte sont ceux du PDF, en anglais si la fiche est en anglais. Le tableau des douze mois les donne en français.
- La liste et le tableau des mois viennent de [onglet_etapes](onglet_etapes.md) : un changement là-bas change aussi cette page.
- **Les postes sont fixes** ([salaires.fiches_odoo](salaires/fiches_odoo.md), `POSTES`) : 0 veut dire que la fiche n'a pas ce poste, « – » qu'il n'y a pas de fiche ce mois-là.
- **Le bloc de la banque est violet**, puis vient une ligne vide qui ne se clique pas : demande de V, pour voir la différence avec la fiche.
- **Seule la case de l'écart est en couleur** : verte à 0, orange dès 0.01, aussi dans le total et dans la liste. C'est une exception que tu as demandée : ce vert n'a pas de ✔ et ne veut pas dire « vérifié ».
- **Un nom seulement proposé** se voit dans la petite fenêtre et dans la colonne « Noms à confirmer », sans couleur.
- **La petite fenêtre s'ouvre au relâchement de la souris** ([petit_detail](petit_detail.md)) : l'appui ferme celle qui était ouverte.
- **La case et le mois choisis sont en bleu** par des étiquettes posées sur le tableau. Bleu veut dire choisi, jamais vérifié.
- Colonnes, lignes et texte de ce tableau se resserrent selon la fenêtre, pour que les douze mois, le total et la dernière ligne se voient sans défiler. Une largeur réglée à la souris est gardée.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_fiches.py` (351 lignes)
- **Dépend de :** [affichage](affichage.md), [apercu_pdf](apercu_pdf.md), [config](config.md), [onglet_etapes](onglet_etapes.md), [petit_detail](petit_detail.md), [salaires.fiches_odoo](salaires/fiches_odoo.md), [salaires.lecture_paie](salaires/lecture_paie.md), [salaires.paye](salaires/paye.md), [tableaux](tableaux.md)
- **Utilisé par :** [onglet_salaires](onglet_salaires.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `VueFiches` : Les noms à gauche, l'année de l'employé à droite. Un mois qui a un PDF s'ouvre à côté de ses montants ; « Tous les mois » revient au tableau.
<!-- fin-auto -->
