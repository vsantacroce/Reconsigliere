# onglet_salaires

## À quoi il sert

L'onglet « Salaires » de la fenêtre. En haut : l'année, **Lire les documents** (lit le classeur de paie, met la fiche à jour et garde la lecture), **Exporter les étapes en Excel**, **Ouvrir le dossier**. En dessous, neuf pages, dans l'ordre du travail. Sur la première ligne :

1. Employés : salaires, allocations et primes par mois, calculés depuis « Données de l'employé » ([onglet_bruts](onglet_bruts.md)) ;
2. Assurances : les taux de chaque année, avec leur PDF ([onglet_assurances](onglet_assurances.md)). Le nom de l'employé ouvert dans la LPP est en haut de la fenêtre. Elle montre toutes les années, celle choisie en bleu : le choix de l'année est caché ;
3. Impôt à la source : le tableau de l'année ([onglet_impot_source](onglet_impot_source.md)). Elle partage l'année des autres pages ;
4. Fiches et payé : ce que la banque a payé face à la fiche d'Odoo, par employé et par mois, avec l'écart, son explication et un document à sortir ([onglet_fiches](onglet_fiches.md)).

La première ligne finit par le Calcul, la deuxième commence par la Réconciliation :

- 5\. Calcul ; 6. Réconciliation (page affichée en premier, avec le total à payer ou à récupérer, les frais, les années précédentes, les bonus et les organismes) ;
- À vérifier : tous les points, à lire en entier d'un clic ;
- Historique : ce qui a changé dans le classeur de paie entre deux lectures ;
- Excel fiduciaire : **Générer**, **Ouvrir**, **Enregistrer sous…**, **Ouvrir la fiche**, la synthèse et les restes de l'année précédente, comme avant.

Les années des contrats et l'année qui suit la dernière fiche sont proposées même sans classeur de paie ; chaque étape dit alors quoi déposer.

Chaque page a son badge ([bandeau_verification](bandeau_verification.md)) et attend les pages dont elle est calculée ([chaine](chaine.md)) : dans 1. Employés, chaque employé a son cadenas et attend sa page de « Données de l'employé » ; 5. Calcul attend les
sept assurances ; 6. Réconciliation, À vérifier et Excel fiduciaire attendent 4 et 5, car le net dû vient du calcul. Une page vérifiée montre sa copie, même si le classeur ou la fiche change ou disparaît.

Dans 4 à 6, les dernières colonnes portent le nom des pages d'où viennent les chiffres et disent, par employé, s'ils sont vérifiés, à vérifier, à revoir, ou pris dans l'Excel de paie.

## Ce qu'il lit

La dernière lecture ([salaires.lectures](salaires/lectures.md)), les fiches ([salaires.fiche](salaires/fiche.md)) et la liste des années (`salaires.exercices_disponibles`).
Tant que le classeur de paie n'est pas lu, la phrase sous l'année reprend le message de la page Fiches et payé : le lire s'il est déjà dans le dossier, sinon le déposer.

## Ce qu'il écrit

La fiche et la lecture (Lire les documents), l'Excel des étapes (Exporter), l'Excel de la fiduciaire (Générer), une copie choisie par toi (Enregistrer sous…).

Sur une page vérifiée, « Lire les documents » garde la nouvelle lecture mais ne réécrit pas la fiche ; le message le dit.

## Ce qui casse si on le change

- **`saisie_en_attente`** : seule une assurance où V a écrit garde sa page et son année. Des taux seulement proposés suivent l'année choisie en haut.
- **Les signes** (`_signes`) sont ceux du jour et ne font pas partie de la copie : sinon vérifier une source ferait passer la page à « À revoir ».
- **L'ordre des pages** est dans `PAGES`, leurs numéros dans `TITRES` de [salaires.etapes](salaires/etapes.md) et dans les contrats : un test vérifie qu'ils disent la même chose.
- Assurances et Impôt à la source ont leur propre badge ; celui des étapes est caché quand elles sont ouvertes.
- Construit par `construire(parent, fenetre)` et actualisé par `_onglet_change` de [fenetre](fenetre.md) (repéré par son widget).
- Les messages d'erreur viennent des exceptions `ClasseurAbsent`, `FormatInconnu`, `FichierOuvert` du paquet salaires.
- Si les virements sont illisibles, Employés, Fiches et payé et Calcul sont quand même lues et le message le dit.
- Le contenu affiché et le badge doivent venir de la même copie : `_montrer` remplit de nouveau la page si son état a changé ailleurs.
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.
- **Retour à la souris** : `lieu` dit ce qui est affiché et `aller` y retourne ([navigation](navigation.md)). Une nouvelle page qui a sa propre année ou son propre détail doit y être ajoutée.
- **Une seule année** pour toutes les pages (`v_annee`), prise en haut de la fenêtre ([annee_choisie](annee_choisie.md)). `annee_lue` est l'année des chiffres gardés : si elle diffère, la page est relue avant d'être montrée. Une assurance ouverte garde l'année de sa case.
- **`employe_montre`** donne le nom écrit en haut de la fenêtre ([annee_choisie](annee_choisie.md)) : vide quand aucun employé n'est ouvert.
- **4. Fiches et payé sans la ligne « Année et documents »** quand elle montre des fiches d'Odoo : ses boutons sont pour le classeur de paie, et le tableau a besoin de la place pour montrer sa dernière ligne, le total de la fiche.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_salaires.py` (527 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [chaine](chaine.md), [config](config.md), [contrats](contrats.md), [copies](copies.md), [employes](employes.md), [installation](installation.md), [ligne_chaine](ligne_chaine.md), [onglet_assurances](onglet_assurances.md), [onglet_bruts](onglet_bruts.md), [onglet_etapes](onglet_etapes.md), [onglet_fiches](onglet_fiches.md), [onglet_impot_source](onglet_impot_source.md), [salaires.bruts](salaires/bruts.md), [salaires.copie](salaires/copie.md), [salaires.etapes](salaires/etapes.md), [salaires.fiche](salaires/fiche.md), [salaires.lectures](salaires/lectures.md), [salaires.reconciliation](salaires/reconciliation.md), [tableaux](tableaux.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `OngletSalaires`
- `construire`
<!-- fin-auto -->
