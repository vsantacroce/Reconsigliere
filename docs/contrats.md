# Les contrats et la chaîne

_Page générée par `python outils/contrats.py` à partir de `src/reconsigliere/contrats.py` : ne pas la modifier à la main._

Pour chaque onglet et sous-onglet : ce qui entre, d'où ça vient, ce qui sort et où ça va. Un clic sur la ligne de cases en bas d'une page montre la même image, avec les badges.

```mermaid
flowchart LR
  c0(["Classeur de paie"])
  c1(["Fiches de salaire Odoo (relevé Excel ou PDF)"])
  c2(["Tes corrections de la fiche de salaires"])
  c3(["Polices et notices des assurances"])
  c4(["Tableau de l'impôt à la source"])
  c5(["Contrats de travail et situation de l'employé"])
  c6(["Relevés de la banque"])
  c7(["Tes corrections dictées"])
  c8(["Transactions à réconcilier"])
  c9(["Factures et reçus"])
  c10(["Pièces déjà comptabilisées"])
  c11(["Mes corrections"])
  c12(["Documents comptables"])
  c13(["Classeur des brevets"])
  c14(["Classeur de la société"])
  c15(["Tes demandes de modification"])
  c16["Salaires 1. Employés"]
  c17["Salaires 2. Assurances"]
  c18["Salaires 3. Impôt à la source"]
  c19["Salaires 4. Fiches et payé"]
  c20["Salaires 5. Calcul"]
  c21["Salaires 6. Réconciliation"]
  c22["Salaires À vérifier"]
  c23["Salaires Historique"]
  c24["Salaires Excel fiduciaire"]
  c25["Banques : Relevé bancaire"]
  c26["Banques : Travail"]
  c27["Données de l'employé"]
  c28["Contrôle canton"]
  c29["Documents : vue d'ensemble"]
  c30["Documents : plan comptable"]
  c31["Documents : bilan"]
  c32["Documents : compte de résultat"]
  c33["Documents : grand livre"]
  c34["Documents : annexe"]
  c35["Documents : autres pages"]
  c36["Brevets"]
  c37["Projets"]
  c38["Revenus"]
  c39["Plan comptable"]
  c40["Partenaires"]
  c41["Année comptable"]
  c42["Réconciliation"]
  c43["Apprentissage"]
  c27 --> c16
  c3 --> c17
  c0 --> c17
  c4 --> c18
  c27 --> c18
  c26 --> c19
  c1 --> c19
  c0 --> c19
  c2 --> c19
  c17 --> c20
  c16 --> c20
  c18 --> c20
  c28 --> c20
  c0 --> c20
  c19 --> c21
  c20 --> c21
  c0 --> c21
  c2 --> c21
  c19 --> c22
  c20 --> c22
  c0 --> c22
  c2 --> c22
  c0 --> c23
  c19 --> c24
  c20 --> c24
  c2 --> c24
  c0 --> c24
  c6 --> c25
  c25 --> c26
  c7 --> c26
  c5 --> c27
  c27 --> c28
  c18 --> c28
  c12 --> c29
  c12 --> c30
  c12 --> c31
  c12 --> c32
  c12 --> c33
  c12 --> c34
  c12 --> c35
  c13 --> c36
  c14 --> c37
  c14 --> c38
  c30 --> c39
  c33 --> c39
  c15 --> c39
  c33 --> c40
  c30 --> c40
  c15 --> c40
  c39 --> c41
  c40 --> c41
  c36 --> c41
  c37 --> c41
  c38 --> c41
  c8 --> c42
  c9 --> c42
  c10 --> c42
  c11 --> c42
  c39 --> c42
  c40 --> c42
  c42 --> c43
  c11 --> c43
  c39 --> c43
  c40 --> c43
```

## Classeur de paie

Vient de l'extérieur : `entrees/08_salaires`.

Ce qui sort :

- Employés, bruts, LPP, impôt, taux → Salaires 2. Assurances, Salaires 5. Calcul, Salaires Historique
- Virements aux employés → Salaires 4. Fiches et payé
- Fiches de paie Odoo → Salaires 4. Fiches et payé
- Net définitif et charges → Salaires 5. Calcul, Salaires Excel fiduciaire
- Notes de frais → Salaires 6. Réconciliation
- Contrôles du classeur → Salaires 6. Réconciliation, Salaires À vérifier

