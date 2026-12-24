# employes

## À quoi il sert

Garde ce que dit le contrat de chaque employé, et en tire ce que la société doit lui payer chaque mois. C'est de là que partent les salaires dans la chaîne.

Pour un employé et une année, il donne : les contrats et leurs modifications, les périodes soumises à l'impôt à la source, l'état civil, les enfants et leur
allocation, les primes, puis douze mois de montants et l'état de chaque mois :

- **pas dans la société** : aucun contrat ce mois-là ;
- **complet** : a travaillé tout ce qui était prévu ;
- **changement** : nouveau contrat, nouveau salaire, nouveau taux, arrivée ou départ en cours de mois ;
- **à venir** : le mois n'a pas encore commencé.

Le calcul d'un mois : salaire annuel à 100 % × taux d'activité ÷ 12, arrondi aux 5 centimes. Un mois incomplet compte les jours civils du contrat sur les jours du
mois. L'allocation d'un enfant est payée entière dès que l'employé a un contrat dans le mois. Une prime est à son mois.

Un seul fichier par employé porte toutes les années : une nouvelle année reprend donc d'elle-même ce qui court encore, il ne reste qu'à la vérifier. Un nouveau
contrat ferme le précédent la veille.

## Ce qu'il lit

`entrees/13_employes/EMPLOYE.json` et les PDF de `entrees/13_employes/documents` (forme dans [donnees.md](../donnees.md)), et l'historique des
[vérifications](verification.md).

## Ce qu'il écrit

Les mêmes fichiers, quand tu enregistres dans la fenêtre. Un employé retiré va dans `entrees/13_employes/retires`, rien n'est effacé.
`sorties/verifications/…` : une copie vérifiée, rouverte en Excel depuis le journal de la page.

## Ce qui casse si on le change

- **Une année vérifiée ne change jamais** : un enregistrement qui modifierait une autre année déjà vérifiée est refusé en entier, avec le nom de l'année.
- **Une fin au 31 décembre n'est pas montrée** sur la page de l'année : sinon un nouveau contrat au 1er janvier changerait l'année précédente déjà vérifiée.
- **`verifiees`** est la seule fonction à utiliser pour calculer un salaire. `dus` montre aussi des données pas encore vérifiées : il ne sert qu'à comparer.
- **La clé d'un employé** ignore les accents, les majuscules et « (inactif) ». C'est elle qui retrouve la même personne dans le tableau de l'impôt : un nom écrit
  dans un autre ordre donnerait deux personnes.
- **La règle du mois incomplet** (jours civils) et l'arrondi doivent être ceux de la paie : les changer ferait apparaître des écarts partout.
- L'arrondi vient de [config](config.md) ; aucun montant d'allocation n'est écrit dans le code, il est saisi avec l'enfant.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/employes.py` (410 lignes)
- **Dépend de :** [config](config.md), [copies](copies.md), [nuage](nuage.md), [verification](verification.md)
- **Utilisé par :** [chaine](chaine.md), [impot_source](impot_source.md), [onglet_bruts](onglet_bruts.md), [onglet_employes](onglet_employes.md), [salaires.bruts](salaires/bruts.md), [salaires.calcul](salaires/calcul.md), [salaires.paiements](salaires/paiements.md)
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
