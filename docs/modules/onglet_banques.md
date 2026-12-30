# onglet_banques

## À quoi il sert

Affiche l'onglet Banques. En haut, une carte par compte : nom, solde, nombre de transactions. La carte choisie est en bleu, un clic en ouvre une autre.

« Tous les comptes » montre toutes les transactions de l'année, mois par mois, la plus récente en haut. Un mois verrouillé y montre sa copie. Un clic sur une transaction ouvre le relevé de son compte, à son mois. L'étape « 2. Travail » y montre « Soldes par compte » : soldes, entrées, sorties, contrôle, jusqu'à quel mois le relevé est verrouillé, lignes à compléter.

Les boutons sont dans l'ordre du travail et se voient dès l'ouverture. « Historique » attend qu'un compte soit choisi, car il y en a un par compte :

- **1. Relevé bancaire** : à gauche les mois ([banques.releve](banques/releve.md)), à droite les transactions du mois choisi, avec les libellés de la banque, une colonne pour les entrées et une pour les sorties. Les quatre totaux du mois sont au-dessus. « Verrouiller jusqu'à novembre » verrouille d'un clic le mois choisi et les mois ouverts d'avant. « Déverrouiller » rouvre le mois choisi.
- **2. Travail** : la liste avec libellé corrigé, partenaire, catégorie, employé et note. On peut filtrer par état et chercher un nom, un montant ou un numéro. Les versements aux employés ont un fond vert, les autres lignes d'un mois pas encore verrouillé un fond orange.
- **3. Par employé** : à gauche les employés avec le nombre et le total des versements, à droite tous les versements de la personne choisie, avec leurs étiquettes ([banques.etiquettes](banques/etiquettes.md)), leur nature et l'origine du nom. Le nom et le total de chaque employé se lisent en entier ([banques.par_employe](banques/par_employe.md)). Cette vue fait partie de Travail : même contrat, même case de la chaîne. Elle réunit tous les comptes de l'année, donc sans le badge, qui vaut pour un seul compte.
- **La colonne « Employé »** de Travail montre aussi le nom lu dans la sous-catégorie ou chez la banque. Ce nom n'est pas écrit dans le journal.
- **La liste des mois** montre toujours le mois et son état, et le nombre de transactions si la fenêtre est large. Les totaux de tous les mois se voient en la faisant défiler. Les transactions prennent le reste de la largeur. Un essai le vérifie aux tailles du PC de V.
- **Dans « Soldes par compte »**, « Verrouillé jusqu'à » est la deuxième colonne, pour se voir sans défiler.
- **Le mois proposé** par le bouton est le dernier mois complet, ou le mois choisi. Un mois pas terminé grise le bouton.
- **Le vert d'un mois** vient de son verrou, jamais du calcul : un mois complet mais ouvert est bleu.
- **Le fond vert** ne colore que le fond. Le texte vert et ✔ restent réservés à ce que tu as vérifié. Une correction qui vient d'arriver garde son fond jaune.
- **Historique** : les corrections.

La fenêtre ne sert pas à saisir : tu dictes tes corrections à Claude. Elle relit le dossier toutes les 3 secondes et surligne en jaune ce qui vient d'arriver. La seule action possible sur une correction est « Annuler ce changement ».

Le badge « Vérifié » ([bandeau_verification](bandeau_verification.md)) est au-dessus de Travail et d'Historique. Une page vérifiée montre sa copie et demande « Déverrouiller » avant toute correction ; « Tous les comptes » dit quelles pages sont vérifiées.

## Ce qu'il lit

Les mois via [banques.releve](banques/releve.md), les listes via [banques.copie](banques/copie.md), [banques.travail](banques/travail.md) et [banques.officiel](banques/officiel.md).

## Ce qu'il écrit

Rien lui-même : les boutons appellent `releve.verrouiller`, `verification.revoquer`, [banques.depot](banques/depot.md), [banques.copie](banques/copie.md), `officiel.refaire` et `travail.annuler`.

## Ce qui casse si on le change

- **`montrer_lignes`** sert à la télécommande : elle choisit la ligne corrigée ou demandée, dans Travail ou dans le relevé, et retire un filtre qui la cacherait. L'affichage des lignes ne change pas.
- **`_partager_largeur`** donne aux mois la place de leurs premières colonnes. Changer l'ordre des colonnes change ce qui se voit sans défiler.
- **`_cadre_voulu`** dit quelle page va avec l'étape et le compte choisis.
- **La barre des étapes** suit `v_page` et `v_vue` : « Par employé » est `v_page` = travail et `v_vue` = employes. Le retour à la souris et la télécommande passent par eux.
- **Les couleurs** : une entrée d'argent n'est pas en vert, car le texte vert veut dire « vérifié ».
- **`choisir_employe`** sert à la télécommande : elle ouvre « Par employé » sur une personne. Son nom s'écrit en haut, à côté de l'année (`employe_montre`), et change en même temps que la liste, même quand la ligne est choisie sans clic. Sinon le haut et la liste nommeraient deux personnes.
- **`choisir_mois`** sert à la télécommande ([pilote](pilote.md)) : elle montre le mois avant de poser la question du cadenas à V.
- Dans « Tous les comptes », la coche suit la chaîne : un compte dont les chiffres ont changé depuis sa vérification est « à revoir ».
- **Surveillance** : elle ne relit les listes que si un fichier a changé, et seulement quand l'onglet est affiché. Relire à chaque passage ralentirait la fenêtre. Dans « Par employé », elle suit les fichiers de tous les comptes.
- **Historique** : sur une page vérifiée, les listes viennent de la copie mais l'historique est celui du jour, pour que tu voies les corrections refusées.
- **Surlignage** : il dure jusqu'au changement de compte ou d'année.
- La ligne choisie et la position dans le tableau sont gardées quand une correction arrive.
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.
- **Retour à la souris** : `lieu` dit ce qui est affiché et `aller` y retourne ([navigation](navigation.md)). Le filtre et la recherche n'en font pas partie.
- **Année** : celle du haut ([annee_choisie](annee_choisie.md)). Un compte sans relevé pour cette année donne une page vide (`_afficher_vide`), jamais une autre année.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/onglet_banques.py` (1032 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [banques.copie](banques/copie.md), [banques.depot](banques/depot.md), [banques.etiquettes](banques/etiquettes.md), [banques.journal](banques/journal.md), [banques.lecteurs](banques/lecteurs.md), [banques.officiel](banques/officiel.md), [banques.par_employe](banques/par_employe.md), [banques.releve](banques/releve.md), [banques.travail](banques/travail.md), [cadenas](cadenas.md), [chaine](chaine.md), [config](config.md), [onglet_etapes](onglet_etapes.md), [salaires.fiche](salaires/fiche.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [fenetre](fenetre.md), [pilote](pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `OngletBanques`
- `construire`
<!-- fin-auto -->
