# installation.py : le dossier de travail et les réglages mémorisés

## À quoi il sert

Gère le dossier de travail (celui qui contient `entrees` et `sorties`), séparé du code : le crée avec tous ses sous-dossiers et leurs
fichiers `LISEZMOI.md`, mémorise le choix, compte les fichiers déposés, ouvre un dossier ou un fichier dans l'explorateur.
Le dossier proposé est `Reconsigliere` dans le OneDrive de l'entreprise s'il est sur le PC ([nuage](nuage.md)), sinon dans `Documents`.
Il garde aussi les réglages personnels : dossier, clé API, modèle d'IA, année choisie en haut.

## Ce qu'il lit

- `reglages.json` : `%APPDATA%\Reconsigliere\reglages.json` sous Windows, `~/.config/Reconsigliere/reglages.json` sous Linux.
  Clés connues : `dossier_travail`, `cle_api_anthropic`, `modele_ia`, `onedrive_refuse`.

## Ce qu'il écrit

- Les dossiers `entrees/01_factures` à `entrees/15_notes`, `entrees/06_societe/imports`, `entrees/08_salaires/fiches`, `sorties`, et un `LISEZMOI.md`
  dans chacun, sans jamais écraser un fichier existant.
- `reglages.json` (`ecrire_reglage` change une clé sans effacer les autres).

## Ce qui casse si on le change

- Les notes `LISEZMOI.md` des dossiers nomment les boutons de la fenêtre (« Vérifier et verrouiller », « Déverrouiller ») : renommer un bouton demande de les corriger.
- **`entrees/09_banques`** n'a pas de titre dans `DOSSIERS` : il n'apparaît pas dans « Dépose tes fichiers », car les relevés passent par l'onglet Banques. `entrees/10_impot_source` non plus : Claude y dépose le tableau. `entrees/11_verifications` non plus : tout s'y fait par la fenêtre. `entrees/12_assurances` non plus : les taux et les PDF s'ajoutent dans Salaires › Assurances. `entrees/13_employes` non plus : tout s'y fait dans l'onglet Données de l'employé.
- **La liste `DOSSIERS`** doit correspondre aux chemins de [config](config.md) et à ceux lus par [societe](societe.md),
  [exercices](exercices.md) et [importation.pipeline](importation/pipeline.md).
- **L'emplacement ou le nom de `reglages.json`** : changer fait oublier le dossier de travail et la clé API à chaque installation existante.
- **`resoudre`** décide si un dossier choisi est déjà un dossier de travail (il contient `entrees`) ou s'il faut y créer `Reconsigliere`.
  Le modifier peut créer un second dossier de travail vide à côté de l'ancien.
- **`passage_propose`** décide si la fenêtre propose de quitter un dossier local pour le OneDrive. Un refus (`onedrive_refuse`) est retenu :
  ensuite, seul « Choisir l'emplacement… » permet d'y passer.
- La clé API y est stockée en clair, dans le profil de l'utilisateur, jamais dans le dépôt.
- **`entrees/15_notes`** n'a pas de titre non plus : les notes s'écrivent dans la fenêtre.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/installation.py` (203 lignes)
- **Dépend de :** [nuage](nuage.md)
- **Utilisé par :** [__main__](__main__.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [fenetre](fenetre.md), [importation.ia](importation/ia.md), [onglet_assurances](onglet_assurances.md), [onglet_employes](onglet_employes.md), [onglet_salaires](onglet_salaires.md), [pilote_actions](pilote_actions.md), [place_fenetre](place_fenetre.md), [societe](societe.md), [tableaux](tableaux.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `resoudre` : Le dossier choisi par l'utilisateur devient le dossier de travail s'il en est déjà un
- `est_installe`
- `creer_dossiers` : Crée les dossiers manquants et leur LISEZMOI. Ne touche jamais aux fichiers existants.
- `compter_fichiers`
- `lire_reglages`
- `ecrire_reglage` : Change un réglage sans effacer les autres (dossier, clé API, modèle IA…).
- `dossier_memorise`
- `memoriser`
- `dossier_propose` : Reconsigliere dans le OneDrive de l'entreprise s'il est sur ce PC, sinon dans Documents.
- `passage_propose` : Le dossier OneDrive à proposer à la place du dossier actuel, ou None (déjà dessus, pas de OneDrive, refusé).
- `refuser_passage`
- `ouvrir` : Ouvre un dossier dans l'explorateur ou un fichier avec son programme habituel.
<!-- fin-auto -->
