# Changements

## 0.43.0 — les notes

- Bouton jaune « Notes » à la fin des onglets : la liste de toutes tes notes. « + » en écrit une.
- Une note est attachée à un employé, à une page ou aux deux, pour une année ou pour toutes. Elle se voit en jaune au-dessus de la page concernée, et chez l'employé quand il est ouvert.
- « À faire » donne une case à cocher. Ce qui est fait est barré et passe à la fin de la liste.
- Tu la modifies ou l'effaces à la main, ou tu la dictes dans la discussion et Claude l'écrit devant toi. « Annuler » marche aussi.
- Une note ne change aucun chiffre et ne touche à aucune page verrouillée.

## 0.42.0 — l'impôt à la source se verrouille par mois

- Salaires, 3. Impôt à la source : un cadenas à côté de chaque mois, pour tous les employés de ce mois. Un clic verrouille, un clic déverrouille.
- « Verrouiller jusqu'à » verrouille d'un coup les mois terminés, jusqu'à celui choisi à côté. Le dernier mois terminé est proposé d'office, le mois en cours reste ouvert.
- Un mois verrouillé garde sa copie, et le dépôt d'un tableau qui le change est refusé. Les autres mois se complètent normalement.
- Quand tu ordonnes un verrou dans la discussion, Claude le pose tout de suite, sans clic de ta part. L'historique dit « par Claude, sur ordre de V », avec ta phrase et sa date. Sans ton ordre, c'est refusé.
- Télécommande : une question qui attend se ferme toute seule si tu utilises le bouton de la page.
- Les douze mois verrouillés : la page est vérifiée. Une année déjà verrouillée en entier le reste, avec son bouton « Déverrouiller ».

## 0.41.0 — la LPP par année, employé par employé

- Salaires, 2. Assurances, LPP : l'année en haut à la place de « Valable dès », et une ligne par employé. Si ses mois sont différents, la ligne montre le plus récent, en orange.
- Un clic sur un nom ouvre ses douze mois. Chaque mois se modifie et se verrouille ; un bouton verrouille tous ses mois remplis.
- « ↓ recopier » remplit les mois suivants qui sont vides, et demande avant de remplacer un autre montant.
- Un mois verrouillé ne peut plus être changé, ni par l'enregistrement, ni par une demande à Claude. Ajouter une facture n'y touche pas.
- Par la télécommande, Claude ouvre un employé de la LPP et ses mois.
- Les mois sans montant sont signalés, jamais comptés comme 0. Tout se voit sans défiler.

## 0.40.0 — la télécommande dans tous les onglets

- Tu l'écris dans la discussion et Claude le lance dans le programme : la réconciliation, l'import des documents, la lecture du classeur de paie, la fiche de la fiduciaire, le document de Fiches et payé, les exports en Excel, le tableau de bord.
- Claude ouvre à l'écran l'Excel ou le PDF que tu demandes : rapport, classeur de paie, contrat d'un employé, assurance, document importé.
- Brevets : Claude ajoute une ligne au journal de la société.
- Année comptable : construire l'année, la modifier, appliquer une suggestion. Le cadenas passe aussi par la télécommande, et c'est toi qui cliques.
- Apprentissage : annuler, rétablir ou reporter une règle.
- Impôt à la source : Claude peut ouvrir le détail d'un chiffre.
- Import par la télécommande : si une page n'est pas reconnue, Claude te demande ce que c'est, puis relance.
- Le programme se rouvre sur le même écran, à la même taille, en plein écran s'il l'était.
- Banques : après deux changements de la même étiquette, on peut annuler le deuxième, puis le premier.
- Relevé bancaire : redemander le mois déjà ouvert remonte à son premier jour.
- « Par employé » : un nom long se lit en entier dans la liste de gauche, et le nom en haut suit toujours la personne choisie.

## 0.39.1 — le mode d'emploi du dossier des fiches d'Odoo

- Le LISEZMOI du dossier des fiches d'Odoo dit que le relevé Excel est lu aussi, pas seulement les PDF. Un LISEZMOI déjà créé n'est pas remplacé.

## 0.39.0 — Banques s'ouvre sur une liste de transactions

- En haut, une carte par compte : son nom, son solde, son nombre de transactions. Un clic l'ouvre, la carte choisie est en bleu.
- « Tous les comptes » montre toutes les transactions de l'année, mois par mois, la plus récente en haut. Un clic mène au relevé du compte et du mois.
- Les entrées et les sorties ont chacune leur colonne, comme sur un relevé de banque.
- Relevé bancaire : les mois à gauche, les transactions du mois à droite, avec les quatre totaux du mois au-dessus. Les totaux des autres mois se voient en faisant défiler la liste des mois.
- Les étapes sont dans l'ordre : 1. Relevé bancaire, 2. Travail, 3. Par employé, puis Historique. Elles se voient dès l'ouverture, « Par employé » compris. Sans compte choisi, Travail montre les soldes et ce qui reste à compléter par compte.

## 0.38.0 — ce qui a été payé et la fiche, sur une seule page

- Salaires, 4. Fiches et payé remplace Fiches Odoo et Payé par la banque. Calcul devient 5, Réconciliation 6.
- Par employé et par mois : payé par la banque, date, fiche d'Odoo, écart et explication, puis les postes de la fiche. Ce que la banque a payé est en haut, sur fond violet, séparé du reste par une ligne vide. La case de l'écart est verte à 0, sinon orange.
- Sous la date, l'étiquette donnée dans Banques : Travail (salaire, bonus…). « À comparer » : elle ne dit pas la même chose que la fiche ; un clic dit quoi.
- La chaîne de Fiches et payé montre ses deux documents de départ, avec leur contenu : les transactions bancaires et les fiches de paie Odoo. « Ouvrir le dossier » mène aux fichiers.
- Un versement va au mois de la fiche qu'il règle, même payé en retard ou en deux fois. Sans nom certain, il reste visible sous « Sans nom ».
- Un clic sur une case montre ses versements et le détail de sa fiche.
- « Sortir le document » écrit un Excel : un total par employé, une ligne par mois avec l'explication, et tous les versements.
- Les versements de salaire pas encore classés dans Banques sont comptés, avec le nom écrit par la banque quand il ne peut désigner qu'une personne.

