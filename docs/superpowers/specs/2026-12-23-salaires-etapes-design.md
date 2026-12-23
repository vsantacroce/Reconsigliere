# Onglet Salaires en cinq étapes : conception

Date : 23.12.2026. Statut : approuvé par V le 23.12.2026, livraison 1 en cours. Tous les chiffres et noms de ce document sont fictifs.

## Intention

V veut savoir, pour chaque employé, ce qu'il reste à payer ou à récupérer, et pouvoir suivre le chemin qui mène à ce résultat :
les employés et leurs assurances, ce que la banque a payé, ce que disent les fiches de paie Odoo, ce que donne le calcul, puis la
réconciliation. Chaque étape doit montrer son document. V a choisi de faire cet onglet avant l'onglet Banques.

## Buts

- Cinq étapes visibles dans l'onglet Salaires, pour l'année choisie.
- Un résultat par employé : à payer, à récupérer ou en ordre, avec la cause de l'écart.
- Le même résultat par organisme : AVS, LPP, LAA, impôt à la source.
- Chaque montant dit d'où il vient : fichier, onglet, date de lecture.
- Une correction dictée à Claude passe par Reconsigliere, s'y voit tout de suite et y laisse une trace.

## Non-buts

- Refaire le calcul des salaires : il reste dans le classeur de paie de V, que le programme lit sans le modifier.
- Écrire dans Odoo, passer un paiement, remplir une déclaration AVS, LPP ou fiscale.
- L'onglet Banques complet (partenaires et catégories de toutes les transactions) : conception séparée, ensuite.
- Changer l'Excel destiné à la fiduciaire : il reste tel que V l'a validé.

## À éviter à tout prix

- Présenter comme « en ordre » un employé ou un organisme dont une source manque.
- Mélanger le solde d'une année précédente avec celui de l'année choisie.
- Compter deux fois un paiement de salaires groupé.

## Approches

1. **Lire toutes les étapes dans le classeur de paie, et les virements dans les relevés de banque quand ils manquent
   (recommandée).** 2025 marche tout de suite, 2026 marche dès que les relevés sont ajoutés. Demande de garder la forme actuelle
   du classeur.
2. Saisir taux, bruts et assurances dans Reconsigliere et y refaire le calcul. Le classeur ne serait plus nécessaire, mais il
   faudrait réécrire et contrôler toutes ses formules, et V aurait deux calculs en parallèle.
3. Faire d'abord tout l'onglet Banques, puis les salaires. Une seule source de paiements dès le départ, mais rien de visible sur
   les salaires avant la fin de Banques ; V a choisi l'ordre inverse.

## Ce que V voit

    Salaires    Année [2025]     [Lire les documents]   [Exporter en Excel]
    [1 Employés] [2 Payé par la banque] [3 Fiches Odoo] [4 Calcul] [5 Réconciliation] [Historique]

    5 Réconciliation
    Employé     Net calculé   Net Odoo    Payé        Écart calcul  Écart paiement   Résultat
    Employé A   60'000.00     59'900.00   59'900.00   100.00        0.00             À payer 100.00
    Employé B   48'000.00     48'000.00   48'050.00   0.00          -50.00           À récupérer 50.00
    Employé C   30'000.00     30'000.00   30'000.00   0.00          0.00             En ordre

    Organisme          Dû          Payé        Résultat
    Impôt à la source  12'000.00   11'000.00   À payer 1'000.00
    LPP                9'000.00    -           Payé non lu

| Étape | Contenu | Source |
|---|---|---|
| 1 Employés | Nom, entrée, sortie, salaire mensuel, taux AVS, AC, LAA, montant LPP, impôt à la source | Classeur : EMPLOYES, BRUT, TAUX, LPP, IS |
| 2 Payé par la banque | Chaque virement à un employé : date, compte, montant, part salaire, frais, année concernée | Classeur : Bank Transactions ; à défaut, relevés de banque |
| 3 Fiches Odoo | Par employé et par mois : brut, chaque retenue, net, frais, versé | Classeur : ODOO |
| 4 Calcul | Les mêmes lignes, calculées avec les taux, plus la part employeur | Classeur : DEFINITIVE |
| 5 Réconciliation | Les tableaux ci-dessus | Étapes 2, 3 et 4 |

- Cliquer sur un employé dans une étape montre ses douze mois. Dans l'étape 5, les trois nets et les deux écarts sont montrés mois
  par mois, pour trouver le mois de l'erreur.
- Chaque étape a un bouton « Ouvrir le document source » et une ligne « Lu le … dans … ».
- « Exporter en Excel » écrit un seul fichier avec une feuille par étape. L'Excel de la fiduciaire garde son propre bouton.
- Une étape sans donnée affiche ce qui manque et où le déposer.

## Règles de la réconciliation

- Écart calcul = net calculé − net Odoo : la fiche de paie est différente du calcul.
- Écart paiement = net Odoo − payé : la banque n'a pas versé ce que dit la fiche.
- Résultat = net calculé − payé, donc la somme des deux écarts. Positif : à payer. Négatif : à récupérer. Moins de 0.05 : en ordre.
- Les frais remboursés ont leur propre ligne (dû, payé, écart). Un prêt n'est jamais compté comme salaire.
- Les restes d'années précédentes et les bonus restent dans des blocs séparés, comme aujourd'hui (D23, D26). Un total général en
  bas additionne les blocs et nomme chacun.
- Si Odoo, le calcul ou le payé manque, le résultat est « incomplet » et dit quelle source manque.

Organismes :

- Dû = part salarié + part employeur du classeur ; pour l'impôt à la source, la retenue seule.
- Payé = virements à l'organisme dans les relevés, pour l'année concernée et non pour l'année du virement.
- L'année et le mois sont lus dans la référence quand elle les contient. Sinon le paiement est « à attribuer » : il est montré à
  part et n'entre dans aucun total avant que V le dise à Claude.
