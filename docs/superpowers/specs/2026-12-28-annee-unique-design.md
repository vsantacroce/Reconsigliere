# Une seule année pour tous les onglets : conception

Date : 28.12.2026. Image montrée à V le 24.12.2026, accord de V le 28.12.2026 (« Oui, comme sur l'image »). Construit sur la version 0.26.0.

## Pourquoi

Chaque onglet choisissait son année, et remplaçait une année vide par la dernière année remplie. V voyait des onglets en 2025 et d'autres en 2027.

## Ce que V voit

- L'année en gros en haut, avec deux flèches et un menu. Tous les onglets annuels la suivent ; elle est retenue à la fermeture.
- Une autre année dans un onglet : bande orange et bouton « Revenir à… ». Fin au prochain changement d'onglet.
- Une année vide : page vide, « Rien pour … ici », années remplies.
- Assurances : toutes les colonnes, celle de l'année choisie en bleu.
- Un clic sur un nom garde l'année regardée. Le retour à la souris remet l'année du haut.

## Façons de faire considérées

- **L'onglet reçoit l'année quand il s'ouvre (retenu)** : un seul endroit la donne, seul l'onglet affiché est relu.
- Relire tous les onglets à chaque changement : lent, les classeurs sont sur OneDrive.
- Retirer le choix de l'année des onglets : V veut pouvoir regarder une autre année sans quitter la sienne.

## Limites

Réconciliation, Brevets, Projets, Revenus et Apprentissage n'ont pas d'année : les y ajouter changerait des contrats de la chaîne, donc une autre demande.

## Étapes

1. `annee_choisie.py`, la barre et la bande. 2. `annee_montree` et `poser_annee` dans chaque onglet. 3. Retour à la souris et chaîne. 4. Documentation, version.