## 0.36.0 — les fiches de salaire d'Odoo, par employé et par mois

- Salaires, 4. Fiches Odoo lit le relevé Excel des fiches d'Odoo, ou des fiches PDF.
- Un clic sur un employé montre son année, par mois et par poste, avec le total. Les noms restent à gauche.
- Les postes sont toujours les mêmes, avec 0 quand la fiche ne les a pas et « – » quand il n'y a pas de fiche. La case et le mois choisis sont en bleu. Les douze mois et le total tiennent dans l'écran.
- Un mois qui a deux fiches a deux colonnes. Un mois qui a un PDF s'ouvre à côté de ses montants.
- Le classeur de paie sert à comparer. Il reste la source d'un employé qui n'a aucune fiche dans l'année.
- Une fiche illisible, mal rangée ou dont les lignes ne font pas le total est signalée dans « À vérifier ».

## 0.35.0 — Claude modifie Banques et Assurances par la télécommande

- Banques, page Travail : tu dictes une correction, Claude la fait devant toi, sur la bonne ligne. Tu peux aussi lui faire ajouter un relevé.
- Banques : Claude peut aller à une date ou à une ligne, dans Travail et dans Relevé bancaire. Sans écriture ce jour-là, il montre le jour le plus proche. Il peut aussi ouvrir « Par employé » sur une personne, dont le nom s'écrit en haut, et changer les étiquettes d'un versement.
- Relevé bancaire : un autre mois s'ouvre toujours à son premier jour.
- Assurances : les taux, un taux changé en cours d'année, les employés de la LPP et le PDF. Les cases changées sont entourées de bleu.
- « Annuler » remet tout ce qu'une demande a changé. Un relevé ajouté ne s'annule pas.
- Une page verrouillée n'est pas modifiée. Si une seule valeur est refusée, rien ne change.
- Assurances : une page qui montre les taux repris du classeur de paie se quitte sans question tant que tu n'y as rien écrit, aussi par la croix ou en changeant d'année.
- Relevé bancaire : quand la bande de Claude est affichée, les écritures du mois gardent au moins cinq lignes visibles en plein écran.

## 0.34.0 — les versements aux employés, sur fond vert et par employé

- Banques, page Travail : chaque versement envoyé à un employé a un fond vert. Il est reconnu à sa catégorie « Salaires & RH », à l'employé donné, ou au libellé « Debit salary » de la ZKB s'il n'est pas encore classé.
- Le texte garde sa couleur : le fond vert ne veut pas dire « vérifié ». Rien n'est validé et aucun montant ne change.
- Dans Travail, le bouton « Par employé » montre la liste des employés avec le total envoyé. Un clic sur un nom montre tous ses versements, de tous les comptes de l'année. Ceux sans nom sont réunis dans « Sans nom ».
- Chaque versement dit sa nature (salaire, prêt…) et d'où vient le nom : donné, écrit par la banque, rapproché, ou proposé par Claude. Un nom proposé est en bleu ; un clic dit pourquoi.
- À gauche de chaque versement, des étiquettes : « Salaire janvier », « Bonus », « Remboursement », « Prêt »… Un « ? » veut dire déduit, « À préciser » que rien ne le dit. Pour en changer, dicte-les.
- La colonne « Employé » montre aussi le nom écrit dans la sous-catégorie ou par la banque.

## 0.33.1 — une mise à jour qui échoue n'empêche plus d'ouvrir le programme

- Si Windows refuse de mettre la nouvelle version en place, le programme réessaie, puis ouvre la version d'avant. La mise à jour est retentée à l'ouverture suivante.

## 0.33.0 — la télécommande, et le nom de l'employé en haut

- Le nom de l'employé ouvert est écrit en haut, à côté de l'année.
- Tu écris une demande dans la discussion et Claude la fait dans le programme ouvert, devant toi, sans prendre la souris ni l'écran : ouvrir une page, lire ce qui est affiché, modifier Données de l'employé.
- La case changée est entourée de bleu. Une bande dit la valeur d'avant et la nouvelle, avec « Annuler » et « Tout ce que Claude a fait ».
- Si ta saisie n'est pas enregistrée, Claude attend. Une page verrouillée n'est pas modifiée.
- Verrouiller ou déverrouiller par Claude, aussi les mois du Relevé bancaire : le programme te pose la question, et rien ne bouge sans ton clic.
- Données de l'employé : le badge est sur la ligne du haut et les boutons du bas prennent une seule ligne. Les douze mois restent visibles avec la bande de Claude.
- Banques, Assurances et les autres onglets : Claude peut les afficher et les lire, pas encore les modifier.

## 0.32.0 — Relevé bancaire, verrouillé mois par mois

