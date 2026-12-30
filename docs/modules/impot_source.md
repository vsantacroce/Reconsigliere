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
mois, il le signale : c'est le moyen de voir un chiffre mal recopié. Il ne calcule pas l'impôt et ne le compare pas encore à la banque.
`du_jour` donne la copie de la page vérifiée, sinon le tableau du jour, à [salaires.calcul](salaires/calcul.md), qui retient l'impôt sur le net.

Il compare le tableau avec les contrats ([employes](employes.md)) : le salaire avec allocations d'un côté et PBI de l'autre, les primes d'un côté et PNR de l'autre,
pour les seuls mois où la personne est soumise à l'impôt à la source. La comparaison porte sur **les totaux de janvier au mois**, pas sur le mois seul : une erreur
corrigée le mois suivant redevient égale, et le premier mois rouge dit où l'écart commence. Des totaux différents au dernier mois comparé
ne bloquent pas cette page, qui se vérifie contre la page du canton : ils bloquent 5. Calcul. L'année finie se compare jusqu'en décembre, l'année en cours jusqu'au dernier mois rempli dans le tableau.

`detail` dit de quoi est fait un montant de la page, pour un employé ou pour tous, un mois ou l'année : c'est ce que montre un clic sur un chiffre.

Un mois se verrouille seul, pour tous les employés. Sa copie remplace le fichier partout : sur la page, dans [Contrôle canton](controle_canton.md) et dans 5. Calcul.

Si l'année est vérifiée ([verification](verification.md)), il refuse d'écrire un nouveau tableau. Si des mois sont verrouillés, il refuse seulement un tableau qui change l'un d'eux. Le refus est noté.

## Ce qu'il lit

`entrees/10_impot_source/impot_source_AAAA.xlsx`, onglet `tableau` (colonnes dans [donnees.md](../donnees.md)), et les données des employés de la même année.

## Ce qu'il écrit

Le même fichier, quand Claude y dépose les chiffres lus sur l'image. La fenêtre ne le modifie jamais.

`entrees/11_verifications/impot_source/mois_MM/AAAA` : le verrou d'un mois et sa copie, seulement après un clic de V.

`sorties/verifications/impot_source_AAAA_verifie_DATE.xlsx` : une copie vérifiée, rouverte depuis le journal de la page.

## Ce qui casse si on le change

- **Les titres de la première ligne** et les noms des rubriques doivent rester ceux du fichier : sinon l'onglet affiche « Lecture impossible ».
- **Une case vide n'est pas zéro** : remplir les vides par des zéros ferait croire que l'employé était présent.
- **Le nom du fichier** donne l'année ; un autre nom n'est pas trouvé.
- **`valeurs`** nomme chaque case (employé, rubrique, mois) : c'est ce que montrent les alertes et le journal de la page.
- **La forme rendue par `lire`** est aussi celle des copies vérifiées : une ancienne copie doit rester affichable.
- **`comparer`** sert aux carrés de la page et à [Contrôle canton](controle_canton.md), qui bloque la vérification de 5. Calcul : une tolérance plus large laisserait passer un impôt calculé sur un mauvais salaire.
- **`COMPARES`** dit ce qui est comparé. Enlever la ligne des primes les affiche sans les comparer.
- **`detail`** ajoute les lignes d'une même personne, comme la page : sinon le détail ne donnerait pas le montant cliqué.
- **La copie vérifiée** garde seulement le tableau. La comparaison est refaite avec les contrats du jour, même sur une page vérifiée. Les copies d'avant la version 0.28.5 contiennent
  aussi les contrats : ils sont ignorés, sinon un contrat modifié ferait passer la page à « À revoir ».
