# banques.copie

## À quoi il sert

Fait d'un compte et d'une année une page que tu peux vérifier. Il prépare la copie complète gardée par la vérification (lignes officielles,
corrections, totaux, historique), la relit, la compare au contenu du jour et l'écrit en Excel.

Il dit aussi quoi montrer : la copie si la page est vérifiée, sinon la liste du jour. Avant de vérifier, il liste les points encore ouverts :
soldes faux, lignes à compléter, propositions à confirmer.

`du_jour` donne ce que montre chaque compte d'une année à [salaires.paiements](../salaires/paiements.md), et nomme les comptes pas encore vérifiés.

## Ce qu'il lit

La liste du jour ([banques.travail](travail.md)) et l'historique des pages vérifiées ([verification](../verification.md)).

## Ce qu'il écrit

Rien lui-même : l'Excel passe par [banques.export](export.md), dans `sorties/banques` pour la page affichée et dans `sorties/verifications` pour une copie du journal.

## Ce qui casse si on le change

- **La forme de la copie** : les copies déjà gardées doivent rester lisibles. On peut ajouter une information, pas en renommer ni en retirer une. Une copie d'avant la 0.32.0 n'a pas de libellé corrigé : il est lu comme vide. Salaires y lit le partenaire, la catégorie, l'employé et le mois.
- **Les valeurs comparées** : en retirer une cacherait un changement fait après la vérification.
- Une page vérifiée reste visible même si sa liste officielle a disparu du dossier.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/copie.py` (88 lignes)
- **Dépend de :** [banques.export](export.md), [banques.lecteurs](lecteurs.md), [banques.officiel](officiel.md), [banques.travail](travail.md), [config](../config.md), [verification](../verification.md)
- **Utilisé par :** [chaine](../chaine.md), [onglet_banques](../onglet_banques.md), [pilote](../pilote.md), [pilote_actions](../pilote_actions.md), [salaires.paiements](../salaires/paiements.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `comptes` : Comptes et années à montrer : ceux qui ont une liste officielle, et les pages vérifiées dont la liste aurait disparu.
- `contenu` : La liste de travail sous une forme que JSON sait garder. Les lignes officielles y sont déjà : inutile de les répéter.
- `relire` : Le contenu du jour, ou None si la liste officielle n'existe pas.
- `vue` : L'inverse de `contenu` : la forme qu'affichent l'onglet et l'Excel.
- `valeurs` : {« N° 12, Catégorie » : valeur}, pour comparer deux versions.
- `du_jour` : ({compte : contenu montré}, comptes pas encore vérifiés) : les transactions qui vont dans les autres pages, vérifiées ou non.
- `affichee` : (contenu à montrer, date de la vérification) : la copie si la page est vérifiée, sinon le contenu du jour.
- `exporter` : L'Excel de la page affichée.
- `exporter_copie`
<!-- fin-auto -->
