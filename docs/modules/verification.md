# verification.py : les pages vérifiées

## À quoi il sert

Tient l'historique de chaque page que tu certifies. Une page est un onglet pour une année, par exemple Impôt à la source 2026.

- **Vérifier** garde une copie complète de la page, avec la date, le PC et ton commentaire.
- **Révoquer** demande un motif. L'ancienne copie reste.
- **Refuser** : un module qui veut modifier une page vérifiée reçoit un refus, noté dans le journal de la page.

Il compare aussi deux copies pour dire ce qui a changé. Aujourd'hui, seul l'onglet Impôt à la source l'utilise.

## Ce qu'il lit

Les fichiers de `entrees/11_verifications/<page>/` (forme dans [donnees.md](../donnees.md)).

## Ce qu'il écrit

Un nouveau fichier par vérification, révocation ou refus dans ce dossier. Aucun fichier n'est modifié ni effacé.

## Ce qui casse si on le change

- **Le nom d'une page** (`impot_source/2026`) est son dossier : le changer fait perdre son badge et son historique.
- **L'état** vient de la dernière vérification ou révocation. Un fichier encore illisible (OneDrive n'a pas fini) bloque les modifications :
  il pourrait contenir une vérification faite sur un autre PC.
- **La forme de la copie** : une copie ancienne doit rester affichable. Si un onglet change de forme, il doit encore savoir lire ses anciennes copies.
- **L'empreinte** montre qu'une copie a été retouchée à la main. Changer son calcul ferait paraître fausses toutes les copies existantes.
- Le programme ne peut pas empêcher de modifier un fichier Excel ailleurs : la page garde alors sa copie et affiche une alerte.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/verification.py` (124 lignes)
- **Dépend de :** [config](config.md), [nuage](nuage.md), [presence](presence.md)
- **Utilisé par :** [bandeau_verification](bandeau_verification.md), [impot_source](impot_source.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `PageVerrouillee` : La page est vérifiée : il faut révoquer la vérification avant de la modifier.
- `Etat`
- `journal` : (événements du plus ancien au plus récent, fichiers pas encore lisibles).
- `est_intacte`
- `etat`
- `pages` : Les pages d'un onglet qui ont un historique.
- `exiger_modifiable` : À appeler avant toute écriture. Le refus est noté dans le journal de la page.
- `verifier` : Fige la page. `contenu` : ce que la personne a sous les yeux, sous une forme que JSON sait garder.
- `revoquer`
- `differences` : [(libellé, avant, après)] pour deux pages mises à plat.
<!-- fin-auto -->
