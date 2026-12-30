# banques.officiel

## À quoi il sert

Tient la liste officielle d'un compte et d'une année. Seul l'ajout d'un relevé y écrit. Chaque ligne reçoit un numéro qui ne change jamais (12, et 12.1, 12.2 pour les détails d'un paiement groupé).

Quand tu ajoutes un relevé, les lignes déjà connues sont reconnues et les nouvelles sont ajoutées. Si le nouveau relevé en dit plus sur une ligne connue (nom, référence, détails d'un paiement groupé), la ligne est complétée, sans être comptée deux fois. Si le relevé contredit la liste (ligne changée, ligne disparue, ligne au milieu d'une liste déjà juste), rien n'est écrit et la différence est montrée.

Il calcule le solde initial, les entrées, les sorties, le solde final, et contrôle que chaque solde découle du précédent.

## Ce qu'il lit

Le relevé choisi (via [banques.lecteurs](lecteurs.md)) et le dossier `entrees/09_banques/COMPTE/AAAA/`.

## Ce qu'il écrit

Dans `entrees/09_banques/COMPTE/AAAA/` : `officiel.csv`, `etat.json` (empreinte, relevés ajoutés, alertes) et une copie de chaque relevé dans `releves/`. L'écriture passe par `ecrire_fichier` de [nuage](../nuage.md).

## Ce qui casse si on le change

- **Numéros** : ils relient chaque correction du journal à sa ligne. Les renuméroter attacherait les corrections à de mauvaises transactions. Une ligne plus ancienne ajoutée après coup reçoit donc un numéro plus grand que ses voisines.
- **Reconnaissance d'une ligne** (`_meme`) : par la référence de la banque, sinon par le montant et le solde, à un jour près. La rendre plus stricte crée des doublons quand le même relevé arrive en CSV puis en Excel.
- **Compléter une ligne** (`_completer`) : seulement un champ vide, un texte coupé (« … ») ou le début du nouveau texte. Date, montant, solde et numéro ne changent jamais. Si une ligne reçoit des détails, une correction déjà faite sur son total est refusée et reste visible dans l'historique : elle est à redonner sur les détails.
- **Totaux** : ils ne comptent que les lignes principales. Ajouter les détails compterait deux fois les paiements groupés.
- **Empreinte** : si `officiel.csv` est modifié à la main, l'onglet le dit et refuse d'y ajouter un relevé. « Refaire » rejoue les copies de `releves/` dans l'ordre (celui de `etat.json` pour deux ajouts dans la même seconde) et retrouve les mêmes numéros : ne renomme pas ces copies.
- **Page vérifiée** : un relevé qui ajouterait des lignes est refusé en entier, pour tous ses comptes. Un relevé qui compléterait des lignes est refusé aussi. Un relevé déjà connu ne change rien et passe. « Refaire » reste permis : il rétablit la liste, et la page montre sa copie.
- **Mois verrouillé** : une écriture nouvelle dans un mois verrouillé de [banques.releve](releve.md) fait refuser tout le relevé. Un relevé qui commence en janvier et répète les mois verrouillés à l'identique passe, et ajoute la suite.
- Un relevé en écart de solde est ajouté, avec un avertissement visible.
- Les tolérances (`CENTIME`) viennent de [config](../config.md) : elles sont les mêmes dans tout le programme et ne se changent que là.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/officiel.py` (355 lignes)
- **Dépend de :** [banques.lecteurs](lecteurs.md), [banques.releve](releve.md), [config](../config.md), [nuage](../nuage.md), [verification](../verification.md)
- **Utilisé par :** [banques.copie](copie.md), [banques.depot](depot.md), [banques.journal](journal.md), [banques.regles](regles.md), [banques.releve](releve.md), [banques.reprise](reprise.md), [banques.travail](travail.md), [onglet_banques](../onglet_banques.md), [pilote](../pilote.md), [pilote_actions](../pilote_actions.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `CompteInconnu` : Le nom du fichier ne dit pas de quel compte il s'agit.
- `RelevesDifferents` : Le relevé contredit la liste officielle : rien n'a été importé.
- `ListeModifiee` : officiel.csv n'est plus celui que le programme a écrit.
- `dossier`
- `page` : Le nom de la page dans l'historique des vérifications.
- `comptes` : {compte: années} pour lesquels une liste officielle existe.
- `a_plat`
- `ruptures` : Les lignes principales dont le solde ne découle pas de la ligne précédente.
- `importer` : Ajoute un relevé. Rend un bilan par compte et par année : ajoutees, connues, completees, alertes, reparations.
- `refaire` : Récrit la liste officielle en rejouant les relevés gardés, dans l'ordre où ils ont été ajoutés : mêmes numéros.
- `lire` : La liste officielle avec ses totaux et ses contrôles. Les totaux ne comptent que les lignes principales.
<!-- fin-auto -->
