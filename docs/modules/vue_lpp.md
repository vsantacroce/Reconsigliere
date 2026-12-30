# vue_lpp.py : la page LPP

## À quoi il sert

La partie gauche de la page LPP.

- **La liste** : l'année en grand, une ligne par employé avec son montant par mois. Fond orange : ses mois sont différents, et la ligne montre le plus récent. « Mois connus » dit jusqu'où les montants sont écrits. Le cadenas compte ses mois verrouillés.
- **Un employé** (un clic sur son nom) : ses douze mois. En orange, les mois différents du plus récent. Un clic sur le cadenas enregistre puis verrouille le mois, ou le déverrouille. « Verrouiller ses … mois » verrouille tous ses mois remplis.
- **« ↓ recopier »** remet le montant sur les mois suivants qui sont vides. S'il y a déjà un autre montant, le programme demande.

## Ce qu'il lit

Les cases de [onglet_assurances](onglet_assurances.md) et les verrous de [lpp](lpp.md).

## Ce qu'il écrit

Rien lui-même : l'enregistrement passe par [onglet_assurances](onglet_assurances.md), le verrou par [lpp](lpp.md).

## Ce qui casse si on le change

- **Un verrou demandé par la télécommande** ([pilote](pilote.md)) passe par les mêmes gestes que le cadenas du mois, après le clic de V.
- **Le vert du cadenas** vient de la [chaîne](chaine.md), jamais d'une comparaison faite ici.
- **Tout tient sans défiler** sur l'écran de V (1440 × 800 à 200 %) : treize employés et le total, ou douze mois et leur total. Un test le contrôle ; ajouter une ligne le casse. Dans une fenêtre plus petite, la ligne du total reste au bord du bas.
- **Un seul cadenas à la fois** : tous les employés dans la liste, un employé dans son détail. Les deux ensemble se confondaient.
- **Un mois verrouillé n'a pas de case** : son montant est du texte, pris dans sa copie.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/vue_lpp.py` (239 lignes)
- **Dépend de :** [affichage](affichage.md), [assurances](assurances.md), [bandeau_verification](bandeau_verification.md), [cadenas](cadenas.md), [chaine](chaine.md), [lpp](lpp.md), [saisie_assurance](saisie_assurance.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [onglet_assurances](onglet_assurances.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `VueLpp` : `o` : la page Assurances, qui garde la saisie (`o.saisie`) et l'enregistre.
<!-- fin-auto -->
