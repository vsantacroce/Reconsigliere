# onglet_fiches

## À quoi il sert

Le détail d'un employé dans « 4. Fiches Odoo » : ses douze mois, puis, d'un clic sur un mois, la fiche PDF à côté des montants lus dedans. C'est là que tu contrôles
que les chiffres sont ceux du document.

## Ce qu'il lit

La vue préparée par [salaires.etapes](salaires/etapes.md), qui porte les fiches de chaque mois, et les PDF de `entrees/14_fiches_odoo` pour les montrer.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- Un employé dont les chiffres viennent encore du classeur de paie n'a pas de boutons de mois : il n'y a pas de PDF à montrer.
- Les libellés de la fiche ouverte sont ceux du PDF, en anglais si la fiche est en anglais. Le tableau des douze mois les donne en français.
- La liste et le tableau des mois viennent de [onglet_etapes](onglet_etapes.md) : un changement là-bas change aussi cette page.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_fiches.py` (89 lignes)
- **Dépend de :** [affichage](affichage.md), [apercu_pdf](apercu_pdf.md), [config](config.md), [onglet_etapes](onglet_etapes.md), [salaires.lecture_paie](salaires/lecture_paie.md)
- **Utilisé par :** [onglet_salaires](onglet_salaires.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `VueFiches` : Les douze mois de l'employé, puis, d'un clic sur un mois, sa fiche. « Tous les mois » revient au tableau.
<!-- fin-auto -->
