# lpp.py : la LPP mois par mois

## À quoi il sert

Lit et change les montants de la LPP comme douze mois, et verrouille un employé pour un mois.

- **La ligne d'un employé** (`resumer`) : le montant du mois connu le plus récent, et si les mois connus sont différents entre eux.
- **Un mois** (`poser`) : ne change que ce mois ; les autres gardent leur montant.
- **Le verrou** (`verrouiller`) : garde une copie des deux montants du mois, avec le nom du PDF. L'année est vérifiée quand chaque mois de chaque employé l'est.
- Un mois vide n'est pas un zéro : il ne compte pas comme une différence et ne se verrouille pas.

## Ce qu'il lit

- `entrees/12_assurances/AAAA/lpp.json`, par [assurances](assurances.md).
- L'historique des mois verrouillés : `entrees/11_verifications/assurances/lpp_EMPLOYE_MM/AAAA/` ([verification](verification.md)).

## Ce qu'il écrit

Le verrou et le déverrouillage d'un mois, dans cet historique, sur un clic de V seulement. Les montants sont enregistrés par [assurances](assurances.md).

## Ce qui casse si on le change

- **`exiger_ouverts`** protège les mois verrouillés : enregistrer, retirer un employé et annuler une demande passent par lui. Sans lui, un montant vérifié pourrait changer.
- **`tenir`** : si le fichier est modifié hors du programme, la copie du mois verrouillé passe quand même au calcul, et la page est à revoir.
- **Le nom de la page** (`page`) contient le nom de l'employé sans accent : renommer un employé fait perdre ses verrous.
- **Le PDF n'entre pas dans la comparaison** : ajouter la facture du trimestre suivant ne remet pas en cause les mois déjà vérifiés.
- **`mois_verrouilles`** dit à la télécommande quels mois sont verrouillés, d'après l'historique des vérifications.
- **Les séries** du fichier gardent leur forme « valable dès » : le calcul et la télécommande les lisent toujours ainsi.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/lpp.py` (181 lignes)
- **Dépend de :** [assurances](assurances.md), [config](config.md), [employes](employes.md), [verification](verification.md)
- **Utilisé par :** [assurances](assurances.md), [chaine](chaine.md), [onglet_assurances](onglet_assurances.md), [pilote](pilote.md), [vue_lpp](vue_lpp.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Resume` : La ligne d'un employé dans la liste.
- `noms`
- `du_mois`
- `douze` : [(part de l'employé, part de l'employeur)] de janvier à décembre.
- `poser` : Les séries, avec ces cases changées pour ce mois seulement.
- `pareilles` : Les mêmes montants chaque mois, même si les séries ne sont pas coupées aux mêmes mois.
- `resumer`
- `periode` : « janv. à juin », ou « 4 mois sur 12 » s'il y a un trou. Vide pour une année entière.
- `manquants` : Ce qui manque, en peu de mots : les mois vides pour tous, puis les employés à qui il manque autre chose.
- `page` : Le nom d'un mois dans l'historique des vérifications.
- `contenu` : Ce que garde la copie d'un mois. Le PDF y est noté, mais une facture ajoutée plus tard ne change pas les montants.
- `valeurs`
- `verrous` : {nom de la page : état} des mois verrouillés de l'année.
- `mois_verrouilles` : {employé : ses mois verrouillés}, pour la télécommande.
- `du_fichier` : Les valeurs du jour d'un mois verrouillé, lues dans le fichier de la LPP. None si l'employé ou un montant n'y est plus.
- `avancement` : (mois verrouillés, mois à verrouiller, un mois verrouillé n'est plus comme sa copie).
- `tenir` : La page de l'année, avec les montants de la copie pour chaque mois verrouillé.
- `exiger_ouverts` : À appeler avant d'écrire : refuse de changer ou de retirer un mois verrouillé.
- `verrouiller` : Verrouille ces mois d'un employé, tels qu'ils sont enregistrés.
<!-- fin-auto -->
