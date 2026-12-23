# impot_source.py : le tableau de l'impôt à la source

## À quoi il sert

Garde le tableau de l'impôt à la source d'une année, de la même forme que celui du programme de paie. Pour chaque employé, cinq
lignes sur douze mois :

- **PBI** : le salaire, allocations pour enfants comprises.
- **PNR** : les prestations spéciales, comme les bonus.
- **IS** : l'impôt à la source.
- **Barème** : le code du barème du mois (par exemple A0N).
- **Cor** : les corrections.

Il recalcule le total de chaque ligne et le total de tous les employés. Si le total « Année » du fichier est différent de la somme des
mois, il le signale : c'est le moyen de voir un chiffre mal recopié. Il ne calcule pas l'impôt et ne le compare pas encore à la banque
ni à l'onglet Salaires.

## Ce qu'il lit

`entrees/10_impot_source/impot_source_AAAA.xlsx`, onglet `tableau` (colonnes dans [donnees.md](../donnees.md)).

## Ce qu'il écrit

Le même fichier, quand Claude y dépose les chiffres lus sur l'image. La fenêtre ne le modifie jamais.

## Ce qui casse si on le change

- **Les titres de la première ligne** et les noms des rubriques doivent rester ceux du fichier : sinon l'onglet affiche « Lecture impossible ».
- **Une case vide n'est pas zéro** : remplir les vides par des zéros ferait croire que l'employé était présent.
- **Le nom du fichier** donne l'année ; un autre nom n'est pas trouvé.
- `ecrire` remplace le fichier entier : relire l'année avant d'ajouter un mois.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/impot_source.py` (146 lignes)
- **Dépend de :** [config](config.md)
- **Utilisé par :** [onglet_impot_source](onglet_impot_source.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `FormatInconnu` : Le fichier de l'année n'a pas la forme attendue.
- `FichierOuvert` : Le fichier de l'année est ouvert dans Excel.
- `chemin`
- `annees`
- `somme`
- `ecrire` : Écrit le tableau de l'année. `employes` : [{nom, PBI, PNR, IS, Cor, Barème : 12 valeurs chacun, annee : {rubrique: total}}].
- `lire` : {employes, total, alertes} de l'année, ou None si le fichier n'existe pas.
- `lignes` : Lignes à afficher : le nom sur la première ligne de chaque employé, puis le total de tous les employés.
<!-- fin-auto -->
