# Comprendre Reconsigliere

Cette documentation explique ce que fait chaque partie du programme, quels fichiers elle lit et écrit, et ce qu'un
changement implique. Elle est tenue à jour à chaque modification du code : un contrôle sur GitHub refuse une modification
d'un module qui ne met pas sa page à jour (voir « Comment cette documentation reste à jour » plus bas).

## Par où commencer

| Je veux… | Page |
|---|---|
| Voir le programme d'un coup d'œil | ce fichier, schéma ci-dessous |
| Savoir ce que fait un module et ce qui casse si on le change | [modules/](modules/) (une page par module) |
| Savoir d'où vient chaque information et où elle va | [contrats.md](contrats.md) (générée), ou un clic sur la ligne de cases en bas d'une page |
| Voir qui utilise qui | [carte.md](carte.md) (générée depuis le code) |
| Savoir quel fichier est lu ou écrit, et ses colonnes | [donnees.md](donnees.md) |
| Savoir où le programme apprend de mes corrections | [apprentissage.md](apprentissage.md) |
| Savoir pourquoi un choix a été fait | [decisions.md](decisions.md) |
| Relire ce qui a été demandé, quand, et ce qui reste ouvert | [LogPose.md](LogPose.md) |
| Voir ce qui a changé de version en version | [CHANGEMENTS.md](../CHANGEMENTS.md) |

## Les neuf parties du programme

1. **Réconciliation** : relie chaque transaction bancaire à sa pièce (facture, reçu) et dit si elle est déjà en comptabilité.
2. **Import de documents** : lit un bilan, un compte de résultat, un grand livre, un plan comptable ou une annexe (PDF, photo, Excel)
   et en fait un classeur normalisé.
3. **Société** (onglets Brevets, Projets, Revenus, Plan comptable, Partenaires, Année comptable) : l'état de la société au jour
   le jour (brevets, projets, revenus, journal) et un référentiel par année, validé puis verrouillé, qui sert à proposer un compte
   pour chaque transaction.
4. **Salaires** : par exercice et par employé, le net dû, payé dans l'année, reporté et payé l'année suivante ;
   un Excel à formules pour la fiduciaire, avec chaque virement et sa preuve. Les taux des assurances, avec leur PDF, servent au calcul une fois vérifiés.
   Les virements viennent de Banques, les bruts des contrats et l'impôt de son tableau, vérifiés ou non, avec leur signe ; le classeur de paie sert à comparer.
5. **Banques** : par compte et par année, le relevé de la banque, jamais modifié, verrouillé mois par mois quand il est complet, et la page Travail avec libellés corrigés, partenaires,
   catégories et historique des corrections dictées à Claude.
6. **Impôt à la source** (page de Salaires) : par année, le tableau par employé et par mois (salaire, bonus, impôt, barème), comparé avec les contrats avant d'être vérifié.
7. **Pages vérifiées** : le badge « Vérifié », la copie figée de chaque page certifiée et son journal. Dans tous les onglets.
8. **Chaîne** : le contrat de chaque page (ce qui entre, ce qui sort), l'image de la chaîne et la règle qui demande de vérifier les pages dans l'ordre.
9. **Données de l'employé** : par employé et par année, contrats et modifications, impôt à la source, état civil, enfants, primes, et ce qui est à payer chaque mois.

## Le flux des fichiers

