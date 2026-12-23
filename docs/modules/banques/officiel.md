# banques.officiel

## À quoi il sert

Tient la liste officielle d'un compte et d'une année. Seul l'ajout d'un relevé y écrit. Chaque ligne reçoit un numéro qui ne change jamais (12, et 12.1, 12.2 pour les détails d'un paiement groupé).

Quand tu ajoutes un relevé, les lignes déjà connues sont reconnues et les nouvelles sont ajoutées. Si le relevé contredit la liste (ligne changée, ligne disparue, ligne au milieu d'une liste déjà juste), rien n'est écrit et la différence est montrée.

Il calcule le solde initial, les entrées, les sorties, le solde final, et contrôle que chaque solde découle du précédent.

## Ce qu'il lit

Le relevé choisi (via [banques.lecteurs](lecteurs.md)) et le dossier `entrees/09_banques/COMPTE/AAAA/`.

## Ce qu'il écrit

Dans `entrees/09_banques/COMPTE/AAAA/` : `officiel.csv`, `etat.json` (empreinte, relevés ajoutés, alertes) et une copie de chaque relevé dans `releves/`.

## Ce qui casse si on le change

- **Numéros** : ils relient chaque correction du journal à sa ligne. Les renuméroter attacherait les corrections à de mauvaises transactions. Une ligne plus ancienne ajoutée après coup reçoit donc un numéro plus grand que ses voisines.
- **Reconnaissance d'une ligne** (`_meme`) : par la référence de la banque, sinon par le montant et le solde, à un jour près. La rendre plus stricte crée des doublons quand le même relevé arrive en CSV puis en Excel.
- **Totaux** : ils ne comptent que les lignes principales. Ajouter les détails compterait deux fois les paiements groupés.
- **Empreinte** : si `officiel.csv` est modifié à la main, l'onglet le dit et refuse d'y ajouter un relevé. « Refaire » rejoue les copies de `releves/` dans l'ordre et retrouve les mêmes numéros : ne renomme pas ces copies.
- Un relevé en écart de solde est ajouté, avec un avertissement visible.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/officiel.py` (308 lignes)
- **Dépend de :** [banques.lecteurs](lecteurs.md), [config](../config.md), [nuage](../nuage.md)
- **Utilisé par :** [banques.depot](depot.md), [banques.journal](journal.md), [banques.regles](regles.md), [banques.reprise](reprise.md), [banques.travail](travail.md), [onglet_banques](../onglet_banques.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `CompteInconnu` : Le nom du fichier ne dit pas de quel compte il s'agit.
- `RelevesDifferents` : Le relevé contredit la liste officielle : rien n'a été importé.
- `ListeModifiee` : officiel.csv n'est plus celui que le programme a écrit.
- `dossier`
- `comptes` : {compte: années} pour lesquels une liste officielle existe.
- `ecrire_fichier` : Écrit à côté puis remplace : une écriture interrompue ne laisse pas de fichier tronqué.
- `a_plat`
- `ruptures` : Les lignes principales dont le solde ne découle pas de la ligne précédente.
- `importer` : Ajoute un relevé. Rend un bilan par compte et par année : ajoutees, connues, alertes, reparations.
- `refaire` : Récrit la liste officielle en rejouant les relevés gardés, dans l'ordre où ils ont été ajoutés : mêmes numéros.
- `lire` : La liste officielle avec ses totaux et ses contrôles. Les totaux ne comptent que les lignes principales.
<!-- fin-auto -->
