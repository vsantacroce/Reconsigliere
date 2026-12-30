# onglet_controle.py : l'onglet Contrôle canton

## À quoi il sert

L'onglet entre « Données de l'employé » et « Salaires ». Une ligne par employé et quatre cases : Salaire, Bonus, Début, Fin. Bleu : égal. Vert avec une coche : égal, et tu as vérifié
l'impôt et la page de l'employé. Rouge : différent, ou la personne n'est que d'un côté.

Un clic sur une ligne montre à droite les mois différents : contrat, canton, différence. À l'ouverture, c'est le premier employé différent. Deux boutons ouvrent ses contrats et la page de l'impôt.
Au-dessus, le badge de la page ([bandeau_verification](bandeau_verification.md)).

## Ce qu'il lit

La comparaison préparée par [controle_canton](controle_canton.md), pour l'année choisie en haut, et l'état des deux pages comparées ([chaine](chaine.md)).

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- **Le vert** vient de `bandeau_verification.egal`, jamais de la comparaison : des chiffres égaux ne sont pas des chiffres vérifiés.
- **Le badge** attend l'impôt, les pages des employés et l'absence d'écart.
- **Pas de phrase d'explication** sur la page (D103).
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) ou par le réglage des [tableaux](tableaux.md).
  Un nom long, « pas de contrat » et « pas au canton » prennent deux lignes : « Fin » et « Différence » restent entières, même avec les tableaux agrandis à 130 %.
- **Partage de la page** : la liste prend la largeur de ses cases, le détail le reste. `corps` garde la taille de la page (`grid_propagate(False)`) : sans cela,
  l'onglet s'ouvrait vide la première fois.
- **Retour à la souris** : `lieu` dit l'année et l'employé ouverts, `aller` y retourne ([navigation](navigation.md)).
- **`employe_montre`** donne le nom écrit en haut de la fenêtre ([annee_choisie](annee_choisie.md)) : vide quand aucun employé n'est ouvert.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_controle.py` (173 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [chaine](chaine.md), [controle_canton](controle_canton.md), [employes](employes.md), [impot_source](impot_source.md), [onglet_etapes](onglet_etapes.md), [tableaux](tableaux.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `en_deux_lignes` : Un texte long, coupé à l'espace le plus proche du milieu : la colonne reste étroite quand les tableaux sont agrandis.
- `OngletControle`
- `construire`
<!-- fin-auto -->
