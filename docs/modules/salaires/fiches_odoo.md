# salaires.fiches_odoo

## À quoi il sert

Lit les fiches de salaire sorties d'Odoo pour la page « 4. Fiches et payé » : un relevé Excel de toutes les fiches de l'année, ou des PDF. Chaque montant vient du fichier d'Odoo, à chaque affichage : rien n'est recopié à la main.

Le net affiché est celui du salaire, sans les notes de frais ni les arriérés d'une autre année versés en même temps. Le total de la fiche, frais compris, est une ligne à part.

**Ce qui n'est pas certain devient un point « À vérifier »** : une fiche illisible (elle n'est pas comptée), une fiche au nom d'un autre employé, un titre qui dit un
autre mois, des lignes dont la somme ne donne pas le brut ou le net, deux fiches le même mois (elles sont additionnées), un net différent de celui du classeur de paie, un PDF qui ne dit pas le même
net que le relevé Excel, une fiche présente dans deux relevés (elle compte une fois).

## Ce qu'il lit

`entrees/14_fiches_odoo/AAAA/*.xlsx`, le relevé Excel : un onglet par mois, avec les colonnes Employé, Fiche n°, Ligne, Code Odoo et Total (CHF). Les autres onglets
(récapitulatif, points à vérifier) ne sont pas lus. Les noms sont rapprochés de ceux de Données de l'employé, même écrits dans un autre ordre.

`entrees/14_fiches_odoo/AAAA/NOM/AAAA-MM.pdf`, une fiche par fichier, en français ou en anglais. Une deuxième fiche du même mois s'appelle `AAAA-MM_2.pdf`.
L'onglet ODOO du classeur de paie sert à comparer, et pour un employé qui n'a aucune fiche dans l'année.

## Ce qu'il écrit

Rien. Les PDF sont rangés par `outils/ranger_fiches_odoo.py`, que Claude lance : il découpe un PDF qui contient plusieurs fiches, n'écrase rien et refuse une page vérifiée.

## Ce qui casse si on le change

- **Le mois vient du nom du fichier** : dans certaines fiches, le titre est lisible à l'écran mais pas par l'ordinateur. Renommer un fichier déplace la fiche.
- **Le nom du dossier** est celui de Données de l'employé. Un autre nom crée un deuxième employé dans Salaires.
- **Le relevé Excel passe avant les PDF**, mois par mois et par employé. Un PDF au même net reste montré à côté.
- **Les rubriques du relevé** (`RUBRIQUES`) : seules celles qui font le net sont gardées, pas les bases, les plafonds ni les parts de l'employeur. Une retenue
  nouvelle dans Odoo manquerait, et la somme des lignes le signalerait.
- **L'année est celle du dossier** : un relevé 2025 rangé dans 2026 serait compté en 2026.
- **Les codes d'Odoo** : 5000 est le brut, 6500 le total de la fiche, de 6000 à 6499 les notes de frais. Un autre numéro dans Odoo rend la fiche illisible ou fausse, et la
  somme des lignes le signale.
- Un PDF remplacé est relu : la mémoire du programme retient sa taille et sa date.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/fiches_odoo.py` (378 lignes)
- **Dépend de :** [config](../config.md), [employes](../employes.md), [nuage](../nuage.md), [salaires.calcul](calcul.md), [salaires.lecture_paie](lecture_paie.md)
- **Utilisé par :** [chaine](../chaine.md), [onglet_fiches](../onglet_fiches.md), [salaires.etapes](etapes.md), [salaires.paiements](paiements.md), [salaires.paye](paye.md)
- **Bibliothèques externes :** openpyxl, pypdfium2

Fonctions et classes publiques :

- `lire_texte` : {nom, periode, lignes: [{code, libelle, montant}]} du texte d'une fiche.
- `textes` : Le texte de chaque page d'un PDF.
- `frais` : Les notes de frais versées avec le salaire : elles sont dans le total de la fiche, pas dans le net du salaire.
- `total` : Ce que la fiche dit de verser, notes de frais comprises.
- `annees`
- `source`
- `lire` : ({employé : douze mois, chacun une liste de fiches}, points). Une fiche : {fichier, nom, lignes}, plus {numero, pdf} si elle vient du
- `libelle`
- `par_poste` : (titres des mois, [{code, libelle, mois}]) : les mêmes postes pour tous les employés de l'année. 0 : la fiche n'a pas ce poste.
- `lignes` : Les fiches d'un employé sous la forme de l'onglet ODOO du classeur : une ligne par rubrique, une colonne par mois.
- `colonnes` : Les colonnes du tableau d'un employé : [(titre, fiches)], une par mois, ou une par fiche quand un mois en a plusieurs.
- `noms_des_pages` : {clé : nom} de Données de l'employé. Une page illisible est signalée là-bas : ici, le nom reste celui d'Odoo.
- `appliquer` : La lecture avec les fiches d'Odoo à la place de l'onglet ODOO du classeur, employé par employé. Le classeur ne sert plus qu'à comparer,
<!-- fin-auto -->
