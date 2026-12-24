# Le contrat en vigueur, mois par mois : conception

Date : 24.12.2026. Image et liste des contrats de la chaîne montrées à V, accord de V le même jour. Construit sur la version 0.25.0.

## Pourquoi

V contrôle une année entière : pour chaque mois, quel contrat est en vigueur, ce qu'il donne, et le PDF à côté. Puis V verrouille l'année en bloc.

## Ce que V voit

- **La liste** : seulement les employés qui ont un contrat dans l'année. « + Nouvel employé… » avec le nom d'un ancien employé rouvre sa page.
- **À gauche** : douze lignes, un menu du contrat par mois, puis taux, vacances, salaire annuel, début, fin et salaire du mois ; le total en bas.
- **À droite** : les contrats de l'année et le PDF. Un clic sur un mois montre son contrat.
- Le reste de la page ne change pas : impôt à la source, état civil, enfants, primes, « À payer ». Le badge verrouille l'année.

## Règles

1. Un mois reprend le contrat du mois d'avant, janvier celui de décembre. Un contrat qui commence prend la suite à sa date.
2. Un choix de V vaut pour les mois suivants, d'une année à l'autre, jusqu'au prochain contrat ou jusqu'au départ.
3. Changement en cours de mois : les deux contrats comptent leurs jours civils, comme avant. V peut n'en choisir qu'un ; il compte alors tous les
   jours sous contrat du mois, ou le mois entier s'il n'y en a aucun.
4. Vacances : semaines par an du contrat × jours par semaine (`config.py`) × taux ÷ 12, au prorata des jours. Case vide : aucun chiffre.
5. Un choix qui changerait une année vérifiée est refusé, comme toute autre modification.
6. Sans choix de V, tous les montants restent ceux de la version 0.25.0.

## Façons de faire considérées

- **Garder seulement les choix de V (retenu)** : `choix`, un mois et la date de début du contrat. Le reste se calcule, une date corrigée suit partout.
- Écrire le contrat des douze mois : simple à lire, mais une date corrigée ne changerait plus les mois déjà écrits.
- Changer les dates des contrats : la page ne dirait plus ce que dit le contrat signé.

## Étapes

1. Calcul et fichier dans `employes.py`, tests d'abord. 2. Page et liste dans `onglet_employes.py`. 3. Preuve de la chaîne, documentation, version.
