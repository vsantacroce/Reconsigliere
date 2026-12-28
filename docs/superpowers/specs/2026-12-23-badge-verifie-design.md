# Badge « Vérifié » : conception

Date : 23.12.2026. Statut : approuvé par V le 23.12.2026 (« oui »).

## Intention

V contrôle une page de Reconsigliere puis la certifie. Une page certifiée porte un badge, ne change plus sans révocation expresse, et
reste dans un historique où V peut expliquer ce qui s'est passé. But : ne travailler qu'avec des documents vérifiés.

## Buts

- Une page = un onglet pour une année. Banques : un compte et une année. Salaires : une étape et une année.
- « Vérifier cette page » garde une copie complète et figée (point de contrôle), avec un commentaire facultatif.
- Une page vérifiée affiche sa copie. Toute modification faite par le programme est refusée et le refus est noté.
- « Révoquer la vérification » exige un motif (retiré le 28.12.2026 à la demande de V : un clic suffit). La page redevient modifiable, l'ancienne copie reste dans l'historique.
- « Journal de la page » : vérifications, révocations, explications, refus, et ce qui a changé entre deux copies. Chaque copie se rouvre.
- Le fichier d'origine change hors du programme : la page garde ses chiffres vérifiés et l'alerte le dit.
- Une page calculée depuis d'autres ne peut être vérifiée que si celles-ci le sont.
- Année comptable garde son verrou actuel, montré avec le même badge.

## Non-buts

- Empêcher Windows ou Excel de modifier un fichier. Signature électronique. Droits par personne.

## À éviter à tout prix

- Vérifier autre chose que ce qui est à l'écran.
- Montrer comme vérifiés des chiffres qui ne le sont pas, ou l'inverse, sans le dire.
- Perdre une copie ou une explication.

## Approches

1. **Copie figée à chaque vérification, un fichier par événement (choisie).** Marche même si le fichier d'origine change, est partagé par
   plusieurs pages ou disparaît ; s'accorde avec OneDrive et deux PC. Coût : chaque page doit savoir s'afficher depuis une copie.
2. Fichiers d'origine en lecture seule : un classeur de paie alimente plusieurs pages, et OneDrive ou Excel contournent l'attribut.
3. Badge seul avec empreinte : dit que la page a changé, mais ne rend pas les chiffres vérifiés.

## Forme

- `entrees/11_verifications/<page>/AAAAMMJJ-HHMMSS_<action>_xxxxxxxx.json`, jamais modifié. Page : `impot_source/2026`,
  `banques/ZKB-CHF/2025`, `salaires/odoo/2025`. Action : `verification`, `revocation`, `refus`.
- L'état vient de la dernière vérification ou révocation. Un fichier illisible (OneDrive pas fini) bloque les modifications et est signalé.
- La copie porte une empreinte SHA-256 ; une copie retouchée à la main est signalée et n'est pas présentée comme vérifiée.
- Seule V vérifie ou révoque, dans la fenêtre. Claude ne dépose jamais de fichier dans ce dossier.

## Livraisons

1. Mécanisme commun et onglet Impôt à la source.
2. Banques, y compris le refus des corrections dictées déposées pendant que la page est vérifiée.
3. Salaires, avec la règle des pages sources.
4. Autres onglets et badge d'Année comptable.
