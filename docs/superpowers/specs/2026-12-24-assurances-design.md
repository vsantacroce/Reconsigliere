# Onglet Assurances (dans Salaires) : conception

Date : 24.12.2026. Statut : approuvé par V le 24.12.2026 (« oui c'est parfait », sur maquette).

## Intention

Les taux des assurances sociales changent chaque année. V veut les voir par année et par assurance, les contrôler contre le document de
la caisse, les valider, puis que ces taux servent à calculer les salaires nets de l'année et ce qui reste à payer après réconciliation.

## Buts

- Salaires › Assurances : un tableau croisé, années en haut, assurances à gauche, un bouton par case. Vert une fois la page vérifiée.
- Sept assurances : AVS / AI / APG, chômage (AC), PC Familles, allocations familiales, accidents (LAA), perte de gain maladie (PGM), LPP.
- Page d'une assurance : taux modifiables à gauche (employé, employeur), PDF gardé dans le programme à droite.
- Un taux peut changer en cours d'année : chaque série de taux est « valable dès » un mois.
- LPP : montants mensuels par employé, pas un taux.
- Badge « Vérifié » existant : page bloquée, copie, révocation avec motif, journal.
- Quand les sept pages d'une année sont vérifiées, le programme calcule les nets avec ces taux. Sinon il garde le calcul du classeur et le dit.

## Non-buts

Lire les taux dans le PDF tout seul ; calculer la LPP ou l'impôt à la source ; franchise des retraités (absente aussi du classeur).

## À éviter à tout prix

- Calculer avec un taux qui n'est pas vérifié, ou sans dire d'où vient le calcul.
- Prendre une case vide pour un taux de zéro.
- Perdre ou remplacer un PDF déjà gardé.

## Approches

1. **Le programme refait le calcul avec les taux vérifiés (choisie).** Contrôlé avant de coder : les règles du classeur 2025, refaites
   dans le programme, donnent les mêmes nets pour tous les employés et tous les mois. Remplace la décision D31.
2. Écrire les taux dans l'onglet TAUX du classeur : le programme modifierait un fichier de V, et les formules ne sont recalculées qu'à
   l'ouverture dans Excel.
3. Comparer seulement les taux vérifiés à ceux du classeur : ne calcule pas les vrais salaires.

## Règles de calcul (celles du classeur)

- Base = brut − allocations familiales. Retenue = base (limitée au plafond annuel / 12 s'il y en a un) × somme des taux, arrondie à 0.05.
- AVS, AC, PC Familles et allocations familiales : rien si la base de l'année est sous le seuil de minime importance.
- LPP : montant de la page LPP. Impôt à la source et bruts : classeur de paie.
- Net = brut − retenues.

## Forme

- `entrees/12_assurances/AAAA/<assurance>.json` : séries de taux et PDF choisi. `entrees/12_assurances/documents/` : les PDF, jamais remplacés.
- Page dans l'historique : `assurances/<assurance>/AAAA`.
- Le PDF est affiché avec pypdfium2 (seule nouvelle bibliothèque).
