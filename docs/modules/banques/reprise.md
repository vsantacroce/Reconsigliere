# banques.reprise

## À quoi il sert

Reprend une liste que tu as annotée à la main (toutes les banques dans une feuille) : partenaire, catégorie, sous-catégorie, et une note avec « passé par » et la pièce. Ces valeurs deviennent les premières corrections, à l'état validé.

Chaque ligne est retrouvée par la référence de la banque, sinon par le montant et le solde, sinon par la date et le montant.

## Ce qu'il lit

L'Excel annoté : colonnes Banque, Date, Montant, Partenaire, Catégorie, et si elles existent Écriture comptable, Solde courant, Sous-catégorie, Passé par, Pièce jointe.

## Ce qu'il écrit

Un lot par compte et par année dans le journal. Les valeurs déjà corrigées ne sont pas touchées : reprendre deux fois la même liste ne change rien.

## Ce qui casse si on le change

- **Paiements identiques le même jour** : rien ne dit lequel est lequel. Seules les valeurs communes sont reprises ; les autres (la pièce, souvent) sont listées.
- **Total d'un paiement détaillé** : il n'est pas repris, sinon le paiement serait compté deux fois.
- Si une seule des pages à compléter est vérifiée, rien n'est repris, pour aucun compte.
- Une ligne sans correspondance unique est listée, jamais devinée.
- « À identifier » n'est pas une catégorie : la ligne reste à compléter.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/reprise.py` (147 lignes)
- **Dépend de :** [banques.journal](journal.md), [banques.lecteurs](lecteurs.md), [banques.officiel](officiel.md), [banques.travail](travail.md), [verification](../verification.md)
- **Utilisé par :** [banques.depot](depot.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `est_liste_annotee`
- `reprendre` : Dépose un lot validé par compte et par année. Une valeur déjà touchée n'est pas reprise.
<!-- fin-auto -->
