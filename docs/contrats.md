# Les contrats et la chaîne

_Page générée par `python outils/contrats.py` à partir de `src/reconsigliere/contrats.py` : ne pas la modifier à la main._

Pour chaque onglet et sous-onglet : ce qui entre, d'où ça vient, ce qui sort et où ça va. L'onglet Chaîne montre la même image, avec les badges.

```mermaid
flowchart LR
  c0(["Classeur de paie"])
  c1(["Tes corrections de la fiche de salaires"])
  c2(["Tableau de l'impôt à la source"])
  c3(["Relevés de la banque"])
  c4(["Tes corrections dictées"])
  c5(["Transactions à réconcilier"])
  c6(["Factures et reçus"])
  c7(["Pièces déjà comptabilisées"])
  c8(["Mes corrections"])
  c9(["Documents comptables"])
  c10(["Classeur des brevets"])
  c11(["Classeur de la société"])
  c12(["Tes demandes de modification"])
  c13["Salaires 1. Employés"]
  c14["Salaires 2. Payé par la banque"]
  c15["Salaires 3. Fiches Odoo"]
  c16["Salaires 4. Calcul"]
  c17["Salaires 5. Réconciliation"]
  c18["Salaires À vérifier"]
  c19["Salaires Historique"]
  c20["Salaires Excel fiduciaire"]
  c21["Banques"]
  c22["Impôt à la source"]
  c23["Documents : vue d'ensemble"]
  c24["Documents : plan comptable"]
  c25["Documents : bilan"]
  c26["Documents : compte de résultat"]
  c27["Documents : grand livre"]
  c28["Documents : annexe"]
  c29["Documents : autres pages"]
  c30["Brevets"]
  c31["Projets"]
  c32["Revenus"]
  c33["Plan comptable"]
  c34["Partenaires"]
  c35["Année comptable"]
  c36["Réconciliation"]
  c37["Apprentissage"]
  c0 --> c13
  c0 --> c14
  c1 --> c14
  c0 --> c15
  c0 --> c16
  c14 --> c17
  c15 --> c17
  c16 --> c17
  c0 --> c17
  c1 --> c17
  c14 --> c18
  c15 --> c18
  c16 --> c18
  c0 --> c18
  c1 --> c18
  c0 --> c19
  c14 --> c20
  c1 --> c20
  c0 --> c20
  c3 --> c21
  c4 --> c21
  c2 --> c22
  c9 --> c23
  c9 --> c24
  c9 --> c25
  c9 --> c26
  c9 --> c27
  c9 --> c28
  c9 --> c29
  c10 --> c30
  c11 --> c31
  c11 --> c32
  c24 --> c33
  c27 --> c33
  c12 --> c33
  c27 --> c34
  c24 --> c34
  c12 --> c34
  c33 --> c35
  c34 --> c35
  c30 --> c35
  c31 --> c35
  c32 --> c35
  c5 --> c36
  c6 --> c36
  c7 --> c36
  c8 --> c36
  c33 --> c36
  c34 --> c36
  c36 --> c37
  c8 --> c37
  c33 --> c37
  c34 --> c37
```

## Classeur de paie

Vient de l'extérieur : `entrees/08_salaires`.

Ce qui sort :

- Employés, bruts, LPP, impôt, taux → Salaires 1. Employés, Salaires Historique
- Virements aux employés → Salaires 2. Payé par la banque
- Fiches de paie Odoo → Salaires 3. Fiches Odoo
- Net définitif et charges → Salaires 4. Calcul, Salaires Excel fiduciaire
- Notes de frais → Salaires 5. Réconciliation
- Contrôles du classeur → Salaires 5. Réconciliation, Salaires À vérifier

## Tes corrections de la fiche de salaires

Vient de l'extérieur : `entrees/08_salaires`.

Ce qui sort :

- Année et part de salaire d'un virement → Salaires 2. Payé par la banque
- Net dû corrigé, bonus, points → Salaires 5. Réconciliation, Salaires À vérifier, Salaires Excel fiduciaire

## Tableau de l'impôt à la source

Vient de l'extérieur : `entrees/10_impot_source`.

Ce qui sort :

- Salaire, bonus, impôt et barème par mois → Impôt à la source

## Relevés de la banque

Vient de l'extérieur : `entrees/09_banques`.

Ce qui sort :

- Transactions et soldes → Banques

## Tes corrections dictées

Vient de l'extérieur : `entrees/09_banques`.

Ce qui sort :

- Partenaire, catégorie, employé, mois → Banques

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

- Employés, bruts, LPP, impôt, taux ← Classeur de paie

Ce qui sort :

- Bruts, LPP et impôt par employé → repris par aucune autre page

## Salaires 2. Payé par la banque

Ce qui entre :

- Virements aux employés ← Classeur de paie
- Année et part de salaire d'un virement ← Tes corrections de la fiche de salaires

Ce qui sort :

- Payé par employé → Salaires 5. Réconciliation, Salaires À vérifier, Salaires Excel fiduciaire

## Salaires 3. Fiches Odoo

Ce qui entre :

- Fiches de paie Odoo ← Classeur de paie

Ce qui sort :

- Net Odoo → Salaires 5. Réconciliation, Salaires À vérifier

## Salaires 4. Calcul

Ce qui entre :

- Net définitif et charges ← Classeur de paie

Ce qui sort :

- Net calculé → Salaires 5. Réconciliation, Salaires À vérifier
- Dû aux assurances et aux impôts → Salaires 5. Réconciliation

## Salaires 5. Réconciliation

Ce qui entre :

- Payé par employé ← Salaires 2. Payé par la banque (deux ans avant, l'année précédente, la même année, l'année suivante)
- Net Odoo ← Salaires 3. Fiches Odoo
- Net calculé ← Salaires 4. Calcul
- Dû aux assurances et aux impôts ← Salaires 4. Calcul
- Notes de frais ← Classeur de paie
- Contrôles du classeur ← Classeur de paie
- Net dû corrigé, bonus, points ← Tes corrections de la fiche de salaires (deux ans avant, l'année précédente, la même année)

Ce qui sort :

- À payer ou à récupérer par employé → repris par aucune autre page

## Salaires À vérifier

Ce qui entre :

- Payé par employé ← Salaires 2. Payé par la banque
- Net Odoo ← Salaires 3. Fiches Odoo
- Net calculé ← Salaires 4. Calcul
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

- Payé par employé ← Salaires 2. Payé par la banque (deux ans avant, l'année précédente, la même année, l'année suivante)
- Net dû corrigé, bonus, points ← Tes corrections de la fiche de salaires (deux ans avant, l'année précédente, la même année)
- Net définitif et charges ← Classeur de paie

Ce qui sort :

- Excel pour la fiduciaire → repris par aucune autre page

## Banques

Ce qui entre :

- Transactions et soldes ← Relevés de la banque
- Partenaire, catégorie, employé, mois ← Tes corrections dictées

Ce qui sort :

- Transactions avec partenaire, catégorie, employé et mois → repris par aucune autre page

## Impôt à la source

Ce qui entre :

- Salaire, bonus, impôt et barème par mois ← Tableau de l'impôt à la source

Ce qui sort :

- Impôt par employé et par mois → repris par aucune autre page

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
