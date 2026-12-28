# Le détail d'un chiffre, au clic

Demande de V du 28.12.2026 : « quand je clique sur un chiffre, j'ai le détail aussi ». Conception et image approuvées par V le même jour (« Oui, cette page d'abord »).

## Ce qui est construit

- Salaires 3. Impôt à la source, tableau de tous les employés : un clic sur un montant ouvre une petite fenêtre à côté.
- Montant d'un employé, pour un mois ou pour l'année : salaire et allocations, prestation spéciale, total, chacun à côté du contrat ; puis barème, impôt, corrections.
  Deux liens : le tableau Excel et les contrats de l'employé.
- Montant de la ligne « Total » : le salaire et l'impôt de chaque employé.
- Elle se ferme d'un clic ailleurs, avec ✕, avec Échap ou en faisant défiler la page. Une seule est ouverte à la fois.
- Affichage seulement : rien n'est écrit, et une page vérifiée montre les chiffres de sa copie.

## Ce qui ne change pas

- Un clic sur le nom ouvre les contrats, un clic sur un carré ouvre la comparaison de l'année.
- Aucun contrat d'onglet : tous ces chiffres entrent déjà dans la page.

## Façons envisagées

1. Une petite fenêtre à côté du chiffre : choisie, le tableau reste visible.
2. Une bande fixe en bas ou à droite : écartée, elle prend de la place même vide.
3. Une page à part : écartée, il faudrait revenir en arrière pour chaque chiffre.

## Suite

Employés, Fiches Odoo, Payé par la banque, Calcul et Réconciliation, avec la même petite fenêtre (`petit_detail.py`), quand V a essayé celle-ci.
