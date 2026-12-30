# vue_notes

## À quoi il sert

Les notes dans la fenêtre :

- **la bande jaune**, au-dessus de la page, avec les notes de l'employé ouvert ou de la page ;
- **le bouton « Notes »** à la fin des onglets, avec le nombre de notes qui ne sont pas faites. Il ouvre la liste ;
- **« + »** et la petite fenêtre pour écrire, modifier ou effacer. L'employé, la page et l'année affichés y sont déjà choisis.

Une case se coche d'un clic, dans la bande ou dans la liste.

## Ce qu'il lit

Les notes ([notes](notes.md)), la page et l'année affichées ([vue_chaine](vue_chaine.md)), la liste des employés ([employes](employes.md)).

## Ce qu'il écrit

Rien directement : tout passe par [notes](notes.md).

## Ce qui casse si on le change

- **`suivre`** passe après chaque geste, avec la bande de l'année ([annee_choisie](annee_choisie.md)). Elle ne redessine que si l'endroit ou une note a changé.
- **La hauteur** : une note seule s'affiche en entier, plusieurs prennent une ligne chacune, trois au plus. Davantage repousserait les tableaux hors de l'écran.
- **La case cochée n'est pas verte** : le vert veut dire « vérifié par V ».
- **La petite fenêtre ouverte fait attendre Claude**, et la croix du programme demande avant de perdre ce qui y est écrit. La liste, elle, ne bloque rien.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/vue_notes.py` (301 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [chaine](chaine.md), [contrats](contrats.md), [employes](employes.md), [notes](notes.md), [vue_chaine](vue_chaine.md)
- **Utilisé par :** [fenetre](fenetre.md), [pilote](pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `nom_employe`
- `titre_page`
- `jour`
- `Notes`
- `FenetreNote` : Écrire, modifier ou effacer une note.
- `Liste` : Toutes les notes, dans l'ordre où elles ont été écrites ; ce qui est fait est à la fin. Un clic ouvre la note, un clic sur la case la coche.
<!-- fin-auto -->
