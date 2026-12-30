# config.py : les réglages du programme

## À quoi il sert

Tient les réglages communs : où se trouve le dossier de travail et ses sous-dossiers, la devise (`CHF`),
les tolérances et les seuils du rapprochement, et les noms de colonnes reconnus dans les Excel des banques
et de la comptabilité. C'est le seul endroit où ces valeurs sont écrites.

## Ce qu'il lit

Rien. Ses valeurs sont dans le code. `definir_racine(dossier)` est appelée au démarrage avec le dossier
de travail mémorisé (voir [installation](installation.md)) et recalcule tous les chemins `entrees/…` et `sorties/…`.

## Ce qu'il écrit

Rien sur le disque. Il fournit aux autres modules :

- les chemins : `RACINE`, `DOSSIER_FACTURES`, `DOSSIER_TRANSACTIONS`, `DOSSIER_INFOS_BANCAIRES`,
  `DOSSIER_COMPTABILITE`, `FICHIER_CORRECTIONS`, `DOSSIER_SORTIES`, `DOSSIER_PDF_RENOMMES`, `DOSSIER_A_COMPTABILISER` ;
- `DEVISE = "CHF"` ;
- `TOLERANCE_MONTANT = 0.01`, `TOLERANCE_JOURS = 15`, `SEUIL_SUR = 60`, `SEUIL_A_CONFIRMER = 40` ;
- `TOLERANCE_JOURS_INFOS = 3` : écart de jours accepté entre une transaction et sa ligne dans les infos bancaires ;
- `CENTIME = 0.005` (deux montants égaux), `SEUIL_EN_ORDRE = 0.05` (salaires : écart « en ordre »), `ARRONDI_SALAIRES = 0.05` (cotisations et salaire du mois aux 5 centimes), `JOURS_PAR_SEMAINE = 5` (vacances des employés),
  `TOLERANCE_EQUILIBRE = 0.01` (débit et crédit d'un document) ;
- `SALAIRES_DEPUIS_LES_PAGES = True` : Salaires prend ses chiffres dans les pages vérifiées ; `CATEGORIE_SALAIRES` : la catégorie de Banques qui veut dire « salaire » ;
- `SEUIL_REGLE = 3` : corrections identiques de compte avant qu'une règle apprise s'applique seule ([apprentissage](apprentissage.md)) ;
- `TELECOMMANDE_LECTURE = 1`, `TELECOMMANDE_VALABLE = 120`, `TELECOMMANDE_ATTENTE = 600` : secondes entre deux regards, âge maximum d'une demande, attente maximum de V ([telecommande](telecommande.md)) ;
- `ALIAS_COLONNES` : pour chaque champ (date, montant, débit, crédit, libellé, IBAN, référence, partenaire, fichier, statut),
  les en-têtes de colonnes acceptés ;
- les chemins des salaires : `DOSSIER_SALAIRES` (`entrees/08_salaires`), `DOSSIER_FICHES_SALAIRES` (`entrees/08_salaires/fiches`), `DOSSIER_LECTURES_SALAIRES` (`entrees/08_salaires/lectures`),
  `DOSSIER_SORTIES_SALAIRES` (`sorties/salaires`) ;
- les chemins des banques : `DOSSIER_BANQUES` (`entrees/09_banques`), `DOSSIER_SORTIES_BANQUES` (`sorties/banques`) ;
- le chemin des assurances : `DOSSIER_ASSURANCES` (`entrees/12_assurances`) ;
- le chemin des données des employés : `DOSSIER_EMPLOYES` (`entrees/13_employes`) ;
- le chemin des fiches de salaire d'Odoo : `DOSSIER_FICHES_ODOO` (`entrees/14_fiches_odoo`) ;
- le chemin des notes : `DOSSIER_NOTES` (`entrees/15_notes`) ;
- les chemins des vérifications : `DOSSIER_VERIFICATIONS` (`entrees/11_verifications`), `DOSSIER_SORTIES_VERIFICATIONS` (`sorties/verifications`) ;
- `CHEMIN_TESSERACT` et `LANGUES_OCR` pour la lecture des images.

## Ce qui casse si on le change

- **Seuils et tolérances** : changent directement les statuts de la réconciliation. Monter `SEUIL_SUR` fait passer des
  transactions de « À comptabiliser » à « À confirmer » ; baisser `SEUIL_A_CONFIRMER` propose plus de PDF, avec plus d'erreurs.
  `TOLERANCE_JOURS` sert aussi à reconnaître une ligne déjà comptabilisée. Voir [rapprochement](rapprochement.md) et la décision D2 de
  [decisions.md](../decisions.md).
- **Les quatre tolérances de contrôle** servent à toutes les parties du programme : en changer une la change partout. Un taux d'assurance n'est jamais ici, il
  vient de la page Assurances. Le contrôle `outils/contrats.py` refuse qu'une de ces valeurs soit réécrite dans un autre module.
- **SALAIRES_DEPUIS_LES_PAGES** : mis à `False`, les virements, les bruts et l'impôt reviennent tous au classeur de paie. Rien n'est effacé.
- **ALIAS_COLONNES** : retirer un nom fait disparaître la colonne correspondante d'un relevé (montant ou date absents = la ligne est ignorée).
  Ajouter un nom trop général (par exemple `compte` pour l'IBAN) peut mal associer une colonne.
- **Noms des dossiers** dans `definir_racine` : doivent rester identiques à ceux de [installation](installation.md) (`DOSSIERS`),
  sinon les fichiers déposés ne sont plus trouvés. Un dossier de travail existant garde ses anciens noms : renommer casse les installations existantes.
- **DEVISE** : écrite dans les noms de PDF renommés, les rapports et le classeur d'import. Le programme ne convertit aucune devise.
- Presque tous les modules l'importent : voir la liste « Utilisé par » ci-dessous.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/config.py` (104 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** [__main__](__main__.md), [apprentissage](apprentissage.md), [assurances](assurances.md), [banques.copie](banques/copie.md), [banques.etiquettes](banques/etiquettes.md), [banques.export](banques/export.md), [banques.lecteurs](banques/lecteurs.md), [banques.officiel](banques/officiel.md), [banques.travail](banques/travail.md), [chaine](chaine.md), [chargement](chargement.md), [controle_canton](controle_canton.md), [copies](copies.md), [corrections](corrections.md), [employes](employes.md), [fenetre](fenetre.md), [importation.catalogue](importation/catalogue.md), [importation.extracteurs](importation/extracteurs.md), [importation.pages](importation/pages.md), [importation.pipeline](importation/pipeline.md), [impot_source](impot_source.md), [lpp](lpp.md), [notes](notes.md), [onglet_apprentissage](onglet_apprentissage.md), [onglet_banques](onglet_banques.md), [onglet_fiches](onglet_fiches.md), [onglet_impot_source](onglet_impot_source.md), [onglet_salaires](onglet_salaires.md), [pdf_extraction](pdf_extraction.md), [pilote](pilote.md), [pilote_actions](pilote_actions.md), [rapprochement](rapprochement.md), [resultats](resultats.md), [salaires.bruts](salaires/bruts.md), [salaires.calcul](salaires/calcul.md), [salaires.etapes](salaires/etapes.md), [salaires.export_etapes](salaires/export_etapes.md), [salaires.fiche](salaires/fiche.md), [salaires.fiches_odoo](salaires/fiches_odoo.md), [salaires.lecture_etapes](salaires/lecture_etapes.md), [salaires.lecture_paie](salaires/lecture_paie.md), [salaires.lectures](salaires/lectures.md), [salaires.paiements](salaires/paiements.md), [salaires.paye](salaires/paye.md), [salaires.reconciliation](salaires/reconciliation.md), [societe](societe.md), [sorties](sorties.md), [telecommande](telecommande.md), [verification](verification.md), [vue_chaine](vue_chaine.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `definir_racine` : Change le dossier de travail (celui qui contient entrees et sorties).
<!-- fin-auto -->
