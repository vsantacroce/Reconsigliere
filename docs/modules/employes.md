# employes

## À quoi il sert

Garde ce que dit le contrat de chaque employé, et en tire ce que la société doit lui payer chaque mois. C'est de là que partent les salaires dans la chaîne.

Pour un employé et une année, il donne : les contrats et leurs modifications, les périodes soumises à l'impôt à la source, l'état civil, les enfants et leur
allocation, les primes, le contrat en vigueur de chaque mois, puis douze mois de montants et l'état de chaque mois :

- **pas dans la société** : aucun contrat ce mois-là ;
- **complet** : a travaillé tout ce qui était prévu ;
- **changement** : nouveau contrat, nouveau salaire, nouveau taux, arrivée ou départ en cours de mois ;
- **à venir** : le mois n'a pas encore commencé.

Le calcul d'un mois : salaire annuel à 100 % × taux d'activité ÷ 12, arrondi aux 5 centimes. Un mois incomplet compte les jours civils du contrat sur les jours du
mois. L'allocation d'un enfant est payée entière dès que l'employé a un contrat dans le mois. Une prime est à son mois.

Le contrat d'un mois suit les dates des contrats. Si tu en choisis un autre, il vaut aussi pour les mois suivants, d'une année à l'autre, jusqu'au prochain contrat
ou jusqu'au départ. Il compte alors seul, pour tous les jours sous contrat du mois (le mois entier s'il n'y en a aucun). Chaque mois donne : salaire annuel, taux, début,
fin et jours de vacances. Vacances : semaines par an du contrat × 5 jours × taux ÷ 12, au prorata des jours ; aucun chiffre si la case du contrat est vide. Le total de l'année
est arrondi une seule fois, pas mois par mois.

Un seul fichier par employé porte toutes les années : une nouvelle année reprend donc d'elle-même ce qui court encore, il ne reste qu'à la vérifier. Un nouveau
contrat ferme le précédent la veille.

## Ce qu'il lit

`entrees/13_employes/EMPLOYE.json` et les PDF de `entrees/13_employes/documents` (forme dans [donnees.md](../donnees.md)), et l'historique des
[vérifications](verification.md).

Les fichiers sont lus par `nuage.lire_texte` : un fichier inchangé n'est pas ouvert deux fois.

## Ce qu'il écrit

Les mêmes fichiers, quand tu enregistres dans la fenêtre. Un employé retiré va dans `entrees/13_employes/retires`, rien n'est effacé.
`sorties/verifications/…` : une copie vérifiée, rouverte en Excel depuis le journal de la page.

## Ce qui casse si on le change

- **Une année vérifiée ne change jamais** : un enregistrement qui modifierait une autre année déjà vérifiée est refusé en entier, avec le nom de l'année.
- **La page d'une année remplace ses lignes et celles des années suivantes** (`lignes_de`) : passer seulement les lignes de l'année à `enregistrer` effacerait les suivantes.
  Les lignes finies avant l'année ne bougent jamais. `contenu` ne garde que l'année : une ligne de 2027 ne change ni les chiffres ni la copie vérifiée de 2026.
- **Une fin au 31 décembre ou plus tard n'entre pas dans le calcul ni dans la copie vérifiée** de l'année : sinon un nouveau contrat au 1er janvier changerait l'année précédente déjà vérifiée. L'onglet montre quand même la vraie date (`avec_les_fins`), et l'Excel dit « pas avant le 31.12 ».
- **`remettre`** annule une modification seulement si l'employé est encore tel qu'elle l'a laissé. La fiche redevient identique (`brute`), même si elle date d'avant la 0.26.0. Il suit la même règle pour les années vérifiées.
- **`verifiees`** est la seule fonction à utiliser pour calculer un salaire. `dus` montre aussi des données pas encore vérifiées : il ne sert qu'à comparer.
- **Le choix d'un mois** est gardé avec la date de début du contrat (`choix`). Un contrat encore choisi pour un mois ne peut pas être enlevé ; un fichier dont le
  choix ne correspond à aucun contrat est déclaré illisible.
