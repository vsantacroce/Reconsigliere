# Banques : « Relevé bancaire », verrouillé mois par mois

État : proposée à V le 28.12.2026. Rien n'est codé avant sa réponse.

## But

Demande de V : une page qui sert seulement à être certain que toutes les transactions de chaque mois sont là, compte par compte, avec les libellés de la
banque. V verrouille les mois terminés et avance au fur et à mesure. Les libellés, les partenaires et le reste se travaillent dans un autre onglet.

## La page

- Banques a trois pages : **Relevé bancaire**, **Travail**, **Historique**. « Relevé bancaire » remplace « Liste officielle », « Travail » remplace « Liste de travail ».
- Relevé bancaire : une ligne par mois (solde au début, entrées, sorties, solde à la fin, nombre d'écritures, état). Un clic sur un mois montre dessous ses
  écritures, telles que la banque les donne. Rien n'y est modifiable.
- Un seul bouton : « Verrouiller jusqu'à novembre ». Il verrouille d'un clic le mois choisi et tous les mois ouverts d'avant.
  « Déverrouiller » rouvre le mois choisi, d'un clic. Pas de phrase d'explication sur la page.

## Quand un mois est complet

| État | Condition | Verrou |
|---|---|---|
| Complet | Une écriture plus récente que la fin du mois existe et tous les soldes se suivent jusqu'à elle, janvier de l'année suivante compris | oui |
| En cours, jusqu'au JJ.MM | Le relevé s'arrête dans ce mois et le mois n'est pas terminé au calendrier | non |
| Fin non prouvée | Le mois est terminé, mais aucune écriture ne vient après | oui, seulement en choisissant ce mois ; V juge |
| Il manque des écritures | Un solde ne découle pas du précédent | non, la ligne en cause est montrée |

Un mois sans écriture entre deux mois est complet si le solde n'a pas bougé.

## Un nouveau relevé

- Il ajoute la suite. Un mois verrouillé ne bouge pas.
- S'il contredit un mois verrouillé (écriture en plus, en moins, date, montant ou solde différent), rien n'est ajouté et la ligne en cause est montrée.
- S'il donne plus de détails pour un mois verrouillé (noms, références), ils vont dans Travail. La page du mois verrouillé reste telle quelle.

## Travail

- Reprend la liste de travail d'aujourd'hui avec toutes ses corrections, plus un champ « Libellé » que V peut faire changer. Le libellé de la banque reste dans Relevé bancaire.
- Les mois pas encore verrouillés y sont visibles, en orange.
- Le verrou par année de Travail existe toujours, sous le même nom (`banques/COMPTE/AAAA`). Il attend que les douze mois soient verrouillés.

## Contrats : avant, après, pages touchées

| Page | Avant | Après |
|---|---|---|
| Banques : Relevé bancaire | n'existe pas | entre : relevés de la banque ; sort : transactions et soldes de chaque mois. N'attend aucune page. Une page à verrouiller par compte et par mois |
| Banques : Travail | « Banques » ; entrent : relevés de la banque, corrections dictées | entrent : Relevé bancaire (les douze mois), corrections dictées ; sort la même chose, plus le libellé corrigé |
| Salaires 5. Payé par la banque | lit « Banques » | lit « Banques : Travail », mêmes chiffres |

Aucune autre page ne change de contrat. La chaîne gagne une case, avant Travail.

## Approches

1. **Un verrou par mois** (retenue) : chaque mois a sa copie et son historique, comme les autres pages. On peut rouvrir un seul mois.
2. Une date « verrouillé jusqu'au » par compte : plus simple, mais rouvrir mars rouvrirait tout ce qui suit.
3. Un fichier de relevé verrouillé entier : ne répond pas à la demande, un relevé couvre plusieurs mois et s'arrête parfois au milieu de l'un d'eux.
