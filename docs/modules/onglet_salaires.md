# onglet_salaires

## À quoi il sert

L'onglet « Salaires » de la fenêtre. En haut : l'année, **Lire les documents** (lit le classeur de paie, met la fiche à jour et garde la lecture), **Exporter les étapes en Excel**, **Ouvrir le dossier**. En dessous, neuf pages :

- Assurances : les taux de chaque année, avec leur PDF ([onglet_assurances](onglet_assurances.md)). Elle montre toutes les années : le choix de l'année est caché ;
1. Employés ; 2. Payé par la banque ; 3. Fiches Odoo ; 4. Calcul ; 5. Réconciliation (page affichée en premier, avec le total à payer ou à récupérer, les frais, les années précédentes, les bonus et les organismes) ;
- À vérifier : tous les points, à lire en entier d'un clic ;
- Historique : ce qui a changé dans le classeur de paie entre deux lectures ;
- Excel fiduciaire : **Générer**, **Ouvrir**, **Enregistrer sous…**, **Ouvrir la fiche**, la synthèse et les restes de l'année précédente, comme avant.

L'année qui suit la dernière fiche est proposée même sans classeur de paie ; chaque étape dit alors quoi déposer.

Chaque page a son badge ([bandeau_verification](bandeau_verification.md)) et attend les pages dont elle est calculée ([chaine](chaine.md)) : 4. Calcul attend les
sept assurances ; 5. Réconciliation et À vérifier attendent 2, 3 et 4 ; Excel fiduciaire attend 2 et 4, car le net dû vient du calcul. Une page vérifiée montre sa copie, même si le classeur ou la fiche change ou disparaît.

## Ce qu'il lit

La dernière lecture ([salaires.lectures](salaires/lectures.md)), les fiches ([salaires.fiche](salaires/fiche.md)) et la liste des années (`salaires.exercices_disponibles`).

## Ce qu'il écrit

La fiche et la lecture (Lire les documents), l'Excel des étapes (Exporter), l'Excel de la fiduciaire (Générer), une copie choisie par toi (Enregistrer sous…).

Sur une page vérifiée, « Lire les documents » garde la nouvelle lecture mais ne réécrit pas la fiche ; le message le dit.

## Ce qui casse si on le change

- La page Assurances a un badge par case du tableau ; celui des étapes est caché quand elle est ouverte.
- Construit par `construire(parent, fenetre)` et actualisé par `_onglet_change` de [fenetre](fenetre.md) (repéré par son widget).
- Les messages d'erreur viennent des exceptions `ClasseurAbsent`, `FormatInconnu`, `FichierOuvert` du paquet salaires.
- Si les virements sont illisibles, les étapes 1, 3 et 4 sont quand même lues et le message le dit.
- Le contenu affiché et le badge doivent venir de la même copie : `_montrer` remplit de nouveau la page si son état a changé ailleurs.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_salaires.py` (421 lignes)
- **Dépend de :** [bandeau_verification](bandeau_verification.md), [config](config.md), [copies](copies.md), [installation](installation.md), [onglet_assurances](onglet_assurances.md), [onglet_etapes](onglet_etapes.md), [salaires.copie](salaires/copie.md), [salaires.etapes](salaires/etapes.md), [salaires.fiche](salaires/fiche.md), [salaires.lectures](salaires/lectures.md), [salaires.reconciliation](salaires/reconciliation.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `OngletSalaires`
- `construire`
<!-- fin-auto -->
