# salaires.etapes

## À quoi il sert

Calcule la réconciliation et prépare les étapes 4 à 7 que la fenêtre et l'Excel affichent. La page 1. Employés vient de [salaires.bruts](bruts.md) ; ce module lui donne
seulement les bruts du classeur de paie, pour comparer.

Le net calculé est celui de [salaires.calcul](calcul.md) si les assurances de l'année sont vérifiées, sinon celui du classeur. Les pages « Payé par la banque » et « Calcul »
disent toujours d'où viennent leurs chiffres, et ce qui reste à vérifier pour ne plus dépendre du classeur.

- **Écart de calcul** = net calculé − net Odoo : la fiche de paie diffère du calcul.
- **Écart de paiement** = net Odoo − payé : la banque n'a pas versé ce que dit la fiche.
- **Résultat** = net calculé − payé : positif « à payer », négatif « à récupérer », moins de 0.05 « en ordre ».
- S'il manque le calcul, Odoo ou les virements, l'employé est « incomplet » et n'entre pas dans le total.

Les frais, les années précédentes et les bonus restent dans des blocs séparés. Le montant dû aux organismes (caisse AVS, LPP, LAA, impôt à la source) est calculé ; leurs paiements ne sont pas encore lus.

## Ce qu'il lit

La dernière lecture ([salaires.lectures](lectures.md)) et les fiches ([salaires.fiche](fiche.md)). Le net vient du calcul fait avec les taux vérifiés, sinon de l'onglet DEFINITIVE, le net Odoo de l'onglet ODOO, le payé des virements de Banques une fois vérifiés ([salaires.paiements](paiements.md)), sinon de la fiche, toujours avec tes corrections. Le détail payé mois par mois vient de l'onglet PAYé, donc sans tes corrections.

## Ce qu'il écrit

Rien : il rend les résultats à [onglet_salaires](../onglet_salaires.md) et à [salaires.export_etapes](export_etapes.md).

## Ce qui casse si on le change

- `SEUIL` (`SEUIL_EN_ORDRE` de config, 0.05) décide ce qui est « en ordre ».
- Un classeur rempli de zéros compte comme absent : c'est voulu, pour ne jamais afficher « en ordre » une année non remplie.
- `ORGANISMES` dit quels codes de DEFINITIVE vont à quelle caisse.
- Les restes et les bonus viennent de [salaires.reconciliation](reconciliation.md) : changer une règle là-bas change aussi la réconciliation.
- `TITRES` donne le titre et le numéro de chaque page, repris par la fenêtre et l'Excel. Les clés nomment l'historique des vérifications : ne pas les changer.
- Les tolérances (`SEUIL_EN_ORDRE`) viennent de [config](../config.md) : elles sont les mêmes dans tout le programme et ne se changent que là.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/etapes.py` (308 lignes)
- **Dépend de :** [config](../config.md), [salaires.lecture_etapes](lecture_etapes.md), [salaires.lecture_paie](lecture_paie.md), [salaires.paiements](paiements.md), [salaires.reconciliation](reconciliation.md)
- **Utilisé par :** [onglet_salaires](../onglet_salaires.md), [salaires.copie](copie.md), [salaires.export_etapes](export_etapes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `etat_de`
- `reconcilier` : Écarts et résultat par employé, frais, années précédentes, organismes et points à vérifier.
- `bruts_du_classeur` : {nom : douze bruts} du classeur de paie. Ils ne servent qu'à comparer : les salaires viennent des contrats.
- `vues` : Une vue par étape : titre, source, colonnes, lignes par employé, détail d'un employé, message si l'étape est vide.
<!-- fin-auto -->
