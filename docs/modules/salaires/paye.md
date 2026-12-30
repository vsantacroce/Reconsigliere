# salaires.paye

## À quoi il sert

Met chaque versement de la banque face à la fiche de salaire qu'il règle, pour la page « 4. Fiches et payé ». Il donne par employé et par mois : payé, date, fiche, écart
(payé moins fiche) et explication. La banque dit ce qui a été payé, la fiche dit pourquoi.

Un versement va au mois de la fiche, dans cet ordre :

1. une fiche du même mois avec exactement ce net ;
2. le mois écrit par la banque ou par toi dans l'étiquette du versement ;
3. le mois de la date, si sa fiche attend encore un paiement ;
4. une fiche d'un autre mois, pas encore payée, avec exactement ce net ;
5. sinon le mois de la date, avec « Pas de fiche » s'il n'y en a pas.

Ce qui règle une autre année est dans une colonne à part. Un versement dont l'employé n'est pas certain est sous « Sans nom » : le total reste celui de la banque.

## Ce qu'il lit

Les virements de [salaires.paiements](paiements.md), les fiches de [salaires.fiches_odoo](fiches_odoo.md), sinon le net et les postes de l'Excel de paie, et les étiquettes de
[banques.etiquettes](../banques/etiquettes.md).

## Ce qu'il écrit

Rien. Le document est écrit par [salaires.export_etapes](export_etapes.md).

## Ce qui casse si on le change

- **L'ordre ci-dessus** : chercher d'abord le net exact dans toute l'année mettrait un salaire de mars sur la fiche de janvier, quand les deux ont le même net.
- **Hors fiche** : l'Excel de paie ne contient pas les frais ni les prêts, ils sont montrés à part et ne font pas d'écart. Une fiche d'Odoo contient ses frais.
- **L'étiquette vient de Banques : Travail**, « Par employé » (décision D131). « ? » : déduite. « Salaire » sans mois quand c'est celui de la colonne. « Non classé » : la banque a payé un employé d'après l'Excel
  de paie, mais Travail ne le range pas dans ses versements.
- **« À comparer »** : l'étiquette et la fiche ne disent pas la même chose (un autre mois, un bonus, des frais, un prêt). Un clic dit quoi. Rien n'est corrigé et l'écart ne change pas.
- **Une ligne d'étiquette et deux d'explication au plus** : chaque ligne de trop rend tout le tableau plus petit. « 2 étiquettes » ou « 3 raisons » : le clic et le document les donnent toutes.
- **En retard** veut dire payé après le 10 du mois suivant (`SALAIRE_DU_MOIS_PRECEDENT_JUSQU_AU` dans [config](../config.md)).
- **Sans aucun virement connu**, une fiche n'est pas dite « Pas payé » : la page demande le relevé de la banque.
- **`versements` et `postes`** font partie de ce que tu vérifies : en retirer cacherait un changement après ta vérification.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/paye.py` (346 lignes)
- **Dépend de :** [banques.etiquettes](../banques/etiquettes.md), [config](../config.md), [salaires.fiches_odoo](fiches_odoo.md), [salaires.lecture_paie](lecture_paie.md)
- **Utilisé par :** [onglet_fiches](../onglet_fiches.md), [salaires.copie](copie.md), [salaires.etapes](etapes.md), [salaires.export_etapes](export_etapes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `cases` : `lus` : des versements de l'année sont connus, sinon une fiche n'est pas dite impayée. Les cases d'un employé : une par mois, ou une par fiche quand un mois en a plusieurs, plus ce qui règle une autre année.
- `jours`
- `dates`
- `lignes_detail` : Une ligne par case qui a quelque chose, dans l'ordre de COLONNES.
- `explication_courte` : Deux lignes au plus : s'il y en a davantage, « 3 raisons » puis la dernière. Le clic les donne toutes.
- `etiquette_courte` : Les étiquettes d'une case sur une seule ligne. « À préciser » passe avant l'étiquette déduite qu'il met en doute ; le clic les donne toutes.
- `tableau` : (titres des colonnes, [{code, libelle, mois}]) : la banque, la fiche, l'écart et l'explication en tête, puis les postes de la fiche.
- `versements` : Tous les versements de l'année, avec le mois de la fiche qu'ils règlent.
- `postes` : [employé, mois, poste, montant] de toutes les fiches montrées.
- `detail` : Les lignes de la petite fenêtre d'une case : les versements, la fiche, l'écart.
- `liste` : (colonnes, une ligne par employé). « Hors fiche » et « Autre année » ne sont là que si l'année en a.
<!-- fin-auto -->
