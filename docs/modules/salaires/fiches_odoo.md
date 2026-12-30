# salaires.fiches_odoo

## À quoi il sert

Lit les fiches de salaire sorties d'Odoo, en PDF, pour la page « 4. Fiches Odoo ». Chaque montant vient du PDF, à chaque affichage : rien n'est recopié à la main.

Le net affiché est celui du salaire, sans les notes de frais versées en même temps. Le total de la fiche, frais compris, est une ligne à part.

**Ce qui n'est pas certain devient un point « À vérifier »** : une fiche illisible (elle n'est pas comptée), une fiche au nom d'un autre employé, un titre qui dit un
autre mois, des lignes dont la somme ne donne pas le brut ou le net, deux fiches le même mois (elles sont additionnées), un net différent de celui du classeur de paie.

## Ce qu'il lit

`entrees/14_fiches_odoo/AAAA/NOM/AAAA-MM.pdf`, une fiche par fichier, en français ou en anglais. Une deuxième fiche du même mois s'appelle `AAAA-MM_2.pdf`.
L'onglet ODOO du classeur de paie sert à comparer, et pour un employé qui n'a aucune fiche dans l'année.

## Ce qu'il écrit

Rien. Les PDF sont rangés par `outils/ranger_fiches_odoo.py`, que Claude lance : il découpe un PDF qui contient plusieurs fiches, n'écrase rien et refuse une page vérifiée.

## Ce qui casse si on le change

- **Le mois vient du nom du fichier** : dans certaines fiches, le titre est lisible à l'écran mais pas par l'ordinateur. Renommer un fichier déplace la fiche.
- **Le nom du dossier** est celui de Données de l'employé. Un autre nom crée un deuxième employé dans Salaires.
- **Les codes d'Odoo** : 5000 est le brut, 6500 le total de la fiche, de 6000 à 6499 les notes de frais. Un autre numéro dans Odoo rend la fiche illisible ou fausse, et la
  somme des lignes le signale.
- Un PDF remplacé est relu : la mémoire du programme retient sa taille et sa date.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/fiches_odoo.py` (219 lignes)
- **Dépend de :** [config](../config.md), [employes](../employes.md), [nuage](../nuage.md), [salaires.calcul](calcul.md), [salaires.lecture_paie](lecture_paie.md)
- **Utilisé par :** [salaires.etapes](etapes.md)
- **Bibliothèques externes :** pypdfium2

Fonctions et classes publiques :

- `lire_texte` : {nom, periode, lignes: [{code, libelle, montant}]} du texte d'une fiche.
- `textes` : Le texte de chaque page d'un PDF.
- `frais` : Les notes de frais versées avec le salaire : elles sont dans le total de la fiche, pas dans le net du salaire.
- `annees`
- `source`
- `lire` : ({employé : douze mois, chacun une liste de fiches}, points). Une fiche : {fichier, nom, lignes}. Une fiche illisible n'est pas comptée.
- `lignes` : Les fiches d'un employé sous la forme de l'onglet ODOO du classeur : une ligne par rubrique, douze mois.
- `appliquer` : La lecture avec les fiches PDF à la place de l'onglet ODOO du classeur, employé par employé. Le classeur ne sert plus qu'à comparer,
<!-- fin-auto -->
