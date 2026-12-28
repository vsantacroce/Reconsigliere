# Contrôle canton : plan

**But :** l'onglet décrit dans `docs/superpowers/specs/2026-12-28-controle-canton-design.md`. **Base :** demande 35 (0.28.5, D104). Exécution dans cette session.

**À respecter :** jamais de vert hors de `bandeau_verification` ; aucune phrase d'explication à l'écran ; aucun vrai nom ni montant ; largeurs par `px`.

**Cas à essayer :** 0.00 au canton après un départ ; tableau rempli jusqu'à un mois de l'année en cours ; employé inactif sans montant ; bonus après le départ ; tableau absent.

- [x] 1. `controle_canton.py` : `page(annee)`, `contenu(annee) -> dict | None`, `ecarts(contenu) -> list[str]`, `ecarts_du_jour(annee) -> list[str]`. Essais : `tests/test_controle_canton.py`.
- [x] 2. `contrats.py` : `Entree.sans_cadenas`, contrat `controle_canton`, entrée de `salaires/calcul` ; `chaine.py` : page du jour et écarts ; preuves. `ecarts` et `ecarts_du_jour` quittent `impot_source`.
- [x] 3. `bandeau_verification.egal(pages, etats)` ; `onglet_controle.py` : `annee_montree`, `poser_annee`, `actualiser`, `lieu`, `aller`, `ouvrir` ; onglet dans `ONGLETS`, 7 par ligne. Essais : `tests/test_fenetre_controle.py`.
- [x] 4. Accord de V noté, documentation, version 0.30.0, série complète, demande de fusion.