## Fiches de salaire Odoo (relevé Excel ou PDF)

Vient de l'extérieur : `entrees/14_fiches_odoo`.

Ce qui sort :

- Montants de chaque fiche, par employé et par mois → Salaires 4. Fiches et payé

## Tes corrections de la fiche de salaires

Vient de l'extérieur : `entrees/08_salaires`.

Ce qui sort :

- Année et part de salaire d'un virement → Salaires 4. Fiches et payé
- Net dû corrigé, bonus, points → Salaires 6. Réconciliation, Salaires À vérifier, Salaires Excel fiduciaire

## Polices et notices des assurances

Vient de l'extérieur : `entrees/12_assurances`.

Ce qui sort :

- Taux, plafonds et montants LPP → Salaires 2. Assurances

## Tableau de l'impôt à la source

Vient de l'extérieur : `entrees/10_impot_source`.

Ce qui sort :

- Salaire, bonus, impôt et barème par mois → Salaires 3. Impôt à la source

## Contrats de travail et situation de l'employé

Vient de l'extérieur : `entrees/13_employes`.

Ce qui sort :

- Contrat, impôt à la source, famille et primes → Données de l'employé
- Ton choix du contrat en vigueur pour chaque mois → Données de l'employé

## Relevés de la banque

Vient de l'extérieur : `entrees/09_banques`.

Ce qui sort :

- Transactions et soldes → Banques : Relevé bancaire

## Tes corrections dictées

Vient de l'extérieur : `entrees/09_banques`.

Ce qui sort :

- Partenaire, catégorie, employé, mois → Banques : Travail
- Libellé corrigé → Banques : Travail

## Transactions à réconcilier

Vient de l'extérieur : `entrees/02_transactions_a_reconcilier`, `entrees/03_infos_bancaires`.

Ce qui sort :

- Transactions à rapprocher → Réconciliation

## Factures et reçus

Vient de l'extérieur : `entrees/01_factures`.

Ce qui sort :

- Montant, date et partenaire des pièces → Réconciliation

## Pièces déjà comptabilisées

Vient de l'extérieur : `entrees/04_comptabilite`.

Ce qui sort :

- Pièces déjà en comptabilité → Réconciliation

## Mes corrections

Vient de l'extérieur : `entrees/05_mes_corrections`.

Ce qui sort :

- Partenaire, pièce, statut et compte corrigés → Réconciliation, Apprentissage
- Règles annulées → Réconciliation, Apprentissage

## Documents comptables

Vient de l'extérieur : `entrees/07_documents`.

Ce qui sort :

- Pages reconnues et classées → Documents : vue d'ensemble, Documents : plan comptable, Documents : bilan, Documents : compte de résultat, Documents : grand livre, Documents : annexe, Documents : autres pages

## Classeur des brevets

Vient de l'extérieur : `entrees/06_societe`.

Ce qui sort :

- Familles, dépôts et coûts → Brevets

## Classeur de la société

Vient de l'extérieur : `entrees/06_societe`.

Ce qui sort :

- Liste des projets → Projets
- Liste des revenus → Revenus

## Tes demandes de modification

Vient de l'extérieur : `entrees/06_societe`.

Ce qui sort :

- Compte ajouté, modifié ou retiré → Plan comptable
- Partenaire ajouté, modifié ou retiré → Partenaires

## Salaires 1. Employés

Ce qui entre :

- Salaire brut, allocations et primes dus par mois ← Données de l'employé

Ce qui sort :

- Salaires bruts, allocations et primes par mois → Salaires 5. Calcul

## Salaires 2. Assurances

Ce qui entre :

- Taux, plafonds et montants LPP ← Polices et notices des assurances
- Employés, bruts, LPP, impôt, taux ← Classeur de paie

Ce qui sort :

- Taux, plafonds et montants LPP → Salaires 5. Calcul

## Salaires 3. Impôt à la source

Ce qui entre :

- Salaire, bonus, impôt et barème par mois ← Tableau de l'impôt à la source
- Salaire brut, allocations et primes dus par mois ← Données de l'employé (seulement pour comparer)
- Mois soumis à l'impôt à la source ← Données de l'employé (seulement pour comparer)

Ce qui sort :

- Impôt par employé et par mois → Salaires 5. Calcul
- Salaire et bonus déclarés au canton par mois → Contrôle canton

