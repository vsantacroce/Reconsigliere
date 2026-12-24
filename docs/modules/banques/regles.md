# banques.regles

## À quoi il sert

Propose un partenaire et une catégorie pour les nouvelles lignes, sans IA : si le même IBAN, sinon le même nom, a déjà été validé, la même valeur est proposée. Les propositions attendent ton accord.

## Ce qu'il lit

Toutes les listes de travail, tous comptes et toutes années ([banques.travail](travail.md)).

## Ce qu'il écrit

Un lot de propositions dans le journal du compte, d'auteur « Règle ».

## Ce qui casse si on le change

- **Unanimité** : si le même nom a reçu deux valeurs différentes, rien n'est proposé. Retirer cette condition remplirait la liste de propositions fausses.
- Rien n'est proposé sur une page vérifiée.
- Une ligne déjà corrigée ou dont la proposition a été annulée n'est pas proposée de nouveau.
- Les chiffres du nom sont ignorés, car un numéro de facture change à chaque paiement.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/regles.py` (57 lignes)
- **Dépend de :** [banques.journal](journal.md), [banques.lecteurs](lecteurs.md), [banques.officiel](officiel.md), [banques.travail](travail.md), [verification](../verification.md)
- **Utilisé par :** [banques.depot](depot.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `proposer` : Dépose un lot de propositions pour les champs jamais touchés. Rend leur nombre.
<!-- fin-auto -->