- Une référence payée deux fois est signalée ; elle n'est pas corrigée automatiquement.
- Le décompte d'une caisse contient aussi des frais administratifs ; l'écart est affiché avec cette remarque.

## Le minimum de Banques nécessaire

- **Pour les employés 2025 : rien.** Le classeur contient déjà la liste des virements.
- **Pour les organismes, et pour 2026 : trois éléments**, repris de la conception de l'onglet Banques :
  1. l'import des relevés et la liste officielle jamais modifiée (`banques/lecteurs`, `banques/officiel`) ;
  2. la reconnaissance des employés et des organismes, par IBAN déjà connu, puis par nom ;
  3. les lignes de détail des paiements de salaires groupés.
- L'onglet Banques, les catégories et les partenaires des autres transactions ne sont pas nécessaires.
- L'ajout d'un relevé se fait, en attendant, par un bouton dans l'étape 2.
- Si le classeur et les relevés contiennent tous deux les virements d'une année, le classeur sert de base et les différences sont
  listées. Les montants ne sont jamais additionnés.

## Corrections dictées à Claude

1. V dit la correction, par exemple : « le virement 14 de 2025 est un remboursement de frais ».
2. Claude dépose un lot dans `entrees/08_salaires/journal/AAAA/`, au même format que celui de l'onglet Banques.
3. Reconsigliere le contrôle, l'écrit dans la fiche de l'année, surligne la ligne et l'ajoute à l'historique.
4. Un changement impossible est montré « refusé » avec sa raison. « Annuler » ajoute un lot inverse ; rien n'est effacé.

- Champs modifiables d'un virement : employé, année concernée, mois, part salaire, type, note. La date et le montant sont refusés.
- L'ancienne valeur doit être la valeur actuelle. Si la nouvelle valeur est déjà en place, le lot est considéré comme appliqué :
  deux PC peuvent lire le même lot sans dommage.
- Si la fiche est ouverte dans Excel, le lot attend et l'onglet le dit.
- Corriger la fiche à la main reste possible, comme aujourd'hui. Ce changement est alors noté dans l'historique à la lecture
  suivante, auteur « fiche modifiée à la main ».
- Un taux, un brut ou un montant d'assurance se corrige dans le classeur de paie, pas dans Reconsigliere.

## Trace des lectures

À chaque lecture, le programme garde les valeurs lues et l'empreinte du fichier. Si le classeur a changé depuis la dernière lecture,
l'historique montre quelles valeurs ont changé (employé, mois, ligne, avant, après).

## Données (dans le dossier de travail)

    entrees/08_salaires/                  classeur de paie (existe)
      fiches/fiche_salaires_AAAA.xlsx     virements et corrections (existe)
      lectures/AAAA/                      valeurs lues, une par lecture différente (nouveau)
      journal/AAAA/                       lots de corrections (nouveau)
    entrees/09_banques/<COMPTE>/<AAAA>/   relevés et liste officielle (nouveau, commun avec Banques)
    sorties/salaires/Etapes_salaires_AAAA.xlsx              (nouveau)
    sorties/salaires/Reconciliation_salaires_AAAA.xlsx      Excel de la fiduciaire (inchangé)

## Contrôles

- Le programme additionne lui-même les lignes par employé ; il ne reprend pas les totaux généraux du classeur. Un total du classeur
  différent de cette somme est signalé avec son onglet et sa cellule.
- Une ligne avec un montant dans un emplacement sans nom d'employé est signalée.
- Les contrôles « ÉCART » de l'onglet CONTROLES du classeur sont recopiés dans l'étape 4.
- Un classeur sans l'un des onglets nécessaires : les autres étapes s'affichent, celle-ci dit ce qui manque.

## Réalisation, en trois livraisons

1. **Les cinq étapes pour 2025**, résultats par employé, export Excel, trace des lectures.
2. **Les corrections par Claude**, historique et annulation.
3. **Les relevés de banque** : virements 2026 et résultats par organisme pour 2025 et 2026.

- `salaires/lecture_etapes.py` lit les onglets EMPLOYES, BRUT, TAUX, LPP, IS, ODOO, DEFINITIVE ; repérage par code de ligne et nom de
  mois, pas par numéro de cellule. `lecture_paie.py` garde les virements.
- `salaires/etapes.py` calcule écarts et résultats ; `salaires/export_etapes.py` écrit l'Excel ; `salaires/journal.py` applique les
  lots ; `onglet_salaires.py` affiche.
- Tests d'abord, avec un classeur fictif : net différent d'Odoo, paiement en trop, source absente, emplacement vide avec montant,
  mois d'entrée et de sortie, lot refusé, lot lu deux fois, annulation, organisme sans période, référence payée deux fois.
- Documentation dans la même modification : pages des modules, `donnees.md`, `decisions.md`, `CHANGEMENTS.md`.

## Encore ouvert

- Les fiches Odoo 2026 sont lues dans l'onglet ODOO du classeur. Lire directement un export Odoo sera ajouté quand un export réel aura
  été vu ; son format n'est pas supposé ici.
- Le classeur 2026 doit contenir les bruts, taux et retenues 2026 ; sans eux, les étapes 1, 4 et 5 restent « incomplètes ».

## Choix faits par Claude, à corriger si besoin

- Le tableau par organisme : V a demandé les sommes d'impôt à la source et d'assurances à payer ; il est placé dans l'étape 5.
- « À payer » se mesure par rapport au net calculé, et non au net Odoo.
- Un seul Excel avec une feuille par étape, plutôt que cinq fichiers.
- Seuil « en ordre » : 0.05.