## Salaires 4. Fiches et payé

Ce qui entre :

- Transactions avec partenaire, catégorie, employé et mois ← Banques : Travail
- Montants de chaque fiche, par employé et par mois ← Fiches de salaire Odoo (relevé Excel ou PDF)
- Fiches de paie Odoo ← Classeur de paie
- Virements aux employés ← Classeur de paie
- Année et part de salaire d'un virement ← Tes corrections de la fiche de salaires

Ce qui sort :

- Net Odoo → Salaires 6. Réconciliation, Salaires À vérifier
- Payé par employé → Salaires 6. Réconciliation, Salaires À vérifier, Salaires Excel fiduciaire

## Salaires 5. Calcul

Ce qui entre :

- Taux, plafonds et montants LPP ← Salaires 2. Assurances
- Salaires bruts, allocations et primes par mois ← Salaires 1. Employés
- Impôt par employé et par mois ← Salaires 3. Impôt à la source
- Écarts entre les contrats et le canton ← Contrôle canton (sans attendre son cadenas)
- Employés, bruts, LPP, impôt, taux ← Classeur de paie
- Net définitif et charges ← Classeur de paie

Ce qui sort :

- Net calculé → Salaires 6. Réconciliation, Salaires À vérifier, Salaires Excel fiduciaire
- Dû aux assurances et aux impôts → Salaires 6. Réconciliation

## Salaires 6. Réconciliation

Ce qui entre :

