# Reconsigliere

*Le consigliere de ta compta. Il sait qui a payé qui, et il garde les preuves.*

Réconcilie les transactions bancaires avec les pièces PDF et la comptabilité.
L'outil retrouve le partenaire de chaque transaction, y attache le bon PDF, le renomme de façon logique et isole ce qui manque encore dans la comptabilité.

## Installation sur Windows (une seule fois)

1. Ouvre le menu Démarrer, tape `PowerShell` et ouvre « Windows PowerShell ».
2. Colle cette ligne puis appuie sur Entrée :

   ```powershell
   irm https://raw.githubusercontent.com/vsantacroce/reconsigliere/main/installer.ps1 | iex
   ```

3. Attends la fin (deux à cinq minutes la première fois). Reconsigliere s'ouvre tout seul.

Ensuite, double-clique sur l'icône **Reconsigliere** du bureau ou du menu Démarrer.
À chaque ouverture, Reconsigliere vérifie sur GitHub s'il existe une nouvelle version et l'installe tout seul.
Sans internet, la version déjà installée s'ouvre.

- Le programme est installé dans `%LOCALAPPDATA%\Reconsigliere`, sans droits administrateur.
- Tes relevés, factures et résultats restent dans ton dossier de travail (`Reconsigliere` dans le OneDrive de l'entreprise, sinon `Documents\Reconsigliere`). Ni la mise à jour ni la désinstallation n'y touchent.
- Pour désinstaller : menu Démarrer › Reconsigliere › Désinstaller Reconsigliere.
- En cas de souci de mise à jour, le détail est dans `%LOCALAPPDATA%\Reconsigliere\journal.txt`.

Pour développer, sans installation : `Reconsigliere.bat` (Windows) ou `./reconsigliere.sh` (Ubuntu, après `sudo apt install python3-tk python3-venv`) lancent la fenêtre depuis ce dossier.

## Utilisation avec la fenêtre

1. Au premier lancement, le dossier de travail est `Reconsigliere` dans le OneDrive de l'entreprise. Sans OneDrive d'entreprise sur le PC,
   la fenêtre propose `Documents\Reconsigliere`.
   Sur un PC où le dossier est encore en local, elle propose de passer au OneDrive et d'y copier les fichiers manquants.
   Le bouton « Choisir l'emplacement… » permet d'en choisir un autre. Les dossiers d'entrée et de sortie y sont créés automatiquement, et le choix est mémorisé.
2. Clique sur « Ouvrir » à côté de chaque dossier et dépose tes fichiers. Le nombre de fichiers s'affiche à côté.
3. Clique sur « Lancer la réconciliation ». La barre de progression montre les 5 étapes.
4. Ouvre les résultats avec les boutons du bas : rapport en page, rapport Excel, pièces à comptabiliser.
5. Corrige ce qui doit l'être avec « Mes corrections », puis relance.

Le code et tes données sont séparés : le dossier de travail peut être n'importe où, hors du dossier du programme et hors de GitHub.
Si tu avais déjà des fichiers dans le dossier `entrees` du programme, choisis le dossier du programme lui-même comme emplacement : il est reconnu et utilisé tel quel.

## Utilisation sans fenêtre

```bash
python -m reconsigliere --dossier "C:\Users\moi\Documents\Reconsigliere"
```

Sans `--dossier`, le dossier choisi dans la fenêtre est utilisé.

## Dossiers d'entrée

Chemins relatifs au dossier de travail.

| Dossier | Contenu |
|---|---|
| `entrees/01_factures` | Toutes les factures, reçus et notes de frais, en PDF, PNG ou JPG |
| `entrees/02_transactions_a_reconcilier` | Excel ou CSV des transactions bancaires à réconcilier |
| `entrees/03_infos_bancaires` | Relevés et Excel qui détaillent les transactions |
| `entrees/04_comptabilite` | Liste Excel des pièces comptabilisées, et leurs PDF dans `pdf` |
| `entrees/05_mes_corrections` | Ton fichier de corrections, créé au premier lancement |
| `entrees/06_societe` | Ton classeur des brevets, et `societe.xlsx` (projets, revenus, journal) créé au premier lancement |
| `entrees/06_societe/imports/AAAA` | Plan comptable et grand livre normalisés de l'exercice AAAA |
| `entrees/06_societe/exercices/AAAA` | Référentiel versionné de l'exercice, géré par Reconsigliere |

## Sorties

| Fichier | Contenu |
|---|---|
| `sorties/reconciliation.xlsx` | Une ligne par transaction, les PDF sans transaction et un résumé |
| `sorties/apprentissage.xlsx` | Ce que le programme a appris de tes corrections de compte : règles, alertes, corrections prises en compte |
| `sorties/reconciliation.html` | La même chose en page interactive, avec recherche, filtres et liens vers les PDF |
| `sorties/societe.html` | Tableau de bord de la société, recréé par le bouton « Tableau de bord » de l'onglet Brevets |
| `sorties/pdf_renommes` | Chaque pièce retrouvée, nommée `AAAA-MM-JJ_Partenaire_Montant_Numero` avec son extension d'origine |
| `sorties/a_comptabiliser` | Seulement les pièces absentes de la comptabilité |

## Banques (onglet Banques)

1. Clique sur « Ajouter un relevé » et choisis tes fichiers : CSV de la ZKB, CSV de Revolut, ou Excel avec Date, Libellé, Partenaire,
   Montant et Solde. Une liste annotée à la main (colonnes Banque, Partenaire, Catégorie) peut être ajoutée en même temps.
2. Choisis un compte et une année. La liste officielle est celle de la banque ; elle ne change jamais.
3. Pour corriger, dis à Claude le compte, l'année et le numéro de la ligne. La correction apparaît dans la liste de travail et dans l'historique.
4. « Exporter en Excel » écrit `sorties/banques/Banque_COMPTE_AAAA.xlsx`.

N'ouvre pas le CSV de la banque dans Excel avant de l'ajouter : Excel transforme certains montants en dates.

## Assurances (onglet Salaires, page Assurances)

1. Clique sur la case d'une assurance et d'une année.
2. « Choisir le PDF… » garde le document de la caisse dans le programme et l'affiche à droite.
3. Contrôle ou corrige les taux à gauche, puis « Enregistrer les taux ». Si un taux change en cours d'année, clique sur « + Taux changé dès… ».
4. « Vérifier et verrouiller… » rend le bouton vert.

Quand les sept assurances d'une année sont vertes, Reconsigliere calcule les salaires nets avec ces taux, et la réconciliation part de ce calcul.

## Données de l'employé (onglet Données de l'employé)

1. Choisis l'année. Chaque employé a douze carrés : gris s'il n'était pas dans la société, vert s'il a travaillé tout ce qui était prévu, orange quand quelque chose a changé.
2. Le **+** à côté d'un employé ajoute un contrat ou une modification dans l'année choisie. Un clic sur son nom ouvre sa page.
3. Contrôle les cases avec le PDF du contrat, à droite, clique sur « Enregistrer », puis sur « Vérifier et verrouiller… ».

Une nouvelle année reprend les informations de la précédente : il reste à la vérifier.

## Impôt à la source (onglet Salaires, page 3)

Envoie à Claude l'image du tableau de l'année. Les chiffres sont déposés dans `entrees/10_impot_source/impot_source_AAAA.xlsx`, et la page
montre, par employé et par mois, le salaire (PBI), les prestations spéciales (PNR), l'impôt (IS), le barème et les corrections (Cor).

Sous le salaire de chaque mois, une case compare les totaux depuis janvier avec les données de l'employé : bleue s'ils sont égaux, verte si tu as aussi vérifié les deux pages, rouge sinon. Un clic montre
le détail et le mois où l'écart commence. Tu verrouilles la page quand ses chiffres sont ceux du canton ; elle n'attend aucune autre page. Un écart avec un contrat bloque seulement 6. Calcul.

## Pages vérifiées (badge)

Dans tous les onglets. Une page est un compte et une année (Banques), une étape et une année (Salaires), une assurance et une année (Assurances), un employé et une année (Données de l'employé), un type de document et une année (Documents), une
année (Impôt à la source, Plan comptable, Partenaires, Année comptable) ou l'onglet entier (Réconciliation, Brevets, Projets, Revenus, Apprentissage).

1. Contrôle la page, puis clique sur « Vérifier et verrouiller… ». Le badge devient vert et une copie de la page est gardée.
2. Une page vérifiée ne change plus. Si le fichier d'origine est modifié ailleurs, la page garde ses chiffres et affiche une alerte.
3. « Déverrouiller » la rend de nouveau modifiable. Un clic suffit, rien ne t'est demandé.
4. Dans Salaires, 1. Employés a un cadenas par employé, et la page est vérifiée quand tous le sont. Calcul demande les assurances de l'année et des salaires égaux entre le canton et les contrats, et Réconciliation demande que Fiches Odoo, Payé par la banque et Calcul soient vérifiés d'abord.
5. « Journal de la page » montre les vérifications, les révocations, les modifications refusées et ce qui a changé entre deux copies.

## Brevets, projets, revenus (onglets Brevets, Projets, Revenus)

Les onglets de la fenêtre sont, dans l'ordre : Réconciliation, Banques, Documents, Données de l'employé, Salaires, Brevets, Projets, Revenus, Plan comptable,
Partenaires, Année comptable, Apprentissage. Chaque onglet finit par une ligne de cases :
les étapes de ses données, grises sans données, orange si une donnée n'est pas vérifiée, vertes si toutes le sont. Un clic ouvre la chaîne. Une page ne peut être vérifiée que si les pages avant elle le sont.

L'onglet Brevets montre les familles de brevets et les dépôts par pays, les coûts capitalisables et en charge, et les points d'attention.
Les onglets Projets et Revenus montrent les lignes des onglets du même nom de `societe.xlsx`.

1. Dépose ton classeur des brevets dans `entrees/06_societe`, tel que tu le tiens déjà.
   Reconsigliere y reconnaît l'onglet de la liste (colonnes `ID`, `Title`, `Patent number`, `Filing date`, `Approved date`, `Abandon date`, `Patent owner`) et les onglets de coûts (colonnes `Brevet`, `Classification` Capitalisable/Charge, `Montant HT CHF`, `Date facture`).
   La famille vient de l'identifiant (`PAT01-03` appartient à `PAT01`), le pays du numéro (`WO…`, `EU: EP…`, `CN: …`). Une ligne « EU, CN, US: submitted July 2025 » compte comme entrées annoncées.
   Un coût qui cite deux familles (« PAT03 + PAT04 ») est regroupé en « à répartir ».
2. Tiens les onglets `Projets`, `Revenus` et `Journal` de `entrees/06_societe/societe.xlsx`. Le bouton « Ajouter au journal… » y écrit une ligne sans ouvrir Excel.
3. Le bouton « Tableau de bord (page) » écrit `sorties/societe.html` et l'ouvre.

Les points d'attention signalent les familles abandonnées qui ont encore des coûts capitalisés, les coûts communs à répartir, les pièces marquées comme doublon et les notes datées dans le futur.

Sans fenêtre : `python -m reconsigliere.societe --dossier "C:\Users\moi\Documents\Reconsigliere"`.

## Année comptable : listes validées et verrouillées chaque année

L'onglet Année comptable tient, pour chaque exercice, un référentiel de cinq listes : plan comptable, partenaires et leur compte habituel, brevets, projets, sources de revenus.

1. Dépose le plan comptable et le grand livre normalisés dans `entrees/06_societe/imports/2024` (onglets `PlanComptable` et `GrandLivre`).
2. « Construire depuis les fichiers… » crée le référentiel 2024. Le compte habituel de chaque partenaire est le compte le plus utilisé avec lui dans le grand livre, sans les comptes de banque, débiteurs, créanciers et TVA. Les brevets sont pris tels qu'ils étaient au 31.12.2024.
3. Contrôle-le avec « Voir les listes de l'année (Excel) » (une copie, l'original n'est jamais ouvert), puis « Valider et verrouiller… ». Le fichier passe en lecture seule, son empreinte SHA-256 est enregistrée, et 2025 s'ouvre comme copie de 2024.
4. Pendant 2025, « Demander une modification… » ajoute, modifie ou retire un élément, avec une date et un motif. Chaque demande reste dans l'onglet `Changements` du référentiel.
   « Suggestions depuis les fichiers… » montre ce que les fichiers déposés disent de différent (nouveaux dépôts de brevets, abandon, comptes) et applique les lignes choisies comme des demandes.
5. « Écarts avec l'année précédente… » compare 2025 en cours à 2024 validé.
6. À la clôture, « Valider et verrouiller… » fige 2025 et ouvre 2026.

Un exercice validé ne se modifie plus. « Rouvrir » le rouvre d'un clic ; la date est inscrite dans l'historique (`etat.json`). Si le fichier d'un exercice validé est modifié à la main, l'Assistant le signale.

La réconciliation utilise le référentiel de l'exercice de chaque transaction : les rapports Excel et HTML ont une colonne « Compte proposé », avec la part des écritures qui ont utilisé ce compte.

## Statuts

- **Comptabilisé** : la transaction est déjà dans la comptabilité.
- **À comptabiliser** : le PDF est trouvé avec certitude, il reste à le comptabiliser.
- **À confirmer** : un PDF est proposé, mais le lien est incertain.
- **PDF manquant** : aucune pièce trouvée.
- **Expliqué sans pièce** : tu as expliqué la transaction, par exemple des frais bancaires.

## Corriger et faire avancer

Dans `mes_corrections.xlsx` :

- **Feuille partenaires** : un mot du libellé bancaire et le partenaire à utiliser. Exemple : `SWISSCOM` donne `Swisscom`.
- **Feuille transactions** : l'`id_transaction` copié depuis la sortie, puis le partenaire, le PDF à lier, une explication, un statut forcé (`Comptabilise`, `Sans piece`, `A comptabiliser`, `Ignorer`) ou le bon `compte`.

Tes corrections passent toujours avant le rapprochement automatique.

## Ce que le programme apprend (onglet Apprentissage)

Après 3 corrections identiques du compte d'un même partenaire (par exemple Migros → 6600), le programme applique seul ce compte
aux transactions suivantes de ce partenaire. Si tes corrections divergent, il cherche ce qui les sépare (date du changement, mot du
libellé, montant) et en fait une règle conditionnelle ; s'il ne trouve pas, il suspend la règle et te prévient. Il signale aussi un
référentiel d'exercice qui range le partenaire sur un autre compte, et les autres partenaires rangés sur ce même compte.

Tout est recalculé à chaque réconciliation depuis `mes_corrections.xlsx` : supprimer une correction retire son effet.
L'onglet Apprentissage montre les règles, leur fiabilité et les alertes, et permet d'annuler une règle ou de la reporter dans
l'exercice ouvert. Le détail est dans `sorties/apprentissage.xlsx` et dans [docs/apprentissage.md](docs/apprentissage.md).

## Import de documents comptables

Dépose un bilan, un compte de résultat, un grand livre, un plan comptable ou une annexe dans
`entrees/07_documents` (PDF, photo ou Excel ; un même PDF peut tout contenir), puis clique sur
« Importer les documents » ou lance `python -m reconsigliere importer`.

1. Chaque page (ou feuille Excel) est lue : texte du PDF, Tesseract pour les photos et les scans.
2. Chaque page est classée par des règles locales : titres, mots-clés, en-têtes de colonnes.
3. Une passe de continuité rattache les pages sans titre à la section en cours (report de solde,
   mêmes en-têtes, « Page 2/12 », lignes d'écritures datées).
4. Les seules pages encore indécises vont à l'IA, avec un extrait de 2000 caractères au plus.
   Sans clé API, la fenêtre te les montre et tu choisis le type.
5. Chaque section passe dans son extracteur, puis des contrôles vérifient le résultat :
   grand livre équilibré, actifs = passifs, pages illisibles ou à vérifier.

Tout se suit dans l'onglet « Documents » de la fenêtre : la Vue d'ensemble liste chaque fichier importé
(exercice, pages, sections trouvées, état), puis un sous-onglet par type montre les sources, les contrôles
et le tableau obtenu, filtrables par exercice.

Résultats : un classeur normalisé par document dans `entrees/06_societe/imports/AAAA`
(onglets `meta`, `pages`, `controles`, `plancomptable`, `grandlivre`, `bilan`, `compteresultat`,
`annexe`), lu par l'onglet Année comptable, et une page lisible dans `sorties/imports`.
Un document déjà importé (même contenu) n'est pas réimporté, sauf avec `--forcer`.

Le partenaire de chaque écriture n'est fiable que depuis un export Excel du grand livre : dans un PDF,
il reste dans le libellé.

### IA

- Clé et modèle : bouton « Réglages IA… », ou variables `ANTHROPIC_API_KEY` et `RECONSIGLIERE_MODELE`.
- Modèle `haiku` (par défaut, le moins cher) ou `sonnet`.
- `python -m reconsigliere banc-ia` fait classer 12 pages ambiguës fictives par les deux modèles et
  affiche le nombre de bonnes réponses, les tokens et le coût de chacun.
- `python -m reconsigliere importer --sans-ia` n'appelle jamais l'IA.

## Images et scans

Les PNG, JPG et PDF scannés ne contiennent pas de texte lisible directement.
Pour qu'ils soient lus automatiquement, installe Tesseract OCR :

```bash
winget install --id UB-Mannheim.TesseractOCR -e
```

Sans Tesseract, ces pièces sont quand même renommées, mais il faut les lier à la main dans `mes_corrections.xlsx`.

## Réglages

Les tolérances de date et de montant, la devise et les noms de colonnes reconnus sont dans `src/reconsigliere/config.py`.

## Confidentialité

Les dossiers `entrees` et `sorties` sont exclus de Git par `.gitignore`. Seuls les scripts vont sur GitHub.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Comprendre le programme

La documentation de chaque module (rôle, fichiers lus et écrits, dépendances, ce qui casse si on le change) est dans [docs/](docs/README.md). Elle est tenue à jour à chaque modification : un contrôle GitHub le vérifie.
