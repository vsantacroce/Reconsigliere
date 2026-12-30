# importation/catalogue.py

## À quoi il sert
Relit ce qui a été importé pour l'onglet Documents, sans tkinter : liste des imports, sections trouvées,
état (OK ou à vérifier), vues par type filtrées par exercice, contrôles par type, arbre du bilan et du
compte de résultat.

Prépare aussi chaque page pour la vérification et refuse l'import d'un document qui changerait une page vérifiée (même exercice, même type, ou la
vue d'ensemble de cet exercice).

## Ce qu'il lit
Les classeurs `entrees/06_societe/imports/AAAA/*.xlsx` qui ont un onglet `meta` et un onglet `pages`
(ceux du pipeline d'import). Un classeur déposé à la main sans ces onglets est ignoré.

## Ce qu'il écrit
Rien.

## Ce qui casse si on le change
- Les noms d'onglets et de colonnes viennent de `importation/sorties.py` (`COLONNES`) : les changer là change ce qui est lu ici.
- `onglet_documents.py` utilise `Import` (source, exercice, nb_pages, methodes, etat, chemin_source, html,
  resume_sections), `charger`, `exercices`, `vue` et `arbre`.
- Les tolérances (`TOLERANCE_EQUILIBRE`) viennent de [config](../config.md) : elles sont les mêmes dans tout le programme et ne se changent que là.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/importation/catalogue.py` (284 lignes)
- **Dépend de :** [config](../config.md), [copies](../copies.md), [importation.classement](classement.md), [importation.sorties](sorties.md), [outils](../outils.md), [verification](../verification.md)
- **Utilisé par :** [chaine](../chaine.md), [importation.pipeline](pipeline.md), [onglet_documents](../onglet_documents.md), [pilote_actions](../pilote_actions.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `Import`
- `plage` : [3, 4, 5, 8] → « p.3–5, 8 ».
- `charger`
- `exercices`
- `vue` : Sources, contrôles et lignes d'un type de document, pour un exercice (None = tous).
- `arbre` : Bilan ou compte de résultat en arbre : rubrique › sous-rubrique › ligne.
- `page`
- `titre`
- `exercices_verifies`
- `contenu_ensemble` : Les documents d'un exercice : une ligne par document, ou None s'il n'y en a pas.
- `contenu` : La page d'un type de document : ses sources, ses contrôles et ses lignes, ou None si rien n'est importé.
- `exiger_import_possible` : Refuse un document qui changerait une page vérifiée de cet exercice.
<!-- fin-auto -->
