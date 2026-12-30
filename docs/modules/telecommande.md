# telecommande

## À quoi il sert

Le passage entre la discussion et le programme ouvert. V écrit une demande à Claude, Claude dépose un petit fichier, et le programme la fait devant V. Personne ne prend la souris ni l'écran.

Ce module lit les demandes, refuse celles qui ne sont pas prévues, écrit les réponses et garde la trace de ce qui modifie quelque chose. Il ne connaît pas la fenêtre : c'est [pilote](pilote.md) qui fait.

Demandes possibles : `montrer` une page, `lire` ce qui est affiché, `modifier_employe`, `nouvel_employe`, `retirer_employe`, `corriger_banque`, `ajouter_releve`, `modifier_assurance`, `lancer` un traitement, `ouvrir` un fichier, `ajouter_journal`, `changer_annee_comptable`, `changer_regle`, `annuler`, `verrouiller`, `deverrouiller`. Aucune ne lance une commande sur le PC.

## Ce qu'il lit

`telecommande/demandes/*.json` dans le dossier de travail (forme dans [donnees.md](../donnees.md)), chaque seconde, seulement les demandes qui nomment ce PC. `telecommande/fichiers` : les PDF et les relevés déposés avec une demande.

## Ce qu'il écrit

- `telecommande/reponses` : une réponse par demande, avec ce que la fenêtre montre vraiment. Effacée après un jour, à l'ouverture du programme.
- `telecommande/journal` : une trace par demande qui modifie quelque chose ou touche un cadenas, aussi quand elle est refusée. Jamais modifiée ni effacée.
- Une demande finie est retirée de `demandes`.

## Ce qui casse si on le change

- **Une demande n'est jamais faite deux fois** : une réponse existe déjà pour son numéro, donc elle est passée, même si OneDrive remet le fichier. Après une panne, elle est « interrompue » et pas refaite.
- **Une demande de plus de deux minutes est refusée** : sinon une demande oubliée changerait une page des heures plus tard. L'heure doit porter son fuseau.
- **`verrouiller` exige l'ordre de V** : sa phrase (`mots`) et quand V l'a écrite (`ordre_le`). Sans eux, avec une date à venir ou un ordre de plus de 24 heures, la demande est refusée. Le programme ne voit pas la discussion : il ne peut pas contrôler la phrase, seulement la garder pour que V la relise.
- **Une information non prévue fait refuser toute la demande** : l'ignorer ferait croire qu'elle a été suivie.
- **Le numéro est le nom du fichier**, et un PDF ou un relevé ne peut venir que de `fichiers` : sans cela, une demande pourrait viser un autre fichier du PC.
- **Les notes** ont trois demandes : `noter`, `modifier_note`, `effacer_note`. Leur texte reste dans la trace, même quand la note est effacée.
- Les durées viennent de [config](config.md). Qui peut écrire dans ce dossier OneDrive peut envoyer une demande, comme il peut déjà modifier les fichiers eux-mêmes.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/telecommande.py` (214 lignes)
- **Dépend de :** [config](config.md), [contrats](contrats.md), [nuage](nuage.md)
- **Utilisé par :** [onglet_assurances](onglet_assurances.md), [pilote](pilote.md), [pilote_actions](pilote_actions.md), [saisie_employe](saisie_employe.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Refus` : La demande ne peut pas être faite. Le message est la réponse donnée à Claude.
- `preparer`
- `controler` : Refuse en entier une demande qui contient autre chose que ce qui est prévu.
- `date_de_l_ordre` : Quand V a ordonné ce verrou. Refuse une date illisible, à venir, ou trop ancienne pour valoir encore.
- `a_faire` : Les demandes pour ce PC, de la plus ancienne à la plus récente. Celles qui ne peuvent pas être acceptées reçoivent tout de suite leur réponse.
- `fichier` : Un PDF ou un relevé déposé avec une demande, dans « fichiers » et nulle part ailleurs.
- `repondre` : `suite` : ce que la fenêtre montre vraiment. Une demande finie est retirée du dossier.
- `fermer_les_interrompues` : À l'ouverture : ce qui était en cours quand le programme s'est arrêté n'est jamais refait.
- `noter` : Un fichier par demande, jamais modifié. `changements` : ce que V lit, {quoi, avant, apres}. `donnees` : de quoi revenir en arrière.
- `lire_journal` : De la plus récente à la plus ancienne.
- `annulable` : De quoi revenir en arrière, si la demande a été faite et pas déjà annulée.
<!-- fin-auto -->
