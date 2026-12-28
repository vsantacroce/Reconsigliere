# banques.export

## À quoi il sert

Écrit l'Excel d'un compte et d'une année : totaux et contrôle, relevé bancaire, travail, historique. La feuille « Travail » montre le libellé corrigé quand il y en a un ; « Relevé bancaire » garde toujours celui de la banque.

## Ce qu'il lit

La liste qu'on lui donne : celle du jour ou une copie vérifiée ([banques.copie](copie.md)). La feuille « Totaux » dit si la page est vérifiée, et depuis quand.

## Ce qu'il écrit

`sorties/banques/Banque_COMPTE_AAAA.xlsx`, refait à chaque export. Une copie rouverte depuis le journal de la page va dans `sorties/verifications/`. Modifier cet Excel ne change rien dans Reconsigliere.

## Ce qui casse si on le change

- **Totaux en formules** : ils visent des colonnes précises (`I` de « Relevé bancaire », `E` et `G` de « Travail »). Déplacer une colonne fausse les totaux.
- La colonne « Montant compté » est vide pour le total d'un paiement détaillé, pour ne pas le compter deux fois.
- Si le fichier est ouvert dans Excel, l'export demande de le fermer.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/export.py` (103 lignes)
- **Dépend de :** [banques.journal](journal.md), [banques.travail](travail.md), [config](../config.md), [nuage](../nuage.md), [salaires.fiche](../salaires/fiche.md), [salaires.reconciliation](../salaires/reconciliation.md)
- **Utilisé par :** [banques.copie](copie.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `chemin_sortie`
- `ecrire` : `vue` : la liste de travail à écrire, celle du jour ou une copie vérifiée. `mention` : ajoutée en haut de la feuille Totaux.
<!-- fin-auto -->
