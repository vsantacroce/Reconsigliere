# contrats

## À quoi il sert

La liste de tous les liens du programme. Pour chaque onglet et sous-onglet, un contrat dit ce qui entre (et de quelle page ou de quel document
extérieur), ce qui sort, dans quels dossiers sont les fichiers et comment s'appelle la page dans l'historique des vérifications.

Tout le reste part de cette liste : la ligne de cases en bas des pages ([ligne_chaine](ligne_chaine.md)), l'image de la chaîne ([vue_chaine](vue_chaine.md)), les pages à vérifier avant une autre
([chaine](chaine.md)), et la page [contrats.md](../contrats.md). Une modification du contrat change donc l'image sans rien dessiner.

Le contrôle `outils/contrats.py` compare le code à cette liste. Il signale une page qui en lit une autre sans le dire, un dossier non annoncé, un
onglet sans contrat, un taux écrit dans le code et un lien sans preuve.

**Un contrat ne change qu'avec ton accord.** `docs/accords_contrats.json` garde les contrats que tu as acceptés, avec la date et tes mots. Si une source, une sortie, une
année utilisée, un dossier ou un nom dans l'historique est différent, le contrôle échoue sur GitHub et nomme le contrat. `--changements` donne la liste en français.

Ce que ce contrôle ne peut pas garantir :

- Il ne sait pas qui a écrit l'accord. Un Claude qui noterait un accord que tu n'as pas donné passerait : la date et les mots restent dans le fichier, pour que tu puisses le voir.
- GitHub signale l'échec, mais la fusion reste possible tant que le dépôt n'a pas de règle qui la bloque.
- Un calcul modifié sans changer ses sources ni ses sorties n'est pas un changement de contrat. Ce sont les essais qui le surveillent.
- Un titre ou un ordre de pages modifié n'est pas signalé.

## Ce qu'il lit

Rien.

## Ce qu'il écrit

Rien lui-même. `python outils/contrats.py` en tire [contrats.md](../contrats.md).

## Ce qui casse si on le change

- **Retirer une entrée** : la page pourra être vérifiée sans que sa source le soit. Le contrôle le refuse si le code lit encore cette source.
- **`obligatoire`** : sans contenu, la source bloque quand même. Le retirer laisserait vérifier la réconciliation sans fiches Odoo.
- **`comparaison`** : l'information est montrée à côté des chiffres de la page, sans y entrer ni bloquer son verrou. Les contrats des employés le sont pour Impôt à la source.
- **`sans_cadenas`** : la page dépend de la source, mais n'attend pas qu'elle soit vérifiée. C'est le cas de Contrôle canton pour 6. Calcul : seul un écart bloque.
- **`annees`** : la réconciliation des salaires utilise aussi les virements des deux années précédentes, qui doivent être vérifiés s'ils existent.
  L'année suivante est montrée mais ne bloque pas, sinon rien ne pourrait être vérifié avant la fin de l'année d'après.
- **`page`** doit rester le nom utilisé dans `entrees/11_verifications`, sinon la chaîne ne trouve plus les badges.
- **Banques : Travail** attend « Banques : Relevé bancaire » : on ne certifie pas un travail fait sur un mois où il peut manquer des écritures.
- **Banques et Impôt à la source** entrent dans Salaires sans être `obligatoire` : une année sans relevé ou sans tableau reste vérifiable avec le classeur de paie. Dès
  qu'un compte existe pour l'année, « Payé par la banque » attend qu'il soit vérifié.
- **Module commun** : [affichage](affichage.md) (taille du texte) et [tableaux](tableaux.md) (taille des tableaux) sont rangés avec ce que toutes les parties utilisent.
- **[navigation](navigation.md)** (retour à la souris) y est aussi : aucun chiffre n'y passe.
- **[changements](changements.md)** (phrases de la télécommande) y est aussi ; [saisie_assurance](saisie_assurance.md) est rangé avec Salaires, comme la page Assurances. [lpp](lpp.md) et [vue_lpp](vue_lpp.md) aussi.
- **[annee_choisie](annee_choisie.md)** (année choisie en haut) y est aussi : elle dit quelle année montrer, aucun chiffre n'y passe.
- **[petit_detail](petit_detail.md)** (détail au clic) y est aussi : il montre les lignes que la page lui donne, sans en lire aucune.
- **[notes](notes.md)** et **[vue_notes](vue_notes.md)** y sont aussi, et `entrees/15_notes` est un dossier commun : une note est un texte, aucune page n'en tire un chiffre (décision D134).

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/contrats.py` (276 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** [chaine](chaine.md), [ligne_chaine](ligne_chaine.md), [notes](notes.md), [onglet_salaires](onglet_salaires.md), [pilote](pilote.md), [pilote_actions](pilote_actions.md), [telecommande](telecommande.md), [vue_chaine](vue_chaine.md), [vue_notes](vue_notes.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Entree`
- `Contrat`
- `avant` : Les sources directes, sans la page elle-même (une année peut partir de l'année précédente), ni ce qui sert seulement à comparer.
- `apres` : Les pages qui utilisent directement celle-ci.
- `consequences` : Toutes les pages qui changent si celle-ci change, de proche en proche.
- `utilisee_par` : Les pages qui reprennent cette sortie. Vide : elle s'arrête ici.
- `niveau` : Le rang dans la chaîne : 0 pour l'extérieur, sinon un de plus que la source la plus avancée.
- `liens` : [(source, page qui l'utilise)], sans doublon, comparaisons comprises.
- `partie` : La partie du programme d'un module : « salaires.fiche » → « salaires ».
- `problemes` : Ce qui rend la liste incohérente : source inconnue, information que la source n'annonce pas, page sans source, boucle.
<!-- fin-auto -->