- Net Odoo ← Salaires 4. Fiches et payé
- Payé par employé ← Salaires 4. Fiches et payé (deux ans avant, l'année précédente, la même année, l'année suivante)
- Net calculé ← Salaires 5. Calcul
- Dû aux assurances et aux impôts ← Salaires 5. Calcul
- Notes de frais ← Classeur de paie
- Contrôles du classeur ← Classeur de paie
- Net dû corrigé, bonus, points ← Tes corrections de la fiche de salaires (deux ans avant, l'année précédente, la même année)

Ce qui sort :

- À payer ou à récupérer par employé → repris par aucune autre page

## Salaires À vérifier

Ce qui entre :

- Payé par employé ← Salaires 4. Fiches et payé
- Net Odoo ← Salaires 4. Fiches et payé
- Net calculé ← Salaires 5. Calcul
- Contrôles du classeur ← Classeur de paie
- Net dû corrigé, bonus, points ← Tes corrections de la fiche de salaires (deux ans avant, l'année précédente, la même année)

Ce qui sort :

- Points à vérifier → repris par aucune autre page

## Salaires Historique

Ce qui entre :

- Employés, bruts, LPP, impôt, taux ← Classeur de paie

Ce qui sort :

- Changements du classeur de paie → repris par aucune autre page

## Salaires Excel fiduciaire

Ce qui entre :

- Payé par employé ← Salaires 4. Fiches et payé (deux ans avant, l'année précédente, la même année, l'année suivante)
- Net calculé ← Salaires 5. Calcul
- Net dû corrigé, bonus, points ← Tes corrections de la fiche de salaires (deux ans avant, l'année précédente, la même année)
- Net définitif et charges ← Classeur de paie

Ce qui sort :

- Excel pour la fiduciaire → repris par aucune autre page

## Banques : Relevé bancaire

Ce qui entre :

- Transactions et soldes ← Relevés de la banque

Ce qui sort :

- Transactions et soldes de chaque mois → Banques : Travail

## Banques : Travail

Ce qui entre :

- Transactions et soldes de chaque mois ← Banques : Relevé bancaire
- Partenaire, catégorie, employé, mois ← Tes corrections dictées
- Libellé corrigé ← Tes corrections dictées

Ce qui sort :

- Transactions avec partenaire, catégorie, employé et mois → Salaires 4. Fiches et payé
- Libellé corrigé → repris par aucune autre page

## Données de l'employé

Ce qui entre :

- Contrat, impôt à la source, famille et primes ← Contrats de travail et situation de l'employé
- Ton choix du contrat en vigueur pour chaque mois ← Contrats de travail et situation de l'employé

Ce qui sort :

- Salaire brut, allocations et primes dus par mois → Salaires 1. Employés, Salaires 3. Impôt à la source, Contrôle canton
- Mois soumis à l'impôt à la source → Salaires 3. Impôt à la source, Contrôle canton
- Contrat en vigueur par mois : salaire annuel, taux, vacances, début et fin → repris par aucune autre page

## Contrôle canton

Ce qui entre :

- Salaire brut, allocations et primes dus par mois ← Données de l'employé
- Mois soumis à l'impôt à la source ← Données de l'employé
- Salaire et bonus déclarés au canton par mois ← Salaires 3. Impôt à la source

Ce qui sort :

- Écarts entre les contrats et le canton → Salaires 5. Calcul

## Documents : vue d'ensemble

Ce qui entre :

- Pages reconnues et classées ← Documents comptables

Ce qui sort :

- État de chaque document → repris par aucune autre page

## Documents : plan comptable

Ce qui entre :

- Pages reconnues et classées ← Documents comptables

Ce qui sort :

- Comptes du document → Plan comptable, Partenaires

## Documents : bilan

Ce qui entre :

- Pages reconnues et classées ← Documents comptables

Ce qui sort :

- Lignes du bilan → repris par aucune autre page

## Documents : compte de résultat

Ce qui entre :

- Pages reconnues et classées ← Documents comptables

Ce qui sort :

- Lignes du compte de résultat → repris par aucune autre page

## Documents : grand livre

Ce qui entre :

- Pages reconnues et classées ← Documents comptables

Ce qui sort :

- Écritures par compte et par partenaire → Plan comptable, Partenaires

## Documents : annexe

Ce qui entre :

- Pages reconnues et classées ← Documents comptables

Ce qui sort :

- Texte de l'annexe → repris par aucune autre page

## Documents : autres pages

Ce qui entre :

- Pages reconnues et classées ← Documents comptables

Ce qui sort :

- Pages non comptables → repris par aucune autre page

## Brevets

Ce qui entre :

- Familles, dépôts et coûts ← Classeur des brevets

Ce qui sort :

- Brevets et leurs coûts → Année comptable

## Projets

Ce qui entre :

- Liste des projets ← Classeur de la société

Ce qui sort :

- Projets et montants activés → Année comptable

## Revenus

Ce qui entre :

- Liste des revenus ← Classeur de la société

Ce qui sort :

- Sources de revenus → Année comptable

## Plan comptable

Ce qui entre :

- Comptes du document ← Documents : plan comptable
- Écritures par compte et par partenaire ← Documents : grand livre
- Compte ajouté, modifié ou retiré ← Tes demandes de modification
- Comptes de l'année ← Plan comptable (l'année précédente)

Ce qui sort :

- Comptes de l'année → Plan comptable, Année comptable, Réconciliation, Apprentissage

## Partenaires

Ce qui entre :

- Écritures par compte et par partenaire ← Documents : grand livre
- Comptes du document ← Documents : plan comptable
- Partenaire ajouté, modifié ou retiré ← Tes demandes de modification
- Compte habituel de chaque partenaire ← Partenaires (l'année précédente)

Ce qui sort :

- Compte habituel de chaque partenaire → Partenaires, Année comptable, Réconciliation, Apprentissage

## Année comptable

Ce qui entre :

- Comptes de l'année ← Plan comptable
- Compte habituel de chaque partenaire ← Partenaires
- Brevets et leurs coûts ← Brevets
- Projets et montants activés ← Projets
- Sources de revenus ← Revenus

Ce qui sort :

- Référentiel de l'année, verrouillé → repris par aucune autre page

## Réconciliation

Ce qui entre :

- Transactions à rapprocher ← Transactions à réconcilier
- Montant, date et partenaire des pièces ← Factures et reçus
- Pièces déjà en comptabilité ← Pièces déjà comptabilisées
- Partenaire, pièce, statut et compte corrigés ← Mes corrections
- Règles annulées ← Mes corrections
- Comptes de l'année ← Plan comptable
- Compte habituel de chaque partenaire ← Partenaires

Ce qui sort :

- Transactions liées à leur pièce, avec leur compte → Apprentissage

## Apprentissage

Ce qui entre :

- Transactions liées à leur pièce, avec leur compte ← Réconciliation
- Partenaire, pièce, statut et compte corrigés ← Mes corrections
- Règles annulées ← Mes corrections
- Comptes de l'année ← Plan comptable
- Compte habituel de chaque partenaire ← Partenaires

Ce qui sort :

- Règles apprises et alertes → repris par aucune autre page
