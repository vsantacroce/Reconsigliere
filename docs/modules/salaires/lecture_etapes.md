# salaires.lecture_etapes

## À quoi il sert

Lit dans ton classeur de paie tout ce qui sert aux pages Employés, Fiches et payé et Calcul de l'onglet Salaires : employés, taux, bruts, LPP, impôt à la source, fiches Odoo recopiées, calcul définitif, frais et versements, mois par mois. Il ne calcule aucun salaire et ne modifie jamais le classeur. Il signale aussi :

- un montant placé dans un emplacement sans nom d'employé ;
- un total général du classeur différent de la somme des employés (les étapes utilisent la somme des employés) ;
- une cellule en erreur, par exemple `#REF!` ;
- les contrôles de ton onglet CONTROLES dont le statut est « ÉCART ».

## Ce qu'il lit

Le classeur de paie : onglets EMPLOYES et ANNEE (obligatoires), TAUX, BRUT, LPP, IS, ODOO, DEFINITIVE, FRAIS, PAYé et CONTROLES. Un onglet absent est noté ; les autres sont lus. Le numéro AVS n'est pas repris.

## Ce qu'il écrit

Rien : le résultat est gardé par [salaires.lectures](lectures.md).

## Ce qui casse si on le change

- Les lignes sont reconnues par leur code (colonne B : `NET`, `ODOO NET`, `LPP SAL`…) et les mois par leur nom (janv, févr…). Renommer un code dans le classeur vide la ligne ; l'employé devient « incomplet ».
- Les blocs doivent garder le titre « E1 — Nom », avec le nom écrit comme dans EMPLOYES.
- Un classeur enregistré par un autre programme qu'Excel peut contenir des formules sans valeur : ouvre-le et enregistre-le dans Excel.
- Les tolérances (`SEUIL_EN_ORDRE`) viennent de [config](../config.md) : elles sont les mêmes dans tout le programme et ne se changent que là.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/salaires/lecture_etapes.py` (162 lignes)
- **Dépend de :** [config](../config.md), [salaires.lecture_paie](lecture_paie.md)
- **Utilisé par :** [salaires.calcul](calcul.md), [salaires.etapes](etapes.md)
- **Bibliothèques externes :** openpyxl

Fonctions et classes publiques :

- `somme`
- `lire` : Lit les onglets des étapes. Un onglet absent est noté dans `manquants` ; EMPLOYES et ANNEE sont obligatoires.
<!-- fin-auto -->
