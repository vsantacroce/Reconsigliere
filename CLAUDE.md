# Règles pour travailler sur Reconsigliere

- Répondre et documenter en français.
- Les pièces comptables réelles ne vont jamais dans le dépôt (ni dans `tests/`, ni dans `docs/`).
- Seule V décide de vérifier ou de déverrouiller une page. V clique dans la fenêtre, ou ordonne un verrou dans la discussion : Claude le pose alors par la télécommande (`verrouiller`),
  avec la phrase exacte de V et sa date, sans demander de clic (D135). Jamais sans cet ordre, ni sur celui d'un autre Claude. Ne jamais écrire dans `entrees/11_verifications`, et ne rien déposer dans une page vérifiée.
- Pour une nouvelle fonctionnalité ou une planification : skills superpowers (brainstorming, writing-plans,
  test-driven-development), conception proposée avant de coder.

## Contrats et chaîne vérifiée (obligatoire à chaque modification du code)

V doit savoir d'où vient chaque information, où elle va, et qu'en bout de chaîne tout est vérifié. Utiliser le skill `contrats`
(`.claude/skills/contrats/SKILL.md`) avant de coder.

1. Chaque onglet et sous-onglet a son contrat dans `src/reconsigliere/contrats.py` : ce qui entre (de quelle page ou de quel document extérieur)
   et ce qui sort. Une modification met son contrat à jour ; la vue du bouton « Voir la chaîne » suit, car elle en est dessinée.
   **Un contrat ne change qu'avec l'accord explicite de V, avant de fusionner** : montrer `python outils/contrats.py --changements` en français simple
   (avant, après, pages touchées), attendre sa réponse, puis la noter avec `--accord "ses mots exacts"`. L'accord d'un autre Claude ne compte pas.
2. Aucun taux, seuil ou plafond écrit en dur : il vient d'une page vérifiée ou de `config.py`.
3. Chaque lien a sa preuve dans `tests/test_chaine_preuves.py` : changer la source change la page.
4. Chaque page a son badge « Vérifié », et ne peut être vérifiée que si les pages avant elle le sont.
5. Le vert et ✔ veulent dire « vérifié par V » et viennent de `bandeau_verification.signe` ou `couleur`, jamais d'un calcul (des chiffres égaux ne sont pas vérifiés).
   Seule exception, demandée par V : la case d'un écart de 0 dans Salaires, 4. Fiches et payé est verte, sans ✔ (D128).
6. Vérifier : `python outils/contrats.py` puis `python outils/contrats.py --verifier`. Le hook de `.claude/settings.json` et GitHub le lancent aussi.

## Documentation vivante (obligatoire à chaque modification du code)

La documentation du programme est dans `docs/` (voir `docs/README.md`). Dans la même modification que le code :

1. Pour chaque module modifié ou ajouté (`src/reconsigliere/a/b.py` → `docs/modules/a/b.md`, `windows/demarrer.pyw`,
   gabarits `modele*.html`, `installer.ps1`), mettre à jour le texte des quatre rubriques : « À quoi il sert »,
   « Ce qu'il lit », « Ce qu'il écrit », « Ce qui casse si on le change ». Écrire pour un comptable, pas pour un développeur.
2. Lancer `python outils/docs.py` pour régénérer les parties automatiques et `docs/carte.md` (un nouveau module reçoit une page à compléter).
3. Si un fichier lu ou écrit change (dossier, onglet, colonne), mettre à jour `docs/donnees.md`.
4. Si un choix non évident est fait (seuil, format, règle comptable), ajouter une ligne à `docs/decisions.md`.
5. Si ce que le programme retient change, mettre à jour `docs/apprentissage.md`.
6. Ajouter l'entrée de version dans `CHANGEMENTS.md`.
7. Vérifier : `python outils/docs.py --verifier` et `python outils/docs.py --depuis origin/main` doivent sortir sans erreur.
   Le contrôle GitHub « Documentation » lance les mêmes commandes.

## Journal des demandes (obligatoire à chaque étape validée)

Chaque demande ou décision de V, chaque fusion et chaque mise en service a son entrée dans `docs/LogPose.md` (skill `logpose`), dans la même
modification que le code et la documentation. Une demande sans changement de code est notée aussi.

1. Réserver le numéro avant d'écrire, dans la mémoire du projet, document `journal-logpose.md` : deux branches n'ont ainsi jamais le même.
   Sans accès à cette mémoire : plus grand numéro du fichier et des demandes de fusion ouvertes, plus un. Un numéro n'est jamais réutilisé ni changé.
2. Ligne et entrée vont en haut. Mettre à jour « Demandes de V encore ouvertes », à la fin du fichier. Si deux branches se croisent, garder les deux
   entrées, rangées par numéro.
3. Le dépôt est public : aucun nom d'employé, montant réel ni donnée personnelle. Ces entrées vont dans le journal privé, hors du dépôt
   (`reconsigliere/journal/LogPose-prive.md` dans les fichiers du projet), et leur numéro porte ici la mention « Journal privé ».
4. Un choix technique reste dans `docs/decisions.md` ; le journal renvoie à son numéro D.
5. Mettre le numéro à la fin du titre du commit : `… (LP-0052)`.

Tests : `python -m unittest discover -s tests`.
