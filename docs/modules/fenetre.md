# fenetre.py : la fenêtre du programme

## À quoi il sert

L'interface que tu utilises sous Windows (tkinter, inclus dans Python ; sous Ubuntu il faut `python3-tk`). Treize onglets principaux,
un par élément, choisis dans une barre de boutons sur deux lignes (ordre et titres dans
[onglets_societe](onglets_societe.md)) :

- **Réconciliation** : choix du dossier de travail, compteurs de fichiers par dossier, bouton « Lancer la réconciliation »
  avec barre de progression et journal, boutons d'ouverture des résultats.
- **Banques** : construit par [onglet_banques](onglet_banques.md) ; relevés, liste officielle, liste de travail, historique.
- **Documents** : construit par [onglet_documents](onglet_documents.md) ; « Importer les documents », réglages IA, vue d'ensemble
  des fichiers importés et un sous-onglet par type de document. La fenêtre garde la logique d'import (`_importer`, `_reglages_ia`,
  choix manuel du type de page).
- **Données de l'employé** : construit par [onglet_employes](onglet_employes.md) ; douze carrés par employé, puis la page d'un employé et d'une année.
- **Salaires** : construit par [onglet_salaires](onglet_salaires.md) ; exercice, assurances, impôt à la source ([onglet_impot_source](onglet_impot_source.md)), lecture du classeur de paie,
  synthèse par employé, Générer, Ouvrir, Enregistrer sous….
- **Brevets** : chiffres des brevets, tableau par famille, points d'attention, journal, tableau de bord, classeur et dossier société.
- **Projets**, **Revenus**, **Plan comptable**, **Partenaires** : tableaux construits par [onglets_societe](onglets_societe.md).
- **Année comptable** : construire l'année, voir ses listes, valider et verrouiller, rouvrir, demander une modification, écarts,
  suggestions.
- **Apprentissage** : construit par [onglet_apprentissage](onglet_apprentissage.md) ; règles apprises de tes corrections, alertes,
  annuler, rétablir, reporter dans l'année ouverte.

En bas de chaque page, une ligne de cases ([ligne_chaine](ligne_chaine.md)) montre les étapes des données et leur état. Un clic ouvre la chaîne : la vue ([vue_chaine](vue_chaine.md)) prend la place de la page, sans avoir d'onglet à elle.

Les petites fenêtres `Journal`, `Changement` et `Ecarts` sont dans le même fichier.

La fenêtre se rouvre où elle était, à la même taille ([place_fenetre](place_fenetre.md)).

Au démarrage, la fenêtre utilise le OneDrive de l'entreprise s'il est là, propose d'y passer si le dossier est encore en local
(copie en arrière-plan par [nuage](nuage.md)), puis avertit si un autre PC a Reconsigliere ouvert ([presence](presence.md)).

Réconciliation, Brevets et Année comptable portent leur badge ici. Une réconciliation vérifiée ne peut pas être relancée avant d'être révoquée.
Une année comptable ne peut être vérifiée que si son plan comptable, ses partenaires, ses brevets, ses projets et ses revenus le sont.
Après « Vérifier et verrouiller » dans Année comptable, l'année vérifiée reste affichée ; la suivante s'ouvre et se choisit dans la liste. Pour une année pas encore construite, le bouton est gris et le dit, et seul « Construire depuis les fichiers… » reste actif.

## Ce qu'il lit

Le dossier de travail mémorisé ([installation](installation.md)), les imports via [importation.catalogue](importation/catalogue.md), l'état de la société ([societe](societe.md)) et des exercices
([exercices](exercices.md)) pour les afficher.

## Ce qu'il écrit

Rien lui-même : chaque bouton appelle un autre module (réconciliation via [__main__](__main__.md), import via
[importation.pipeline](importation/pipeline.md), journal et tableau de bord via [societe](societe.md), référentiels via
[exercices](exercices.md), réglages via [installation](installation.md)).

## Ce qui casse si on le change

- **Travail en arrière-plan** : la réconciliation et l'import tournent dans un fil séparé et parlent à la fenêtre par une file de messages.
  Toucher directement aux éléments de la fenêtre depuis ce fil fait planter tkinter de façon aléatoire.
- **Passage au OneDrive** : si un seul fichier n'a pas pu être copié, la fenêtre reste sur l'ancien dossier. Changer cela ferait
  travailler sur des données incomplètes.
- **Saisie pas enregistrée à la fermeture** (`_demander_fermeture`) : la croix montre la fiche d'employé, l'assurance ou la petite fenêtre concernée et demande avant de fermer. Seul ce que V a écrit compte (`saisie_en_attente`), pas les taux proposés. Une nouvelle page
  avec des cases doit y être ajoutée, sinon la croix perd ce qui y est écrit. La mise à jour automatique ne passe qu'avant l'ouverture de la fenêtre, jamais pendant.
