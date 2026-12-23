# Onglet Banques : conception

Date : 23.12.2026. Statut : à approuver par V. Rien n'est codé.

## Intention

V veut, par banque et par année, la liste de toutes les transactions officielles, jamais modifiée, et une deuxième liste où chaque
transaction reçoit un partenaire, une catégorie et une explication. V corrige en parlant à Claude ; la correction passe dans
Reconsigliere, où V la voit tout de suite, et Reconsigliere garde la trace de ce qui a été fait. Cette liste de travail alimentera
ensuite l'onglet Salaires (payé par la banque).

## Buts

- Onglet « Banques » : choix du compte et de l'année, totaux, liste officielle, liste de travail, historique.
- Preuve que la liste officielle est complète : solde initial + mouvements = solde final.
- Chaque correction dictée à Claude apparaît dans la fenêtre sans rien recharger, avec sa date et son motif.
- Export Excel des deux listes et de l'historique.

## Non-buts

- L'onglet Salaires par étapes (conception séparée, juste après).
- Écrire dans Odoo ; se connecter à une banque ; convertir les devises (chaque compte garde sa devise).
- Remplacer l'onglet Réconciliation (factures contre transactions) : il ne change pas.
- Lire les relevés en PDF : les CSV et Excel existent pour les 7 comptes de 2025.

## À éviter à tout prix

- Qu'une correction change une date ou un montant officiel.
- Qu'un paiement groupé soit compté en total et en détail.
- Qu'une correction soit perdue ou refusée sans que V le voie.

## Approches

1. **V corrige en parlant à Claude, Claude dépose la correction, Reconsigliere la contrôle, l'affiche et la garde (choix de V,
   23.12.2026).** Demande que le PC soit allumé avec l'application Claude ouverte pour déposer une correction.
2. Corriger dans la fenêtre : historique complet aussi, mais V doit saisir ligne par ligne.
3. Corriger dans Excel : habituel, mais un montant peut être modifié par erreur et les changements ne sont pas datés un à un.
4. Corriger dans Odoo : le programme ne ferait que lire des exports refaits à chaque fois.

## Ce que V voit (chiffres fictifs)

    Banques     Compte [ZKB-CHF]   Année [2025]      [Ajouter un relevé]  [Exporter en Excel]
    Solde initial 10'000.00 | Entrées … | Sorties … | Solde final 50'000.00 | Contrôle : juste
    [ Liste officielle ]  [ Liste de travail ]  [ Historique ]
    N°    Date        Libellé           Montant     Partenaire      Catégorie   État
    12    24.12.2025  Salaires (2)      -9'000.00
    12.1                                -5'000.00   Employé A       Salaires    validé
    12.2                                -4'000.00   Employé B       Salaires    proposé

- Le numéro ne change jamais. V peut dire : « ZKB 2025, numéro 12.1, c'est le salaire de décembre ».
- Un écran « Tous les comptes » montre une ligne par compte pour l'année : soldes, entrées, sorties, contrôle, lignes à compléter.
- Filtres : à compléter, proposé, validé ; recherche par texte ou montant.
- Historique : date et heure, numéro, champ, ancienne valeur, nouvelle valeur, auteur, motif. Bouton « Annuler ce changement ».
- La saisie directe dans la fenêtre n'est pas prévue ; seule l'annulation y est possible.

## Le chemin d'une correction

1. V dit la correction à Claude, ou demande à Claude de proposer les partenaires manquants.
2. Claude écrit un petit fichier « lot » dans le dossier OneDrive de Reconsigliere.
3. Reconsigliere surveille ce dossier toutes les 3 secondes quand il est ouvert, et à chaque ouverture.
4. Il contrôle chaque changement du lot, l'affiche dans la liste de travail (ligne surlignée) et dans l'historique.
5. Un changement impossible est montré « refusé » avec sa raison ; les autres changements du lot passent.

État d'une valeur : **validé** si V l'a dictée ou acceptée ; **proposé** si Claude ou une règle l'a trouvée seul. Une proposition ne
remplace jamais une valeur validée. Claude fait lui-même les propositions dans la discussion : aucune clé d'IA n'est nécessaire dans
le programme. Les règles connues (IBAN déjà vu, puis mot du libellé) passent avant Claude.