```mermaid
flowchart LR
  subgraph entrees["Dossier de travail : entrees/"]
    F01["01_factures<br/>PDF, photos"]
    F02["02_transactions_a_reconcilier<br/>Excel/CSV banque"]
    F03["03_infos_bancaires<br/>relevés détaillés"]
    F04["04_comptabilite<br/>liste + PDF comptabilisés"]
    F05["05_mes_corrections<br/>mes_corrections.xlsx"]
    F06["06_societe<br/>brevets, societe.xlsx"]
    F07["07_documents<br/>bilan, grand livre…"]
    F08["08_salaires<br/>classeur de paie"]
    FIC["08_salaires/fiches<br/>fiche par exercice"]
    LEC["08_salaires/lectures<br/>valeurs lues, par date"]
    BOF["09_banques/COMPTE/AAAA<br/>relevés et liste officielle"]
    BJO["09_banques/COMPTE/AAAA/journal<br/>corrections"]
    FIS["10_impot_source<br/>impot_source_AAAA.xlsx"]
    VER["11_verifications<br/>copies vérifiées, journal"]
    ASS["12_assurances<br/>taux et PDF par année"]
    EMP["13_employes<br/>contrats et situation"]
    FOD["14_fiches_odoo<br/>fiches de salaire, Excel ou PDF"]
    NOT["15_notes<br/>notes et choses à faire"]
    IMP["06_societe/imports/AAAA<br/>classeurs normalisés"]
    EXE["06_societe/exercices/AAAA<br/>référentiel verrouillé"]
  end

  subgraph reco["Réconciliation"]
    CH["chargement"]
    PE["pdf_extraction"]
    CO["corrections"]
    RA["rapprochement"]
    SO["sorties"]
  end

  subgraph import["Import de documents"]
    PI["importation.pipeline<br/>pages → classement → continuité<br/>→ IA si besoin → extracteurs"]
  end

  subgraph sal["Salaires"]
    LP["salaires.lecture_paie"]
    FI["salaires.fiche"]
    RS["salaires.reconciliation"]
    LE["salaires.lecture_etapes<br/>et lectures"]
    ET["salaires.etapes"]
    CAL["salaires.calcul"]
    PAI["salaires.paiements"]
  end

  subgraph banq["Banques"]
    BDE["banques.depot<br/>lecteurs, reprise, règles"]
    BRE["banques.releve<br/>verrou par mois"]
    BTR["banques.travail"]
  end

  subgraph assistant["Société (onglets Brevets à Année comptable)"]
    SOC["societe"]
    EX["exercices"]
  end

  F02 --> CH
  F03 --> CH
  F04 --> CH
  F01 --> PE
  F04 --> PE
  F05 --> CO
  CH --> RA
  PE --> RA
  CO --> RA
  EXE -- "compte proposé" --> RA
  RA --> SO
  SO --> OUT1["sorties/reconciliation.xlsx<br/>reconciliation.html<br/>pdf_renommes, a_comptabiliser"]

  F07 --> PI
  PI --> IMP
  PI --> OUT2["sorties/imports/*.html"]

  F06 --> SOC
  SOC --> OUT3["sorties/societe.html"]
  SOC --> EX
  IMP --> EX
  EX --> EXE

  REL(["relevés choisis<br/>dans la fenêtre"]) --> BDE
  CLA(["corrections dictées<br/>à Claude"]) --> BJO
  BDE --> BOF
  BDE --> BJO
  BOF --> BTR
  BJO --> BTR
  BTR -- "annulation" --> BJO
  BTR --> OUT6["onglet Banques,<br/>sorties/banques/Banque_COMPTE_AAAA.xlsx"]

  IMG(["image du tableau<br/>envoyée à Claude"]) --> FIS
  EMP -- "comparé" --> OUT7
  EMP -- "Vérifier" --> VER
  FIS --> OUT7["Salaires, page Impôt à la source"]
  OUT7 -- "Vérifier et verrouiller" --> VER
  VER -- "copie vérifiée" --> OUT7
  OUT6 -- "Vérifier et verrouiller" --> VER
  VER -- "copie vérifiée" --> OUT6
  VER <-- "vérifier, copie vérifiée" --> OUT5
  VER <-- "vérifier, copie vérifiée" --> AUTRES["onglets Réconciliation, Documents, Brevets, Projets, Revenus,<br/>Plan comptable, Partenaires, Apprentissage"]

  F08 --> LP
  LP --> FI
  FI --> FIC
  FIC --> RS
  RS --> OUT4["sorties/salaires/<br/>Reconciliation_salaires_AAAA.xlsx"]
  F08 --> LE
  FOD --> ET
  LE --> LEC
  LEC --> CAL
  ASS -- "Vérifier" --> VER
  VER -- "taux, bruts et impôt vérifiés" --> CAL
  VER -- "comptes de Banques" --> PAI
  FIC -- "corrections" --> PAI
  PAI --> RS
  PAI --> ET
  CAL --> ET
  CAL -- "net dû" --> FI
  FIC --> ET
  RS -- "restes, bonus" --> ET
  ET --> OUT5["onglet Salaires,<br/>sorties/salaires/Etapes_salaires_AAAA.xlsx"]
```

La fenêtre ([modules/fenetre.md](modules/fenetre.md)) n'est qu'un tableau de commande : chaque bouton appelle un des modules ci-dessus.
Le lanceur Windows ([modules/windows/demarrer.md](modules/windows/demarrer.md)) met le programme à jour depuis GitHub avant d'ouvrir la fenêtre.

## Où sont les choses

- Le **code** est dans `src/reconsigliere/` ; l'installation Windows le place dans `%LOCALAPPDATA%\Reconsigliere\app`.
- Tes **données** sont dans le dossier de travail (`Reconsigliere` dans le OneDrive de l'entreprise, sinon `Documents\Reconsigliere`), jamais dans le dépôt GitHub.
- Les **réglages** (dossier choisi, clé API, modèle d'IA) sont dans `%APPDATA%\Reconsigliere\reglages.json`.
- Les **tests** sont dans `tests/`, sur des données fictives ; ils tournent sur GitHub à chaque envoi.
  `tests/isolement.py` les enferme dans un dossier temporaire et arrête la série à la première écriture ailleurs. Chaque fichier de tests l'importe
  avant le programme ; un test le contrôle.

## Comment cette documentation reste à jour

Chaque page de module a deux parties :

- **le texte écrit à la main**, avec quatre rubriques obligatoires : « À quoi il sert », « Ce qu'il lit », « Ce qu'il écrit »,
  « Ce qui casse si on le change » ;
- **une partie générée** depuis le code (dépendances, modules qui l'utilisent, bibliothèques, fonctions), entre
  `<!-- debut-auto -->` et `<!-- fin-auto -->`, ainsi que toute la page [carte.md](carte.md).

Le script `outils/docs.py` fait le travail :

```bash
python outils/docs.py                   # régénère les parties automatiques (et crée la page d'un nouveau module)
python outils/docs.py --verifier        # échoue si une page manque, est incomplète ou n'est pas à jour
python outils/docs.py --depuis main     # échoue si un module a changé depuis main sans que sa page change
```

Sur GitHub, le contrôle « Documentation » lance les deux vérifications à chaque envoi et à chaque pull request :
une modification d'un module sans mise à jour de sa page ne peut pas passer au vert.
La même règle est écrite dans [CLAUDE.md](../CLAUDE.md) pour toute session de Claude qui travaille sur le dépôt.

Les contrats ont le même genre de contrôle :

```bash
python outils/contrats.py               # régénère contrats.md
python outils/contrats.py --verifier    # échoue si le code et les contrats ne disent pas la même chose
```

Il est lancé par GitHub, et par Claude Code après chaque modification et avant de finir (`.claude/settings.json`). Le mode d'emploi pour Claude est dans
`.claude/skills/contrats/SKILL.md`.

Quand un choix important est fait (un seuil, un format de fichier, une règle comptable), il s'ajoute à [decisions.md](decisions.md).

Chaque demande ou décision de V et chaque étape validée s'ajoute au journal, [LogPose.md](LogPose.md), au même moment que la documentation.
