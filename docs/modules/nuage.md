# nuage.py : le dossier de travail sur OneDrive

## À quoi il sert

Permet de garder les données sur le OneDrive de l'entreprise, donc de les retrouver sur chaque PC :

- trouve ce OneDrive sur le PC (jamais le OneDrive personnel) ; s'il y en a plusieurs, celui qui contient déjà `Reconsigliere` ;
- reprend l'ancien dossier local : copie seulement les fichiers qui manquent ;
- demande à Windows de garder les fichiers sur le PC, pour travailler sans connexion ;
- réessaie un enregistrement quand OneDrive occupe le fichier ;
- écrit un fichier sous un nom provisoire puis le renomme, pour ne jamais laisser un fichier à moitié écrit (`ecrire_fichier`, utilisé par Banques et les vérifications).

## Ce qu'il lit

- La variable Windows `OneDriveCommercial` et les dossiers `OneDrive - …` du profil.
- Pendant la reprise : `entrees` et `sorties` de l'ancien dossier, sans les `LISEZMOI.md`, les fichiers temporaires d'Excel (`~$…`),
  `sorties/pdf_renommes` et `sorties/a_comptabiliser` (recréés à chaque lancement).

## Ce qu'il écrit

- Les fichiers manquants, au même endroit dans le dossier OneDrive. L'ancien dossier n'est jamais modifié.
- `versions_ancien_pc/<PC>/…` : les fichiers de l'ancien PC qui diffèrent de ceux du OneDrive. À comparer à la main.

## Ce qui casse si on le change

- **`lire_texte`** garde le texte des petits fichiers et ne les ouvre de nouveau que si leur date ou leur taille change : ouvrir des centaines de fichiers est lent sous Windows.
- **Mettre les versions différentes à côté des originaux** : le programme lirait deux fois les mêmes transactions ou le même classeur.
- **Copier une année comptable fichier par fichier** : l'empreinte d'une année validée ne correspondrait plus à son référentiel.
  `entrees/06_societe/exercices/AAAA` se copie ou se met de côté en entier.
- **La durée des essais** (`reessayer`, 2 secondes) : plus long, la fenêtre semble figée quand un classeur est ouvert dans Excel.
- Les nombres marqués « valeur fixe » dans le code sont des réglages internes avec leur raison ; aucun n'est un taux ni un montant comptable.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/nuage.py` (165 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** [apprentissage](apprentissage.md), [assurances](assurances.md), [banques.export](banques/export.md), [banques.journal](banques/journal.md), [banques.lecteurs](banques/lecteurs.md), [banques.officiel](banques/officiel.md), [copies](copies.md), [corrections](corrections.md), [employes](employes.md), [exercices](exercices.md), [fenetre](fenetre.md), [importation.pipeline](importation/pipeline.md), [importation.sorties](importation/sorties.md), [installation](installation.md), [notes](notes.md), [resultats](resultats.md), [salaires.export_etapes](salaires/export_etapes.md), [salaires.fiche](salaires/fiche.md), [salaires.fiches_odoo](salaires/fiches_odoo.md), [salaires.lectures](salaires/lectures.md), [salaires.reconciliation](salaires/reconciliation.md), [societe](societe.md), [sorties](sorties.md), [telecommande](telecommande.md), [verification](verification.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `dossier_onedrive` : Le OneDrive professionnel synchronisé sur ce PC, ou None. Jamais le OneDrive personnel.
- `est_dans`
- `reessayer` : Exécute action() et recommence si Windows répond que le fichier est occupé (OneDrive l'envoie).
- `lire_texte` : Le texte d'un petit fichier. Il n'est ouvert de nouveau que si sa date ou sa taille a changé : ouvrir est lent sous Windows.
- `ecrire_fichier` : Écrit à côté puis remplace : une écriture interrompue ne laisse pas de fichier tronqué.
- `garder_sur_pc` : Équivaut à « Toujours conserver sur cet appareil » : les fichiers restent lisibles sans connexion.
- `Bilan`
- `copier_manquants` : Copie dans cible les fichiers de source qui n'y sont pas. N'écrase rien et ne modifie pas source.
<!-- fin-auto -->
