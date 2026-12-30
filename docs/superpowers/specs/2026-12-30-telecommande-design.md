# La télécommande de Reconsigliere : conception

30.12.2026, sur la version 0.32.0. Acceptée par V le 30.12.2026, avec sa règle du cadenas. Image : `maquette-telecommande.png` dans les fichiers du projet.

## Ce que V demande

V écrit une demande dans la discussion. Claude la fait tout de suite dans le programme ouvert, devant V, sans prendre la souris, l'écran ni le PC. Toutes les fonctions du programme sont concernées. Le nom de l'employé est en haut, à côté de l'année.

## Ce que V voit

- La page concernée s'ouvre, la case change et reste entourée de bleu. Une bande dit la valeur d'avant et la nouvelle, avec « Annuler » et « Tout ce que Claude a fait ».
- Si V a une saisie pas enregistrée ou une petite fenêtre ouverte, Claude attend et la bande le dit. Rien n'est perdu ni remplacé. Après 10 minutes, la demande est abandonnée et Claude le dit.
- Page verrouillée : la modification est refusée, rien ne change, et Claude dit quelle page déverrouiller.

## Ce que Claude pourra faire, onglet par onglet

| Onglet | Fonctions |
|---|---|
| Partout | Ouvrir une page, un employé, un compte, une année, la chaîne. Lire ce qui est affiché. Ouvrir un Excel ou un PDF à l'écran. |
| Réconciliation | Lancer la réconciliation, ouvrir les résultats |
| Banques | Ajouter un relevé, corriger une ligne de Travail (libellé, partenaire, catégorie, employé, mois, note), annuler un changement, refaire le relevé, exporter |
| Documents | Importer, choisir le type d'un document, ouvrir la source ou le classeur |
| Données de l'employé | Nouvel employé, contrats, contrat d'un mois, impôt à la source, état civil, enfants, primes, PDF, enregistrer, retirer l'employé |
| Contrôle canton | Ouvrir un employé et ses mois différents |
| Salaires | Lire les documents, remplir les assurances (taux, taux changé dès, employés de la LPP, PDF), ouvrir le détail d'un chiffre, générer la fiche de la fiduciaire, exporter |
| Projets, Revenus, Brevets | Ajouter au journal, ouvrir le tableau de bord et les classeurs |
| Plan comptable, Partenaires, Année comptable | Construire l'année, demander une modification, écarts, appliquer des suggestions |
| Apprentissage | Annuler ou rétablir une règle, la reporter dans l'exercice |
| Cadenas (toutes les pages, mois de Banques, année comptable) | Verrouiller et déverrouiller après la validation de V, voir plus bas |

Un taux ou une donnée qui se modifie aujourd'hui dans un Excel (projets, revenus, brevets) reste dans cet Excel : le programme n'a pas de case pour ça.

**Pas par la télécommande** : changer le dossier de travail (elle se couperait elle-même) et la clé des réglages IA (un secret ne passe pas par un fichier).

## Le cadenas

Règle de V (30.12.2026) : « Je peux verrouiller, moi. Mais si je te demande explicitement (tu dois me demander et je dois valider), alors tu peux aussi verrouiller. »

- V verrouille à la main, comme avant.
- Ou V le demande dans la discussion pour une page. Claude ouvre cette page, et le programme pose la question dans la bande. V clique sur « Verrouiller » : c'est sa validation, et le programme verrouille. « Non », ou aller sur une autre page, annule la demande.
- Même règle pour déverrouiller. V n'a parlé que de verrouiller.
- Sans ce clic, rien ne se verrouille : vert veut toujours dire « vérifié par V ». Les contrôles d'avant un verrou restent les mêmes.

## Les mêmes contrôles que la main de V

La télécommande appelle les fonctions des boutons, pas les fichiers. Une date fausse, un taux de 150 % ou une page verrouillée sont refusés avec le même message, envoyé à Claude au lieu d'une petite fenêtre. Une demande est faite en entier ou pas du tout. Claude donne la valeur qu'il croit remplacer : si elle a changé entre-temps, c'est refusé.

## La trace

Chaque demande de modification ou de cadenas, même refusée, garde un fichier jamais modifié : la date, les mots de V, la page, la valeur d'avant, la nouvelle et le résultat. « Tout ce que Claude a fait » les montre. « Annuler » remet la valeur d'avant par les mêmes contrôles, et le note aussi. Si l'employé a encore changé depuis, l'annulation est refusée. Annulation possible pour les cases des employés, des assurances et de Banques. Pour un relevé ajouté, un document importé ou une année construite, la bande n'a pas de bouton « Annuler ». Un employé retiré reste gardé dans « retires », comme aujourd'hui.

## Comment ça passe

- Dossier `telecommande` dans le dossier de travail sur OneDrive, à côté de `entrees` et `sorties` : `demandes`, `reponses`, `journal`, et `fichiers` pour un PDF ou un relevé à ajouter.
- Une demande est un petit fichier qui nomme le PC visé. Le programme regarde chaque seconde, une demande à la fois, dans l'ordre. Une demande de plus de 2 minutes n'est pas commencée. Aucune n'est faite deux fois, même après une panne.
- La réponse contient ce que la fenêtre montre et la valeur **relue après l'enregistrement**. Sans réponse, Claude ne dit pas que c'est fait.
- Liste fermée de demandes. Aucune ne lance une commande sur le PC ni ne touche autre chose que Reconsigliere.
- Le programme doit être ouvert.

Limite : qui peut écrire dans ce dossier OneDrive peut envoyer une demande. Cette personne peut déjà modifier les fichiers eux-mêmes aujourd'hui.

## Façons de faire considérées

- **Fichiers dans le dossier de travail (retenu)** : marche avec l'accès au dossier, sans commande sur le PC.
- Un petit serveur dans le programme : plus rapide, mais il faut une session de commande sur le PC à chaque fois.
- Claude modifie directement les fichiers de données : contourne les contrôles et peut écraser la saisie de V.
- Souris et écran : refusé par V.

## À mesurer sur le PC, avant tout le reste

- L'accès au dossier OneDrive n'est pas ouvert d'avance dans chaque fil (contrôlé dans ce fil le 30.12.2026) : V peut devoir l'autoriser une fois par fil. Pour l'éviter, un seul fil tient la télécommande et les autres lui passent les demandes.
- Le temps entre la demande et l'écran : 1 à 2 secondes attendues dans le programme, plus le temps de Claude pour lire la demande et écrire. Mesuré sous Windows le 30.12.2026 : 1,2 à 2,1 secondes du dépôt à l'écran.

## Contrats et chaîne

Aucun contrat d'onglet ne change : les chiffres entrent par les mêmes pages. Confirmé le 30.12.2026 par `python outils/contrats.py --changements`.

## Livraisons

1. Le nom en haut, le passage demande et réponse, afficher et lire toutes les pages, Données de l'employé, la trace et « Annuler », le cadenas. Essai avec V sur son PC.
2. Banques (corriger une ligne de Travail, ajouter un relevé) et Assurances (taux, séries, employés de la LPP, PDF), avec « Annuler » sauf pour un relevé.
3. Le reste du tableau.
