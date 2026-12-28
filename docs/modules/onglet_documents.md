# onglet_documents.py

## À quoi il sert
Construit l'onglet principal « Documents » de la fenêtre : bouton d'import, réglages IA, filtre d'exercice,
une Vue d'ensemble des fichiers importés et un sous-onglet par type (Plan comptable, Bilan, Compte de résultat,
Grand livre, Annexe, Autres pages) avec sources, contrôles et tableau.

Chaque page (vue d'ensemble ou type de document) a son badge pour l'exercice choisi. Avec « Tous », une phrase demande de choisir un exercice. Une page
vérifiée reste affichée même si le classeur importé disparaît.

## Ce qu'il lit
Rien directement sur le disque : tout passe par `importation.catalogue.charger(dossier)`, donc par les classeurs
de `entrees/06_societe/imports/AAAA`.

## Ce qu'il écrit
Rien. Il ouvre les fichiers (document source, classeur, page lisible) avec le programme habituel.

## Ce qui casse si on le change

- Un contrôle automatique juste est écrit en bleu, jamais en vert : le vert est réservé aux pages vérifiées.- `fenetre.py` appelle `construire(parent, fenetre)` et s'attend à `fenetre.btn_importer` créé ici, ainsi qu'à
  `actualiser()` et `lbl_etat` sur l'objet renvoyé.
- Il utilise `fenetre._importer`, `fenetre._reglages_ia`, `fenetre._ouvrir` et `fenetre.dossier`.
- `montrer_type` ouvre le sous-onglet d'un type : la vue de la chaîne s'en sert pour revenir à la bonne page.
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.
- **Retour à la souris** : `lieu` dit ce qui est affiché et `aller` y retourne ([navigation](navigation.md)). L'endroit est le type de document et l'exercice.
- **Exercice** : celui du haut à l'ouverture ([annee_choisie](annee_choisie.md)). « Tous » reste au choix, avec la bande orange.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_documents.py` (305 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [copies](copies.md), [importation.catalogue](importation/catalogue.md), [importation.classement](importation/classement.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `OngletDocuments`
- `construire`
<!-- fin-auto -->
