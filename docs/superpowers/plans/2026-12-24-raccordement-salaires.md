# Banques, Employés et Impôt à la source reliés à Salaires : plan

**But :** Payé par la banque lit Banques, Calcul lit Employés et Impôt à la source, dès que ces pages sont vérifiées.

**Conception :** [2026-12-24-raccordement-salaires-design.md](../specs/2026-12-24-raccordement-salaires-design.md)

**Contraintes :** aucune donnée réelle dans le dépôt ; aucun taux ni seuil en dur ; ne jamais écrire dans `entrees/11_verifications` ; un `@preuve` par lien ;
documentation dans la même modification ; pas de fusion sans l'accord de V.

**Cas à ne pas oublier :** deux employés au même nom de famille ; deux virements égaux le même jour ; compte en euros ; année sans classeur de paie ; page vérifiée
puis révoquée.

- [x] **1. Virements.** Créer `salaires/paiements.py` : `appliquer(annee, fiche) -> fiche` (virements de Banques, points d'écart, clé `paiements` : `{banques, attend, comptes}`),
  et `banques.copie.verifiees(annee) -> (contenus, comptes à vérifier)`. Essais : `tests/test_salaires_paiements.py`.
- [x] **2. Calcul.** `bruts.verifies(annee)`, `impot_source.verifiee(annee)`, `calcul.appliquer` prend ses bases là quand les deux existent. Essais : `tests/test_calcul_salaires.py`.
- [x] **3. Réglage.** `config.SALAIRES_DEPUIS_LES_PAGES = False` rend les anciens chiffres. Un essai par page.
- [x] **4. Contrats et chaîne.** Nouvelles entrées, preuves `banques → payes`, `salaires/employes → calcul`, `impot_source → calcul`, dossiers relus par `chaine.pages_du_jour`.
- [x] **5. Contrôle sur les vrais chiffres 2025**, hors du dépôt : virements par employé, Banques contre fiche.
- [x] **6. Documentation, accord de V noté, essais complets.**
