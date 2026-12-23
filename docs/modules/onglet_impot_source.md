# onglet_impot_source.py : l'onglet Impôt à la source

## À quoi il sert

Montre le tableau de l'année choisie : cinq lignes par employé (PBI, PNR, IS, barème, Cor), une colonne par mois et le total de l'année,
puis le total de tous les employés en bas. Au-dessus : le total de l'impôt de l'année et les totaux à vérifier. Deux boutons ouvrent le
fichier Excel de l'année et son dossier.

## Ce qu'il lit

Le tableau préparé par [impot_source](impot_source.md).

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- L'année la plus récente est choisie à l'ouverture ; l'année choisie est gardée quand tu reviens sur l'onglet.
- Le tableau à deux défilements vient de [onglet_etapes](onglet_etapes.md) : le changer change aussi les onglets Salaires et Banques.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_impot_source.py` (85 lignes)
- **Dépend de :** [config](config.md), [impot_source](impot_source.md), [onglet_etapes](onglet_etapes.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `OngletImpotSource`
- `construire`
<!-- fin-auto -->
