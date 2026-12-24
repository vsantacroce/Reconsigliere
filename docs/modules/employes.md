# employes

## À quoi il sert

_À compléter._

## Ce qu'il lit

_À compléter._

## Ce qu'il écrit

_À compléter._

## Ce qui casse si on le change

_À compléter._

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/employes.py` (410 lignes)
- **Dépend de :** [config](config.md), [copies](copies.md), [nuage](nuage.md), [verification](verification.md)
- **Utilisé par :** [chaine](chaine.md), [impot_source](impot_source.md), [onglet_employes](onglet_employes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `FormatInconnu` : Le fichier de l'employé ou le PDF n'est pas lisible.
- `SaisieInvalide` : Une case ne contient pas ce qui est attendu.
- `Colonne`
- `Section`
- `cle` : La même clé pour « Élodie Durand », « elodie durand » et « Élodie Durand (inactif) ».
- `page` : Le nom de la page dans l'historique des vérifications.
- `titre`
- `chemin`
- `liste` : Les clés de tous les employés.
- `lire` : {nom, contrats, impot, etat_civil, enfants, primes} : toutes les années. Les dates sont écrites AAAA-MM-JJ.
- `creer` : Ajoute un employé sans contrat. Rend sa clé.
- `retirer` : Sort l'employé de la liste ; son fichier est gardé dans « retires ». Refusé si une de ses années est vérifiée.
- `lignes_de` : Ce que l'on modifie sur la page de l'année, avec les vraies dates de fin.
- `contenu` : La page d'un employé pour une année, ou None s'il n'a pas de contrat cette année-là. Une fin au 31 décembre
- `carres` : L'état de chacun des douze mois.
- `en_texte` : Une valeur du fichier telle qu'elle s'écrit dans une case.
- `depuis_texte` : L'inverse : « 16.3.2026 » → « 2026-03-16 », « 96'000 » → 96000.0. Case vide → None si c'est permis.
- `enregistrer` : Remplace ce qui touche l'année ; le reste ne bouge pas. Refusé si une année vérifiée changerait, celle-ci ou une autre.
- `garder_pdf` : Copie le PDF dans le programme, sous son empreinte. Rend de quoi l'attacher à un contrat.
- `pdf` : (chemin du PDF, problème). Un PDF modifié en dehors du programme est signalé et n'est pas montré.
- `du_jour` : {employé : contenu actuel} de ceux qui ont un contrat cette année-là.
- `verifiees` : {employé : contenu vérifié} pour les copies intactes : les seules données qui servent à calculer un salaire.
- `dus` : La copie vérifiée de chaque employé, sinon ses données actuelles : de quoi comparer avant que tout soit vérifié.
- `annees` : De la première année d'un contrat à l'année en cours, avec les années vérifiées.
- `tableaux`
- `valeurs`
- `exporter`
<!-- fin-auto -->
