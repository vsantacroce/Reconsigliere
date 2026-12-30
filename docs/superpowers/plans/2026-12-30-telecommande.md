# Télécommande, première livraison : plan

**But :** Claude affiche, lit et modifie Reconsigliere ouvert par de petits fichiers, sans prendre le PC.

**Principe :** `telecommande.py` lit et contrôle les demandes, écrit les réponses et la trace, sans fenêtre. `pilote.py` les exécute dans la fenêtre par les fonctions des boutons, et montre les bandes. Les onglets donnent `employe_montre` et, pour Données de l'employé, `modifier`.

**Conception :** [2026-12-30-telecommande-design.md](../specs/2026-12-30-telecommande-design.md). Exécution : dans ce fil, tests d'abord.

## Contraintes

- Dossier `telecommande` du dossier de travail : `demandes`, `reponses`, `journal`, `fichiers`.
- Durées dans `config.py` : lecture chaque seconde, demande valable 2 minutes, attente de V 10 minutes.
- Jamais d'écriture dans `entrees/11_verifications` sans un clic de V. Aucun contrat d'onglet ne change.
- Aucune petite fenêtre d'erreur pour une demande de Claude : le message part dans la réponse.

## Cas à surveiller

1. OneDrive n'a pas fini d'écrire la demande : attendre, ne pas refuser tout de suite.
2. Le programme s'arrête pendant une demande : jamais refaite, réponse « interrompue ».
3. Une question de Windows est ouverte : la demande attend.
4. V change de page pendant la question du cadenas : la question tombe.
5. Deux demandes en même temps : une à la fois, dans l'ordre.

## Étapes

- [x] 1. `telecommande.py` : `a_faire(pc, maintenant)`, `controler(demande)`, `repondre(id, etat, …)`, `noter(…)`, `lire_journal()`, `fermer_les_interrompues(pc)`. Essais : `tests/test_telecommande.py`.
- [x] 2. `employes.remettre(employe, avant, apres)` : revient en arrière seulement si rien n'a bougé depuis. Essais : `tests/test_employes.py`.
- [x] 3. Nom de l'employé en haut : `AnneeChoisie.montrer_employe`, `employe_montre()` dans les onglets. Essais : `tests/test_fenetre_pilote.py`.
- [x] 4. `pilote.py`, montrer et lire toutes les pages des contrats, attente, bandes. Mêmes essais.
- [x] 5. Données de l'employé : `OngletEmployes.modifier(changements)`, nouveau, retirer, annuler, trace. Mêmes essais.
- [x] 6. Cadenas demandé, question, clic de V. Mêmes essais.
- [x] 7. Documentation, décisions, journal LP-0057, version 0.33.0, suite entière, aperçu en image.
