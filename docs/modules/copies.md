# copies

## À quoi il sert

Donne à toutes les pages vérifiées une forme commune : des tableaux. Il sait les garder sans rien perdre (dates comprises), comparer deux
versions d'une page pour dire quelle case a changé, et rouvrir une copie en Excel, une feuille par tableau. Impôt à la source et Banques ont leur
propre forme ; tous les autres onglets utilisent celle-ci.

## Ce qu'il lit

Rien : il reçoit les tableaux de la page.

## Ce qu'il écrit

`sorties/verifications/PAGE_verifie_DATE.xlsx`, quand tu cliques sur « Ouvrir cette copie » dans « Journal de la page ».

## Ce qui casse si on le change

- **La forme gardée** (`figer`, `relever`) : les copies existantes doivent rester lisibles.
- **Ce qui nomme une ligne** (`cle`) : les comptes ont un numéro, donc chaque case est comparée. Les écritures d'un grand livre et les virements n'ont
  pas de nom : la ligne entière est comparée, sinon une seule ligne ajoutée ferait paraître toutes les suivantes changées.
- Un texte qui commence par « = » est écrit comme texte, jamais comme formule.
- Les montants d'une copie sont écrits tels quels : rien n'est recalculé.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/copies.py` (110 lignes)
- **Dépend de :** [config](config.md), [nuage](nuage.md)
- **Utilisé par :** [apprentissage](apprentissage.md), [assurances](assurances.md), [bandeau_verification](bandeau_verification.md), [chaine](chaine.md), [controle_canton](controle_canton.md), [employes](employes.md), [importation.catalogue](importation/catalogue.md), [onglet_documents](onglet_documents.md), [onglet_salaires](onglet_salaires.md), [onglets_societe](onglets_societe.md), [resultats](resultats.md), [salaires.bruts](salaires/bruts.md), [salaires.copie](salaires/copie.md), [salaires.export_etapes](salaires/export_etapes.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `FichierOuvert` : La copie est déjà ouverte dans Excel.
- `figer` : La même chose sous une forme que JSON sait garder et rendre à l'identique.
- `relever` : L'inverse de `figer` : les dates redeviennent des dates.
- `tableau`
- `valeurs` : {« Plan comptable, 1020, Nom » : valeur}, pour comparer deux versions d'une page.
- `exporter` : Écrit en Excel la copie gardée par une vérification : une feuille par tableau, rien n'est recalculé.
<!-- fin-auto -->
