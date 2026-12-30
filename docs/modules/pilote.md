# pilote

## À quoi il sert

Fait dans la fenêtre ce que V a demandé à Claude ([telecommande](telecommande.md)), par les mêmes fonctions que les boutons. Une bande bleue au-dessus de la page dit ce qui vient de changer, avec la valeur d'avant, « Annuler », « Tout ce que Claude a fait » et « ◀ Revenir à ma page ».

- Une saisie pas enregistrée, une petite fenêtre ouverte ou un traitement en cours : Claude attend, la bande est orange et le dit. Après dix minutes, la demande est abandonnée.
- Verrouiller : V l'ordonne dans la discussion, Claude le fait tout de suite, sans clic. La bande et l'historique disent « par Claude, sur ordre de V », avec la phrase et sa date.
- Déverrouiller : la bande pose la question et V clique. Sans ce clic, rien ne bouge. « Non », une autre page ou dix minutes sans réponse annulent la question.
- Les traitements, les fichiers à ouvrir, le journal de la société, l'année comptable et les règles apprises sont dans [pilote_actions](pilote_actions.md).
- `Liste` montre toutes les traces, la plus récente en haut, avec « Annuler » pour celles qui peuvent l'être.

## Ce qu'il lit

Les demandes ([telecommande](telecommande.md)), l'état de la fenêtre ([navigation](navigation.md), [vue_chaine](vue_chaine.md)) et celui du badge de la page.

## Ce qu'il écrit

Rien directement. Les données passent par [onglet_employes](onglet_employes.md) et [employes](employes.md), [banques.travail](banques/travail.md) et [banques.depot](banques/depot.md), [onglet_assurances](onglet_assurances.md) et [assurances](assurances.md), les cadenas par [bandeau_verification](bandeau_verification.md), les réponses et la trace par [telecommande](telecommande.md).

## Ce qui casse si on le change

- **Le cadenas** : `_verrouiller` agit toujours dans `verification.sur_ordre`. Sans cela, un verrou de Claude se lirait comme un clic de V. `_valider`, qui déverrouille, n'est appelé que par le bouton de la bande.
- **Le bouton de la page** répond aussi à la question : si V ouvre le cadenas depuis la page pendant qu'elle attend, elle se ferme avec la réponse « par V ».
- **Impôt à la source** : une demande sans mois est refusée, sinon elle verrouillerait l'année entière avec le mois en cours. Verrouiller prend aussi les mois ouverts d'avant.
- **Relevé bancaire** : la demande vaut pour un compte et un mois. Verrouiller prend aussi les mois ouverts d'avant, comme le bouton ; déverrouiller n'ouvre qu'un mois. Choisir un autre mois annule la question.
- **LPP** : `employe` ouvre ses douze mois, et un cadenas demande aussi `mois`. Sans cette règle, une demande sur un employé verrouillerait toute l'année.
- **Les pages de Salaires** qu'une demande peut ouvrir sur un employé sont dans `DETAILS`, avec le nom de leur contrat : « salaires/paye » pour 4. Fiches et payé.
- **Un refus** est noté dans la trace de la télécommande, jamais dans l'historique des vérifications.
- **`empeche`** protège la saisie de V : une nouvelle page avec des cases doit y être ajoutée, sinon Claude peut changer de page pendant que V écrit.
- **Annuler** : la trace garde le genre de la demande (employé, banque, assurance). Une trace de la 0.33 n'en a pas : c'est un employé. Un relevé ajouté ne s'annule pas.
- **Une étiquette** s'écrit dans la note de la ligne ([banques.etiquettes](banques/etiquettes.md)), jamais dans un fichier à part. Elle est comparée au texte affiché, et le reste de la note est gardé.
- **Une note** ([notes](notes.md)) s'écrit aussi sur une page verrouillée, car elle n'en change rien. Elle est écrite d'abord ; la page où elle se voit s'ouvre ensuite. « Annuler » remet son texte d'avant.
- **La réponse dit ce qui est affiché**, lu sur la fenêtre après coup. Répéter la demande ferait dire à Claude que c'est fait sans le savoir.
- **La trace est écrite avant la réponse**. Si OneDrive refuse, les deux sont réécrites à la seconde suivante.
- La fenêtre passe devant les autres sans prendre le clavier : V peut continuer d'écrire ailleurs.
- **Nouvel onglet** : sa sous-page va dans `DETAILS`, et son badge est retrouvé par le nom donné dans son contrat.
- **Année comptable** a son propre verrou. La réponse donne le nombre de changements et d'écarts, et le verrou ouvre aussi l'année suivante, comme le bouton.
- Tout tourne dans la fenêtre elle-même, pas à côté : une demande lente la bloquerait. La réconciliation et l'import tournent à côté ([pilote_actions](pilote_actions.md)).

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/pilote.py` (894 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [assurances](assurances.md), [bandeau_verification](bandeau_verification.md), [banques.copie](banques/copie.md), [banques.depot](banques/depot.md), [banques.etiquettes](banques/etiquettes.md), [banques.officiel](banques/officiel.md), [banques.par_employe](banques/par_employe.md), [banques.releve](banques/releve.md), [banques.travail](banques/travail.md), [changements](changements.md), [config](config.md), [contrats](contrats.md), [employes](employes.md), [exercices](exercices.md), [impot_source](impot_source.md), [lpp](lpp.md), [navigation](navigation.md), [notes](notes.md), [onglet_banques](onglet_banques.md), [onglet_etapes](onglet_etapes.md), [onglet_impot_source](onglet_impot_source.md), [pilote_actions](pilote_actions.md), [presence](presence.md), [tableaux](tableaux.md), [telecommande](telecommande.md), [verification](verification.md), [vue_chaine](vue_chaine.md), [vue_notes](vue_notes.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Cadenas` : Le bouton du cadenas de ce qui est affiché : celui de la page, ou celui d'un mois du relevé bancaire.
- `Pilote`
- `textes` : Tout ce qui se lit à l'écran, de haut en bas dans l'ordre de construction. Les petites fenêtres ne sont pas lues.
- `Liste` : « Tout ce que Claude a fait », la plus récente en haut.
<!-- fin-auto -->
