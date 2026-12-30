# assurances.py : les taux de chaque assurance, par année

## À quoi il sert

Garde, pour chaque assurance et chaque année, les taux et le PDF qui les prouve. Sept assurances : AVS / AI / APG, chômage (AC), PC Familles,
allocations familiales, accidents (LAA), perte de gain maladie (PGM) et LPP. Une page = une assurance et une année.

- Les taux sont en pour cent, avec une part employé et une part employeur. La LPP est un montant en CHF par mois et par employé.
- Un taux qui change en cours d'année donne une deuxième série, valable dès un autre mois.
- Une case vide n'est pas un zéro : une page qui en a ne peut pas être vérifiée.
- La première fois, les cases reprennent les taux du classeur de paie de l'année ; rien n'est enregistré sans toi.
- Les quatre assurances de la caisse AVS partagent la même notice : choisir le PDF sur l'une l'ajoute aux autres qui n'en ont pas.

`du_jour(annee)` est la porte par laquelle le calcul reçoit les taux : la copie d'une page vérifiée, sinon les taux enregistrés si aucune case n'est vide (pour la LPP, avec la copie des mois verrouillés). `verifiees(annee)` ne rend
que les copies vérifiées et intactes.

## Ce qu'il lit

- `entrees/12_assurances/AAAA/ASSURANCE.json` : les taux et le nom du PDF.
- `entrees/12_assurances/documents/*.pdf` : les PDF, contrôlés par leur empreinte avant d'être montrés.
- L'historique des pages vérifiées ([verification](verification.md)).
- La dernière lecture du classeur de paie, seulement pour la première proposition.

## Ce qu'il écrit

Les deux mêmes endroits, après « Enregistrer les taux » ou « Choisir le PDF… ». Un PDF n'est jamais remplacé : un nouveau s'ajoute à côté.
Rien n'est écrit si la page est vérifiée, ou si un mois verrouillé de la LPP changerait ([lpp](lpp.md)) ; l'essai est noté dans le journal de la page.

Pour annuler une modification demandée à Claude, `remettre` remet le contenu d'avant (`brutes`) de chaque assurance touchée, à l'identique.

## Ce qui casse si on le change

- **`remettre`** refuse si une seule des assurances touchées a changé depuis : annuler effacerait ce changement. Un PDF ajouté reste dans `documents`, sans servir.

- **Les codes des taux** (`AVS SAL`, `AANP SAL`, `LAAC EMP`…) sont ceux du classeur de paie et du calcul ([salaires.calcul](salaires/calcul.md)) : en
  changer un fait disparaître la cotisation du calcul.
- **Les clés des assurances** (`avs`, `laa`…) sont des noms de fichiers et de pages vérifiées : les changer fait perdre les badges.
- **`TAUX_MAX`** (10 %) attrape un taux en pour mille recopié tel quel, par exemple 14.09 au lieu de 1.409.
- **L'empreinte du PDF** est gardée dans la copie vérifiée : on sait toujours quel document a servi.
- **Le nom d'un employé** dans la page LPP doit être écrit comme dans le classeur de paie, sinon sa LPP n'est pas déduite ; le calcul le signale.
- Les nombres marqués « valeur fixe » dans le code sont des réglages internes avec leur raison ; aucun n'est un taux ni un montant comptable.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/assurances.py` (325 lignes)
- **Dépend de :** [config](config.md), [copies](copies.md), [lpp](lpp.md), [nuage](nuage.md), [verification](verification.md)
- **Utilisé par :** [chaine](chaine.md), [lpp](lpp.md), [onglet_assurances](onglet_assurances.md), [pilote](pilote.md), [pilote_actions](pilote_actions.md), [saisie_assurance](saisie_assurance.md), [salaires.calcul](salaires/calcul.md), [vue_lpp](vue_lpp.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `FormatInconnu` : Le fichier des taux ou le PDF n'est pas lisible.
- `SaisieInvalide` : Une case ne contient pas un nombre acceptable.
- `Assurance`
- `page` : Le nom de la page dans l'historique des vérifications.
- `titre`
- `chemin`
- `annees` : Années qui ont des taux enregistrés ou un historique de vérification.
- `lignes` : [libellé, code employé, code employeur] ; pour la LPP, une ligne par employé.
- `codes_lpp`
- `libelles` : {code : libellé complet} de toutes les cases de la page.
- `lire` : Tout ce que la page montre, ou None si rien n'est enregistré pour cette année.
- `manquants` : Les cases vides : une page qui en a ne peut pas être vérifiée.
- `a_verifier` : Le contenu si toutes ses cases sont remplies.
- `nombre` : « 4.35 », « 4,35 % » ou « 148'200 » → nombre ; case vide → None.
- `enregistrer` : Remplace les séries de taux de la page. Refusé si elle est vérifiée.
- `lire_pdf`
- `garder_pdf` : Copie le PDF dans le programme et l'attache à la page. La notice de la caisse AVS est aussi attachée aux autres pages de la caisse
- `pdf` : (chemin du PDF de la page, problème). Un PDF modifié en dehors du programme est signalé et n'est pas montré.
- `brutes` : {assurance : ce qui est écrit dans son fichier, ou None s'il n'existe pas}, pour le remettre à l'identique.
- `remettre` : Annule une modification : remet `avant`, seulement si ces pages sont encore telles que la modification les a laissées (`apres`).
- `proposer` : Séries à montrer quand rien n'est enregistré : les taux du classeur de paie de l'année, sinon des cases vides.
- `verifiees` : {assurance: contenu vérifié} pour les copies intactes.
- `du_jour` : {assurance: contenu} des pages remplies : la copie vérifiée, sinon les taux du jour. Une page qui a une case vide n'y est pas.
- `valeurs_du_mois` : Les valeurs valables ce mois-là (1 à 12).
- `tableaux`
- `valeurs`
- `exporter`
<!-- fin-auto -->
