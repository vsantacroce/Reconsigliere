# encart_chaine

## À quoi il sert

Les deux lignes en haut de chaque page. **Ce qui entre** : chaque source, avec sa couleur et son état (vert : vérifié par toi ; gris : à vérifier ; orange : à revoir ;
blanc : un document à toi, contrôlé en vérifiant la page qui le lit). **Où ça va** : les pages qui utilisent celle-ci.

Un clic sur une case ouvre la page, ou le dossier du document.

## Ce qu'il lit

Rien directement : les liens viennent de [contrats](contrats.md), les états de [chaine](chaine.md).

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- Il montre la page ouverte, trouvée par `page_affichee` de [vue_chaine](vue_chaine.md) : une nouvelle sous-page doit y être ajoutée.
- « Où ça va » n'a volontairement pas de couleur d'état : ces pages ne disent rien de la sûreté de celle que tu regardes.
- [fenetre](fenetre.md) le rafraîchit quand l'onglet, l'année ou une vérification change, à travers le [badge](bandeau_verification.md) de chaque page.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/encart_chaine.py` (78 lignes)
- **Dépend de :** [affichage](affichage.md), [chaine](chaine.md), [config](config.md), [contrats](contrats.md), [vue_chaine](vue_chaine.md)
- **Utilisé par :** [fenetre](fenetre.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `texte` : « ✔ Salaires 2. Assurances : vérifié », « Classeur de paie : document à toi ».
- `Encart`
<!-- fin-auto -->
