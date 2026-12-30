# affichage.py : la même taille de texte sur tous les écrans

## À quoi il sert

Fait que les onglets, les titres, les textes et les colonnes grandissent ensemble quand Windows agrandit l'affichage (100, 125, 150 ou 200 %).
Il règle la netteté avant la première fenêtre, lit l'échelle de l'écran et la donne aux onglets pour leurs largeurs.

Si une fenêtre a été ouverte avant ce réglage, une partie du texte devient deux fois trop petite. Le programme le voit, se ferme et se
rouvre aussitôt, une seule fois. Cela n'arrive qu'avec un lanceur d'avant la version 0.21.1.

## Ce qu'il lit

L'agrandissement choisi dans Windows. Aucun fichier.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- **L'ordre** : `nettete` doit passer avant la toute première fenêtre, y compris « Mise à jour… » du [lanceur](windows/demarrer.md).
- **Les largeurs** : dans un onglet, une largeur de colonne ou de texte s'écrit `px(…)`, pensée à 100 %. Un nombre seul coupe le texte sur un
  écran agrandi.
- **La relance** n'a lieu qu'une fois. Sans cette limite, le programme pourrait se rouvrir sans fin.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/affichage.py` (71 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [cadenas](cadenas.md), [fenetre](fenetre.md), [ligne_chaine](ligne_chaine.md), [onglet_apprentissage](onglet_apprentissage.md), [onglet_assurances](onglet_assurances.md), [onglet_banques](onglet_banques.md), [onglet_bruts](onglet_bruts.md), [onglet_controle](onglet_controle.md), [onglet_documents](onglet_documents.md), [onglet_employes](onglet_employes.md), [onglet_etapes](onglet_etapes.md), [onglet_fiches](onglet_fiches.md), [onglet_impot_source](onglet_impot_source.md), [onglet_salaires](onglet_salaires.md), [onglets_societe](onglets_societe.md), [petit_detail](petit_detail.md), [pilote](pilote.md), [tableaux](tableaux.md), [vue_chaine](vue_chaine.md), [vue_lpp](vue_lpp.md), [vue_notes](vue_notes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `nettete` : À appeler avant la toute première fenêtre : Tk garde l'échelle lue à ce moment-là jusqu'à la fin du programme.
- `dpi_ecran` : Points par pouce annoncés par Windows, None ailleurs.
- `regler` : Lit l'échelle de la fenêtre ; px() et taille() s'en servent ensuite.
- `px` : Une largeur pensée à 100 %, agrandie comme le texte.
- `taille` : Taille d'une petite fenêtre, agrandie comme le texte et bornée à l'écran.
- `echelle_juste` : Faux si une fenêtre ouverte avant nettete() a laissé à Tk une échelle différente de celle de l'écran.
- `relancer` : Rouvre le programme dans un processus neuf, une seule fois. Vrai si c'est parti : celui-ci doit alors se fermer.
<!-- fin-auto -->
