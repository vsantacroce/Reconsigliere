# Les fichiers lus et écrits

Chemins relatifs au dossier de travail. « Lu par » et « écrit par » renvoient aux pages des modules.
Aucun de ces fichiers n'est dans le dépôt GitHub : `.gitignore` exclut `entrees/` et `sorties/` (sauf les `LISEZMOI.md`).

## Entrées

| Chemin | Contenu | Écrit par | Lu par |
|---|---|---|---|
| `entrees/01_factures/` | Factures, reçus, notes de frais (PDF, PNG, JPG) | toi | [pdf_extraction](modules/pdf_extraction.md) |
| `entrees/02_transactions_a_reconcilier/` | Excel ou CSV de la banque : date, montant ou débit/crédit, libellé ; IBAN, référence, partenaire facultatifs | toi | [chargement](modules/chargement.md) |
| `entrees/03_infos_bancaires/` | Relevés détaillés (mêmes colonnes) | toi | [chargement](modules/chargement.md) |
| `entrees/04_comptabilite/` | Liste Excel des pièces comptabilisées, PDF dans `pdf/` | toi | [chargement](modules/chargement.md), [pdf_extraction](modules/pdf_extraction.md) |
| `entrees/05_mes_corrections/mes_corrections.xlsx` | Feuilles `partenaires`, `transactions` (dont la colonne `compte`) et `regles_apprises` (règles apprises annulées) | [corrections](modules/corrections.md) (modèle, annulations), puis toi | [corrections](modules/corrections.md) |
| `entrees/06_societe/*.xlsx` | Classeur des brevets tel que tenu | toi | [societe](modules/societe.md) |
| `entrees/06_societe/societe.xlsx` | Onglets `Projets`, `Revenus`, `Journal` | [societe](modules/societe.md) (modèle, journal), toi | [societe](modules/societe.md), [exercices](modules/exercices.md) |
| `entrees/06_societe/imports/AAAA/*.xlsx` | Classeurs normalisés d'un exercice (format ci-dessous) | [importation.sorties](modules/importation/sorties.md), ou toi | [exercices](modules/exercices.md), [importation.catalogue](modules/importation/catalogue.md) (onglet Documents, seulement les classeurs avec onglets `meta` et `pages`) |
| `entrees/06_societe/exercices/AAAA/referentiel.xlsx` | Référentiel de l'exercice | [exercices](modules/exercices.md) seulement | [exercices](modules/exercices.md) |
| `entrees/06_societe/exercices/AAAA/etat.json` | Statut, empreinte, historique | [exercices](modules/exercices.md) seulement | [exercices](modules/exercices.md) |
| `entrees/07_documents/` | Documents à importer (PDF, photo, Excel) | toi | [importation.pipeline](modules/importation/pipeline.md) |
| `entrees/08_salaires/*.xlsx` | Classeur de paie au format 2025 : onglets `EMPLOYES` (noms en colonne B dès la ligne 7), `ANNEE` (exercice en B1, colonnes `Net définitif` et `Versé selon PAYE` en ligne 5), `PAYé` (lignes V1–V3, PAYE FRAIS, PAYE HP par mois), `FRAIS` facultatif (lignes HP : le reste dû de l'année précédente ; lignes « Nom — Note »), `Bank Transactions AAAA` (colonnes `Date`, `Employé`, `Type`, `Montant (CHF)`, `Libellé`, `Banque`, `Écriture comptable`, `Rapprochement fiche`). Pour les étapes : `TAUX`, `BRUT`, `LPP`, `IS`, `ODOO`, `DEFINITIVE`, `CONTROLES` (lignes repérées par leur code en colonne B, colonnes janv à déc) | toi | [salaires.lecture_paie](modules/salaires/lecture_paie.md), [salaires.lecture_etapes](modules/salaires/lecture_etapes.md) |
| `entrees/08_salaires/fiches/fiche_salaires_AAAA.xlsx` | Fiche de l'exercice : feuilles `du` (`employe`, `net_du`, `source`, `remarque`, `reste_prec_classeur`, `note_classeur`), `virements` (`id`, `employe`, `date`, `banque`, `montant`, `exercice`, `part_salaire`, `type`, `libelle`, `piece`, `imputation`, `controle`, `preuve`), `points` (`employe`, `point`), `bonus` (`employe`, `brut`, `part_salariee`, `net_a_payer`, `source`), `auto` cachée (valeurs calculées, pour reconnaître tes corrections) | [salaires.fiche](modules/salaires/fiche.md), puis toi (`exercice`, `part_salaire`, `imputation`, `preuve`, lignes ajoutées) | [salaires.fiche](modules/salaires/fiche.md) |
| `entrees/08_salaires/lectures/AAAA/lecture_*.json` | Une copie des valeurs lues dans le classeur de paie à chaque changement : `le`, `classeur`, `empreinte`, `valeurs` (employés, lignes par onglet et par mois, taux, onglets manquants, alertes, contrôles). Jamais modifiée, sans numéro AVS | [salaires.lectures](modules/salaires/lectures.md) seulement | [salaires.lectures](modules/salaires/lectures.md) |
| `entrees/09_banques/COMPTE/AAAA/releves/` | Copie de chaque fichier de la banque, telle quelle. Nom : date, empreinte, nom d'origine | [banques.officiel](modules/banques/officiel.md) seulement | [banques.officiel](modules/banques/officiel.md) (pour refaire la liste) |
| `entrees/09_banques/COMPTE/AAAA/officiel.csv` | Liste officielle : `numero`, `parent` (numéro du paiement groupé), `date`, `date_valeur`, `libelle`, `contrepartie`, `iban`, `reference`, `montant`, `solde`, `id_banque`, `source`. À ne pas enregistrer depuis Excel | [banques.officiel](modules/banques/officiel.md) seulement | [banques.officiel](modules/banques/officiel.md) |
| `entrees/09_banques/COMPTE/AAAA/etat.json` | Devise, empreinte de `officiel.csv`, relevés ajoutés avec leurs alertes et réparations | [banques.officiel](modules/banques/officiel.md) seulement | [banques.officiel](modules/banques/officiel.md) |
| `entrees/09_banques/COMPTE/AAAA/journal/*.json` | Un lot de corrections par fichier (forme ci-dessous) | Claude (corrections dictées), [banques.travail](modules/banques/travail.md) (annulations), [banques.regles](modules/banques/regles.md), [banques.reprise](modules/banques/reprise.md) | [banques.journal](modules/banques/journal.md) |
| `entrees/10_impot_source/impot_source_AAAA.xlsx` | Onglet `tableau` : `Employé`, `Rubrique` (PBI, PNR, IS, Barème, Cor), `janv.` à `déc.`, `Année` (total donné par la source, contrôlé). Case vide : rien ce mois-là | Claude (depuis l'image de V), ou toi | [impot_source](modules/impot_source.md) |
| `entrees/11_verifications/PAGE/*.json` | Historique d'une page vérifiée, un fichier par événement (forme ci-dessous) | [verification](modules/verification.md) seulement | [verification](modules/verification.md) |
| `entrees/11_verifications/impot_source/mois_MM/AAAA/*.json` | Le verrou d'un mois de l'impôt à la source, pour tous les employés. Copie : `annee`, `mois`, `employes` (`nom`, PBI, PNR, IS, Barème, Cor de ce mois) | [impot_source](modules/impot_source.md), sur un clic de V | [impot_source](modules/impot_source.md), [chaine](modules/chaine.md) |
| `entrees/11_verifications/assurances/lpp_EMPLOYE_MM/AAAA/*.json` | Le verrou d'un employé pour un mois de LPP. Copie : `employe`, `annee`, `mois`, `sal`, `emp`, `document` | [lpp](modules/lpp.md), sur un clic de V | [lpp](modules/lpp.md), [chaine](modules/chaine.md) |
| `entrees/12_assurances/AAAA/ASSURANCE.json` | Les taux d'une assurance et d'une année (forme ci-dessous). `ASSURANCE` : `avs`, `ac`, `fcf` (PC Familles), `af`, `laa`, `pgm`, `lpp` | [assurances](modules/assurances.md) (fenêtre), Claude si la page n'est pas vérifiée | [assurances](modules/assurances.md) |
| `entrees/12_assurances/documents/*.pdf` | Les PDF des caisses, nommés par leur empreinte. Jamais remplacés | [assurances](modules/assurances.md), Claude | [assurances](modules/assurances.md), [apercu_pdf](modules/apercu_pdf.md) |
| `entrees/13_employes/EMPLOYE.json` | Toutes les années d'un employé (forme ci-dessous). `EMPLOYE` : son nom sans accent, avec des tirets | [employes](modules/employes.md) (fenêtre), Claude si aucune année n'est vérifiée | [employes](modules/employes.md) |
| `entrees/13_employes/documents/*.pdf` | Les contrats signés, nommés par leur empreinte. Jamais remplacés | [employes](modules/employes.md), Claude | [employes](modules/employes.md), [apercu_pdf](modules/apercu_pdf.md) |
| `entrees/13_employes/retires/*.json` | Les employés retirés de la liste | [employes](modules/employes.md) | — |
| `entrees/14_fiches_odoo/AAAA/*.xlsx` | Le relevé Excel des fiches d'Odoo : un onglet par mois, colonnes Employé, Fiche n°, Ligne, Code Odoo, Total (CHF). Il passe avant les PDF | Claude, avec l'accord de V, si la page n'est pas vérifiée | [salaires.fiches_odoo](modules/salaires/fiches_odoo.md), [onglet_fiches](modules/onglet_fiches.md) |
| `entrees/14_fiches_odoo/AAAA/NOM/AAAA-MM.pdf` | Les fiches de salaire d'Odoo, une par fichier ; `AAAA-MM_2.pdf` pour une deuxième fiche du même mois. `NOM` : le nom de Données de l'employé | Claude, avec `outils/ranger_fiches_odoo.py`, si la page n'est pas vérifiée | [salaires.fiches_odoo](modules/salaires/fiches_odoo.md), [onglet_fiches](modules/onglet_fiches.md) |
| `entrees/15_notes/DATE-HEURE.json` | Une note : `texte`, `etat` (`note`, `a_faire`, `fait`), `employe` (clé ou vide), `page` (nom du contrat ou vide), `annee` (vide pour toutes), `le`, `par` (V ou Claude), `effacee`, `versions` (les textes d'avant) | [notes](modules/notes.md) | [vue_notes](modules/vue_notes.md), [pilote](modules/pilote.md) |

`COMPTE` s'écrit banque, tiret, devise : `ZKB-CHF`, `REV-EUR`.

### Forme d'un lot de corrections

Nom du fichier : `AAAAMMJJ-HHMMSS_xxxxxxxx.json` (les huit derniers caractères au hasard). Un lot n'est jamais modifié : une nouvelle
correction est un nouveau fichier.

```json
{
 "lot": "20260105-101500_1a2b3c4d",
 "le": "2026-01-05T10:15:00+01:00",
 "auteur": "V",
 "demande": "les mots de la demande",
 "changements": [
  {"numero": "12.1", "champ": "partenaire", "ancienne": "", "nouvelle": "Employé A", "etat": "validé", "motif": "dicté"}
 ]
}
```

- `auteur` : `V` (dicté), `Claude` (trouvé par Claude), `regle`, `reprise`. `etat` : `validé` si V l'a dicté ou accepté, sinon `proposé`.
- `champ` : `libelle_corrige` (depuis la 0.32.0), `partenaire`, `categorie`, `sous_categorie`, `employe`, `periode` ou `note`. Une note qui contient « Étiquettes : Salaire novembre, Bonus » donne les étiquettes du versement dans « Par employé » (jusqu'au point).
- `ancienne` : la valeur actuelle de la liste de travail, vide si aucune correction n'a encore été faite, même si la banque donne un nom.
- `numero` : entre guillemets, car 12.1 et 12.10 sont deux lignes différentes.
- Pour accepter une proposition : même valeur dans `ancienne` et `nouvelle`, `etat` à `validé`.

### Forme des taux d'une assurance

```json
{
 "assurance": "laa",
 "annee": 2025,
 "periodes": [
  {"des": 1, "valeurs": {"AANP SAL": 1.5, "AAP EMP": 0.2, "PLAFOND": 148200.0}},
  {"des": 3, "valeurs": {"AANP SAL": 1.4, "AAP EMP": 0.2, "PLAFOND": 148200.0}}
 ],
 "document": {"nom": "police.pdf", "fichier": "0123456789ab.pdf", "empreinte": "0123456789ab…"}
}
```

- `des` : premier mois où la série est valable, 1 pour janvier. Il faut toujours une série dès janvier.
- `valeurs` : pour cent ; `SAL` part employé, `EMP` part employeur ; `null` : case vide, à remplir. `PLAFOND` (salaire maximum assuré) et `SEUIL` (aucune
  cotisation en dessous) sont en CHF par an. LPP : `"Nom|SAL"` et `"Nom|EMP"`, en CHF par mois.
- `fichier` : les douze premiers caractères de l'empreinte SHA-256 du PDF.

### Forme des données d'un employé

```json
{
 "nom": "Employé A",
 "contrats": [{"debut": "2025-03-16", "fin": null, "salaire": 60000.0, "taux": 80.0, "vacances": 5.0,
               "document": {"nom": "contrat.pdf", "fichier": "0123456789ab.pdf", "empreinte": "0123456789ab…"}}],
 "impot": [{"debut": "2025-03-16", "fin": null, "raison": null}],
 "etat_civil": [{"debut": "2025-03-16", "etat": "célibataire"}],
 "enfants": [{"nom": "Enfant", "naissance": "2024-05-01", "allocation": 100.0, "debut": "2025-03-16", "fin": null}],
 "primes": [{"mois": "2025-11", "montant": 1000.0, "motif": "prime de fin d'année"}],
 "choix": {"2025-04": "2025-03-16"}
}
```

- Toutes les années sont dans le même fichier. Une année verte dans la fenêtre ne doit plus changer : une correction s'ajoute avec une nouvelle ligne.
- `salaire` : CHF par an pour un taux de 100 %. `taux` : taux d'activité en pour cent. `allocation` et `montant` : CHF, par mois et une seule fois.
- `vacances` : semaines par an, `null` si ce n'est pas encore indiqué. `choix` : le contrat que V a choisi pour un mois, par sa date de début ; seulement les choix
  faits à la main, Claude n'en écrit pas. Un fichier d'avant la version 0.26.0 n'a ni l'un ni l'autre.
- `fin` : dernier jour compris, `null` si ça court encore. `document` : `null` sans PDF.

### Forme d'un événement de vérification

`PAGE` : `impot_source/2026`, `impot_source/mois_03/2026` (le mois de mars), `controle_canton/2026`, `banques/ZKB-CHF/2025` (page Travail), `releve_bancaire/ZKB-CHF_03/2026` (le mois de mars du relevé), `salaires/employes/EMPLOYE/2025` (un employé de « 1. Employés »), `salaires/ETAPE/2025` (`payes`, `odoo`, `calcul`, `reconciliation`, `points`, `historique`,
`fiduciaire`), `assurances/ASSURANCE/2025`, `employes/EMPLOYE/2025`, `documents/TYPE/2024` (`ensemble`, `plan_comptable`, `bilan`, `compte_resultat`, `grand_livre`, `annexe`, `autre`), `plan/2024`, `partenaires/2024`, `reconciliation`,
`brevets`, `projets`, `revenus`, `apprentissage`. Nom du fichier : `AAAAMMJJ-HHMMSS_ACTION_xxxxxxxx.json`. `ACTION` : `verification`, `revocation` ou `refus`.

- Toujours : `page`, `action`, `le`, `pc`, `explication` (commentaire de la vérification, ou ce qui a été refusé ; vide pour un déverrouillage depuis la 0.28.3, les anciens motifs restent).
- Vérification : `contenu` (copie complète de la page) et `empreinte` (SHA-256 de cette copie).
- Verrou posé par Claude : `par` (« Claude, sur ordre de V ») et `ordre` (`mots` : la phrase de V, `le` : sa date). Sans `par`, c'est V qui a cliqué.

Claude ne dépose, ne modifie et n'efface jamais un fichier de ce dossier : V clique dans la fenêtre, ou ordonne un verrou que le programme pose par la télécommande. Avant de déposer un
nouveau tableau ou une correction, Claude lit ce dossier ; si la dernière vérification n'a pas été révoquée, il ne dépose rien et le dit à V.

Une correction de Banques déposée quand même pendant que la page est vérifiée est refusée. Elle le reste après la révocation : il faut la redonner.

## Sorties

| Chemin | Contenu | Écrit par |
|---|---|---|
| `sorties/reconciliation.xlsx` | Feuilles `reconciliation` (dont `compte_propose`, `fiabilite_compte`, `origine_compte`), `pdf_sans_transaction`, `resume` | [sorties](modules/sorties.md) |
| `sorties/apprentissage.xlsx` | Onglets `resume`, `regles`, `alertes`, `corrections` : ce que le programme a appris de tes corrections de compte | [apprentissage](modules/apprentissage.md) ; relu par [onglet_apprentissage](modules/onglet_apprentissage.md) |
| `sorties/reconciliation.html` | Page interactive (gabarit `modele.html`) | [sorties](modules/sorties.md) |
| `sorties/pdf_renommes/` | Pièces renommées `AAAA-MM-JJ_Partenaire_MontantCHF_Numero` (vidé à chaque lancement) | [sorties](modules/sorties.md) |
| `sorties/a_comptabiliser/` | Pièces « À comptabiliser » et « À confirmer » (vidé à chaque lancement) | [sorties](modules/sorties.md) |
| `sorties/societe.html` | Tableau de bord de la société (gabarit `modele_societe.html`) | [societe](modules/societe.md) |
| `sorties/imports/<document>.html` | Relecture d'un document importé | [importation.sorties](modules/importation/sorties.md) |
| `sorties/banques/Banque_COMPTE_AAAA.xlsx` | Feuilles `Totaux` (formules), `Relevé bancaire`, `Travail`, `Historique` | [banques.export](modules/banques/export.md) |
| `sorties/verifications/Banque_COMPTE_AAAA_verifie_DATE.xlsx` | Une copie vérifiée du compte, même forme que l'export | [banques.export](modules/banques/export.md) |
| `sorties/verifications/impot_source_AAAA_verifie_DATE.xlsx` | Une copie vérifiée du tableau, rouverte depuis « Journal de la page » | [impot_source](modules/impot_source.md) |
| `sorties/verifications/PAGE_verifie_DATE.xlsx` | Une copie vérifiée d'une autre page, une feuille par tableau | [copies](modules/copies.md) |
| `sorties/salaires/Reconciliation_salaires_AAAA.xlsx` | Feuilles `Synthèse` (formules SOMME.SI.ENS), `Dû AAAA`, `Reste AAAA−2` (si les fiches AAAA−2 et AAAA−1 existent), `Reste AAAA−1` (si la fiche précédente existe), `Bonus AAAA−1` (si la fiche précédente a des bonus), `Payé en AAAA`, `Payé en AAAA+1`, `Points à vérifier` | [salaires.reconciliation](modules/salaires/reconciliation.md) |
| `sorties/salaires/Etapes_salaires_AAAA.xlsx` | Feuilles `6 Réconciliation` (écarts et totaux en formules), `1 Employés`, `4 Fiches et payé`, `5 Calcul`, `À vérifier`, `Historique` | [salaires.export_etapes](modules/salaires/export_etapes.md) |
| `sorties/salaires/Fiches_et_paye_AAAA.xlsx` | Feuilles `Payé AAAA` (un total par employé), `Par mois` (payé, date, étiquette, fiche, écart, explication) et `Versements` | [salaires.export_etapes](modules/salaires/export_etapes.md) |
| `sorties/imports/index.json` | Documents déjà importés (empreinte → chemin du classeur relatif au dossier de travail) | [importation.pipeline](modules/importation/pipeline.md) |

## Télécommande

Ce que V demande dans la discussion passe par `telecommande/`, à côté de `entrees` et `sorties`.

| Chemin | Contenu | Écrit par | Lu par |
|---|---|---|---|
| `telecommande/demandes/ID.json` | Une demande. Retirée quand elle est finie | Claude | [telecommande](modules/telecommande.md) |
| `telecommande/reponses/ID.json` | La réponse, gardée un jour | [telecommande](modules/telecommande.md) | Claude |
| `telecommande/journal/DATE_ID.json` | La trace d'une demande qui modifie, faite ou refusée. Jamais modifiée | [telecommande](modules/telecommande.md) | [pilote](modules/pilote.md) (« Tout ce que Claude a fait ») |
| `telecommande/fichiers/*` | Un PDF à joindre à un contrat ou à une assurance, ou un relevé de banque à ajouter | Claude | [saisie_employe](modules/saisie_employe.md), [onglet_assurances](modules/onglet_assurances.md), [pilote](modules/pilote.md) |

Une demande a toujours `id` (le nom du fichier : 4 à 60 lettres, chiffres, tirets), `pc`, `le` (date, heure et fuseau) et `action`. Toute autre information que celles-ci la fait refuser :

| `action` | Obligatoire | Facultatif |
|---|---|---|
| `montrer` | `page` (nom du contrat, par exemple `salaires/calcul`) | `annee`, et `employe`, `compte` ou `assurance` selon la page ; `mois` (1 à 12) avec `releve_bancaire` et `compte`, ou avec `impot_source` et `employe` pour ouvrir le détail du chiffre ; `employe` avec `salaires/assurances` et `assurance` = `lpp` : ses douze mois ; `ligne` (numéro) ou `date` (`15.03.2026`, sinon le jour le plus proche) avec `banques` ou `releve_bancaire` et `compte` ; `vue` = `employes` ou `employe` avec `banques` : les versements par employé, tous comptes réunis |
| `lire` | | |
| `modifier_employe` | `employe`, `annee`, `changements`, `mots` (les mots de V) | |
| `nouvel_employe` | `nom`, `annee`, `mots` | |
| `retirer_employe` | `employe`, `mots` | |
| `noter` | `texte`, `mots` | `etat` (`note` sinon, `a_faire`, `fait`), `employe`, `page`, `annee` (toutes les années sinon). La réponse donne `note`, son numéro |
| `modifier_note` | `note` (numéro), `mots` | ce qui change : `texte`, `etat`, `employe`, `page`, `annee` |
| `effacer_note` | `note` (numéro), `mots` | |
| `corriger_banque` | `compte`, `annee`, `changements`, `mots` | |
| `ajouter_releve` | `fichier`, `mots` | `compte` (`BCV-CHF`), si le fichier ne le dit pas |
| `modifier_assurance` | `assurance`, `annee`, `changements`, `mots` | |
| `lancer` | `quoi`, `mots` | selon `quoi`, voir plus bas |
| `ouvrir` | `quoi` | selon `quoi`, voir plus bas |
| `ajouter_journal` | `date` (`15.03.2026`), `evenement`, `mots` | `categorie` (« Autre » sinon), `lien`, `montant` |
| `changer_annee_comptable` | `annee`, `changements`, `mots` (gardés comme motif) | `date` (aujourd'hui sinon) |
| `changer_regle` | `faire` (`annuler`, `retablir`, `reporter`), `partenaire`, `compte`, `mots` | |
| `annuler` | `demande` (numéro de la demande à annuler), `mots` | |
| `verrouiller` | `page`, `mots` (la phrase de V), `ordre_le` (quand V l'a écrite) | comme `montrer`. `releve_bancaire` exige `compte` et `mois` : prend aussi les mois ouverts d'avant. `impot_source` exige `mois`, avec la même règle. `salaires/assurances` avec `assurance` = `lpp`, `employe` et `mois` : un mois d'un employé ; sans `employe`, toute l'année |
| `deverrouiller` | `page`, `mots` | comme `verrouiller`, mais un seul mois à la fois. `impot_source` sans `mois` : une année verrouillée en entier |

La réponse à `lire` contient aussi `notes` : toutes les notes avec leur numéro.

Un changement d'employé dit quoi `faire` :

| `faire` | Contient |
|---|---|
| `changer` | `section`, `ligne`, `champ`, `avant`, `apres` |
| `ajouter` | `section`, `valeurs` (champ et texte) |
| `retirer` | `section`, `ligne`, `avant` (première case de la ligne) |
| `mois` | `mois` (1 à 12), `avant`, `apres` (numéros de contrat) |
| `pdf` | `ligne` du contrat, `fichier` |

Un changement de Banques contient `numero` (de la ligne), `champ`, `avant` (la valeur affichée) et `apres`, en texte. Champs : `libelle_corrige`, `partenaire`, `categorie`, `sous_categorie`, `employe`, `periode`, `note`, et `etiquettes` pour un versement de « Par employé » (`avant` : le texte affiché, donné dans `versements` par la réponse ; `apres` : « Salaire novembre, Bonus »), écrites dans la note sans effacer le reste. La même valeur dans `avant` et `apres` accepte une proposition.

Un changement d'assurance dit quoi `faire`. `des` est le premier mois de la série de taux (1 pour toute l'année) :

| `faire` | Contient |
|---|---|
| `changer` | `des`, `code` (donné par `lire`, dans `libelles`), `avant`, `apres` |
| `serie`, `retirer_serie` | `des` (2 à 12) |
| `employe`, `retirer_employe` | `nom` (LPP seulement) |
| `pdf` | `fichier` |

`lancer` accepte dans `quoi` :

| `quoi` | Il faut aussi | Peut avoir |
|---|---|---|
| `reconciliation`, `tableau_de_bord` | | |
| `import_documents` | | `types` : `{"divers.pdf p.1": "annexe"}` pour les pages que la réponse précédente a citées |
| `lire_documents`, `fiche_fiduciaire`, `exporter_etapes`, `sortir_paye` (Salaires ; `sortir_paye` = « Sortir le document » de Fiches et payé) | `annee` | |
| `refaire_releve`, `exporter_banque` | `annee`, `compte` | |
| `construire_annee` | `annee` | `effacer_changements` (`true`) si l'année existe déjà |

La réconciliation et l'import répondent d'abord `commencée`, puis `faite` ou `refusée` à la fin.

`ouvrir` accepte dans `quoi` : `rapport`, `rapport_excel`, `pieces_a_comptabiliser`, `pieces_renommees`, `corrections`, `apprentissage`, `societe` ; avec `annee` : `classeur_paie`, `fiche_salaires`, `fiche_fiduciaire`, `listes_annee` ; `contrat` avec `annee`, `employe` et `ligne` (numéro du contrat) ; `assurance` avec `annee` et `assurance` ; `document_source`, `document_classeur`, `document_page` avec `document` (nom du fichier importé).

Un changement de l'année comptable a `faire`, `liste` (`PlanComptable`, `Partenaires`, `Brevets`, `Projets`, `Revenus`) et `element` (code, nom ou identifiant), puis :

| `faire` | Contient aussi |
|---|---|
| `modification` | `champ`, `avant`, `apres` |
| `ajout` | `valeurs` (champ et texte) |
| `retrait` | |
| `suggestion` | `champ` (vide pour un ajout ou un retrait) : applique ce que `lire` donne dans `suggestions` sur la page `annee` |

La réponse a `etat` (`commencée`, `en attente`, `faite`, `refusée`, `abandonnée`, `interrompue`), `message`, `montre` (page, année, employé, verrouillée ou non), et selon la demande `changements`, `cases` ou `texte`. Pour la LPP, `mois_verrouilles` donne les mois verrouillés de chaque employé.
La trace garde en plus la demande entière et de quoi annuler : les données d'un employé ou d'une assurance avant et après, ou le lot du journal de Banques : c'est ce qui permet d'annuler.

## Partage entre plusieurs PC

| Chemin | Contenu | Écrit par |
|---|---|---|
| `presence/<PC>.json` | Un fichier par PC où Reconsigliere est ouvert : nom du PC (`pc`) et dernière heure vue (`vu`) | [presence](modules/presence.md) |
| `versions_ancien_pc/<PC>/…` | Fichiers de l'ancien dossier local qui différaient de ceux du OneDrive. À comparer à la main ; jamais lus par le programme | [nuage](modules/nuage.md) |

## Hors du dossier de travail

| Chemin | Contenu | Module |
|---|---|---|
| `%APPDATA%\Reconsigliere\reglages.json` (Linux : `~/.config/Reconsigliere/`) | `dossier_travail`, `cle_api_anthropic`, `modele_ia`, `onedrive_refuse` (passage au OneDrive refusé), `annee` (année choisie en haut de la fenêtre), `fenetre` (place et taille de la fenêtre, écrites par [place_fenetre](modules/place_fenetre.md)), `tableaux` (`zoom`, et `largeurs` des colonnes de chaque tableau, écrits par [tableaux](modules/tableaux.md)) | [installation](modules/installation.md) |
| `%LOCALAPPDATA%\Reconsigliere\` | `app/`, `app.ancien/` (version d'avant, pendant une mise à jour), `version.txt`, `branche.txt`, `requirements.installe`, `journal.txt` | [windows.demarrer](modules/windows/demarrer.md), [installer](modules/windows/installer.md) |

## Contrat entre l'import et l'Assistant société

Le classeur écrit par l'import et lu par les exercices est le seul format partagé entre deux parties du programme.
Changer une colonne demande de changer [importation.sorties](modules/importation/sorties.md) (`COLONNES`) et
[exercices](modules/exercices.md) (`lire_imports`) dans la même modification.

| Onglet | Colonnes |
|---|---|
| `meta` | `cle`, `valeur` (société, dates, devise, fichier source, empreinte, modèle IA, appels et tokens) |
| `pages` | `page`, `type`, `methode` (regles, continuite, ia, manuel, a_verifier, illisible), `score`, `source` |
| `controles` | `controle`, `resultat` (ok, ecart), `detail` |
| `plancomptable` | `code`, `nom`, `type`, `exercice`, `source` |
| `grandlivre` | `date`, `compte`, `libelle_compte`, `piece`, `partenaire`, `libelle`, `debit`, `credit`, `exercice`, `source` |
| `bilan`, `compteresultat` | `rubrique`, `compte`, `libelle`, `montant`, `colonne_exercice_precedent`, `niveau`, `exercice`, `source` |
| `annexe` | `page`, `texte`, `source` |

Règles : `exercice` entier (pour le grand livre, l'année de la date) ; `code` et `compte` en texte ; `debit` et `credit` positifs ou vides ;
`partenaire` vide si absent ; bilan et compte de résultat gardent le signe du document.
Les exercices ne lisent aujourd'hui que `plancomptable` et `grandlivre`.