- **Fermeture** (`_fermer`) : efface le signal de ce PC. Sans elle, l'autre PC avertit à tort pendant 15 minutes.
- **Barre de progression** : `NB_ETAPES = 5` doit suivre les lignes `N/5` de [__main__](__main__.md).
- **Imports tardifs** : pandas et le pipeline d'import ne sont chargés qu'au clic, pour que la fenêtre s'ouvre vite. Les remonter en
  haut du fichier ralentit l'ouverture.
- **Choix manuel du type de page** (`_demander_type`) : appelé par le pipeline quand ni les règles ni l'IA ne savent classer une page.
- **Onglets repérés par leur clé** : `self.cadres` (clé → cadre) et `self.actualisations` (clé → actualisation). Un nouvel onglet
  s'ajoute dans `ONGLETS` de [onglets_societe](onglets_societe.md), puis dans ces deux dictionnaires,
  et reçoit son contrat dans [contrats](contrats.md).
- **Barre d'onglets** : la rangée d'onglets de tkinter est cachée (style `SansOnglets.TNotebook`) car treize onglets ne tiennent pas
  sur une ligne ; les boutons `Onglet.TRadiobutton` la remplacent. Remettre la rangée d'onglets fait disparaître ceux qui dépassent.
- **Taille** : calculée par `onglets_societe.geometrie` selon l'agrandissement de Windows et bornée à l'écran. Les pages Réconciliation,
  La molette ne change la valeur d'aucun menu : avant la 0.28.2, faire défiler une page pouvait changer un état civil sans que tu le voies.
  Brevets et Année comptable sont dans un cadre qui défile (`_page_defilante`) ; la hauteur des lignes de tableau suit la police.
  Revenir à une taille fixe en pixels coupe le bas de la fenêtre à 125–150 %.
- C'est le point d'entrée de l'icône Windows (via [windows.demarrer](windows/demarrer.md)) : une erreur à l'import de ce module
  empêche le programme de s'ouvrir.
- **Badge d'Année comptable** : posé sur le verrou de l'année ([exercices](exercices.md)), il n'a pas d'historique dans `11_verifications`.
- **Taille du texte** : l'échelle vient d'[affichage](affichage.md). Au démarrage, si elle ne correspond pas à l'écran, le programme se rouvre une fois.
- **Boutons latéraux de la souris** : [navigation](navigation.md) retient les endroits visités ; choisir un autre dossier de travail les oublie.
- **`actualise`** : tkinter annonce un changement d'onglet après coup. Un onglet déjà actualisé ne l'est pas une deuxième fois, sinon le détail rouvert par un retour se refermerait.
- **`rafraichir_chaine`** recalcule la ligne du bas ; le badge de chaque page l'appelle quand il change.
- **Télécommande** : [pilote](pilote.md) regarde les demandes chaque seconde et place sa bande au-dessus de la page. Il est prévenu quand le dossier de travail est choisi (`_utiliser`).
- **Année du haut** : `_onglet_change` la donne à l'onglet qui s'ouvre ([annee_choisie](annee_choisie.md)). `montrer_onglet(onglet, année)` ouvre sur une autre année, pour un lien.
- **Notes** : [vue_notes](vue_notes.md) met son bouton dans la première place libre après les onglets, et sa bande au-dessus de la page. Avec quatorze onglets, il passe à la ligne suivante.
- **« Voir les listes de l'année »** ouvre l'année de l'onglet où est le bouton.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/fenetre.py` (1418 lignes)
- **Dépend de :** [__main__](__main__.md), [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [chaine](chaine.md), [config](config.md), [exercices](exercices.md), [importation.classement](importation/classement.md), [importation.ia](importation/ia.md), [importation.pipeline](importation/pipeline.md), [installation](installation.md), [ligne_chaine](ligne_chaine.md), [navigation](navigation.md), [nuage](nuage.md), [onglet_apprentissage](onglet_apprentissage.md), [onglet_banques](onglet_banques.md), [onglet_controle](onglet_controle.md), [onglet_documents](onglet_documents.md), [onglet_employes](onglet_employes.md), [onglet_salaires](onglet_salaires.md), [onglets_societe](onglets_societe.md), [pilote](pilote.md), [place_fenetre](place_fenetre.md), [presence](presence.md), [resultats](resultats.md), [societe](societe.md), [tableaux](tableaux.md), [verification](verification.md), [vue_chaine](vue_chaine.md), [vue_notes](vue_notes.md)
- **Utilisé par :** aucun module (point d'entrée)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `AnneeComptable` : L'onglet « Année comptable », vu par le choix de l'année et par les boutons latéraux de la souris.
- `Fenetre`
- `Journal` : Petite fenêtre pour ajouter un événement au journal de la société.
- `Changement` : Demande de changement : ajout, modification ou retrait d'un élément d'une liste du référentiel.
- `Ecarts` : Liste des écarts entre deux exercices.
- `lancer`
<!-- fin-auto -->
