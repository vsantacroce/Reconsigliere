# banques.etiquettes

## À quoi il sert

Donne à chaque versement ses étiquettes, à gauche dans « Par employé » : « Salaire janvier », « Bonus », « Remboursement », « Allocations », « Prêt », « Correction ». Le mois est celui du salaire, pas celui du paiement.

Un « ? » veut dire que l'étiquette est déduite ou proposée. « À préciser » veut dire que rien ne dit ce que contient le montant. Un clic sur la ligne donne la raison.

## Ce qu'il lit

Dans cet ordre, la première source qui répond :

1. ce que tu as dicté dans la note : « Étiquettes : Salaire novembre, Bonus » ;
2. la colonne « Mois concerné » et la sous-catégorie de Travail ;
3. la référence écrite par la banque, comme « Month : 02feb + RMB » ;
4. le nom de la fiche de paie jointe, écrit dans la note ;
5. le libellé de la banque, seulement si rien d'autre ne parle : la BCV garde souvent un vieux libellé ;
6. la date du paiement.

Les limites (jours du mois, écart de montant) viennent de [config](../config.md).

## Ce qu'il écrit

Rien. Une étiquette dictée est une correction de la note, déposée dans le journal comme les autres.

## Ce qui casse si on le change

- **Mois déduit de la date** : jusqu'au 10, le salaire est celui du mois d'avant ; à partir du 20, celui du mois. Entre les deux, le mois n'est pas deviné.
- **Bonus** : jamais déduit d'un montant élevé. Un salaire de plus de 5 % au-dessus des salaires voisins est « À préciser ».
- **Même mois écrit deux fois** par la banque pour une personne : la fiche de paie jointe tranche, avec un « ? ».
- **`dans_la_note`** sert à la télécommande ([pilote](../pilote.md)) : elle remplace seulement la partie « Étiquettes : … ». Remplacer toute la note effacerait le nom de la fiche de paie.
- **La note plutôt que la sous-catégorie** pour tes étiquettes : la sous-catégorie change le calcul de Salaires 4. Fiches et payé, la note non. Un mois écrit dans une étiquette dit en revanche quelle fiche le versement règle.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/etiquettes.py` (129 lignes)
- **Dépend de :** [banques.releve](releve.md), [banques.travail](travail.md), [config](../config.md)
- **Utilisé par :** [banques.par_employe](par_employe.md), [chaine](../chaine.md), [onglet_banques](../onglet_banques.md), [pilote](../pilote.md), [salaires.paiements](../salaires/paiements.md), [salaires.paye](../salaires/paye.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `mois_ecrit` : Le mois nommé dans une étiquette : « Salaire février » → 2.
- `mois_de_la_date` : Un salaire part en fin de mois, ou au début du mois suivant. Entre les deux, rien n'est deviné.
- `de` : ([(étiquette, sûre)], raison) de chaque versement d'une personne, dans l'ordre des dates. `personne` faux : les versements sans nom.
- `dans_la_note` : La note avec ces étiquettes à la place des anciennes : « Salaire juin, Bonus » ou « Salaire juin + Bonus ». Le reste de la note est gardé.
- `texte` : « Salaire mai ? + Remboursement » : le point d'interrogation dit que l'étiquette est proposée.
<!-- fin-auto -->
