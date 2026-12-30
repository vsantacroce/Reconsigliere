# banques.par_employe

## À quoi il sert

Réunit les versements envoyés à chaque employé, pour la vue « Par employé » de Banques, page Travail. Tous les comptes de l'année sont ensemble, avec un total par monnaie : des francs et des euros ne sont jamais additionnés.

Il prend exactement les lignes sur fond vert de [banques.travail](travail.md). Chaque versement dit d'où vient son nom :

- **donné** : écrit dans Travail, par la colonne « Employé » ou par « Salaire - NOM » ;
- **banque** : écrit tel quel par la banque, sans l'adresse ;
- **rapproché** : la banque l'écrit autrement, le programme l'a réuni avec un nom donné ;
- **proposé** : une correction proposée par Claude, en bleu, que tu dois encore confirmer. Un clic sur la ligne dit pourquoi.

Chaque versement dit aussi sa nature (salaire, prêt, remboursement) : un prêt ne passe pas pour un salaire.

À gauche, ses étiquettes viennent de [banques.etiquettes](etiquettes.md).

Un versement dont personne n'a donné le nom va dans « Sans nom », à la fin : rien ne manque au total.

## Ce qu'il lit

Ce que montre Travail pour chaque compte de l'année ([banques.copie](copie.md)). Le nom vient, dans cet ordre, de la colonne « Employé », de la sous-catégorie « Salaire - NOM », puis de la contrepartie écrite par la banque. La raison d'un nom proposé vient du journal.

## Ce qu'il écrit

Rien. Le nom trouvé sert à l'affichage : il n'entre pas dans le journal. Salaires 4. Fiches et payé prend la même liste de versements et les mêmes noms.

## Ce qui casse si on le change

- **Réunir deux écritures d'un même nom** : la banque coupe ou abîme parfois un nom. Il rejoint un nom donné dans Travail si les deux commencent par les mêmes 7 lettres au moins et si une seule personne correspond. Baisser ce nombre mélangerait les versements de deux personnes aux noms proches.
- **Dans le doute, deux lignes** : un nom qui peut être celui de deux personnes reste écrit comme la banque l'écrit.
- **Adresse** : la banque écrit « Nom, Prénoms, Rue … ». Le nom s'arrête à la première partie qui contient un chiffre ou commence par un mot d'adresse (`_ADRESSE`). S'arrêter à la première virgule mélangerait deux personnes du même nom.
- **Paiement groupé** : seuls ses détails sont comptés. Compter aussi son total doublerait les montants.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/banques/par_employe.py` (85 lignes)
- **Dépend de :** [banques.etiquettes](etiquettes.md), [banques.travail](travail.md)
- **Utilisé par :** [onglet_banques](../onglet_banques.md), [pilote](../pilote.md), [salaires.paiements](../salaires/paiements.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `noms` : (nom de l'employé, origine) de chaque ligne, vides s'il n'est écrit nulle part. Un nom de la banque rejoint un nom déjà donné dans
- `nature` : Salaire, prêt, remboursement… : la sous-catégorie sans le nom de la personne, sinon la catégorie.
- `grouper` : [{nom, lignes, totaux}] par nom de famille, « Sans nom » à la fin. `contenus` : {compte : ce que montre Travail}.
<!-- fin-auto -->