- Banques a trois pages : « Relevé bancaire », « Travail » et « Historique ». Les deux premières remplacent « Liste officielle » et « Liste de travail ».
- Relevé bancaire : une ligne par mois avec les soldes, les entrées, les sorties et le nombre d'écritures. Un clic sur un mois montre ses écritures, avec les libellés de la banque. Rien n'y est modifiable.
- « Verrouiller jusqu'à novembre » verrouille d'un clic tous les mois jusque-là. Un mois pas terminé ou incomplet ne se verrouille pas. « Déverrouiller » rouvre un mois, d'un clic.
- Un nouveau relevé ajoute la suite. S'il apporte une écriture dans un mois verrouillé, il est refusé en entier.
- Travail : un libellé corrigé s'ajoute à côté de celui de la banque. La page se vérifie quand les douze mois du compte sont verrouillés.
- « Tous les comptes » montre jusqu'à quel mois chaque relevé est verrouillé.

## 0.31.0 — relevé Excel avec débit et crédit, noms complétés par un relevé plus détaillé

- Banques lit un Excel avec les colonnes Date, Libellé, Débit, Crédit, Solde, et sa feuille « Détail des groupes » : chaque paiement groupé
  reçoit ses détails. Un détail qui ne correspond à aucun paiement, ou une somme fausse, est signalé.
- Un relevé plus détaillé ajouté après coup (le CSV de la banque) complète les lignes déjà connues : noms, références, détails des paiements groupés.
  Aucune transaction n'est comptée deux fois ; dates, montants, soldes et numéros ne changent pas.
- Un relevé en francs ne peut plus être rangé dans un compte en euros.
- « Refaire la liste officielle » garde les mêmes numéros aussi quand deux relevés ont été ajoutés dans la même seconde.

## 0.30.0 — Contrôle canton

- Nouvel onglet « Contrôle canton », entre « Données de l'employé » et « Salaires » : par employé, le salaire, le bonus, le début et la fin sont-ils les mêmes dans les contrats et sur la fiche du canton ?
  Un clic montre les mois différents, avec les deux montants.
- « égal » est bleu, et vert seulement quand tu as vérifié l'impôt et la page de l'employé. « différent » est rouge.
- La fiche du canton n'a que des mois : le début et la fin sont comparés par mois, pas par jour.
- 6. Calcul est bloqué par un écart lu dans cet onglet : aussi un début, une fin, ou une personne qui n'est que d'un côté. Les carrés d'Impôt à la source restent. Aucun montant ne change.
- Les boutons des onglets sont sept par ligne au lieu de six.

## 0.29.0 — le détail d'un chiffre, au clic

- Salaires 3. Impôt à la source : un clic sur un montant ouvre une petite fenêtre à côté. Elle montre le salaire, le bonus et le total à côté du contrat, puis le barème,
  l'impôt et les corrections. Sur la ligne « Total », elle montre chaque employé.
- Un clic ailleurs, ✕ ou Échap la ferme. Elle ne change rien et marche aussi sur une page verrouillée.
- Un clic sur le nom ou sur un carré fait la même chose qu'avant. Aucun calcul ne change.

## 0.28.5 — Impôt à la source se verrouille sans attendre les employés

- Salaires 3. Impôt à la source est une page source : tu la verrouilles quand ses chiffres sont ceux du canton. Elle n'attend plus les pages des employés,
  et un écart avec un contrat ne bloque plus son verrou. Un contrat modifié ensuite ne la touche plus.
- Les écarts restent en rouge sur la page. Ils bloquent maintenant 6. Calcul, qui réunit l'impôt et les contrats ; la raison est écrite à côté du bouton.
- Un carré est vert si les montants sont égaux et que tu as vérifié les deux pages, l'impôt et l'employé. Aucun montant ne change.

## 0.28.4 — moins de texte sur les pages

- La phrase sous le titre et la phrase en haut de chaque onglet n'existent plus.
- Sous le badge, la longue liste des pages à vérifier n'est plus affichée. « Vérifie d'abord les pages d'avant. » reste à côté du bouton gris.
  La liste est dans la chaîne : un clic sur la case de la page, en bas.
- Les totaux, les légendes de couleurs, les alertes et les erreurs ne changent pas. Aucun calcul ne change.

## 0.28.3 — déverrouiller d'un clic, sans motif

- « Déverrouiller » ne demande plus de motif, dans tous les onglets et pour le cadenas de chaque employé. Un clic suffit.
- Année comptable : « Rouvrir » non plus. Le motif d'une modification demandée dans les listes de l'année ne change pas.
- Le journal garde la date de chaque déverrouillage. Les motifs déjà écrits restent lisibles.

## 0.28.2 — lignes vides et fin des contrats dans Données de l'employé

- Impôt à la source, état civil, enfants, primes et contrats : une ligne ajoutée avec « + » et laissée vide ne bloque plus « Enregistrer », elle est ignorée.
  Une ligne remplie à moitié est toujours refusée.
- Une ligne peut avoir une date de n'importe quelle année, depuis la page de n'importe quelle année. Une ligne de 2027 écrite sur la page 2026 y reste visible,
  avec « compte dès 2027 », et ne change pas les chiffres de 2026. Si 2027 est verrouillée, l'enregistrement est refusé et le programme dit de déverrouiller 2027.
- La molette de la souris ne change plus la valeur d'un menu, dans aucun onglet. Elle pouvait changer l'état civil pendant que tu faisais défiler la page.
- Ajouter ou retirer une ligne ne fait plus remonter la page : les autres lignes restent sous tes yeux.
- Données de l'employé : un contrat qui finit au 31 décembre ou plus tard affichait « sans fin » dans les douze mois. La colonne « Fin » montre maintenant sa date,
  aussi quand la page est vérifiée. « Sans fin » veut dire que la case est vide. Aucun montant ne change.
- Dans l'Excel d'une page vérifiée, ces mois disent « pas avant le 31.12 » au lieu de « sans fin ».

## 0.28.1 — une page de Salaires vide dit ce qui lui manque

