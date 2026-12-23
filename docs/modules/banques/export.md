# banques.export

## À quoi il sert

Écrit l'Excel d'un compte et d'une année : totaux et contrôle, liste officielle, liste de travail, historique.

## Ce qu'il lit

La liste de travail et la liste officielle ([banques.travail](travail.md)).

## Ce qu'il écrit

`sorties/banques/Banque_COMPTE_AAAA.xlsx`, refait à chaque export. Modifier cet Excel ne change rien dans Reconsigliere.

## Ce qui casse si on le change

- **Totaux en formules** : ils visent des colonnes précises (`I` de la liste officielle, `E` et `G` de la liste de travail). Déplacer une colonne fausse les totaux.
- La colonne « Montant compté » est vide pour le total d'un paiement détaillé, pour ne pas le compter deux fois.
- Si le fichier est ouvert dans Excel, l'export demande de le fermer.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/export.py` (102 lignes)
- **Dépend de :** [banques.journal](journal.md), [banques.travail](travail.md), [config](../config.md), [nuage](../nuage.md), [salaires.fiche](../salaires/fiche.md), [salaires.reconciliation](../salaires/reconciliation.md)
- **Utilisé par :** [onglet_banques](../onglet_banques.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `chemin_sortie`
- `ecrire`
<!-- fin-auto -->