## Données (dans le dossier de travail)

    entrees/09_banques/<COMPTE>/<AAAA>/
      releves/        copie du fichier de la banque, telle quelle, avec son empreinte
      officiel.csv    liste officielle, écrite seulement par l'import
      etat.json       soldes, empreintes, devise, date des imports
      journal/        un fichier par lot de corrections, jamais modifié ni effacé
    sorties/banques/Banque_<COMPTE>_<AAAA>.xlsx

- `officiel.csv` : `numero`, `parent`, `date`, `date_valeur`, `libelle`, `contrepartie`, `iban`, `reference`, `montant`, `solde`,
  `id_banque`, `source`.
- La liste de travail n'est pas un fichier : elle est recalculée à partir de la liste officielle et du journal. Elle ne peut donc
  pas s'écarter des montants officiels.
- Lot : `lot`, `le`, `auteur` (`V`, `Claude`, `regle`), `demande` (les mots de V), `changements` : `numero`, `champ`, `ancienne`,
  `nouvelle`, `etat`, `motif`. Nom du fichier : date, heure et identifiant unique ; deux PC ne peuvent pas écrire le même.
- Champs modifiables : `partenaire`, `categorie`, `sous_categorie`, `employe`, `periode` (mois concerné), `note`. Tout autre champ est refusé.
- `ancienne` doit être la valeur actuelle ; sinon le changement est refusé, pour ne pas écraser une correction plus récente.
- Annuler ajoute un lot inverse ; rien n'est effacé.
- Si l'empreinte de `officiel.csv` ne correspond plus, l'onglet le dit et propose de le refaire depuis `releves/`.

## Import d'un relevé

- Lecteurs : CSV ZKB, CSV Revolut, et un Excel simple (Date, Libellé, Partenaire, Montant, Solde courant) pour BCV.
- Pour ZKB, le CSV et non le fichier camt.053 : seul le CSV donne les noms dans un paiement de salaires groupé.
- Paiement groupé : la ligne de total est officielle ; les détails sont des sous-lignes (12.1, 12.2). Les totaux ne comptent que
  les lignes principales. La somme des détails doit être égale au total, sinon la ligne est signalée.
- Identité d'une ligne : référence de la banque ; à défaut date, montant, libellé et solde. Deux paiements identiques le même jour
  restent deux lignes.
- Ajouter un relevé plus récent ajoute les nouvelles lignes. Si une ligne déjà officielle a changé, rien n'est importé et la
  différence est montrée.
- Contrôles : continuité du solde ligne par ligne, solde final, lignes illisibles. Un relevé en écart est importé avec un
  avertissement visible, jamais en silence.
- CSV abîmé par Excel : un montant comme 26.10 y devient « 26.oct ». Il est rétabli seulement si la somme du groupe retombe
  exactement sur le total ; la réparation est notée. Sinon la ligne est signalée et un nouvel export est demandé.

## Reprise de la liste annotée 2025

Les partenaires et catégories de la liste annotée de V deviennent le premier lot du journal, à l'état validé. Rapprochement par
référence de banque, puis date et montant. Les lignes sans correspondance unique sont listées, pas devinées. Une ligne de
total déjà détaillée n'est pas reprise.

## Vérification faite sur les vrais fichiers (hors dépôt)

CSV ZKB-CHF 2025 : 174 lignes principales, dont 23 groupes et 92 détails ; aucune rupture de solde ; ouverture et clôture exactes.
Trois montants de détail ont été abîmés par Excel.

## Réalisation

- Paquet `banques/` : `lecteurs`, `officiel`, `journal`, `travail`, `export` ; fenêtre `onglet_banques.py`, placée après Réconciliation.
- Écritures par `nuage.reessayer` ; un lot à moitié synchronisé est relu au passage suivant, pas refusé.
- Tests sur données fictives : paiement groupé, doublon réel, ligne changée, champ interdit, ancienne valeur dépassée, annulation,
  montant abîmé, lot incomplet.
- Documentation dans la même modification : pages des modules, `donnees.md`, `decisions.md`, `CHANGEMENTS.md`.

## Choix faits par Claude, à corriger si besoin

- Banques avant Salaires.
- La fenêtre affiche et annule, mais ne sert pas à saisir.
- Les propositions de Claude restent « proposé » jusqu'à l'accord de V.
- Première année reprise : 2025, les 7 comptes.