- Quand le classeur de paie est dans le dossier mais pas encore lu, les pages demandent de cliquer sur « Lire les documents », et non plus de le déposer.
- 6. Calcul vide nomme les assurances à remplir, ou demande les contrats. Il rappelle que l'Excel de paie n'est pas obligatoire. Aucun calcul ne change.

## 0.28.0 — toute la chaîne en bas de chaque page, et un cadenas par employé

- En bas de chaque page, une ligne de cases montre les étapes des données : grise sans données, orange si une donnée n'est pas vérifiée, verte si toutes le sont.
  Un clic ouvre la chaîne sur cette case. Le bouton « Voir la chaîne » n'existe plus.
- Salaires 1. Employés : un cadenas par employé. Un clic vérifie et verrouille sa ligne pour l'année ; elle ne bouge plus tant que tu ne la déverrouilles pas. Si ses contrats
  changent, une alerte le dit. La page est vérifiée quand tous les employés le sont.
- Tous les chiffres passent aux pages suivantes, vérifiés ou non. Dans Salaires 4 à 7, des colonnes disent par employé si chaque source est vérifiée.
- L'Excel de paie ne sert plus qu'à comparer. Il ne remplace que ce qu'une page n'a pas du tout (pas de tableau d'impôt, employé sans contrat), et la page le dit.

## 0.27.0 — une seule année pour tous les onglets

- L'année est en haut, en gros, avec deux flèches et un menu. Tous les onglets qui ont une année la suivent. Elle est retenue à la fermeture.
- Tu peux regarder une autre année dans un onglet : une bande orange le dit, avec un bouton pour revenir. L'onglet reprend l'année du haut dès que tu en changes.
- Une année sans données donne une page vide avec « Rien pour 2027 ici » et les années remplies, jamais une autre année.
- Assurances garde ses colonnes par année ; celle de l'année choisie est en bleu. Impôt à la source a la même année que les autres pages de Salaires.
- Un clic sur un nom qui ouvre un autre onglet garde l'année que tu regardais. Le bouton « précédent » de la souris remet aussi l'année du haut.
- « Voir les listes de l'année » dans Plan comptable et Partenaires ouvre l'année affichée ; avant, c'était celle d'Année comptable.

## 0.26.0 — le contrat en vigueur, mois par mois

- Données de l'employé : la page d'un employé montre les douze mois de l'année, chacun avec un menu pour choisir le contrat en vigueur. Un mois reprend le contrat du
  mois d'avant, et janvier celui de décembre. À droite : les contrats de l'année et le PDF du contrat choisi.
- Chaque mois donne le salaire du mois, le salaire annuel, le taux, les vacances, le début et la fin du contrat. Les semaines de vacances sont une nouvelle case du contrat.
- Si le contrat change en cours de mois, les deux comptent leurs jours. Tu peux aussi n'en garder qu'un pour ce mois.
- Dans tous les onglets, le bouton du badge est plus grand et s'appelle « Vérifier et verrouiller… », puis « Déverrouiller… ». Quand il est gris, la raison est à côté.
- Un cadenas montre l'état : ouvert tant que la page n'est pas verrouillée, fermé ensuite, vert si elle est vérifiée. Il est aussi dans la liste des employés.
- La liste ne montre que les employés qui ont un contrat dans l'année. Un ancien employé revient par « + Nouvel employé… ».

## 0.25.0 — revenir en arrière avec la souris

- Le bouton latéral « précédent » de la souris revient à l'endroit d'avant, comme dans un navigateur : onglet, page de Salaires, année, employé, assurance, compte de
  banque, type de document, « Voir la chaîne ». Le bouton « suivant » avance.
- Si des cases ne sont pas enregistrées, le programme demande avant de quitter la page, et maintenant aussi avant de se fermer.

## 0.24.0 — Salaires relié à Banques, aux contrats et à l'impôt

- 5. Payé par la banque : les virements viennent de Banques, dès que tous les comptes de l'année y sont vérifiés. Tes corrections de la fiche sont gardées.
- 6. Calcul : les salaires viennent de 1. Employés et l'impôt de 3. Impôt à la source, dès que ces deux pages sont vérifiées.
- Avant ces vérifications, l'Excel de paie reste utilisé. Chaque page dit d'où viennent ses chiffres et ce qui reste à vérifier.
- L'Excel de paie sert ensuite à comparer : chaque différence est dans « À vérifier ». Un virement incertain n'est pas compté, il est signalé.
- L'ordre de vérification change : Payé par la banque attend les comptes de Banques, Calcul attend Employés et Impôt à la source.

## 0.23.1 — une seule ouverture à la fois

- Un second clic sur l'icône ramène la fenêtre déjà ouverte, ou attend la fin de l'ouverture en cours. Deux ouvertures en même temps pendant une mise
  à jour pouvaient faire échouer le démarrage.

## 0.23.0 — tableaux lisibles et à ta taille

- Impôt à la source : le quadrillage est revenu, avec l'impôt de chaque mois et son total sous le salaire, et le total de tous les employés en bas. Les mois après le
  départ d'un employé sont gris. Les noms ne sont plus coupés.
- Tous les tableaux ont un quadrillage. La colonne des noms a la largeur des noms.
- Tire le bord d'un titre pour élargir ou rétrécir une colonne. Ctrl + molette agrandit ou réduit les cases et le texte ; Ctrl + 0 revient à la taille normale. Le
  programme retient tes tailles sur ce PC.
- Le total de l'année est à droite, après décembre. Il reste visible quand les mois ne tiennent pas dans la fenêtre.
- « Ce qui entre » et « Où ça va » ne sont plus en haut des pages. Ils sont dans « Voir la chaîne », avec le nombre de pages vérifiées ; un clic sur un nom
  ouvre la page ou le dossier.

## 0.22.0 — le vert veut dire « vérifié »

- Dans tous les onglets, le vert et la coche veulent dire « vérifié par toi », et rien d'autre. Avant, une case pouvait être verte parce que deux chiffres étaient
  égaux ou qu'un mois était rempli, alors que rien n'avait été vérifié.
- Une page vérifiée dont le fichier ou une source a changé garde ses chiffres, mais son badge devient orange : « À REVOIR ».
- En haut de chaque page : ce qui entre, d'où ça vient, si c'est vérifié, et où ça va. Un clic ouvre la page ou le dossier.
- Un contrat ne change plus sans ton accord : les contrats acceptés sont gardés, et le contrôle refuse tout écart tant que ta réponse n'est pas notée.
- Contrôle automatique : une couleur verte écrite ailleurs que par la chaîne est refusée. Un essai ouvre toutes les pages sans vérification et contrôle qu'aucune
  n'est verte.
- Salaires › 1. Employés montre le salaire brut, les allocations et les primes par employé et par mois, avec le total de l'année, calculés depuis les contrats de
  « Données de l'employé ». Rien à saisir ; un clic sur un employé ouvre ses contrats. Le classeur de paie n'y sert qu'à comparer.
- Impôt à la source : total de l'année à côté du nom, petits carrés, bleus quand les chiffres sont égaux au contrat et verts seulement quand la page de l'employé est
  vérifiée. Un clic sur le nom ouvre les contrats.

## 0.21.1 — taille du texte

- Les onglets, les titres et le chemin du dossier ont de nouveau la bonne taille sur un écran agrandi. Ils devenaient deux fois trop petits quand le
  programme s'ouvrait juste après une mise à jour.
- Les colonnes, les textes et les petites fenêtres suivent l'agrandissement de Windows : plus de titres coupés à 125, 150 ou 200 %.
- À la première ouverture après cette mise à jour, la fenêtre peut se fermer et se rouvrir une fois, toute seule.

## 0.21.0 — données de l'employé et contrôle de l'impôt à la source

- Nouvel onglet « Données de l'employé » : douze petits carrés par employé (gris : pas dans la société, vert : a travaillé tout ce qui était prévu,
  orange : changement ce mois-là) et un bouton + pour ajouter un contrat ou une modification dans l'année choisie.
