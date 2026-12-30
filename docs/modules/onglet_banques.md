# onglet_banques

## À quoi il sert

Affiche l'onglet Banques. « Tous les comptes » montre une ligne par compte : soldes, entrées, sorties, contrôle, jusqu'à quel mois le relevé est verrouillé, lignes à compléter. Un clic ouvre le compte, avec trois pages :

- **Relevé bancaire** : une ligne par mois ([banques.releve](banques/releve.md)) et, dessous, les écritures du mois choisi, avec les libellés de la banque. « Verrouiller jusqu'à novembre » verrouille d'un clic le mois choisi et les mois ouverts d'avant. « Déverrouiller » rouvre le mois choisi.
- **Travail** : la liste avec libellé corrigé, partenaire, catégorie, employé et note. On peut filtrer par état et chercher un nom, un montant ou un numéro. Les versements aux employés ont un fond vert, les autres lignes d'un mois pas encore verrouillé un fond orange.
- **Par employé**, dans Travail : à gauche les employés avec le nombre et le total des versements, à droite tous les versements de la personne choisie, avec leurs étiquettes ([banques.etiquettes](banques/etiquettes.md)), leur nature et l'origine du nom. Le nom et le total de chaque employé se lisent en entier ([banques.par_employe](banques/par_employe.md)). Cette vue réunit tous les comptes de l'année, donc sans le badge, qui vaut pour un seul compte.
- **Les filtres** de Travail sont à côté des boutons « Toutes les écritures » et « Par employé » si la fenêtre est assez large, sinon dessous. Le tableau gagne ainsi une rangée.
- **La colonne « Employé »** de Travail montre aussi le nom lu dans la sous-catégorie ou chez la banque. Ce nom n'est pas écrit dans le journal.
- **Les deux tableaux de « Relevé bancaire »** se partagent la hauteur. Les douze mois passent d'abord : à 200 % avec des tableaux à 130 %, ils se voient tous en plein écran. Dans une fenêtre plus petite, la liste commence à janvier et les écritures du mois gardent quelques lignes. Un essai le vérifie aux tailles du PC de V.
- **Les colonnes de « Relevé bancaire »** tiennent dans la fenêtre à sa taille d'ouverture. Dans « Tous les comptes », « Verrouillé jusqu'à » est la deuxième colonne, pour se voir sans défiler.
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
- **`partager`** : sous la bande de Claude, les écritures du mois gardent cinq lignes entières et ce sont les mois qui défilent. Sans la bande, les douze mois passent d'abord. Le détail de l'écriture choisie tient sur une ligne pour la même raison.
- **`choisir_employe`** sert à la télécommande : elle ouvre « Par employé » sur une personne. Son nom s'écrit en haut, à côté de l'année (`employe_montre`).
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

- **Fichier :** `src/reconsigliere/onglet_banques.py` (882 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [bandeau_verification](bandeau_verification.md), [banques.copie](banques/copie.md), [banques.depot](banques/depot.md), [banques.etiquettes](banques/etiquettes.md), [banques.journal](banques/journal.md), [banques.lecteurs](banques/lecteurs.md), [banques.officiel](banques/officiel.md), [banques.par_employe](banques/par_employe.md), [banques.releve](banques/releve.md), [banques.travail](banques/travail.md), [cadenas](cadenas.md), [chaine](chaine.md), [config](config.md), [onglet_etapes](onglet_etapes.md), [salaires.fiche](salaires/fiche.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [fenetre](fenetre.md), [pilote](pilote.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `OngletBanques`
- `construire`
<!-- fin-auto -->