- **`vigueur`** rend le contrat de chaque mois, aussi pour une page vérifiée avant la version 0.26.0, qui n'en a pas la liste.
- **La clé d'un employé** ignore les accents, les majuscules et « (inactif) ». C'est elle qui retrouve la même personne dans le tableau de l'impôt : un nom écrit
  dans un autre ordre donnerait deux personnes.
- **La règle du mois incomplet** (jours civils) et l'arrondi doivent être ceux de la paie : les changer ferait apparaître des écarts partout.
- L'arrondi et les jours de travail par semaine viennent de [config](config.md) ; aucun montant d'allocation n'est écrit dans le code, il est saisi avec l'enfant.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/employes.py` (548 lignes)
- **Dépend de :** [config](config.md), [copies](copies.md), [nuage](nuage.md), [verification](verification.md)
- **Utilisé par :** [chaine](chaine.md), [impot_source](impot_source.md), [lpp](lpp.md), [onglet_bruts](onglet_bruts.md), [onglet_controle](onglet_controle.md), [onglet_employes](onglet_employes.md), [onglet_salaires](onglet_salaires.md), [pilote](pilote.md), [pilote_actions](pilote_actions.md), [saisie_employe](saisie_employe.md), [salaires.bruts](salaires/bruts.md), [salaires.calcul](salaires/calcul.md), [salaires.fiches_odoo](salaires/fiches_odoo.md), [salaires.paiements](salaires/paiements.md), [vue_notes](vue_notes.md)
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
- `lire` : {nom, contrats, impot, etat_civil, enfants, primes, choix} : toutes les années. Les dates sont écrites AAAA-MM-JJ.
- `brute` : La fiche telle qu'elle est écrite dans le fichier, pour la remettre à l'identique.
- `creer` : Ajoute un employé sans contrat. Rend sa clé.
- `retirer` : Sort l'employé de la liste ; son fichier est gardé dans « retires ». Refusé si une de ses années est vérifiée.
- `choix_de` : {« 3 » : début du contrat choisi pour mars} : les choix faits dans l'année, sans ceux qui en découlent.
- `commence_apres` : La ligne ne compte que pour une année suivante.
- `lignes_de` : Ce que l'on modifie sur la page de l'année, avec les vraies dates de fin : les lignes de l'année, puis celles des années suivantes.
- `present` : L'employé a un contrat dans l'année.
- `avec_les_fins` : Les contrats d'une page vérifiée, avec la fin écrite dans le fichier quand la page n'en a pas (31 décembre ou plus tard).
- `vacances_de_l_annee` : Les jours de vacances de l'année, arrondis une seule fois : additionner des mois arrondis donnerait 20.04 au lieu de 20.
- `vigueur` : Le contrat de chaque mois d'une page. Une page vérifiée avant la version 0.26.0 n'en a pas la liste : elle suit les dates.
- `en_vigueur` : Le texte d'un mois pour `champ` : « 80 », ou « 80 → 100 » quand deux contrats se partagent le mois.
- `contenu` : La page d'un employé pour une année, ou None s'il n'a pas de contrat cette année-là. Une fin au 31 décembre
- `carres` : L'état de chacun des douze mois.
- `en_texte` : Une valeur du fichier telle qu'elle s'écrit dans une case.
- `depuis_texte` : L'inverse : « 16.3.2026 » → « 2026-03-16 », « 96'000 » → 96000.0. Case vide → None si c'est permis.
- `essayer` : La page telle qu'elle serait après « Enregistrer », sans rien écrire.
- `enregistrer` : Remplace ce que montre la page de l'année ; le reste ne bouge pas. Refusé si une année vérifiée changerait, celle-ci ou une autre.
- `remettre` : Annule une modification : remet `avant` (voir `brute`), seulement si l'employé est encore tel que la modification l'a laissé (`apres`).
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
