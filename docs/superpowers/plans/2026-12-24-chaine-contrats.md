# Plan : contrats et chaîne vérifiée (livraison 1)

**But :** une liste unique des entrées et sorties de chaque page, contrôlée contre le code, dessinée dans la fenêtre et utilisée par le badge.
**Conception :** `../specs/2026-12-24-chaine-contrats-design.md`. **Exécution :** dans la session, un test avant chaque code.

## Contraintes

- Textes en français ; données fictives seulement ; Python 3.12, tkinter, aucune bibliothèque de plus.
- `contrats.py` et `outils/contrats.py` n'importent que la bibliothèque standard.
- Ne jamais écrire dans `entrees/11_verifications`.

## À surveiller

- Page vérifiée dont la source est vide ou illisible : l'onglet reste utilisable, la case le dit.
- Banques : plusieurs comptes pour une seule case ; « tous vérifiés » ou « 2 sur 7 ».
- Année sans données ; dossier de travail pas encore choisi.
- Deux années qui se suivent : la boucle année N−1 → N ne doit pas tourner sans fin.
- Écran étroit ou agrandi : la chaîne défile.

## Tâches

- [ ] **1. Contrats.** `src/reconsigliere/contrats.py` : `Entree(de, quoi, annees=(0,))`, `Contrat(cle, titre, genre, entrees, sorties, dossiers,
  modules, page, onglet)`, `CONTRATS: dict[str, Contrat]`, `avant(cle)`, `apres(cle)`, `niveaux()`, `problemes()`. Tests `tests/test_contrats.py` :
  source connue, information annoncée par la source, pas de boucle dans une même année, tout onglet et toute étape a son contrat.
- [ ] **2. Contrôle du code.** `outils/contrats.py` : `verifier(racine) -> list[str]`, `--hook` (code 2 si problème). Tests : un dossier non déclaré, un
  import non déclaré et un taux en dur, dans un dépôt fictif, sont signalés. Les tolérances répétées vont dans `config.py`.
- [ ] **3. État.** `src/reconsigliere/chaine.py` : `etat(cle, annee) -> Etat(statut, detail, attend)`, `a_verifier_avant(page) -> list[str]`,
  `vue(cle, annee)` et `vue_complete(annee)` (cases placées et liens). Tests : verte, grise, en attente, source changée, compte manquant.
- [ ] **4. Badge.** `Bandeau` appelle `chaine.a_verifier_avant` pour toutes les pages ; Année comptable aussi. Tests dans `test_fenetre_pages.py`.
- [ ] **5. Fenêtre.** `src/reconsigliere/onglet_chaine.py` et bouton « Voir la chaîne » par onglet. Test : chaque onglet ouvre la chaîne centrée sur lui.
- [ ] **6. Preuves.** `tests/test_chaine_preuves.py` : une preuve par lien entre deux pages ; un lien sans preuve fait échouer le contrôle.
- [ ] **7. Règles du dépôt.** `.claude/skills/contrats/SKILL.md`, `.claude/settings.json`, CI, CLAUDE.md, `docs/contrats.md` généré, pages de modules,
  `donnees.md`, `decisions.md`, `CHANGEMENTS.md`, version.

La livraison 2 aura son propre plan, écrit sur le code de l'onglet Assurances une fois fusionné.
