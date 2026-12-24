# contrats

## À quoi il sert

La liste de tous les liens du programme. Pour chaque onglet et sous-onglet, un contrat dit ce qui entre (et de quelle page ou de quel document
extérieur), ce qui sort, dans quels dossiers sont les fichiers et comment s'appelle la page dans l'historique des vérifications.

Tout le reste part de cette liste : l'image de « Voir la chaîne » ([vue_chaine](vue_chaine.md)), les pages à vérifier avant une autre
([chaine](chaine.md)), et la page [contrats.md](../contrats.md). Une modification du contrat change donc l'image sans rien dessiner.

Le contrôle `outils/contrats.py` compare le code à cette liste. Il signale une page qui en lit une autre sans le dire, un dossier non annoncé, un
onglet sans contrat, un taux écrit dans le code et un lien sans preuve.

## Ce qu'il lit

Rien.

## Ce qu'il écrit

Rien. `python outils/contrats.py` en tire [contrats.md](../contrats.md).

## Ce qui casse si on le change

- **Retirer une entrée** : la page pourra être vérifiée sans que sa source le soit. Le contrôle le refuse si le code lit encore cette source.
- **`obligatoire`** : sans contenu, la source bloque quand même. Le retirer laisserait vérifier la réconciliation sans fiches Odoo.
- **`annees`** : la réconciliation des salaires utilise aussi les virements des deux années précédentes, qui doivent être vérifiés s'ils existent.
  L'année suivante est montrée mais ne bloque pas, sinon rien ne pourrait être vérifié avant la fin de l'année d'après.
- **`page`** doit rester le nom utilisé dans `entrees/11_verifications`, sinon la chaîne ne trouve plus les badges.
- **Sorties sans destination** : Banques et Impôt à la source (page de Salaires) ne sont repris par aucune autre page à ce jour. La chaîne le montre en orange.
- **Module commun** : [affichage](affichage.md) (taille du texte) est rangé avec ce que toutes les parties utilisent.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/contrats.py` (254 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** [chaine](chaine.md), [encart_chaine](encart_chaine.md), [vue_chaine](vue_chaine.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `Entree`
- `Contrat`
- `avant` : Les sources directes, sans la page elle-même (une année peut partir de l'année précédente).
- `apres` : Les pages qui utilisent directement celle-ci.
- `consequences` : Toutes les pages qui changent si celle-ci change, de proche en proche.
- `utilisee_par` : Les pages qui reprennent cette sortie. Vide : elle s'arrête ici.
- `niveau` : Le rang dans la chaîne : 0 pour l'extérieur, sinon un de plus que la source la plus avancée.
- `liens` : [(source, page qui l'utilise)], sans doublon.
- `partie` : La partie du programme d'un module : « salaires.fiche » → « salaires ».
- `problemes` : Ce qui rend la liste incohérente : source inconnue, information que la source n'annonce pas, page sans source, boucle.
<!-- fin-auto -->
