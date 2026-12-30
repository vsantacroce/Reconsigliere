# banques.par_employe

## À quoi il sert

Réunit les versements envoyés à chaque employé, pour la vue « Par employé » de Banques, page Travail. Tous les comptes de l'année sont ensemble, avec un total par monnaie : des francs et des euros ne sont jamais additionnés.

Il prend exactement les lignes sur fond vert de [banques.travail](travail.md). Un versement dont personne n'a donné le nom va dans « Sans nom », à la fin : rien ne manque au total.

## Ce qu'il lit

Ce que montre Travail pour chaque compte de l'année ([banques.copie](copie.md)). Le nom vient, dans cet ordre, de la colonne « Employé », de la sous-catégorie « Salaire - NOM », puis de la contrepartie écrite par la banque.

## Ce qu'il écrit

Rien. Le nom trouvé sert à l'affichage : il n'entre pas dans le journal et n'arrive pas dans Salaires 5. Payé par la banque.

## Ce qui casse si on le change

- **Réunir deux écritures d'un même nom** : la banque coupe ou abîme parfois un nom. Il rejoint un nom donné dans Travail si les deux commencent par les mêmes 7 lettres au moins et si une seule personne correspond. Baisser ce nombre mélangerait les versements de deux personnes aux noms proches.
- **Dans le doute, deux lignes** : un nom qui peut être celui de deux personnes reste écrit comme la banque l'écrit.
- **Paiement groupé** : seuls ses détails sont comptés. Compter aussi son total doublerait les montants.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/par_employe.py` (60 lignes)
- **Dépend de :** [banques.travail](travail.md)
- **Utilisé par :** [onglet_banques](../onglet_banques.md), [pilote](../pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `noms` : Le nom de l'employé de chaque ligne, vide s'il n'est écrit nulle part. Un nom de la banque rejoint un nom déjà donné dans Travail
- `grouper` : [{nom, lignes, totaux}] par nom de famille, « Sans nom » à la fin. `contenus` : {compte : ce que montre Travail}.
<!-- fin-auto -->
