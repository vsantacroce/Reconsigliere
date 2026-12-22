# Plan : dossier de travail sur OneDrive

Conception : `docs/superpowers/specs/2026-12-22-dossier-onedrive-design.md`. Exécution directe, test écrit avant le code.

1. `nuage.py` + `tests/test_nuage.py` : `dossier_onedrive(env, maison) -> Path | None`, `est_dans(chemin, parent) -> bool`.
   `installation.dossier_propose()` s'en sert ; `installation.passage_propose(actuel) -> Path | None`, `refuser_passage()`.
2. `nuage.copier_manquants(source, cible, pc) -> Bilan(copies, de_cote, echecs)` : absent, identique, différent, année en bloc,
   relance sans doublon, fichiers `~$` et `LISEZMOI.md` ignorés, fichier illisible signalé.
3. `presence.py` + `tests/test_presence.py` : `signaler(racine)`, `autres(racine) -> list[str]`, `retirer(racine)`.
4. `nuage.reessayer(action, essais=5, pause=0.5)` à chaque enregistrement ; `nuage.garder_sur_pc(dossier)`.
5. `importation/pipeline.py` : index en chemins relatifs, anciens chemins complets encore lus.
6. `fenetre.py` : premier lancement, proposition de passage (copie en arrière-plan), avertissement, fermeture. Essai sous Xvfb.
7. Documentation vivante, D27 à D30, `CHANGEMENTS.md` 0.12.0, README ; suite complète et `outils/docs.py --verifier`.

Cas à surveiller : OneDrive absent ou personnel seulement ; PC arrêté brutalement (présence périmée) ; dossier ancien vide ;
classeur ouvert dans Excel pendant la copie ; année validée d'un côté, ouverte de l'autre.
