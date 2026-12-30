# verification.py : les pages vérifiées

## À quoi il sert

Tient l'historique de chaque page que tu certifies. Une page est un onglet pour une année, par exemple Impôt à la source 2026.

- **Vérifier** garde une copie complète de la page, avec la date, le PC et ton commentaire.
- **Déverrouiller** (« révocation » dans les fichiers) ne demande rien : la date et le PC sont notés, l'ancienne copie reste. Les motifs écrits avant la version 0.28.3 restent lisibles.
- **Refuser** : un module qui veut modifier une page vérifiée reçoit un refus, noté dans le journal de la page.

Il compare aussi deux copies pour dire ce qui a changé. Tous les onglets l'utilisent. Une page est
un compte et une année dans Banques, une étape et une année dans Salaires, un type de document et une année dans Documents. Réconciliation, Brevets,
Projets, Revenus et Apprentissage sont une seule page chacun. Année comptable garde son propre verrou ([exercices](exercices.md)).

## Ce qu'il lit

Les fichiers de `entrees/11_verifications/<page>/` (forme dans [donnees.md](../donnees.md)).

Le journal est lu par `nuage.lire_texte` : un fichier inchangé n'est pas ouvert deux fois.

## Ce qu'il écrit

Un nouveau fichier par vérification, révocation ou refus dans ce dossier. Aucun fichier n'est modifié ni effacé.

## Ce qui casse si on le change

- **`sur_ordre`** : pendant un verrou ordonné par V dans la discussion, l'événement porte « Claude, sur ordre de V », la phrase et sa date. L'enlever effacerait la différence avec un clic de V.
- **`refus_ailleurs`** : pendant une demande de la [télécommande](pilote.md), un refus n'est pas écrit ici, mais dans la trace de la télécommande. Une modification refusée faite à la main reste notée ici.
- **Le nom d'une page** (`impot_source/2026`) est son dossier : le changer fait perdre son badge et son historique.
- **L'état** vient de la dernière vérification ou révocation. Un fichier encore illisible (OneDrive n'a pas fini) bloque les modifications :
  il pourrait contenir une vérification faite sur un autre PC.
- **La forme de la copie** : une copie ancienne doit rester affichable. Si un onglet change de forme, il doit encore savoir lire ses anciennes copies.
- **Les périodes** pendant lesquelles une page était vérifiée servent à refuser les corrections de Banques déposées à ce moment-là.
- **L'empreinte** montre qu'une copie a été retouchée à la main. Changer son calcul ferait paraître fausses toutes les copies existantes.
- Le programme ne peut pas empêcher de modifier un fichier Excel ailleurs : la page garde alors sa copie et affiche une alerte.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/verification.py` (173 lignes)
- **Dépend de :** [config](config.md), [nuage](nuage.md), [presence](presence.md)
- **Utilisé par :** [__main__](__main__.md), [assurances](assurances.md), [bandeau_verification](bandeau_verification.md), [banques.copie](banques/copie.md), [banques.depot](banques/depot.md), [banques.journal](banques/journal.md), [banques.officiel](banques/officiel.md), [banques.regles](banques/regles.md), [banques.releve](banques/releve.md), [banques.reprise](banques/reprise.md), [banques.travail](banques/travail.md), [chaine](chaine.md), [corrections](corrections.md), [employes](employes.md), [exercices](exercices.md), [fenetre](fenetre.md), [importation.catalogue](importation/catalogue.md), [importation.pipeline](importation/pipeline.md), [impot_source](impot_source.md), [lpp](lpp.md), [onglet_apprentissage](onglet_apprentissage.md), [onglet_assurances](onglet_assurances.md), [onglet_banques](onglet_banques.md), [onglet_bruts](onglet_bruts.md), [onglet_documents](onglet_documents.md), [onglet_employes](onglet_employes.md), [onglet_impot_source](onglet_impot_source.md), [onglets_societe](onglets_societe.md), [pilote](pilote.md), [salaires.bruts](salaires/bruts.md), [salaires.copie](salaires/copie.md), [vue_lpp](vue_lpp.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `PageVerrouillee` : La page est vérifiée : il faut révoquer la vérification avant de la modifier.
- `Etat`
- `journal` : (événements du plus ancien au plus récent, fichiers pas encore lisibles).
- `est_intacte`
- `etat`
- `periodes` : [(vérifiée le, révoquée le ou None)] : ce qui est daté dans une de ces périodes est arrivé sur une page verrouillée.
- `pages` : Les pages d'un onglet qui ont un historique.
- `refus_ailleurs` : Pendant une demande de la télécommande : un refus va dans sa trace, rien n'est écrit dans l'historique des vérifications.
- `sur_ordre` : Pendant que Claude verrouille ce que V a demandé dans la discussion : l'historique le dit, avec la phrase de V et sa date.
- `explication_de_l_ordre` : Vide quand c'est V qui clique.
- `exiger_modifiable` : À appeler avant toute écriture. Le refus est noté dans le journal de la page. `titre` : la page, si le message ne suffit pas à la dire.
- `verifier` : Fige la page. `contenu` : ce que la personne a sous les yeux, sous une forme que JSON sait garder.
- `revoquer`
- `differences` : [(libellé, avant, après)] pour deux pages mises à plat.
<!-- fin-auto -->
