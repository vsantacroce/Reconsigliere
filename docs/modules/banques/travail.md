# banques.travail

## À quoi il sert

Construit la liste de travail : la liste officielle, avec les partenaires, catégories et notes du journal. Elle est recalculée à chaque affichage et n'est pas un fichier : elle ne peut donc pas s'écarter des montants de la banque.

Il contrôle chaque changement et refuse, avec une raison, ceux qui sont impossibles. Il donne l'état de chaque ligne (validé, proposé, à compléter), les totaux par catégorie, l'historique, la recherche et l'annulation.

## Ce qu'il lit

La liste officielle ([banques.officiel](officiel.md)) et les lots ([banques.journal](journal.md)).

## Ce qu'il écrit

Rien pour l'affichage. `corriger` dépose dans le journal ce que V a demandé à Claude ([pilote](../pilote.md)), à l'état « validé ». « Annuler ce changement » (`annuler`) et l'annulation d'une demande entière (`annuler_lot`) ajoutent un lot qui remet la valeur d'avant.

## Ce qui casse si on le change

- **`corriger` essaie tout le lot avant d'écrire** : un seul changement impossible et rien n'est déposé. La valeur d'avant est celle affichée, aussi quand c'est le nom donné par la banque ; si elle est fausse, le refus dit ce que l'écran montre.
- **`annuler_lot`** remet toutes les lignes de la demande, ou aucune si l'une d'elles a changé depuis.
- **Annuler deux fois de suite** : une fois le deuxième changement annulé, le premier peut l'être aussi. L'annulation elle-même s'annule encore, ce qui remet la valeur.

- **Champs modifiables** (`CHAMPS`) : libellé corrigé, partenaire, catégorie, sous-catégorie, employé, mois concerné, note. Y ajouter un montant ou une date permettrait de fausser les chiffres de la banque.
- **Ancienne valeur** : un changement dont l'ancienne valeur n'est plus la bonne est refusé. Sans ce contrôle, une correction tardive effacerait une correction plus récente.
- **Libellé corrigé** : il s'ajoute à côté du libellé de la banque, qui reste intact dans « Relevé bancaire ».
- **Proposé et validé** : une proposition ne remplace jamais une valeur validée.
- **Paiement groupé** : les corrections portent sur les détails, et les totaux par catégorie comptent les détails à la place du total. Si la somme des détails est fausse, c'est l'inverse.
- **Page vérifiée** : une correction datée pendant que la page était vérifiée est refusée, et le reste après « Déverrouiller ». Sans cela, déverrouiller appliquerait d'un coup des corrections que tu n'as pas revues.
- **Versement à un employé** (`versements_employes`) : une sortie d'argent classée en salaires, avec un employé, ou pas encore classée et nommée « Debit salary » par la ZKB. La catégorie que tu donnes passe avant le libellé de la banque. Le total d'un paiement groupé en est un si tous ses détails en sont. Cela ne sert qu'à la couleur : Salaires 5. Payé par la banque a sa propre règle.
- **À compléter** : une ligne sans catégorie, ou sans partenaire ni nom donné par la banque.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/travail.py` (211 lignes)
- **Dépend de :** [banques.journal](journal.md), [banques.lecteurs](lecteurs.md), [banques.officiel](officiel.md), [config](../config.md), [verification](../verification.md)
- **Utilisé par :** [banques.copie](copie.md), [banques.etiquettes](etiquettes.md), [banques.export](export.md), [banques.par_employe](par_employe.md), [banques.regles](regles.md), [banques.reprise](reprise.md), [onglet_banques](../onglet_banques.md), [pilote](../pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `AnnulationImpossible` : Le changement a été refusé, ou un autre l'a remplacé depuis.
- `CorrectionRefusee` : Une correction ne peut pas être appliquée. Le message dit laquelle et pourquoi.
- `construire` : Liste de travail, historique, totaux par catégorie et nombre de lignes par état.
- `corriger` : Dépose ce que V a dicté : [{numero, champ, avant, apres}]. Tout, ou rien si un seul changement serait refusé.
- `annuler_lot` : Annule tous les changements d'un lot, ou aucun si l'un d'eux a été remplacé depuis.
- `annuler` : Annule un seul changement.
- `versements_employes` : Les numéros des versements envoyés aux employés : classés en salaires, ou avec un employé, ou pas encore classés mais nommés « salary »
- `filtrer` : Lignes dans l'état demandé et contenant le texte, le montant ou le numéro cherché.
<!-- fin-auto -->
