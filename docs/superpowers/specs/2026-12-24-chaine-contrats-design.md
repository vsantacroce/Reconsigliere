# Contrats et chaîne vérifiée : conception

Approuvée par V le 24.12.2026 (« oui parfait »), avec l'option 1 pour la source des virements et de l'impôt.

## Pourquoi

V veut savoir d'où vient chaque chiffre, où il va, et ce qu'une modification change. Rien ne doit être écrit en dur : un taux mis à 5
est repris partout où il sert. Au bout de la chaîne, tout ce qui a servi est vérifié. Tout travail futur sur le programme suit ce système.

## Ce que V voit

- **Onglet Chaîne** : toutes les pages d'une année, de ce qui vient de l'extérieur jusqu'aux résultats, avec les vrais badges.
- **« Voir la chaîne »** dans chaque onglet : la page affichée (étape, type de document, compte) est au milieu, entourée en bleu ; ce qui
  entre est à gauche, là où ça va est à droite. Un clic sur une case la place au milieu ; son contrat s'écrit en dessous.
- **Badges** : vérifié ; à vérifier ; attend une page avant elle ; rien à vérifier.

## Règles

1. Chaque onglet et sous-onglet a un contrat dans `contrats.py` : ce qui entre et d'où, ce qui sort. C'est la seule liste ; l'image dans la
   fenêtre et `docs/contrats.md` sont dessinées depuis elle.
2. Une page calculée ne se vérifie que si les pages avant elle le sont et n'ont pas changé depuis. Une page sans contenu ne bloque pas.
   Les années précédentes comptent quand elles servent ; l'année suivante est montrée, mais ne bloque pas.
3. Le badge couvre le document extérieur et les chiffres lus dedans.
4. Une information n'entre qu'à un endroit. Banques et Impôt à la source alimentent Salaires ; le classeur de paie sert à comparer.
   Un seul réglage permet de revenir au classeur de paie.
5. Une valeur fixe (tolérance, seuil) est dans `config.py`, ou justifiée sur sa ligne par `# valeur fixe : raison`.

## Contrôles

`outils/contrats.py` compare le code aux contrats, sans rien installer : dossier lu ou écrit sans être déclaré, lien entre deux onglets
absent du contrat, onglet sans contrat, valeur écrite en dur, lien sans preuve. Il est lancé par le hook, par GitHub et par les tests.
Une **preuve** est un test qui change la source d'un lien et contrôle que la page suivante change.

## Façons de faire considérées

- **Contrats écrits seulement dans la documentation** : simple, mais ils vieillissent sans que rien ne le signale.
- **Contrats dans le code, comparés au code (retenu)** : l'image, la vérification et les contrôles partent de la même liste.
- **Moteur qui recalcule tout le programme** : le plus strict, mais il faudrait réécrire chaque onglet.

## Livraisons

1. Contrats, contrôles, preuves, onglet Chaîne, bouton, vérification de bout en bout, skill, hook.
2. Banques et Impôt à la source raccordés à Salaires, après la fusion de l'onglet Assurances, qui remplace le calcul.

Hors de cette conception : modifier les chiffres depuis l'onglet Chaîne.