- La page d'un employé pour une année : contrats et modifications avec leur PDF, impôt à la source, état civil, enfants et allocations, primes, et ce qui
  est à payer chaque mois. Une nouvelle année reprend les informations de la précédente : il reste à la vérifier.
- Impôt à la source : sous le salaire de chaque mois, une case verte ou rouge compare les totaux depuis janvier avec le contrat. Un clic ouvre le détail et
  dit à partir de quel mois les totaux sont différents. L'ancien tableau est derrière « Voir le tableau complet ».
- L'impôt à la source ne peut être vérifié que si les données des employés le sont et si les totaux sont égaux.
- Nouveau dossier `entrees/13_employes`.

## 0.20.0 — contrats et chaîne vérifiée

- Dans chaque onglet, un bouton « Voir la chaîne » montre d'où vient chaque information, où elle va et ce qui est vérifié, avec la page affichée au milieu
  et son contrat.
- Dans tous les onglets, une page ne peut être vérifiée que si les pages avant elle le sont. Année comptable et l'Excel fiduciaire suivent la même règle.
- Les tolérances écrites à plusieurs endroits sont maintenant dans un seul fichier.
- Salaires suit l'ordre du travail : Employés, Assurances, Impôt à la source, Fiches Odoo, Payé par la banque, puis en dessous Calcul et Réconciliation.
  Impôt à la source est maintenant une page de Salaires. Les pages déjà vérifiées le restent.
- Contrôles automatiques : lien non déclaré, onglet sans contrat, taux écrit en dur, lien sans preuve. Ils tournent sur GitHub et quand Claude travaille.
- Un test par lien change la source et contrôle que la page suit.

## 0.19.0 — assurances et calcul des salaires nets

- Salaires a une page « Assurances » : un tableau avec les années en haut et les assurances à gauche, un bouton par case, vert quand les taux sont vérifiés.
- Un clic ouvre les taux, modifiables, et le PDF de la caisse, gardé dans le programme et affiché à droite. Un taux peut changer en cours d'année.
- Quand les sept assurances d'une année sont vérifiées, le programme calcule les salaires nets avec ces taux ; la réconciliation, les organismes et la
  fiche partent de ce calcul. Avant, le calcul du classeur reste affiché.
