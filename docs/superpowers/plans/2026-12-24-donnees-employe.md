# Plan : Données de l'employé et contrôle de l'impôt à la source

**But :** les salaires dus viennent des contrats, et l'impôt à la source ne se vérifie que s'il part des mêmes montants.
**Conception :** `../specs/2026-12-24-donnees-employe-design.md`. **Exécution :** dans la session, tests d'abord.

## Contraintes

Textes en français ; noms et montants fictifs ; aucune bibliothèque de plus ; arrondi et tolérance pris dans `config.py` ; ne jamais écrire dans
`entrees/11_verifications`.

## À surveiller

- Contrat qui traverse deux années dont une vérifiée : la fin ajoutée dans la seconde ne doit pas changer la première.
- Même personne écrite avec ou sans accent, ou suivie de « (inactif) ».
- Année en cours dont le tableau s'arrête avant décembre : les mois sans tableau ne sont pas rouges.
- Fichier abîmé ou pas encore copié par OneDrive : l'onglet le dit et ne l'écrase pas.
- Saisie non enregistrée quand on change d'année ou quand on quitte.

## Tâches

- [ ] **1. Données.** `employes.py` : `cle(nom)`, `page(cle, annee)`, `liste()`, `lire(cle)`, `creer(nom)`, `retirer(cle)`, `contenu(donnees, annee)`,
  `enregistrer(cle, annee, sections)`, `garder_pdf(source)`, `pdf(document)`, `carres(contenu, aujourdhui)`, `verifiees(annee)`, `du(annee)`.
  Tests `tests/test_employes.py`.
- [ ] **2. Contrôle.** `impot_source.contenu(annee)`, `etats(ligne, jusqu_a)`, `jusqu_a(contenu, aujourdhui)`, `ecarts(contenu)`. Tests dans
  `tests/test_impot_source.py`.
- [ ] **3. Chaîne.** Contrats `ext/contrats` et `employes`, entrée obligatoire d'`impot_source`, écart ajouté à `a_verifier_avant`, preuves.
- [ ] **4. Onglet.** `onglet_employes.py` : carrés, page de l'employé, « + ». Tests `tests/test_fenetre_employes.py`.
- [ ] **5. Onglet Impôt à la source.** Cases par mois, détail, tableau complet.
- [ ] **6. Documentation**, version 0.21.0, contrôles `docs.py` et `contrats.py`.
