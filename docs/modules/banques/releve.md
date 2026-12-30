# banques.releve

## À quoi il sert

Dit, pour un compte et une année, si toutes les écritures de chaque mois sont là. Il découpe la liste officielle en douze mois : solde au début, entrées, sorties, solde à la fin, écritures avec les libellés de la banque. Rien n'y est modifiable.

L'état d'un mois :

- **Complet** : une écriture plus récente que la fin du mois existe et tous les soldes se suivent jusqu'à elle.
- **En cours** : le relevé s'arrête dans un mois qui n'est pas terminé. Il ne se verrouille pas.
- **Fin non prouvée** : le mois est terminé, mais aucune écriture ne vient après. Tu peux le verrouiller en le choisissant.
- **Il manque des écritures** : un solde ne découle pas du précédent, dans l'année ou d'une année à l'autre. Il ne se verrouille pas.

Verrouiller un mois verrouille aussi les mois ouverts d'avant. Un mois verrouillé montre sa copie.

## Ce qu'il lit

La liste officielle de l'année, de l'année d'avant et de l'année d'après ([banques.officiel](officiel.md)), et l'historique des mois verrouillés ([verification](../verification.md)).

## Ce qu'il écrit

Un événement par mois verrouillé, dans `entrees/11_verifications/releve_bancaire/COMPTE_MM/AAAA/`, par [verification](../verification.md) et seulement quand V clique dans la fenêtre.

## Ce qui casse si on le change

- **Le nom d'un mois** (`page`) : il relie un mois à son verrou. Le changer ferait paraître tous les mois ouverts.
- **Les valeurs comparées** (`valeurs`) : dates, montants et soldes. Y ajouter le libellé ou le nom mettrait un mois verrouillé « à revoir » dès qu'un relevé plus détaillé apporte un nom.
- **Ce que V a sous les yeux** (`vus`) : si un relevé arrive entre l'affichage et le clic, rien n'est verrouillé. Sans ce contrôle, V verrouillerait des chiffres jamais vus.
- **Tout ou rien** : si un seul mois demandé n'est pas verrouillable, aucun ne l'est.
- **Un relevé sans solde** ne prouve rien : ses mois ne sont jamais « complets ».

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/releve.py` (172 lignes)
- **Dépend de :** [banques.lecteurs](lecteurs.md), [banques.officiel](officiel.md), [verification](../verification.md)
- **Utilisé par :** [banques.etiquettes](etiquettes.md), [banques.officiel](officiel.md), [chaine](../chaine.md), [onglet_banques](../onglet_banques.md), [pilote](../pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `VerrouImpossible` : Un des mois demandés ne peut pas être verrouillé : aucun ne l'a été.
- `page` : Le nom d'un mois dans l'historique des vérifications.
- `nom_mois` : « releve_bancaire/BCV-CHF_03/2026 » → « BCV-CHF, mars ».
- `du_jour` : Les douze mois lus dans la liste officielle, ou une liste vide si le compte n'a rien pour cette année.
- `contenu` : Ce que garde la copie d'un mois verrouillé.
- `valeurs` : {libellé : valeur}, pour comparer un mois à sa copie. Un nom ajouté par un relevé plus détaillé ne compte pas : les écritures sont les mêmes.
- `mois` : Les douze mois à montrer : la copie de chaque mois verrouillé, sinon le relevé du jour. « verrouille » : depuis quand.
- `dernier_complet` : Le mois jusqu'où tout est prouvé, 0 si aucun.
- `empechement` : Pourquoi on ne peut pas verrouiller jusqu'à ce mois. Vide : on peut.
- `verrouiller` : Verrouille ce mois et tous les mois ouverts d'avant. `vus` : ce que V a sous les yeux ; si un relevé vient d'arriver, rien n'est verrouillé.
- `comptes` : Les comptes et années à suivre : ceux qui ont une liste officielle, et ceux dont un mois est verrouillé.
- `pages` : {nom de chaque mois : valeurs du jour, ou None si la liste n'est plus là}, pour la chaîne.
<!-- fin-auto -->