- **Les mois verrouillés** : `tenir` met leur copie à la place du fichier. Lire le fichier avec `lire` au lieu de `du_jour` donnerait des chiffres non vérifiés.
- **Une personne** est reconnue par son nom sans « (inactif) » : sinon un départ mettrait à revoir tous les mois verrouillés.
- `ecrire` remplace le fichier entier : relire l'année avant d'ajouter un mois.
- Les tolérances (`CENTIME`) viennent de [config](config.md) : elles sont les mêmes dans tout le programme et ne se changent que là.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/impot_source.py` (400 lignes)
- **Dépend de :** [config](config.md), [employes](employes.md), [verification](verification.md)
- **Utilisé par :** [chaine](chaine.md), [controle_canton](controle_canton.md), [onglet_controle](onglet_controle.md), [onglet_impot_source](onglet_impot_source.md), [pilote](pilote.md), [salaires.calcul](salaires/calcul.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `FormatInconnu` : Le fichier de l'année n'a pas la forme attendue.
- `FichierOuvert` : Le fichier de l'année est ouvert dans Excel.
- `chemin`
- `page` : Le nom de la page dans l'historique des vérifications.
- `annees` : Années qui ont un tableau ou un historique de vérification : une page vérifiée reste visible sans son fichier.
- `somme`
- `ecrire` : Écrit le tableau de l'année. `employes` : [{nom, PBI, PNR, IS, Cor, Barème : 12 valeurs chacun, annee : {rubrique: total}}].
- `exporter_copie` : Écrit en Excel la copie gardée par une vérification, pour la rouvrir sans toucher au tableau de l'année.
- `lire` : {employes, total, alertes} de l'année, ou None si le fichier n'existe pas.
- `MoisChange` : Le tableau n'est plus celui que V a sous les yeux : aucun mois n'a été verrouillé.
- `page_du_mois` : Le nom d'un mois (1 à 12) dans l'historique des vérifications.
- `mois_de` : « impot_source/mois_03/2026 » → 3. None pour la page de l'année.
- `contenu_du_mois` : Ce que garde la copie d'un mois : les cinq valeurs de chaque employé qui en a une ce mois-là.
- `valeurs_du_mois`
- `extraire_mois` : Les valeurs d'un seul mois, prises dans celles de l'année (voir `valeurs`).
- `verrous` : {mois : état} des mois verrouillés de l'année.
- `avancement` : (mois verrouillés, un mois verrouillé n'est plus comme sa copie).
- `tenir` : Le tableau, avec la copie de chaque mois verrouillé à la place du fichier. Sans fichier, il reste les mois verrouillés.
- `dernier_mois_fini` : 12 pour une année passée, le mois d'avant pour l'année en cours, 0 pour une année à venir.
- `verrouiller` : Verrouille ces mois pour tous les employés. `vu` : le tableau à l'écran ; si le fichier a changé depuis, rien n'est verrouillé.
- `contenu` : La page de l'année : le tableau, tel que la source le donne. C'est ce que garde une vérification.
- `comparer` : Le tableau avec sa comparaison aux contrats du jour, même s'il vient d'une copie vérifiée.
- `du_jour` : Le tableau qui va dans le calcul des salaires : la copie vérifiée de l'année ou de chaque mois verrouillé, sinon le fichier du jour.
- `dernier_mois` : Jusqu'où comparer : décembre pour une année finie, sinon le dernier mois rempli dans le tableau.
- `cumuls` : Le total de janvier à chaque mois.
- `etats` : Une case par mois : égal si les totaux depuis janvier sont les mêmes, écart sinon, vide s'il n'y a rien ce mois-là ou plus de tableau.
- `debut_ecart` : Le mois à partir duquel les totaux sont différents jusqu'au dernier mois comparé, ou vide s'ils y sont égaux.
- `detail` : De quoi est fait un montant de la page. `employe` vide : le total de tous ; `mois` : 0 pour janvier, None pour l'année.
- `lignes` : Lignes à afficher : le nom sur la première ligne de chaque employé, puis le total de tous les employés.
- `valeurs` : {« employé, rubrique, mois » : valeur}, pour comparer deux versions du tableau.
<!-- fin-auto -->
