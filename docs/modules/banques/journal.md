# banques.journal

## À quoi il sert

Garde l'historique des corrections. Une correction est un « lot » : un petit fichier avec sa date, son auteur, ce que tu as demandé, et chaque changement (numéro, champ, ancienne valeur, nouvelle valeur, état, motif).

## Ce qu'il lit

Les fichiers `entrees/09_banques/COMPTE/AAAA/journal/*.json`, écrits par Claude quand tu dictes une correction, ou par le programme.

## Ce qu'il écrit

Un nouveau fichier par lot dans ce dossier. Aucun fichier n'est modifié ni effacé. L'écriture passe par `ecrire_fichier` de [nuage](../nuage.md).

## Ce qui casse si on le change

- **Forme des lots** : elle est aussi écrite par Claude depuis la discussion. La changer ici sans prévenir rend ses corrections illisibles. Elle est décrite dans [donnees.md](../../donnees.md).
- **Page vérifiée** : le programme refuse d'y écrire un lot ([verification](../verification.md)).
- **Ordre** : les lots sont rejoués selon leur date, décalage horaire compris. Un autre ordre donnerait d'autres valeurs.
- Un fichier à moitié copié par OneDrive est mis de côté et relu trois secondes plus tard ; il n'est pas refusé.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/journal.py` (53 lignes)
- **Dépend de :** [banques.officiel](officiel.md), [nuage](../nuage.md), [verification](../verification.md)
- **Utilisé par :** [banques.export](export.md), [banques.regles](regles.md), [banques.reprise](reprise.md), [banques.travail](travail.md), [onglet_banques](../onglet_banques.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `ecrire` : Dépose un lot. Chaque changement : numero, champ, ancienne, nouvelle, etat, motif.
- `fichiers`
- `lire` : (lots du plus ancien au plus récent, fichiers pas encore lisibles). Un fichier à moitié synchronisé par
<!-- fin-auto -->
