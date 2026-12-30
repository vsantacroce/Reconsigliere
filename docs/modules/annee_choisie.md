# annee_choisie

## À quoi il sert

L'année écrite en gros en haut de la fenêtre, avec deux flèches et un menu où l'année choisie est marquée. Tous les onglets qui ont une année la montrent : Banques, Documents, Données de l'employé,
Salaires et toutes ses pages, Plan comptable, Partenaires, Année comptable, et la vue de la chaîne.

Une autre année peut être regardée dans un onglet : une bande orange le dit, avec un bouton pour revenir. L'onglet reprend l'année du haut dès qu'on en change. Une année
sans données donne une page vide avec « Rien pour 2027 ici » et les années remplies, jamais les chiffres d'une autre année.

À gauche de l'année, le nom de l'employé ouvert dans la page. Rien n'est écrit quand la page en montre plusieurs. Un nom long rétrécit, puis il est coupé : l'année reste entière.

Réconciliation, Brevets, Projets, Revenus et Apprentissage n'ont pas d'année : rien n'y change.

## Ce qu'il lit

Le réglage `annee` de ce PC ([installation](installation.md)) et, à l'ouverture du menu, les années qui ont des données ([chaine](chaine.md)).

## Ce qu'il écrit

Le réglage `annee`, à chaque changement : l'année est la même à la prochaine ouverture. Aucune donnée comptable.

## Ce qui casse si on le change

- **Un nouvel onglet avec une année** doit avoir `annee_montree` et `poser_annee`, sinon il reste sur une autre année que celle du haut. S'il a des cases à remplir, aussi
  `laisser_annee` et `saisie_en_attente`.
- **Une saisie pas enregistrée** garde sa page et son année, et la bande orange le dit. Changer l'année du haut pose la question seulement pour la page affichée.
- **Le nom de l'employé** vient de `employe_montre`, que chaque page peut avoir. Une nouvelle page qui ouvre un employé doit l'avoir, sinon le haut n'affiche rien.
- **Les notes** ([vue_notes](vue_notes.md)) suivent la page par `montrer_bande` : un changement de page qui ne l'appelle pas laisserait les notes de la page d'avant.
- `montrer_bande` passe après chaque geste et chaque changement d'onglet : elle doit rester rapide.
- Les onglets ne doivent plus remplacer une année vide par une autre : c'était la cause des onglets affichés sur des années différentes.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/annee_choisie.py` (157 lignes)
- **Dépend de :** [affichage](affichage.md), [chaine](chaine.md), [installation](installation.md)
- **Utilisé par :** [fenetre](fenetre.md), [onglet_assurances](onglet_assurances.md), [onglet_banques](onglet_banques.md), [onglet_controle](onglet_controle.md), [onglet_documents](onglet_documents.md), [onglet_impot_source](onglet_impot_source.md), [onglet_salaires](onglet_salaires.md), [onglets_societe](onglets_societe.md), [pilote](pilote.md), [vue_chaine](vue_chaine.md), [vue_notes](vue_notes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `retenue` : L'année gardée à la dernière fermeture, sinon l'année en cours.
- `proposees` : Les années d'un menu : celles qui ont des données, et celle qui est montrée, même vide.
- `rien`
- `AnneeChoisie`
<!-- fin-auto -->
