# chaine

## À quoi il sert

Dit où en est chaque page d'une année, et ce qu'il faut vérifier avant elle. Une page est :

- **vérifiée** : elle a son badge, ses chiffres n'ont pas changé et tout ce qui est avant elle est vérifié ;
- **à vérifier** : tout ce qui est avant elle est vérifié, il ne manque que ton contrôle ;
- **en attente** : une page avant elle n'est pas vérifiée ;
- **à revoir** : elle a son badge, mais ses chiffres ont changé depuis, ou une page avant elle n'est plus vérifiée ;
- **rien à vérifier** : elle est vide cette année-là.

Un document extérieur est couvert quand toutes les pages qui le lisent sont vérifiées. Banques, Assurances et Données de l'employé ont une page par compte, par assurance ou par employé :
la case est verte quand toutes le sont. Salaires 1. Employés aussi, et chacune de ses lignes n'attend que les contrats du même employé. Une année comptable validée couvre son plan comptable et ses partenaires.

`etapes` donne les cases de la ligne du bas ([ligne_chaine](ligne_chaine.md)) : tout ce qui mène à une page, elle-même, puis les pages qui l'utilisent.
Pour 4. Fiches et payé, deux documents de départ s'y ajoutent (décision D130) : « Transactions bancaires » et « Fiches de paie Odoo ». `contenu_depart` dit ce qu'ils contiennent : le nombre de versements aux
employés, le nombre de fiches et leur fichier. Sans donnée cette année-là, leur case est grise.

Le module place aussi les cases dans l'image : la page choisie au milieu, ce qui entre à gauche, là où ça va à droite.

## Ce qu'il lit

Les contrats ([contrats](contrats.md)), l'historique des vérifications ([verification](verification.md)) et le contenu du jour de chaque page, par
les mêmes modules que les onglets.

## Ce qu'il écrit

Rien. Il garde en mémoire ce qu'il a lu, tant que les fichiers ne changent pas.

## Ce qui casse si on le change

- **`etat_page`** donne l'état d'une seule page (une assurance, un compte, un employé). Toute couleur verte du programme vient de cette réponse.
- **La LPP** est vérifiée d'un seul verrou pour l'année, ou quand chaque mois de chaque employé est verrouillé ([lpp](lpp.md)). Un mois verrouillé qui a changé la met à revoir.
- **L'impôt à la source** suit la même règle : un verrou pour l'année, ou ses douze mois verrouillés. Un mois changé depuis la met à revoir ([impot_source](impot_source.md)).
- **`a_verifier_avant`** est la règle du badge de tous les onglets ([bandeau_verification](bandeau_verification.md)) et d'Année comptable : une erreur
  ici laisserait vérifier une page trop tôt, ou bloquerait tout.
- **Le contenu du jour** (`pages_du_jour`) doit être celui que l'onglet montre. Sinon une page juste paraîtrait changée. Un nouvel onglet s'ajoute ici.
- **`moment`** : pendant un affichage, chaque dossier n'est parcouru qu'une fois, sinon l'ouverture de Salaires devient lente sous Windows. Rien ne doit être écrit pendant ce temps.
- **`DEPARTS`** dit quels documents de départ sont montrés avec une page. Un document qu'aucune page de sa chaîne ne lit ferait échouer l'affichage.
- **La mémoire des lectures** dépend des dossiers surveillés : les salaires dépendent aussi de Banques, des assurances, des données des employés, des fiches PDF d'Odoo, et des vérifications de ces pages, de l'impôt à la source et de 1. Employés. Oublier un
  dossier montrerait un état ancien. Les écarts entre l'impôt et les contrats dépendent aussi des vérifications de ces deux pages.
- **Relevé bancaire** a une page par compte et par mois. Banques : Travail d'un compte n'attend que les douze mois de ce compte, pas ceux des autres.
- **5. Calcul** a une condition de plus : les salaires de l'impôt à la source doivent être ceux des contrats. Les écarts sont nommés parmi ce qui bloque son badge.
- **Une entrée « seulement pour comparer »** ne bloque pas la page et ne la place pas après sa source : Impôt à la source est au début de la chaîne.
- La réconciliation attend les années comptables qui couvrent les dates de ses transactions ; l'apprentissage attend la dernière année ouverte.
- Un classeur posé à la main dans `entrees/06_societe/imports`, sans passer par l'onglet Documents, remplit l'année comptable mais n'a pas de page
  Documents : la chaîne ne peut pas le montrer.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/chaine.py` (558 lignes)
- **Dépend de :** [apprentissage](apprentissage.md), [assurances](assurances.md), [banques.copie](banques/copie.md), [banques.etiquettes](banques/etiquettes.md), [banques.releve](banques/releve.md), [config](config.md), [contrats](contrats.md), [controle_canton](controle_canton.md), [copies](copies.md), [employes](employes.md), [exercices](exercices.md), [importation.catalogue](importation/catalogue.md), [impot_source](impot_source.md), [lpp](lpp.md), [onglets_societe](onglets_societe.md), [resultats](resultats.md), [salaires.bruts](salaires/bruts.md), [salaires.copie](salaires/copie.md), [salaires.fiches_odoo](salaires/fiches_odoo.md), [verification](verification.md)
- **Utilisé par :** [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [fenetre](fenetre.md), [ligne_chaine](ligne_chaine.md), [onglet_assurances](onglet_assurances.md), [onglet_banques](onglet_banques.md), [onglet_bruts](onglet_bruts.md), [onglet_controle](onglet_controle.md), [onglet_employes](onglet_employes.md), [onglet_impot_source](onglet_impot_source.md), [onglet_salaires](onglet_salaires.md), [vue_chaine](vue_chaine.md), [vue_lpp](vue_lpp.md), [vue_notes](vue_notes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Etat`
- `Case`
- `Vue`
- `moment` : Le temps d'un affichage : chaque dossier n'est parcouru qu'une fois. Rien ne doit être écrit pendant ce temps, l'état serait ancien.
- `pages_du_jour` : {nom de la page dans l'historique : valeurs du jour, ou None si elle est vide}.
- `contenu_depart` : Ce que contient un document de départ : « 116 fiches, Fiches_2026.xlsx » ou « 117 versements aux employés ». Vide sans données.
- `Chaine` : Les états d'un moment : chaque page n'est lue qu'une fois.
- `contrat_de` : « salaires/calcul/2025 » → (« salaires/calcul », 2025).
- `a_verifier_avant` : Pour le badge : les pages à vérifier avant celle-ci.
- `vue` : La chaîne centrée sur une page : colonne 0 au milieu, ce qui entre à gauche, là où ça va à droite.
- `etapes` : Les pages de la ligne du bas, étape par étape : tout ce qui mène à cette page, elle-même, puis celles qui l'utilisent directement.
- `vue_complete` : Toutes les pages, de l'extérieur jusqu'aux résultats. Une source extérieure est placée juste avant la page qui la lit.
- `annees` : Les années qui ont des données dans au moins un onglet.
<!-- fin-auto -->
