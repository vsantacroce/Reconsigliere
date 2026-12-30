# bandeau_verification.py : le badge en haut d'une page

## À quoi il sert

Montre l'état de la page et les deux boutons qui vont avec :

- **À VÉRIFIER** (gris) : « Vérifier et verrouiller… » demande un commentaire facultatif.
- **✔ VÉRIFIÉ le…** (vert) : la page montre la copie gardée. Un clic sur « Déverrouiller » suffit, rien ne t'est demandé.
- **COPIE VÉRIFIÉE MODIFIÉE** (rouge) : la copie a été retouchée hors du programme. La page montre le fichier actuel.

« Journal de la page » ouvre la liste des vérifications, révocations et modifications refusées, avec les explications. En choisissant une
copie, tu vois ce qui a changé depuis la copie précédente et tu peux l'ouvrir en Excel. Le même bandeau sert à tous les onglets.

Quand le bouton est gris, la raison est écrite à côté : cases pas enregistrées, contrat manquant, pages d'avant pas encore vérifiées. L'onglet donne la sienne par `bloquer`. Le bouton
porte un cadenas ([cadenas](cadenas.md)) : ouvert, puis fermé, de la couleur du badge.

Une page calculée depuis d'autres ne peut être vérifiée que si celles-ci le sont ; le bandeau dit seulement « Vérifie d'abord les pages d'avant. », et la [chaîne](vue_chaine.md) nomme celles qui manquent (un clic sur la case de la page, en bas). S'il ne reste que des salaires différents entre l'impôt et les contrats, le bandeau le dit. La règle vaut pour tous les
onglets et vient des contrats, par [chaine](chaine.md). Si l'une est révoquée plus tard, la page garde son badge et une alerte le dit. Année comptable montre le même badge sur son verrou, avec un journal simple.

**Le vert veut dire « vérifié par toi », et rien d'autre.** Une page vérifiée dont le fichier ou une source a bougé depuis garde ses chiffres, mais son badge passe
à l'orange, « À REVOIR ». `signe` et `couleur` donnent le texte et la couleur d'une page d'après la [chaîne](chaine.md) : tous les onglets passent par là. `case` donne la couleur
d'une case de la ligne du bas, `signe_etat` le signe écrit à côté d'une valeur, `badge_ensemble` le badge d'une page dont chaque ligne se vérifie seule.

## Ce qu'il lit

L'historique tenu par [verification](verification.md) et le contenu que l'onglet lui donne.

## Ce qu'il écrit

Rien directement : les vérifications passent par [verification](verification.md), les copies Excel par le module de la page.

## Ce qui casse si on le change

- **`dire_action`** écrit dans les journaux qui a posé le verrou. Un verrou de Claude, sur ordre de V, est vert comme les autres, et la page le dit à côté du badge.
- **`nommer`** dit ce que verrouille le bouton, ou le cache, quand la page a d'autres cadenas (LPP). Il s'appelle après `montrer`.
- **`deja_demande`** saute la question du bouton, seulement quand V vient d'y répondre dans la bande de Claude ([pilote](pilote.md)). Tous les contrôles restent. `fenetre.bandeaux` garde chaque badge pour le retrouver.
- **Une seule exception**, choisie par V : le fond vert clair des versements aux employés dans Banques. Le contrôle l'accepte comme fond, dans cette page seulement.
- **`VERT` ne s'utilise pas ailleurs** : `outils/contrats.py` refuse une couleur verte ou une coche écrite dans un autre module. Deux chiffres égaux, un contrôle
  automatique juste ou une case remplie ne sont pas des vérifications : ils prennent une autre couleur.
- **La relecture juste avant de vérifier** : si le fichier a changé depuis l'affichage, rien n'est vérifié. La retirer permettrait de certifier
  des chiffres jamais vus. La comparaison porte sur ce qui était affiché au moment du clic, même si la page se recharge pendant la question.
- **`montrer` rend le contenu à afficher** : un onglet qui afficherait autre chose montrerait un badge sur des chiffres non vérifiés.
- Une page qui a des points à vérifier (total faux) demande une confirmation avant d'être certifiée.
- **La règle des pages sources** vient de `chaine.a_verifier_avant` et n'est pas à redire par onglet ; elle est contrôlée à l'affichage et juste avant de vérifier : une source peut être révoquée pendant la question.
- **Largeurs** : elles passent par `px` ([affichage](affichage.md)) pour suivre l'agrandissement de Windows. Un nombre seul coupe le texte à 150 ou 200 %.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `src/reconsigliere/bandeau_verification.py` (357 lignes)
- **Dépend de :** [affichage](affichage.md), [cadenas](cadenas.md), [chaine](chaine.md), [copies](copies.md), [installation](installation.md), [onglet_etapes](onglet_etapes.md), [tableaux](tableaux.md), [verification](verification.md)
- **Utilisé par :** [fenetre](fenetre.md), [ligne_chaine](ligne_chaine.md), [onglet_apprentissage](onglet_apprentissage.md), [onglet_assurances](onglet_assurances.md), [onglet_banques](onglet_banques.md), [onglet_bruts](onglet_bruts.md), [onglet_controle](onglet_controle.md), [onglet_documents](onglet_documents.md), [onglet_employes](onglet_employes.md), [onglet_impot_source](onglet_impot_source.md), [onglet_salaires](onglet_salaires.md), [onglets_societe](onglets_societe.md), [pilote](pilote.md), [vue_chaine](vue_chaine.md), [vue_lpp](vue_lpp.md)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `dire_action` : Ce que montre le journal. Un verrou posé par Claude ne se lit jamais comme un clic de V.
- `Page`
- `poser_badge`
- `signe` : (texte, couleur) d'une page d'après la chaîne : verte si sa copie est intacte, ses chiffres inchangés et ses sources vérifiées.
- `signe_etat` : Le signe d'une valeur qui vient d'une page, écrit à côté d'elle.
- `case` : (fond, texte) d'une case de la ligne du bas : grise sans données, verte si la page et tout ce qui y entre sont vérifiés, sinon orange.
- `badge_ensemble` : Le badge d'une page dont chaque ligne se vérifie seule. `detail` : combien le sont.
- `couleur` : Le vert si la page est vérifiée, sinon la couleur `sinon`.
- `egal` : Deux pages disent la même chose : bleu, et vert avec la coche seulement si V a vérifié les deux.
- `badge_verifie` : Le badge d'une page vérifiée : vert, ou orange si ses fichiers ou ses sources ont bougé depuis.
- `poser_bouton` : Le même bouton sur toutes les pages, Année comptable comprise. `couleur` : celle du badge, donc verte seulement si la page est vérifiée.
- `page_tableaux` : Une page dont le contenu a ses tableaux sous « tableaux » (voir copies) : comparaison et Excel sont les mêmes pour toutes.
- `Bandeau`
- `JournalSimple` : Le journal d'une page qui a son propre verrou (Année comptable) : [(quand, action, explication)].
- `Journal` : Tous les événements de la page, le plus récent en haut ; en dessous, ce qui a changé depuis la copie précédente.
<!-- fin-auto -->
