# banques.lecteurs

## À quoi il sert

Lit un fichier de la banque et le transforme en lignes toutes semblables : date, libellé, contrepartie, IBAN, référence, montant, solde, référence de la banque. Trois formes sont reconnues d'après leurs titres de colonnes : le CSV de la ZKB, le CSV de Revolut (un fichier pour plusieurs comptes) et un Excel ou CSV simple (Date, Libellé, Partenaire, Solde, et soit Montant, soit Débit et Crédit).

Un paiement groupé de la ZKB est une ligne de total avec ses détails. Dans un Excel, ces détails sont sur une autre feuille (Date, Groupe, Bénéficiaire, Débit) : ils sont rattachés par la date, le libellé et le nombre entre parenthèses, « Debit salary (2) ». Le module contrôle que la somme des détails est égale au total. Il rétablit aussi un montant qu'Excel a pris pour une date (« 26.oct » était 26.10), mais seulement si un total ou les soldes voisins le confirment.

## Ce qu'il lit

Le fichier choisi, sans le modifier. Pour un Excel simple, le compte est lu dans le nom du fichier ou de la feuille (« BCV CHF »). La devise est lue dans le titre de la colonne Solde (« Solde CHF »).

## Ce qu'il écrit

Rien. Il rend les lignes, les réparations faites et les alertes à [banques.officiel](officiel.md).

## Ce qui casse si on le change

- **Titres de colonnes** : si la banque change les siens, le fichier est refusé avec la liste des formes acceptées. Il faut alors ajouter le nouveau titre ici.
- **Signe** : une sortie d'argent est négative, une entrée positive. Tous les totaux en dépendent.
- **Ordre de la feuille des détails** : deux paiements groupés de même nom le même jour sont départagés par leur ordre, le même que celui des transactions. Une somme fausse ou un détail sans paiement donne une alerte.
- **Réparation des montants** : accepter un montant non confirmé mettrait un chiffre deviné dans la liste officielle.
- **Revolut** : seules les transactions exécutées (`COMPLETED`) sont prises. Le montant retenu est `Total amount`, frais compris, car c'est lui qui explique le solde.
- L'ordre du fichier (récent d'abord ou ancien d'abord) est reconnu ; les lignes rendues vont toujours de la plus ancienne à la plus récente.
- Les tolérances (`CENTIME`) viennent de [config](../config.md) : elles sont les mêmes dans tout le programme et ne se changent que là.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/lecteurs.py` (366 lignes)
- **Dépend de :** [config](../config.md), [nuage](../nuage.md)
- **Utilisé par :** [banques.copie](copie.md), [banques.depot](depot.md), [banques.officiel](officiel.md), [banques.regles](regles.md), [banques.releve](releve.md), [banques.reprise](reprise.md), [banques.travail](travail.md), [onglet_banques](../onglet_banques.md), [pilote_actions](../pilote_actions.md), [salaires.paiements](../salaires/paiements.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `FormatInconnu` : Le fichier n'est pas un relevé reconnu.
- `Releve`
- `normaliser`
- `chf`
- `jour`
- `lire_date`
- `lire_montant`
- `montant_abime` : Le montant qu'Excel a pris pour une date : « 26.oct » était 26.10, « août.70 » était 8.70.
- `ligne`
- `tableau` : [(nom de la feuille, lignes)]. Un CSV n'a qu'une feuille, sans nom.
- `lire` : Un relevé par compte trouvé dans le fichier.
- `suit` : Vrai si le solde de la deuxième ligne découle de celui de la première. Un solde absent ne prouve rien.
- `groupe_juste` : Vrai si la ligne a des détails et si leur somme est exactement son montant.
<!-- fin-auto -->
