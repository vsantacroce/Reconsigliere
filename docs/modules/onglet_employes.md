# onglet_employes

## À quoi il sert

L'onglet « Données de l'employé », le seul endroit où les contrats se saisissent. D'abord la liste : une ligne par employé qui a un contrat dans l'année, douze petits carrés pour l'année choisie, un bouton **+** et l'état de la page
(cadenas ouvert ou fermé, vérifiée ou non). Un mois complet est bleu, puis vert quand tu as vérifié la page. Un clic sur un nom ou un carré ouvre sa page pour cette année.

La page montre à gauche les douze mois : un menu avec le contrat en vigueur, puis ce qu'il donne (taux, vacances, salaire annuel, début, fin, salaire du mois) et le
total de l'année. Un mois en orange suit un contrat que tu as choisi. En dessous, les autres cases à remplir, chaque partie avec son **+** (impôt à la source, état civil,
enfants, primes). À droite, les contrats de l'année et le PDF : un clic sur un mois montre son contrat. Les chiffres suivent les cases pendant la saisie ; rien n'est
gardé avant « Enregistrer ». Un ancien employé revient par « + Nouvel employé… », en écrivant son nom. En bas ce qui est à payer chaque mois et la liste des changements de l'année. Le badge « Vérifié » est en haut.

## Ce qu'il lit

Les données préparées par [employes](employes.md). Si la page est vérifiée, il montre la copie gardée par la vérification.

## Ce qu'il écrit

Rien lui-même : « Enregistrer », le choix d'un PDF et « Retirer l'employé… » passent par [employes](employes.md), le badge par
[bandeau_verification](bandeau_verification.md).

## Ce qui casse si on le change

- **On ne vérifie que ce qui est enregistré** : le bouton du badge est gris tant que les cases sont différentes du fichier, et dit à côté ce qu'il attend.
- **La saisie n'est jamais perdue en silence** : changer d'année ou revenir à la liste demande confirmation ; une date fausse laisse les cases comme elles sont.
- **`modifier`** écrit dans les cases ce que V a demandé à Claude ([pilote](pilote.md)), enregistre comme le bouton, puis entoure de bleu ce qui a changé et le fait défiler à l'écran. Une case refusée : rien n'est enregistré et la page reste comme avant.
- **Une ligne laissée vide n'est pas enregistrée** et ne bloque rien. Pour un contrat, le salaire, le taux et les vacances repris par « + » ne comptent pas comme écrits.
  Une ligne vide choisie dans le menu d'un mois, ou remplie à moitié, est refusée.
- **Les lignes des années suivantes sont montrées aussi**, avec « compte dès 2027 » (contrats : « Contrats de 2026 et après »). Retirer une telle ligne l'enlève de toutes
  les années. Une ligne finie avant l'année est enregistrée, mais se voit sur son année ; la page le dit.
- **La page ne défile pas toute seule** quand une ligne est ajoutée ou retirée. Avant la 0.28.2 elle remontait, et la première ligne semblait supprimée avec la deuxième.
- **Un choix égal au contrat normal du mois n'est pas gardé** : le mois continue ainsi de suivre le mois d'avant.
- **Les douze mois tiennent dans une fenêtre de 1440 × 800** (à 100 %), aussi avec la bande de Claude. C'est pour cela que le badge est sur la ligne du haut, et que les boutons, l'état et les changements partagent une seule ligne : agrandir les lignes ou les titres du tableau oblige à le faire défiler. La ligne « Année » reste visible en bas ([tableaux](tableaux.md)).
- Quand le mois change, les chiffres s'affichent d'abord ; un PDF déjà montré n'est pas relu.
- **La molette de la souris ne change aucun menu** : elle fait défiler la page. Sans cela, un contrat changerait sans que tu le voies.
- **La fin d'un contrat qui dépasse l'année** (31 décembre ou plus tard) n'est pas dans la copie vérifiée. La colonne « Fin » et la case la lisent dans le fichier :
  sans cela, elles diraient « sans fin » ou resteraient vides. Aucun montant n'en dépend.
- Une page vérifiée ou un fichier illisible bloque les cases.
- Les couleurs des carrés suivent les états donnés par [employes](employes.md) : un nouvel état doit recevoir sa couleur et sa légende. Le vert vient de la chaîne ([bandeau_verification](bandeau_verification.md)).
- `ouvrir(employé, année)` est aussi appelé par [onglet_impot_source](onglet_impot_source.md) et [onglet_bruts](onglet_bruts.md), et `choix` par [vue_chaine](vue_chaine.md).
- La taille des carrés et du texte suit Ctrl + molette ([tableaux](tableaux.md)).
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.
- **Retour à la souris** : `lieu` dit ce qui est affiché et `aller` y retourne ([navigation](navigation.md)). `laisser` pose la question avant de quitter des cases pas enregistrées : l'enlever ferait perdre la saisie. La croix de la fenêtre pose la même question.
- **Année** : celle du haut ([annee_choisie](annee_choisie.md)). Une saisie pas enregistrée garde la page et son année.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_employes.py` (751 lignes)
- **Dépend de :** [affichage](affichage.md), [apercu_pdf](apercu_pdf.md), [bandeau_verification](bandeau_verification.md), [cadenas](cadenas.md), [chaine](chaine.md), [employes](employes.md), [installation](installation.md), [onglet_etapes](onglet_etapes.md), [saisie_employe](saisie_employe.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `PasEnregistre` : Les cases à l'écran ne sont pas celles du fichier.
- `carre` : Un petit carré de couleur.
- `OngletEmployes`
- `construire`
<!-- fin-auto -->
