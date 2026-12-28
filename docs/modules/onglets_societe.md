# onglets_societe.py : les onglets, un élément par onglet

## À quoi il sert

Donne l'ordre des onze onglets de la fenêtre (Réconciliation, Banques, Documents, Salaires, Brevets, Projets, Revenus, Plan comptable,
Partenaires, Année comptable, Apprentissage) et la phrase qui explique chacun (pour Salaires : les étapes, employé par employé). Construit les onglets simples à tableau :

- **Projets** et **Revenus** : les lignes des onglets Projets et Revenus de `societe.xlsx`, avec un bouton pour ouvrir le classeur.
- **Plan comptable** et **Partenaires** : la liste de l'année choisie dans le référentiel de l'année (compte habituel de chaque
  partenaire, nombre d'écritures, part). Sans année construite, une phrase renvoie vers l'onglet « Année comptable ».

Calcule aussi la taille de la fenêtre : 1040 × 900 à 100 %, agrandie avec l'affichage de Windows, jamais plus grande que l'écran.

Chaque onglet a son badge « Vérifié » : une page par année pour Plan comptable et Partenaires, une seule page pour Projets, Revenus et Brevets. Une page
sans ligne ne peut pas être vérifiée. Le module prépare aussi le contenu de l'onglet Brevets, et celui des quatre listes pour
[chaine](chaine.md) (`contenu_liste`).

## Ce qu'il lit

`societe.xlsx` et le classeur des brevets via [societe](societe.md), le référentiel de l'année via [exercices](exercices.md), et l'historique des
pages vérifiées ([verification](verification.md)).

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- `ONGLETS` fixe l'ordre et les titres ; chaque clé doit avoir sa phrase dans `EXPLICATIONS` et son cadre dans [fenetre](fenetre.md).
  Les tests vérifient l'ordre et l'absence des anciens titres (« État de la société », « Exercices », « Assistant »).
- Les colonnes lues (`code`, `nom`, `type`, `partenaire`, `compte`, `libelle_compte`, `occurrences`, `part`) sont celles du
  référentiel écrit par [exercices](exercices.md) ; les renommer là-bas vide ces tableaux.
- `ONGLETS_PAR_LIGNE = 6` : la barre fait deux lignes ; avec onze onglets il reste une place.
- Les clés `plan`, `partenaires`, `projets`, `revenus` et `brevets` nomment aussi l'historique des vérifications : les changer fait perdre les badges.
- Le statut d'un brevet dépend de la date du jour : une page vérifiée peut donc signaler un changement sans que le classeur ait été touché.
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.
- **Retour à la souris** : `lieu` dit ce qui est affiché et `aller` y retourne ([navigation](navigation.md)). Pour ces onglets, l'endroit est l'année.
- **Année** : Plan comptable et Partenaires suivent celle du haut ([annee_choisie](annee_choisie.md)), même si elle n'est pas construite.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglets_societe.py` (280 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [copies](copies.md), [exercices](exercices.md), [societe](societe.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [chaine](chaine.md), [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `lignes_projets`
- `lignes_revenus`
- `lignes_referentiel` : Lignes d'une liste (PlanComptable ou Partenaires) du référentiel de l'année, et une phrase d'état.
- `geometrie` : Taille de la fenêtre en pixels : 1040 × 900 à 100 %, agrandie avec l'affichage de Windows, bornée à l'écran.
- `contenu_liste` : Le contenu du jour de Projets, Revenus, Plan comptable ou Partenaires, comme le montre son onglet.
- `OngletTableau` : Un onglet simple : phrase d'état, choix d'année facultatif, tableau, boutons.
- `remplir_projets`
- `remplir_revenus`
- `contenu_brevets` : Ce que montre l'onglet Brevets, ou None s'il n'y a aucune famille.
<!-- fin-auto -->
