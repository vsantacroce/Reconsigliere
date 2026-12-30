# pilote_actions

## À quoi il sert

La suite de la télécommande ([pilote](pilote.md)), pour les onglets autres que Données de l'employé, Banques et Assurances :

- **Lancer** : la réconciliation, l'import des documents, « Lire les documents » de Salaires, la fiche de la fiduciaire, les exports en Excel, refaire un relevé bancaire, le tableau de bord, construire une année.
- **Ouvrir à l'écran** un Excel, un rapport, le PDF d'un contrat ou d'une assurance, un document importé.
- **Écrire** une ligne dans le journal de la société, un changement dans l'année comptable, ou annuler, rétablir et reporter une règle apprise.

## Ce qu'il lit

La demande ([telecommande](telecommande.md)), les listes de l'année ([exercices](exercices.md)), les documents importés ([importation.catalogue](importation/catalogue.md)) et les règles affichées par [onglet_apprentissage](onglet_apprentissage.md).

Le PDF d'une assurance est celui noté dans son fichier de l'année ([assurances](assurances.md)).

## Ce qu'il écrit

Rien directement : chaque demande appelle la fonction du bouton ([salaires](salaires.md), [banques.officiel](banques/officiel.md), [societe](societe.md), [exercices](exercices.md), [corrections](corrections.md)). La trace est écrite par [pilote](pilote.md).

## Ce qui casse si on le change

- **La liste des traitements et des fichiers est fermée** (`TRAITEMENTS`, `FICHIERS`). Accepter un chemin libre laisserait une demande ouvrir n'importe quel fichier du PC.
- **La réconciliation et l'import durent** : la réponse part à la fin, avec le résultat ou l'erreur, sans petite fenêtre. D'ici là, les autres demandes attendent.
- **Une page pas reconnue pendant un import** : le document n'est pas importé, la réponse cite la page et son début. V dit le type, et l'import relancé avec `types` le prend. Sans cela, la page serait rangée dans « Autres pages » et le document ne serait plus jamais relu.
- **Un changement de l'année comptable** donne la valeur qu'il remplace. Un seul refus, et l'année redevient ce qu'elle était. Le motif gardé est la demande de V.
- **Reconstruire une année** efface ses changements : c'est refusé sans `effacer_changements`.
- Ces demandes n'ont pas de bouton « Annuler ». Pour une règle ou un changement de l'année, la demande inverse remet la valeur.

- **Un fichier qui n'existe pas** est nommé en français avec son année (`NOMS`), jamais par son nom interne ni son chemin.
- **Le classeur de paie** s'ouvre même s'il est déposé et pas encore lu.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/pilote_actions.py` (352 lignes)
- **Dépend de :** [apprentissage](apprentissage.md), [assurances](assurances.md), [banques.copie](banques/copie.md), [banques.lecteurs](banques/lecteurs.md), [banques.officiel](banques/officiel.md), [config](config.md), [contrats](contrats.md), [corrections](corrections.md), [employes](employes.md), [exercices](exercices.md), [importation.catalogue](importation/catalogue.md), [importation.classement](importation/classement.md), [installation](installation.md), [salaires.fiche](salaires/fiche.md), [salaires.lecture_paie](salaires/lecture_paie.md), [salaires.lectures](salaires/lectures.md), [salaires.reconciliation](salaires/reconciliation.md), [societe](societe.md), [telecommande](telecommande.md)
- **Utilisé par :** [pilote](pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Actions`
<!-- fin-auto -->
