# onglet_impot_source.py : la page Impôt à la source de Salaires

## À quoi il sert

Troisième page de l'onglet [Salaires](onglet_salaires.md). Trois vues de l'année choisie :

- **Contrôle** (à l'ouverture) : un tableau quadrillé avec, par employé, trois lignes : le salaire de chaque mois, l'impôt de chaque mois, et un petit carré de contrôle.
  Le total de l'année est à droite, après décembre, et reste visible quand les mois défilent ; celui de tous les employés en bas. Gris : rien ce mois-là, par exemple après un départ. Bleu : totaux depuis janvier égaux à ceux du
  contrat. Vert : égaux, et tu as vérifié cette page et celle de l'employé. Rouge : différents. Un clic sur le nom ouvre les contrats, un clic sur un carré ouvre le détail.
  Un clic sur un montant ouvre une petite fenêtre à côté ([petit_detail](petit_detail.md)) : de quoi il est fait, et le contrat. Sur la ligne « Total » : chaque employé.
  À côté de chaque mois, un cadenas verrouille ou ouvre ce mois pour tous les employés. Vert : vérifié. Orange : le fichier a changé depuis. Un carré n'est vert que si tous les mois depuis janvier le sont.
- **Détail**, en cliquant sur une case : mois par mois et depuis janvier, le contrat, l'impôt et l'écart ; une phrase dit à partir de quel mois les totaux sont
  différents, et pourquoi rien n'est vert. Un bouton ouvre ses contrats.
- **Tableau complet** : cinq lignes par employé (PBI, PNR, IS, barème, Cor), le total de l'année après décembre, toujours visible, et celui de tous les employés.

Au-dessus : le total de l'impôt de l'année, les totaux à vérifier et le badge « Vérifié » ([bandeau_verification](bandeau_verification.md)). « Verrouiller jusqu'à » verrouille d'un clic les mois ouverts jusqu'au mois choisi à côté : le dernier mois terminé, sauf si tu en choisis un autre.
Une année verrouillée en entier avant la version 0.42.0 garde son bouton « Déverrouiller » ; ses cadenas par mois reviennent ensuite. « Journal de la page » réunit les événements de l'année et de ses mois. Deux boutons ouvrent le fichier
Excel de l'année et son dossier.

La télécommande ouvre le même petit détail qu'un clic sur un chiffre (`montrer_chiffre`).

## Ce qu'il lit

Le tableau préparé par [impot_source](impot_source.md), et l'état de la page de chaque employé ([chaine](chaine.md)). Si la page est vérifiée (« Déverrouiller » pour la modifier), il affiche la copie gardée par la vérification, pas le fichier ; la comparaison suit les contrats du jour.

## Ce qu'il écrit

Rien directement. Un clic sur un cadenas verrouille ou ouvre un mois par [impot_source](impot_source.md) et [verification](verification.md).

## Ce qui casse si on le change

- **L'impôt de chaque mois** est le but de la page : ne pas le retirer de la vue Contrôle.
- **Le vert** vient de la chaîne, jamais de la comparaison : des chiffres égaux ne sont pas des chiffres vérifiés.
- Le tableau affiché est celui que rend le bandeau : afficher directement le fichier montrerait un badge sur des chiffres non vérifiés.
- **Le verrou de l'année entière** est caché tant qu'il n'est pas déjà posé : le montrer verrouillerait aussi un mois qui n'est pas terminé.
- **Année** : la même que les autres pages de Salaires. Sans tableau pour cette année, la page est vide et le dit ([annee_choisie](annee_choisie.md)).
- Le tableau à deux défilements vient de [onglet_etapes](onglet_etapes.md) : le changer change aussi les onglets Salaires et Banques.
- **Le détail d'un montant** vient du même contenu que la page : lire le fichier à la place montrerait d'autres chiffres que ceux d'une page vérifiée.
  Sa colonne « Contrat » est celle du jour, comme les carrés.
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.
- **Retour à la souris** : `lieu` dit ce qui est affiché et `aller` y retourne ([navigation](navigation.md)). Une nouvelle vue de la page doit pouvoir y être rouverte.
- **`employe_montre`** donne le nom écrit en haut de la fenêtre ([annee_choisie](annee_choisie.md)) : vide quand aucun employé n'est ouvert.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_impot_source.py` (437 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [cadenas](cadenas.md), [chaine](chaine.md), [config](config.md), [impot_source](impot_source.md), [onglet_etapes](onglet_etapes.md), [petit_detail](petit_detail.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [onglet_salaires](onglet_salaires.md), [pilote](pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `OngletImpotSource`
- `construire`
<!-- fin-auto -->
