# pilote

## À quoi il sert

Fait dans la fenêtre ce que V a demandé à Claude ([telecommande](telecommande.md)), par les mêmes fonctions que les boutons. Une bande bleue au-dessus de la page dit ce qui vient de changer, avec la valeur d'avant, « Annuler », « Tout ce que Claude a fait » et « ◀ Revenir à ma page ».

- Une saisie pas enregistrée, une petite fenêtre ouverte ou un traitement en cours : Claude attend, la bande est orange et le dit. Après dix minutes, la demande est abandonnée.
- Un cadenas : la bande pose la question et V clique sur « Verrouiller » ou « Déverrouiller ». Sans ce clic, rien ne bouge. « Non », une autre page ou dix minutes sans réponse annulent la question.
- `Liste` montre toutes les traces, la plus récente en haut, avec « Annuler » pour celles qui peuvent l'être.

## Ce qu'il lit

Les demandes ([telecommande](telecommande.md)), l'état de la fenêtre ([navigation](navigation.md), [vue_chaine](vue_chaine.md)) et celui du badge de la page.

## Ce qu'il écrit

Rien directement. Les données passent par [onglet_employes](onglet_employes.md) et [employes](employes.md), [banques.travail](banques/travail.md) et [banques.depot](banques/depot.md), [onglet_assurances](onglet_assurances.md) et [assurances](assurances.md), les cadenas par [bandeau_verification](bandeau_verification.md), les réponses et la trace par [telecommande](telecommande.md).

## Ce qui casse si on le change

- **Le cadenas** : `_valider` n'est appelé que par le bouton de la bande. L'appeler depuis une demande verrouillerait sans V, et le vert ne voudrait plus dire « vérifié par V ».
- **Le bouton de la page** répond aussi à la question : si V verrouille ou ouvre depuis la page pendant qu'elle attend, elle se ferme avec la réponse « par V ».
- **Impôt à la source** : une demande sans mois est refusée, sinon elle verrouillerait l'année entière avec le mois en cours. Verrouiller prend aussi les mois ouverts d'avant.
- **Relevé bancaire** : la question vaut pour un compte et un mois. Verrouiller prend aussi les mois ouverts d'avant, comme le bouton ; déverrouiller n'ouvre qu'un mois. Choisir un autre mois annule la question.
- **Les pages de Salaires** qu'une demande peut ouvrir sur un employé sont dans `DETAILS`, avec le nom de leur contrat : « salaires/paye » pour 4. Fiches et payé.
- **Un refus** est noté dans la trace de la télécommande, jamais dans l'historique des vérifications.
- **`empeche`** protège la saisie de V : une nouvelle page avec des cases doit y être ajoutée, sinon Claude peut changer de page pendant que V écrit.
- **Annuler** : la trace garde le genre de la demande (employé, banque, assurance). Une trace de la 0.33 n'en a pas : c'est un employé. Un relevé ajouté ne s'annule pas.
- **Une étiquette** s'écrit dans la note de la ligne ([banques.etiquettes](banques/etiquettes.md)), jamais dans un fichier à part. Elle est comparée au texte affiché, et le reste de la note est gardé.
- **La réponse dit ce qui est affiché**, lu sur la fenêtre après coup. Répéter la demande ferait dire à Claude que c'est fait sans le savoir.
- **La trace est écrite avant la réponse**. Si OneDrive refuse, les deux sont réécrites à la seconde suivante.
- La fenêtre passe devant les autres sans prendre le clavier : V peut continuer d'écrire ailleurs.
- **Nouvel onglet** : sa sous-page va dans `DETAILS`, et son badge est retrouvé par le nom donné dans son contrat. Le cadenas d'Année comptable ne passe pas encore par ici (`SANS_BANDEAU`).
- Tout tourne dans la fenêtre elle-même, pas à côté : une demande lente la bloquerait.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/pilote.py` (747 lignes)
- **Dépend de :** [affichage](affichage.md), [annee_choisie](annee_choisie.md), [assurances](assurances.md), [bandeau_verification](bandeau_verification.md), [banques.copie](banques/copie.md), [banques.depot](banques/depot.md), [banques.etiquettes](banques/etiquettes.md), [banques.officiel](banques/officiel.md), [banques.par_employe](banques/par_employe.md), [banques.releve](banques/releve.md), [banques.travail](banques/travail.md), [changements](changements.md), [config](config.md), [contrats](contrats.md), [employes](employes.md), [impot_source](impot_source.md), [navigation](navigation.md), [onglet_banques](onglet_banques.md), [onglet_etapes](onglet_etapes.md), [onglet_impot_source](onglet_impot_source.md), [presence](presence.md), [tableaux](tableaux.md), [telecommande](telecommande.md), [verification](verification.md), [vue_chaine](vue_chaine.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Cadenas` : Le bouton du cadenas de ce qui est affiché : celui de la page, ou celui d'un mois du relevé bancaire.
- `Pilote`
- `textes` : Tout ce qui se lit à l'écran, de haut en bas dans l'ordre de construction. Les petites fenêtres ne sont pas lues.
- `Liste` : « Tout ce que Claude a fait », la plus récente en haut.
<!-- fin-auto -->
