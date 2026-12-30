# navigation

## À quoi il sert

Les boutons latéraux de la souris. **Précédent** revient à l'endroit d'avant, **suivant** refait le chemin dans l'autre sens, comme dans un navigateur.

Un endroit, c'est l'onglet et ce qu'il montre : la page de Salaires, l'année, l'employé ou l'assurance ouverts, le compte de banque, le type de document, ou la
page au milieu de la chaîne. Aller ailleurs après un retour efface ce qui était devant.

## Ce qu'il lit

Aucun fichier. Il demande à chaque onglet ce qu'il montre (`lieu`), après chaque clic, touche ou choix dans une liste.

## Ce qu'il écrit

Rien. Le chemin est gardé en mémoire et oublié à la fermeture. Un retour ne vérifie, ne révoque et n'enregistre jamais rien.

## Ce qui casse si on le change

- **Saisie pas enregistrée** : avant de quitter la page d'un employé ou d'une assurance, l'onglet pose la question (`laisser`). « Non » ne bouge rien. Aller dans un autre
  onglet garde les cases, donc sans question.
- **`revenir`** sert aussi au bouton « ◀ Revenir à ma page » de la bande de Claude ([pilote](pilote.md)).
- **Numéros des boutons** : sous Windows, Tk 8.6 nomme les boutons latéraux 4 et 5 ; sous Linux, 4 et 5 sont la molette. Les mélanger ferait changer de page en défilant.
- **Petite fenêtre ouverte** : le retour ne fait rien tant qu'elle n'est pas fermée.
- **Un nouvel onglet avec une année ou des sous-pages** doit avoir `lieu` et `aller`, sinon le retour ouvre l'onglet sans retrouver la bonne page.
- **Un endroit qui n'existe plus** (un employé retiré) est sauté.
- **Année du haut** : elle fait partie de l'endroit ([annee_choisie](annee_choisie.md)). Revenir en arrière la remet aussi.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/navigation.py` (99 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** [fenetre](fenetre.md), [pilote](pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `sens` : -1 : revenir, 1 : avancer, 0 : un autre bouton. Tk 8.6 sous Windows les nomme 4 et 5, qui sont la molette sous Linux ; Tk 9 les nomme 8 et 9.
- `lieu` : L'endroit affiché : (année du haut, onglet, ce que l'onglet montre). Un onglet qui a des années ou des sous-pages a une méthode `lieu`.
- `aller` : Montre un endroit. Faux si des cases ne sont pas enregistrées et que V veut rester : rien n'a bougé.
- `Navigation` : Retient les endroits visités. Rien n'est écrit sur le disque : le chemin est oublié à la fermeture.
<!-- fin-auto -->
