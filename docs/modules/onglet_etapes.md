# onglet_etapes

## À quoi il sert

Affiche une étape de l'onglet Salaires : la liste des employés, puis, quand tu cliques sur un employé, son détail à la même place. « ←  Tous les employés » revient à la liste.

Son tableau à deux défilements sert aussi aux onglets [Banques](onglet_banques.md) et [Impôt à la source](onglet_impot_source.md).

## Ce qu'il lit

Une vue préparée par [salaires.etapes](salaires/etapes.md), et le signe de chaque source par employé, donné par [onglet_salaires](onglet_salaires.md) : une colonne de plus par source.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- **`entourer` et `faire_voir`** : le cadre bleu autour d'une case changée par Claude, et le défilement jusqu'à elle. Données de l'employé et Assurances s'en servent.

- **`defilement_discret`** cache la barre du bas d'un tableau quand aucune colonne ne dépasse. Banques et Données de l'employé s'en servent pour gagner une ligne.
- Les couleurs suivent l'état : orange « à payer », bleu « à récupérer », gris « incomplet ».
- Le nombre et l'ordre des colonnes viennent de la vue, pas de ce module.
- Les nombres marqués « valeur fixe » dans le code sont des réglages internes avec leur raison ; aucun n'est un taux ni un montant comptable.
- Le quadrillage et les tailles viennent de [tableaux](tableaux.md) : `colonnes` lui donne chaque nouveau tableau.
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.
- **Retour à la souris** : `employe` dit quel détail est ouvert ; [onglet_salaires](onglet_salaires.md) le rouvre au retour.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_etapes.py` (147 lignes)
- **Dépend de :** [affichage](affichage.md), [tableaux](tableaux.md)
- **Utilisé par :** [bandeau_verification](bandeau_verification.md), [onglet_assurances](onglet_assurances.md), [onglet_banques](onglet_banques.md), [onglet_bruts](onglet_bruts.md), [onglet_controle](onglet_controle.md), [onglet_employes](onglet_employes.md), [onglet_fiches](onglet_fiches.md), [onglet_impot_source](onglet_impot_source.md), [onglet_salaires](onglet_salaires.md), [petit_detail](petit_detail.md), [pilote](pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `lisible`
- `tableau` : Tableau avec défilement dans les deux sens.
- `colonnes` : `largeurs` : {rang de la colonne : largeur à 100 %}, à la place de celle de son genre.
- `VueEtape` : Deux pages au même endroit : la liste des employés, puis le détail de celui sur lequel on clique.
- `defilement_discret` : La barre du bas ne prend de la place que si des colonnes dépassent ; celle de droite (« vertical »), que si des lignes dépassent.
- `entourer` : Un cadre bleu autour d'une case que Claude vient de changer ; il disparaît au prochain changement de la page.
- `faire_voir` : Fait défiler la page (`interieur` : voir Fenetre._page_defilante) jusqu'à cette case.
<!-- fin-auto -->
