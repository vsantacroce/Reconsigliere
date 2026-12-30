# onglet_assurances.py : Salaires › Assurances

## À quoi il sert

Le tableau croisé (assurances en lignes, années en colonnes) avec un bouton par case, et la page qui s'ouvre au clic : les taux à gauche, le PDF à droite.

| Bouton | Sens |
|---|---|
| ✔ Vérifié (vert) | Les taux sont certifiés et servent au calcul |
| À vérifier (gris) | Toutes les cases sont remplies, il reste à vérifier |
| À remplir (gris clair) | Il manque des taux |
| Copie modifiée ou Illisible (rouge) | Un fichier a été touché en dehors du programme |

Sur la page : « Valable dès » choisit la série de taux, « + Taux changé dès… » en ajoute une, « Retirer » l'enlève ; les totaux se calculent seuls.
La LPP n'a pas de « Valable dès » : la page montre l'année, une ligne par employé, puis ses douze mois ([vue_lpp](vue_lpp.md)). Son badge compte les mois verrouillés. Le badge est
celui de tous les onglets ([bandeau_verification](bandeau_verification.md)).

## Ce qu'il lit

Les taux et les PDF ([assurances](assurances.md)) et, pour la première proposition, la dernière lecture du classeur de paie, sinon les noms de la fiche de salaires.

## Ce qu'il écrit

Rien lui-même : l'enregistrement passe par [assurances](assurances.md), la vérification par le bandeau.

## Ce qui casse si on le change

- Une case verte suit la chaîne : si les taux du fichier changent après la vérification, elle passe à « À revoir ».
- **Seul ce qui est enregistré peut être vérifié** : tant qu'une case a changé, le bouton « Vérifier » reste éteint.
- **Une proposition n'est pas une saisie** (`saisie_en_attente`) : tant que V n'a rien écrit, les taux repris du classeur de paie se quittent sans question (retour, autre année, croix de la fenêtre) et ne font pas attendre Claude.
- **`modifier`** écrit ce que V a demandé à Claude ([saisie_assurance](saisie_assurance.md)), enregistre comme le bouton, puis entoure de bleu les cases changées. Une case ou un PDF refusé : rien n'est enregistré.
- **`_placer_boutons`** met « Enregistrer » sur la ligne du titre pour la LPP : en bas, il cachait les derniers mois.
- **Une actualisation ne doit pas effacer la saisie** : la fenêtre se relit souvent, les cases modifiées sont gardées.
- Une page vérifiée montre sa copie, pas le fichier. Un fichier illisible bloque la saisie pour ne pas être écrasé.
- Vérifier ou révoquer une page recalcule tout de suite les étapes de [onglet_salaires](onglet_salaires.md).
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.
- **Retour à la souris** : `lieu` dit ce qui est affiché et `aller` y retourne ([navigation](navigation.md)). `laisser` pose la question avant de quitter des cases pas enregistrées : l'enlever ferait perdre la saisie. La croix de la fenêtre pose la même question.
- **Année choisie** : sa colonne est en bleu, et une assurance ouverte passe à cette année ([annee_choisie](annee_choisie.md)), sauf si sa saisie n'est pas enregistrée.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_assurances.py` (509 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [apercu_pdf](apercu_pdf.md), [assurances](assurances.md), [bandeau_verification](bandeau_verification.md), [chaine](chaine.md), [installation](installation.md), [lpp](lpp.md), [onglet_etapes](onglet_etapes.md), [saisie_assurance](saisie_assurance.md), [salaires.fiche](salaires/fiche.md), [salaires.lectures](salaires/lectures.md), [telecommande](telecommande.md), [verification](verification.md), [vue_lpp](vue_lpp.md)
- **Utilisé par :** [onglet_salaires](onglet_salaires.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `PasEnregistre` : Les cases à l'écran ne sont pas celles du fichier.
- `OngletAssurances`
- `construire`
<!-- fin-auto -->