- L'étape « 4. Calcul » ne peut être vérifiée que si les sept assurances le sont.
- Nouveau dossier `entrees/12_assurances`, nouvelle bibliothèque `pypdfium2` (installée à l'ouverture).
- 50 tests ajoutés.

## 0.18.0 — badge « Vérifié » dans tous les onglets

- Salaires (chaque étape et année), Documents (chaque type et exercice), Plan comptable et Partenaires (chaque année), Réconciliation, Brevets,
  Projets, Revenus et Apprentissage peuvent être vérifiés, révoqués, et ont leur journal. Chaque copie se rouvre en Excel.
- Année comptable : le même badge, posé sur le verrou qui existait déjà. L'année vérifiée reste affichée.
- Salaires : l'étape 5 et la page « À vérifier » demandent que les étapes 2, 3 et 4 soient vérifiées ; l'Excel fiduciaire demande l'étape 2.
- Refusés sur une page vérifiée, avec une trace dans le journal : relancer la réconciliation, importer un document du même type et du même exercice,
  modifier le plan comptable ou un partenaire, réécrire la fiche de salaires, annuler ou rétablir une règle.
- Le résumé de la dernière réconciliation reste affiché après la réouverture du programme.
- 22 tests ajoutés.

## 0.17.0 — badge « Vérifié » dans Banques

- Chaque compte et année peut être vérifié : copie complète, révocation avec motif, journal, copie rouverte en Excel.
- Sur une page vérifiée, un relevé qui ajoute des lignes, une liste annotée, une annulation et une correction dictée sont refusés. Les
  corrections refusées se voient dans l'historique ; après une révocation, il faut les redonner.
- « Tous les comptes » montre quelles pages sont vérifiées. « Exporter en Excel » dit si la page est vérifiée.
- Une page qui change pendant que la question est affichée n'est pas vérifiée.
- 12 tests ajoutés.

## 0.16.0 — badge « Vérifié »

- Onglet Impôt à la source : « Vérifier cette page » met un badge vert et garde une copie complète de la page, avec un commentaire facultatif.
- Une page vérifiée ne change plus : un nouveau tableau est refusé, et un fichier modifié ailleurs déclenche une alerte sans changer les chiffres.
- « Révoquer la vérification » demande un motif. « Journal de la page » montre tout l'historique, les changements entre deux copies, et rouvre
  chaque copie en Excel.
- Nouveau dossier `entrees/11_verifications`.
- 23 tests ajoutés.

## 0.15.0 — onglet Impôt à la source

- Nouvel onglet Impôt à la source : par année, le tableau par employé et par mois (PBI, PNR, IS, barème, Cor), avec le total de tous les employés.
- Les chiffres sont dans `entrees/10_impot_source/impot_source_AAAA.xlsx`. Un total d'année différent de la somme des mois est signalé.
- 14 tests ajoutés.

## 0.14.0 — onglet Banques

- Nouvel onglet Banques : par compte et par année, solde initial, entrées, sorties, solde final et contrôle des soldes ligne par ligne.
- Liste officielle, jamais modifiée, et liste de travail avec partenaire, catégorie, sous-catégorie, employé, mois concerné et note.
- « Ajouter un relevé » : CSV de la ZKB (paiements groupés avec leurs détails), CSV de Revolut (plusieurs comptes), Excel simple. Un relevé
  ajouté deux fois ne crée pas de doublon ; un relevé qui contredit la liste officielle n'est pas ajouté.
- Montants transformés en dates par Excel : rétablis seulement quand un total ou les soldes le prouvent.
- Reprise d'une liste annotée à la main comme premières corrections.
- Corrections dictées à Claude : elles apparaissent dans la fenêtre en quelques secondes, avec l'historique et « Annuler ce changement ».
- Propositions pour les noms et IBAN déjà validés.
- « Exporter en Excel » : totaux, liste officielle, liste de travail, historique.
- Barre d'onglets : six onglets par ligne.
- 59 tests ajoutés.

## 0.13.0 — salaires en cinq étapes

- Onglet Salaires : cinq pages, Employés, Payé par la banque, Fiches Odoo, Calcul, Réconciliation. Un clic sur un employé montre son détail.
- Réconciliation : par employé, écart de calcul (net calculé − net Odoo), écart de paiement (net Odoo − payé) et résultat « à payer »,
  « à récupérer », « en ordre » ou « incomplet ». Frais, années précédentes et bonus à part, avec un total général.
- Montant dû pour l'année à la caisse AVS, à la LPP, à la LAA et pour l'impôt à la source. Leurs paiements seront lus dans une version suivante.
- Page « À vérifier » : montant sans nom d'employé, total du classeur faux, cellule en erreur, contrôles en écart, notes.
- Page « Historique » : ce qui a changé dans le classeur de paie entre deux lectures. Chaque lecture différente est gardée.
- « Exporter les étapes en Excel » : une feuille par étape. L'Excel de la fiduciaire ne change pas.
- « Lire le classeur de paie » s'appelle « Lire les documents ».
- 55 tests ajoutés.

## 0.12.0 — dossier de travail sur OneDrive

- Premier lancement : si le OneDrive de l'entreprise est sur le PC, le dossier de travail est `Reconsigliere` dans ce OneDrive, sans question.
- Ancien PC : la fenêtre propose de passer au dossier OneDrive et y copie les fichiers manquants. Rien n'est écrasé ; un fichier
  différent est gardé dans `versions_ancien_pc/<PC>`.
- Avertissement quand Reconsigliere est aussi ouvert sur un autre PC (dossier `presence`).
- Les fichiers du dossier OneDrive restent disponibles sans connexion ; un fichier occupé par OneDrive est réessayé.
- Les documents déjà importés sont reconnus sur tous les PC (chemins relatifs dans `sorties/imports/index.json`).
- 39 tests ajoutés.

## 0.11.0 — salaires : année suivante et bonus

- Feuille `bonus` dans la fiche d'un exercice : bonus brut, part salariée, net à payer par employé (gardée à la relecture).
- Un virement dont le type commence par « Bonus » est un bonus : il ne compte que dans le bloc bonus, jamais comme salaire.
- Excel de l'année N : nouveaux blocs « Restes N−2 encore dus, payés en N » et « Bonus N−1 payés en N », feuilles « Reste N−2 » et « Bonus N−1 ».
- L'année qui suit la dernière fiche (2026) se génère sans classeur de paie : colonnes à zéro, prêtes pour les virements.
- Onglet Salaires : cette année est proposée ; le résumé montre le reste N−2 et le bonus restant.
- 7 tests ajoutés.

## 0.10.1 — salaires : onglet FRAIS et notes

- Le lecteur du classeur de paie lit l'onglet FRAIS (lignes HP) : le reste de l'année précédente annoncé par ton classeur.
- Les lignes « Nom — Note » des onglets PAYé et FRAIS sont reprises dans la fiche, la feuille « Dû » et les points à vérifier.
- Bloc « Restes N−1 payés en N » : nouvelle colonne « Selon votre classeur (FRAIS) » ; une différence avec la fiche N−1 devient un point à vérifier.
- Onglet Salaires : même colonne dans le tableau des restes.
- 6 tests ajoutés.

## 0.10.0 — un élément par onglet

- Plus de sous-onglets « État de la société » et « Exercices et changements » ni d'onglet « Assistant société » : chaque élément
  est un onglet principal. Ordre : Réconciliation, Documents, Salaires, Brevets, Projets, Revenus, Plan comptable, Partenaires,
  Année comptable, Apprentissage.
- Les onglets sont une barre de grands boutons sur deux lignes ; l'onglet ouvert est surligné en bleu. Chaque onglet commence par
  une phrase qui dit ce qu'il montre.
- Nouveaux onglets Projets et Revenus (tableaux de `societe.xlsx`), Plan comptable et Partenaires (liste de l'année choisie).
- « Exercices et changements » devient « Année comptable » : « Demander une modification… », « Écarts avec l'année précédente… »,
  « Voir les listes de l'année (Excel) ».
- La fenêtre suit l'agrandissement de l'affichage de Windows (125 %, 150 %) et reste dans l'écran ; les pages Réconciliation,
  Brevets et Année comptable défilent quand elles sont trop hautes ; les lignes des tableaux ne se chevauchent plus.
- 10 tests ajoutés (`tests/test_onglets.py`).

## 0.9.0 — salaires

- Nouvel onglet principal « Salaires », juste après « Documents » : choisir l'année, lire le classeur de paie, voir la synthèse
  par employé (dû, payé dans l'année, reporté, payé l'année suivante, écart) et les restes de l'année précédente ;
  boutons Générer, Ouvrir, Enregistrer sous….
- Nouveaux dossiers `entrees/08_salaires` (classeur de paie au format 2025) et `entrees/08_salaires/fiches` (une fiche par exercice).
- La fiche garde tes corrections (exercice, part de salaire, imputation, preuve, lignes ajoutées) quand le classeur est relu.
- Nouvelle sortie `sorties/salaires/Reconciliation_salaires_AAAA.xlsx` : synthèse à formules, feuilles des virements N et N+1,
  reste N−1, points à vérifier.
- Nouvelle commande `python -m reconsigliere salaires AAAA [--lire]`.
- 36 tests ajoutés (`tests/test_salaires.py`).

## 0.8.0 — apprentissage visible

- Nouvelle colonne `compte` dans la feuille transactions de `mes_corrections.xlsx` : corriger le compte d'une transaction.
- Après 3 corrections identiques pour un partenaire, le programme applique seul ce compte aux transactions suivantes
  (`SEUIL_REGLE` dans `config.py`). Si les corrections divergent, il cherche le critère qui sépare les comptes (date du changement,
  mot du libellé, seuil de montant) ; sans critère, la règle est suspendue et une alerte demande de trancher.
- Alertes : référentiel d'exercice qui range le partenaire sur un autre compte (avec les autres partenaires sur ce même compte),
  compte absent du plan comptable, correction contraire, « mon analyse se trompait ».
- Nouvel onglet « Apprentissage » : résumé, règles (condition, état, fiabilité, compte du référentiel), alertes ; boutons
  Annuler la règle, Rétablir la règle, Reporter dans l'exercice ouvert.
- Nouvelle sortie `sorties/apprentissage.xlsx` ; nouvelle colonne `origine_compte` dans `sorties/reconciliation.xlsx`.
- Tout est recalculé à chaque réconciliation ; les annulations sont gardées dans la feuille `regles_apprises`.
- 25 tests ajoutés (`tests/test_apprentissage.py`).

## 0.7.0 — onglet Documents

- Nouvel onglet principal « Documents » entre « Réconciliation » et « Assistant société » ; le bouton
  « Importer les documents » et « Réglages IA… » y déménagent.
- Vue d'ensemble : chaque fichier importé avec son exercice, ses pages, les sections trouvées
  (« Bilan p.1 · Grand livre p.3–4 »), comment chaque page a été reconnue et un état ✓ / ⚠.
- Un sous-onglet par type (Plan comptable, Bilan, Compte de résultat, Grand livre, Annexe, Autres pages) :
  sources et pages, contrôles (équilibre du grand livre, actifs = passifs, codes en double, lignes sans compte,
  partenaires lus), tableau du résultat ; bilan et compte de résultat en arbre avec l'exercice précédent.
- Filtre par exercice ; boutons pour ouvrir le document source, le classeur et la page lisible.
- L'onglet Assistant société n'est plus repéré par sa position.

## Documentation vivante (sans changement du programme)

- Nouveau dossier `docs/` : vue d'ensemble avec schéma du flux, une page par module (à quoi il sert, ce qu'il lit, ce qu'il écrit,
  ce qui casse si on le change), carte des modules, fichiers lus et écrits, journal des décisions, où le programme apprend.
- `outils/docs.py` régénère la partie automatique de chaque page depuis le code et vérifie que la documentation suit le code.
- Contrôle GitHub « Documentation » : une modification d'un module sans mise à jour de sa page ne passe pas.
- `CLAUDE.md` : la règle pour toute session de Claude qui travaille sur le dépôt.
- 12 tests ajoutés (`tests/test_docs.py`).

## 0.6.0 — import de documents comptables

- Nouveau dossier `entrees/07_documents` et bouton « Importer les documents » : bilan, compte de résultat,
  grand livre, plan comptable, annexe, en PDF, photo ou Excel, plusieurs états dans un même document.
- Classement page par page par règles locales, passe de continuité, IA seulement pour les pages indécises
  (extrait court, Haiku par défaut, Sonnet en option), choix manuel sans clé.
- Classeur normalisé par document dans `entrees/06_societe/imports/AAAA` pour l'Assistant société,
  page lisible dans `sorties/imports`, contrôles (grand livre équilibré, actifs = passifs).
- `python -m reconsigliere importer` et `python -m reconsigliere banc-ia` (comparaison Haiku / Sonnet).
- Les dates AAAA-MM-JJ ne sont plus lues avec le jour et le mois inversés.
- Les réglages (dossier, clé API, modèle) sont conservés ensemble.

## 0.5.0 — exercices validés et verrouillés

- Deux parties dans la fenêtre : « Réconciliation » et « Assistant société » (sous-onglets État de la société, Exercices et changements).
- Nouveau module `exercices.py` : un référentiel par exercice (plan comptable, partenaires et compte habituel, brevets, projets, revenus) dans `entrees/06_societe/exercices/AAAA`.
- Construire depuis les fichiers (`imports/AAAA` au format du pipeline d'import, classeur des brevets au 31.12, `societe.xlsx`), valider et verrouiller (lecture seule + empreinte SHA-256), ouverture automatique de l'exercice suivant, réouverture avec motif obligatoire.
- Demandes de changement datées et motivées (ajout, modification, retrait), gardées dans l'onglet Changements ; écarts avec l'exercice précédent ; suggestions depuis les fichiers déposés, applicables ligne par ligne.
- Détection d'un référentiel validé modifié à la main.
- Réconciliation : colonne « Compte proposé » selon le référentiel de l'exercice de chaque transaction (par partenaire, sinon par le libellé).
- 9 tests ajoutés (`tests/test_exercices.py`), sur des données fictives.

## 0.4.0 — état de la société

- Nouvel onglet « Société » dans la fenêtre : familles de brevets actives, dépôts par pays, coûts capitalisables et en charge, projets capitalisables, sources de revenus, points d'attention.
- Nouveau dossier `entrees/06_societe` : Reconsigliere lit le classeur des brevets tel qu'il est tenu (onglet de la liste et onglets de coûts par année), sans ressaisie.
- `societe.xlsx` créé au premier lancement avec les onglets Projets, Revenus et Journal ; bouton « Ajouter au journal… ».
- Page `sorties/societe.html` : tableau de bord complet (brevets par famille, coûts par année, projets, revenus, journal).
- Ligne de commande : `python -m reconsigliere.societe`.
- 7 tests ajoutés (`tests/test_societe.py`), sur des données fictives.
- La fenêtre passe à 920 × 880 pour loger les onglets. La réconciliation n'a pas changé.

## 0.3.0 — installé une fois, mis à jour tout seul

- `installer.ps1` : installation Windows en une commande PowerShell, sans droits administrateur. Installe Python 3.12 si besoin (winget, sinon python.org), télécharge le programme dans `%LOCALAPPDATA%\Reconsigliere`, installe les bibliothèques dans un environnement isolé, crée les icônes du bureau et du menu Démarrer.
- `windows/demarrer.pyw` : lancé par l'icône. À chaque ouverture, il compare la version installée au dernier commit de `main` sur GitHub, télécharge la nouvelle version si besoin, réinstalle les bibliothèques si `requirements.txt` a changé, puis ouvre la fenêtre. Hors ligne, la version installée s'ouvre.
- `windows/desinstaller.ps1` : retire le programme et les icônes, garde le dossier de travail.
- Icône Reconsigliere pour la fenêtre, le bureau et le menu Démarrer.
- La fenêtre affiche le commit installé.

## 0.2.1 — nouveau nom : Reconsigliere

- Le logiciel s'appelle Reconsigliere partout : fenêtre, rapport HTML, README, dossier du programme.
- Le lanceur Windows s'appelle `Reconsigliere.bat`, celui d'Ubuntu `reconsigliere.sh`.
- Le module Python s'appelle `reconsigliere` : `python -m reconsigliere --dossier ...`.
- Le dossier de travail et ses réglages ne changent pas.

## 0.2.0 — interface en fenêtre

- Nouvelle fenêtre (`src/reconsigliere/fenetre.py`, tkinter, inclus dans Python pour Windows) : choix du dossier de travail, création automatique des dossiers, compteurs de fichiers, bouton Lancer avec barre de progression et journal, boutons d'ouverture des résultats.
- Le dossier de travail (entrees + sorties) est séparé du code et mémorisé dans `%APPDATA%\Reconsigliere\reglages.json` (Windows) ou `~/.config/Reconsigliere/reglages.json` (Linux).
- `config.definir_racine()` permet de changer de dossier de travail ; `installation.py` crée les dossiers et leurs LISEZMOI sans jamais écraser un fichier existant.
- `Reconsigliere.bat` vérifie Python, installe les bibliothèques une seule fois, puis ouvre la fenêtre sans console noire. Nouveau `reconsigliere.sh` pour Ubuntu.
- Message clair quand `reconciliation.xlsx` est ouvert dans Excel, au lieu d'un plantage.
- OCR Tesseract sous Windows : plus de fenêtre noire qui clignote pour chaque image.
- `xlrd` ajouté aux dépendances : les fichiers `.xls` ne font plus planter le programme.
- 4 tests ajoutés (`tests/test_installation.py`).
- La logique de rapprochement n'a pas changé.
