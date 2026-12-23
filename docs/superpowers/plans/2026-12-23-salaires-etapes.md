# Onglet Salaires en cinq étapes, première livraison : plan de réalisation

> **Pour qui exécute :** sous-compétence requise `superpowers:executing-plans`, tâche par tâche.

**But :** montrer pour 2025, dans l'onglet Salaires, les cinq étapes (employés, payé, Odoo, calcul, réconciliation) et le résultat
par employé, avec export Excel et trace des lectures.

**Architecture :** un lecteur tire du classeur de paie des lignes « employé, code, douze mois ». Chaque lecture différente est gardée
en JSON ; l'écran et l'Excel sont faits à partir de la dernière lecture et de la fiche existante, sans rouvrir le classeur.
Le calcul des vues est séparé de la fenêtre et se teste sans écran.

**Outils :** Python, openpyxl, tkinter, unittest. Aucune bibliothèque nouvelle.

**Conception :** `docs/superpowers/specs/2026-12-23-salaires-etapes-design.md` (accord de V le 23.12.2026, livraison 1).

## Contraintes générales

- Textes affichés en français. Aucune donnée réelle dans le dépôt : tests sur `tests/paie_fictive.py`.
- Le classeur de paie n'est jamais modifié. Les numéros AVS ne sont pas recopiés dans les lectures.
- Repérage par code de ligne et nom de mois, jamais par numéro de cellule.
- Seuil « en ordre » : moins de 0.05. Écart calcul = net calculé − net Odoo ; écart paiement = net Odoo − payé.
- L'Excel de la fiduciaire ne change pas.
- Documentation vivante et `CHANGEMENTS.md` dans la même modification ; version 0.13.0.

## Points à surveiller

1. Classeur de l'année suivante rempli de zéros : « incomplet », jamais « en ordre » (tâche 3).
2. Classeur enregistré sans valeurs calculées (formules vides) : « incomplet » (tâche 3).
3. Cellule en erreur (`#REF!`) : signalée avec son onglet et sa ligne, pas lue comme zéro en silence (tâche 1).
4. Classeur remplacé depuis la dernière lecture : l'onglet le dit (tâche 2).
5. Fiche corrigée à la main : le payé suit la correction (tâche 3).

### Tâche 1 : lire les étapes

**Fichiers :** créer `src/reconsigliere/salaires/lecture_etapes.py`, `tests/test_salaires_etapes.py` ; compléter `tests/paie_fictive.py`
par `ajouter_etapes(chemin, **cas)` (onglets TAUX, BRUT, LPP, IS, ODOO, DEFINITIVE, CONTROLES).

**Produit :** `lire(chemin: Path) -> dict` avec `annee`, `employes` (`nom`, `actif`, `remarque`), `lignes`
(`{onglet: {employé: [{code, libelle, ligne, mois[12]}]}}`), `taux` (`code, libelle, mois`), `manquants`, `alertes`, `controles`.

- [ ] Tests : codes et mois lus ; onglet manquant → dans `manquants`, le reste est lu ; montant dans un emplacement libre → alerte
  avec onglet et ligne ; total général faux → alerte ; `#REF!` → alerte ; contrôle « ÉCART » recopié ; aucun numéro AVS dans le résultat.
- [ ] Échec constaté, code, succès, commit.

### Tâche 2 : garder les lectures

**Fichiers :** créer `salaires/lectures.py` ; `config.DOSSIER_LECTURES_SALAIRES` ; `salaires.lire_documents(annee)`.

**Produit :** `empreinte(chemin) -> str` ; `enregistrer(annee, lu, chemin, le) -> Path | None` (None si l'empreinte est déjà la
dernière) ; `derniere(annee) -> dict | None` ; `historique(annee) -> list[dict]` (`le, onglet, employe, libelle, mois, avant, apres`) ;
`classeur_change(annee) -> bool`. `lire_documents` rend le bilan de `lire_classeur` plus `etapes_lues` ; si les virements ne sont pas
lisibles, les étapes sont quand même lues et le bilan porte `virements_illisibles`.

- [ ] Tests : relire le même fichier n'écrit rien ; une valeur changée donne une ligne d'historique avant/après ; fichier JSON abîmé
  ignoré ; classeur modifié détecté ; onglet Bank Transactions absent.
- [ ] Échec constaté, code, succès, commit.

### Tâche 3 : calculer

**Fichiers :** créer `salaires/etapes.py`.

**Produit :** `reconcilier(annee, lecture, fiches) -> dict` avec `lignes` (`employe, calcule, odoo, paye, ecart_calcul,
ecart_paiement, resultat, etat, manque, mois`), `frais`, `blocs` (restes et bonus), `total`, `organismes`, `points` ; et
`vues(annee, lecture, fiches) -> list[dict]`, une vue par étape (`cle, titre, source, colonnes, lignes, colonnes_detail, detail,
message`), utilisée par la fenêtre et par l'Excel.

- [ ] Tests : à payer, à récupérer, en ordre à 0.04, incomplet pour Odoo absent, calcul absent, zéros partout et valeurs vides ;
  prêt et frais hors du payé ; correction de la fiche suivie ; total général = somme des blocs ; organismes dus par nature ;
  lecture absente → chaque vue dit quoi déposer.
- [ ] Échec constaté, code, succès, commit.

### Tâche 4 : exporter

**Fichiers :** créer `salaires/export_etapes.py`.

**Produit :** `ecrire(annee, lecture, fiches, historique) -> Path` → `sorties/salaires/Etapes_salaires_AAAA.xlsx`, une feuille par
étape, plus « À vérifier » et « Historique ». Écarts, résultat et totaux de la réconciliation en formules.

- [ ] Tests : feuilles attendues ; formules ; recalcul LibreOffice égal à `reconcilier` ; fichier ouvert → `FichierOuvert`.
- [ ] Échec constaté, code, succès, commit.

### Tâche 5 : afficher

**Fichiers :** créer `src/reconsigliere/onglet_etapes.py` (`VueEtape`) ; modifier `onglet_salaires.py` (cinq étapes, À vérifier,
Fiduciaire) ; test dans `tests/test_fenetre_salaires.py` (ignoré sans écran).

- [ ] Tests : après lecture, cinq étapes remplies ; clic sur un employé → ses mois ; année sans classeur → message, sans erreur ;
  l'écran fiduciaire garde Générer, Ouvrir, Enregistrer sous.
- [ ] Capture d'écran relue ; commit.

### Tâche 6 : documenter et vérifier

- [ ] Pages des modules, `donnees.md`, `decisions.md`, `apprentissage.md` si besoin, `README.md` du dossier docs, `CHANGEMENTS.md`,
  version, phrase périmée de `docs/modules/windows/installer.md`.
- [ ] `python outils/docs.py --verifier` et `--depuis origin/main` sans erreur ; tous les tests.
- [ ] Classeur réel de 2025 lu hors dépôt : totaux comparés à ceux du classeur.
- [ ] Demande de fusion.
