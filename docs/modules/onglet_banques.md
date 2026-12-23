# onglet_banques

## À quoi il sert

Affiche l'onglet Banques. « Tous les comptes » montre une ligne par compte : soldes, entrées, sorties, contrôle, lignes à compléter. Un clic ouvre le compte, avec trois pages : Liste de travail, Liste officielle, Historique. On peut filtrer par état et chercher un nom, un montant ou un numéro.

La fenêtre ne sert pas à saisir : tu dictes tes corrections à Claude. Elle relit le dossier toutes les 3 secondes et surligne en jaune ce qui vient d'arriver. La seule action possible sur une correction est « Annuler ce changement ».

## Ce qu'il lit

Les listes via [banques.travail](banques/travail.md) et [banques.officiel](banques/officiel.md).

## Ce qu'il écrit

Rien lui-même : les boutons appellent [banques.depot](banques/depot.md), [banques.export](banques/export.md), `officiel.refaire` et `travail.annuler`.

## Ce qui casse si on le change

- **Surveillance** : elle ne relit les listes que si un fichier a changé, et seulement quand l'onglet est affiché. Relire à chaque passage ralentirait la fenêtre.
- **Surlignage** : il dure jusqu'au changement de compte ou d'année.
- La ligne choisie et la position dans le tableau sont gardées quand une correction arrive.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_banques.py` (428 lignes)
- **Dépend de :** [banques.depot](banques/depot.md), [banques.export](banques/export.md), [banques.journal](banques/journal.md), [banques.lecteurs](banques/lecteurs.md), [banques.officiel](banques/officiel.md), [banques.travail](banques/travail.md), [config](config.md), [onglet_etapes](onglet_etapes.md), [salaires.fiche](salaires/fiche.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `OngletBanques`
- `construire`
<!-- fin-auto -->
