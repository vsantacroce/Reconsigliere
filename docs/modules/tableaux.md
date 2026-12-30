# tableaux

## À quoi il sert

Règle la taille de tous les tableaux du programme.

- **Colonnes à la souris** : tire le bord droit d'un titre. Seule cette colonne change ; si le tableau devient plus large que la fenêtre, il défile.
- **Ctrl + molette** : les cases, le texte et les petits carrés grandissent ou rétrécissent, dans tous les tableaux à la fois. Ctrl + 0 revient à la taille normale.
- **Quadrillage** : un trait autour de chaque case remplie.
- Une colonne de noms prend la largeur des noms. Seul un texte long (remarque, motif, explication) prend la place libre, tant que tu n'as rien réglé.

- **Total à droite, toujours visible** : quand les mois dépassent la fenêtre, la colonne du total (« Total » ou « Année ») reste au bord droit pendant que les mois défilent.
  Un clic sur ce total vaut un clic sur la case d'origine.
- **Total en bas, toujours visible** (`total_en_bas`) : quand la page est trop courte, la dernière ligne des douze mois d'un employé reste au bord du bas.

La page de cases d'[Impôt à la source](onglet_impot_source.md) suit les mêmes gestes. La grille de carrés de [Données de l'employé](onglet_employes.md) suit seulement
Ctrl + molette ; ses colonnes se règlent toutes seules.

## Ce qu'il lit

Les tailles choisies, dans les réglages de ce PC ([installation](installation.md)).

## Ce qu'il écrit

Les mêmes réglages, à chaque changement : l'agrandissement et, par tableau, la largeur de ses colonnes. Rien dans le dossier de travail : chaque PC a son écran, donc ses
tailles.

## Ce qui casse si on le change

- **Lignes serrées** (`SERRE`) : pour un tableau dont toutes les lignes doivent se voir ensemble, comme les douze mois de Banques. Même texte, lignes un peu moins hautes.
- **Tout nouveau tableau** passe par `regler`, une fois ses colonnes et ses défilements posés. Sinon il ne suit ni la souris, ni la molette, et n'a pas de quadrillage.
- **Une police dans un tableau** est `NORMAL` ou `GRAS`, jamais une taille écrite en nombre : elle ne suivrait pas la molette.
- **`apres`** est appelé après chaque dessin d'un tableau : 4. Fiches et payé y pose ses cases bleues. La copie du total prend le même style que le tableau, sinon ses lignes ne sont plus en face.
- La colonne gardée à droite est reconnue par son titre, « Total » ou « Année », en dernière position : un autre titre ou une autre place, et elle défile avec le reste.
- Un tableau est reconnu par ses titres sans les années : les renommer fait oublier ses largeurs, sans autre effet.
- Les largeurs sont gardées à 100 % : elles restent justes si l'agrandissement de Windows change.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/tableaux.py` (500 lignes)
- **Dépend de :** [affichage](affichage.md), [installation](installation.md)
- **Utilisé par :** [bandeau_verification](bandeau_verification.md), [fenetre](fenetre.md), [onglet_apprentissage](onglet_apprentissage.md), [onglet_banques](onglet_banques.md), [onglet_bruts](onglet_bruts.md), [onglet_controle](onglet_controle.md), [onglet_documents](onglet_documents.md), [onglet_employes](onglet_employes.md), [onglet_etapes](onglet_etapes.md), [onglet_fiches](onglet_fiches.md), [onglet_impot_source](onglet_impot_source.md), [onglet_salaires](onglet_salaires.md), [onglets_societe](onglets_societe.md), [petit_detail](petit_detail.md), [pilote](pilote.md), [vue_lpp](vue_lpp.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `installer` : À appeler une fois, avant de construire les onglets.
- `agrandir` : Tous les tableaux grandissent ou rétrécissent ensemble. 0 cran : retour à la taille normale.
- `au_changement` : `f` est appelée quand la taille change : pour ce qui n'est pas un tableau de colonnes, comme les petits carrés.
- `cote` : Une taille pensée à 100 %, agrandie comme l'écran et comme les tableaux.
- `Reglage` : Les largeurs d'un tableau. Celles choisies à la souris remplacent celles du programme.
- `ReglageGrille` : Les mêmes gestes pour des cases posées une à une. Les cases demandent peu de place : c'est la colonne qui décide.
- `regler` : À appeler quand les colonnes et les défilements du tableau sont posés, et chaque fois que ses colonnes changent.
<!-- fin-auto -->
