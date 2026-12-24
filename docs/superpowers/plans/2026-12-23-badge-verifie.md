# Badge « Vérifié », livraison 1 : plan

**But :** mécanisme commun de vérification et onglet Impôt à la source.

**Architecture :** `verification.py` (sans fenêtre) tient les événements ; `bandeau_verification.py` montre le badge, les boutons et le
journal pour n'importe quel onglet ; `impot_source.py` refuse d'écrire une page vérifiée ; `onglet_impot_source.py` affiche la copie.

**Conception :** `docs/superpowers/specs/2026-12-23-badge-verifie-design.md`

**Contraintes :** textes en français ; données fictives dans les tests ; documentation dans la même modification ; pas de nouvelle bibliothèque.

**Points de revue :** source modifiée entre l'affichage et le clic ; fichier d'origine supprimé après vérification ; événement à moitié
synchronisé ; copie retouchée à la main ; commentaire annulé (Annuler) différent de commentaire vide.

## Tâche 1 : `verification.py`

- [x] Tests `tests/test_verification.py`, puis code. Interface :
  - `etat(page) -> Etat(verifiee, evenement, illisibles, intacte)` ; `verrouillee` = vérifiée ou événement illisible
  - `verifier(page, contenu, commentaire="")`, `revoquer(page, motif)`, `exiger_modifiable(page, demande)`
  - `journal(page) -> (evenements, illisibles)`, `pages(prefixe)`, `differences(avant, apres)`
- [x] `ecrire_fichier` passe de `banques.officiel` à `nuage`.

## Tâche 2 : `impot_source`

- [x] `ecrire` appelle `exiger_modifiable` ; `classeur(employes)` rend le classeur sans l'enregistrer ; `valeurs(tableau)` met à plat pour comparer ;
  `annees()` compte aussi les années vérifiées ; `exporter_copie(annee, evenement)` écrit dans `sorties/verifications/`.

## Tâche 3 : bandeau et onglet

- [x] Bandeau : badge, un seul bouton (vérifier ou révoquer), journal. L'onglet affiche la copie si la page est vérifiée.
- [x] Capture d'écran de contrôle.

## Tâche 4 : documentation, version 0.16.0, demande de fusion
