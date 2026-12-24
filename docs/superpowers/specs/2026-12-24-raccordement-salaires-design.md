# Banques, Employés et Impôt à la source reliés à Salaires : conception

Approuvée par V le 24.12.2026 (« oui »), avec l'option qui garde le classeur de paie en attendant les vérifications. Suite de
[la chaîne vérifiée](2026-12-24-chaine-contrats-design.md), livraison 2.

## Pourquoi

Une information n'entre qu'à un endroit. Les virements viennent de la banque, les salaires des contrats de travail, l'impôt de son tableau. Le classeur
de paie, qui répète tout cela, ne sert plus qu'à comparer.

## Ce qui change

| Page | Avant | Après |
|---|---|---|
| 5. Payé par la banque | virements de l'onglet Bank Transactions du classeur | lignes de Banques classées en salaires, avec l'employé, le mois et la catégorie |
| 6. Calcul | bruts et impôt du classeur | bruts, allocations et primes de 1. Employés ; impôt de 3. Impôt à la source |

Pages touchées ensuite : Réconciliation, À vérifier, Excel fiduciaire.

## Règles

1. **Jamais de mélange.** Une année passe aux pages quand toutes celles qu'il faut sont vérifiées : tous les comptes de l'année pour les virements ; 1. Employés et
   3. Impôt à la source ensemble pour le calcul. Avant, la page garde le classeur et l'écrit.
2. **Une correction de V sur un virement reste** (année, part de salaire, imputation de la fiche). Le virement de la banque est relié à la ligne de la fiche par
   l'employé, le montant et la date, à quelques jours près.
3. **Rien n'est deviné.** Un virement de salaire dont l'employé n'est pas certain, ou en monnaie étrangère sans montant en francs, n'est pas compté et devient un point
   à vérifier.
4. **Tout écart avec le classeur est signalé**, jamais corrigé : virement d'un seul côté, brut, impôt, net.
5. **Un seul réglage** (`SALAIRES_DEPUIS_LES_PAGES` dans `config.py`) rend tout au classeur.

## Façons de faire considérées

- **Garder le classeur en attendant (retenu par V)** : les chiffres restent lisibles pendant les vérifications.
- **Pages vides en attendant** : plus strict, mais plus rien à voir avant la fin.
- **Recopier les virements de Banques dans la fiche** : deux exemplaires qui peuvent s'écarter. Écarté : la fiche ne garde que les corrections.

## Hors de cette conception

Les paiements aux caisses (AVS, LPP, LAA) lus dans Banques.
