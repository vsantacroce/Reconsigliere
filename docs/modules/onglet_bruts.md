# onglet_bruts

## À quoi il sert

La page « 1. Employés » de Salaires. Pour l'année choisie, elle montre par employé le salaire brut, les allocations pour enfants et les primes de chaque mois, avec le
total de l'année après décembre, toujours visible, puis le total de l'entreprise. Rien n'est saisi ici : un clic sur un employé ouvre ses contrats dans « Données de l'employé ».

**Un cadenas par employé**, dans la première colonne. Un clic dessus vérifie et verrouille sa ligne pour l'année ; un autre clic la déverrouille, sans rien demander. Au-dessus du tableau
s'affichent alors son badge, son journal et, si ses contrats ont changé depuis, l'alerte. Une ligne verrouillée garde ses chiffres. « Contrats d'abord » : sa page dans « Données de
l'employé » n'est pas encore vérifiée. Le badge en haut compte les employés vérifiés ; il devient vert quand tous le sont.

Sous chaque nom, l'état de ses contrats : à vérifier, vérifié ou à revoir. Si le classeur de paie de l'année est lu, son brut est écrit en dessous, en orange s'il est
différent de celui du contrat. Un message nomme les personnes du classeur qui n'ont pas de contrat.

## Ce qu'il lit

Le contenu préparé par [salaires.bruts](salaires/bruts.md), avec la copie gardée de chaque ligne vérifiée, et les bruts du classeur de paie donnés par
[onglet_salaires](onglet_salaires.md).

## Ce qu'il écrit

Rien directement : le cadenas passe par le même bandeau que les autres pages ([bandeau_verification](bandeau_verification.md)).

## Ce qui casse si on le change

- **Le classeur de paie ne sert qu'à comparer** : il n'entre ni dans les totaux, ni dans la copie vérifiée.
- L'état des contrats vient de la chaîne ([bandeau_verification](bandeau_verification.md)) : l'écrire autrement montrerait un « vérifié » qui ne l'est pas.
- **Le clic sur le cadenas** ne sélectionne pas la ligne : sinon il ouvrirait aussi les contrats.
- La colonne Employé prend la largeur des noms ([tableaux](tableaux.md)).
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows.
- **Année** : les contrats d'un employé s'ouvrent sur l'année regardée ici, même si celle du haut est différente.
- **`employe_montre`** donne le nom écrit en haut de la fenêtre ([annee_choisie](annee_choisie.md)) : vide quand aucun employé n'est ouvert.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_bruts.py` (173 lignes)
- **Dépend de :** [affichage](affichage.md), [bandeau_verification](bandeau_verification.md), [cadenas](cadenas.md), [chaine](chaine.md), [employes](employes.md), [onglet_etapes](onglet_etapes.md), [salaires.bruts](salaires/bruts.md), [salaires.copie](salaires/copie.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [onglet_salaires](onglet_salaires.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `VueBruts`
<!-- fin-auto -->
