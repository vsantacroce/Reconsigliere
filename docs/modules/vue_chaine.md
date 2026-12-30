# vue_chaine

## À quoi il sert

La vue qui dessine d'où vient chaque information et où elle va, avec l'état de chaque case (vérifié, à vérifier, en attente, à revoir).

Ce n'est pas un onglet : un clic dans la ligne de cases en bas de la page ([ligne_chaine](ligne_chaine.md)) l'ouvre à la place de la page. La case cliquée se met au milieu, encadrée en bleu : à gauche ce qui entre, à droite où
ça va. Un clic sur une autre case la place au milieu. **Voir toute la chaîne** montre toutes les pages ; **Revenir à…** rouvre la page de départ,
comme un clic sur l'onglet resté surligné ;
**Ouvrir cette page** va à la page du milieu ; pour un document extérieur, **Ouvrir le dossier** montre ses fichiers. Vue depuis 4. Fiches et payé, la case d'un document de départ dit ce qu'elle contient.

En bas, le contrat de la page du milieu : ce qui entre et combien de pages sont vérifiées, ce qui sort et où, et tout ce qui changera si tu modifies cette page.
Un clic sur un nom en bleu ouvre la page, ou le dossier d'un document extérieur.

## Ce qu'il lit

Rien directement : les cases, les liens et les états viennent de [chaine](chaine.md) et de [contrats](contrats.md).

## Ce qu'il écrit

Rien. On ne vérifie rien dans cette vue : la vérification se fait dans chaque page.

## Ce qui casse si on le change

- **« Seulement pour comparer »** est écrit à côté d'une information que la page montre sans l'attendre, comme les contrats dans Impôt à la source. Cette source n'est pas dessinée avant la page.
- **Ces informations ne sont que dans cette vue** (décision D78) : ne pas les remettre en haut des pages.
- **L'image n'est jamais dessinée à la main** : un lien absent de l'image est un lien absent des contrats.
- **`page_affichee`** dit quelle page est à l'écran dans chaque onglet (étape de Salaires, type de document, page de Banques), et `montrer_page` y retourne. Un onglet qui
  gagne des sous-onglets doit y être ajouté, sinon la ligne du bas montrerait la mauvaise case. Un test passe par tous les onglets. Impôt à la source est une page de Salaires avec son propre contrat.
- Les liens qui sautent par-dessus la page du milieu ne sont pas dessinés : ils ne la concernent pas. Ils sont dans « Voir toute la chaîne ».
- **Taille des cases** : elle vient de l'échelle commune d'[affichage](affichage.md), comme le texte.
- **Retour à la souris** : `lieu` dit ce qui est affiché et `aller` y retourne ([navigation](navigation.md)). La page de départ en fait partie, pour que « Revenir à… » et l'onglet surligné restent justes.
- **Année** : la chaîne s'ouvre sur l'année de la page et suit celle du haut ([annee_choisie](annee_choisie.md)). `montrer_page` ouvre une page sur l'année regardée dans la chaîne.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/vue_chaine.py` (321 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [chaine](chaine.md), [config](config.md), [contrats](contrats.md)
- **Utilisé par :** [fenetre](fenetre.md), [ligne_chaine](ligne_chaine.md), [pilote](pilote.md), [vue_notes](vue_notes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `page_affichee` : (contrat, année) de ce que montre l'onglet : l'étape de Salaires, le type de document, sinon l'onglet lui-même.
- `montrer_page` : Va à la page d'un contrat : son onglet, son année, son étape ou son type de document.
- `VueChaine`
- `resume` : « vérifié », « 6 page(s) vérifiée(s) sur 7 », « document à toi ».
- `phrase` : L'état d'une page en une phrase.
- `construire`
<!-- fin-auto -->
