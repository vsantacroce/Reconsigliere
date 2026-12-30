# apercu_pdf.py : montrer un PDF dans la fenêtre

## À quoi il sert

Affiche le PDF à droite des taux, une page à la fois, à la largeur disponible. Flèches pour changer de page, − et + pour la taille.

## Ce qu'il lit

Le PDF dont [onglet_assurances](onglet_assurances.md) donne le chemin. Le fichier est lu en mémoire : il ne reste pas bloqué pour OneDrive.

## Ce qu'il écrit

Rien.

## Ce qui casse si on le change

- **La bibliothèque `pypdfium2`** dessine les pages. Elle s'installe toute seule à l'ouverture du programme ; si elle manque ou si le PDF est abîmé, un
  message le dit, et « Ouvrir le PDF » marche toujours.
- **La largeur** : la page est redessinée quand la fenêtre change de taille, après une courte pause pour ne pas ralentir.
- Les nombres marqués « valeur fixe » dans le code sont des réglages internes avec leur raison ; aucun n'est un taux ni un montant comptable.
- **`sans_marge`** : la page s'ouvre sur sa première ligne écrite. Les fiches d'Odoo ont un grand blanc en haut ; sans ce réglage, on ne voit que lui.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/apercu_pdf.py` (133 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** [onglet_assurances](onglet_assurances.md), [onglet_employes](onglet_employes.md), [onglet_fiches](onglet_fiches.md)
- **Bibliothèques externes :** pypdfium2

Fonctions et classes publiques :

- `LecteurAbsent` : La bibliothèque qui dessine les PDF n'est pas installée sur ce PC.
- `dessiner` : (image PPM de la page `numero` à cette largeur, nombre de pages).
- `ApercuPdf`
<!-- fin-auto -->
