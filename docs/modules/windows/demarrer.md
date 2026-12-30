# windows/demarrer.pyw : le lanceur installé, qui se met à jour

## À quoi il sert

Lancé par l'icône du bureau. À chaque ouverture : demande à GitHub le dernier commit de `main`, télécharge le code s'il est plus récent,
réinstalle les bibliothèques si `requirements.txt` a changé, puis ouvre la fenêtre ([fenetre](../fenetre.md)). Sans internet ou en cas
d'erreur, la version installée s'ouvre.

Pendant une mise à jour, la version d'avant est gardée dans `app.ancien` jusqu'à ce que la nouvelle soit en place. Si Windows refuse de renommer un dossier,
le lanceur réessaie pendant dix secondes, puis remet la version d'avant et l'ouvre. La mise à jour est retentée à l'ouverture suivante.

Une seule ouverture à la fois : si la fenêtre est déjà ouverte, un nouveau clic la ramène devant, sans mise à jour. Si une ouverture est
en cours, le second clic attend qu'elle se termine.

## Ce qu'il lit

- `api.github.com` (dernier commit) et `codeload.github.com` (zip du code), avec un délai réseau de 5 secondes.
- Dans `%LOCALAPPDATA%\Reconsigliere` : `version.txt`, `branche.txt` (branche suivie, `main` par défaut), `requirements.installe`.

## Ce qu'il écrit

Dans `%LOCALAPPDATA%\Reconsigliere` : le dossier `app` (remplacé à chaque mise à jour), `app.nouveau` et `app.ancien` le temps de la mise à jour, `version.txt`, `requirements.installe`,
`journal.txt`, et `verrou` (fichier vide, tenu par le programme ouvert). Il ne touche jamais au dossier de travail.

## Ce qui casse si on le change

- **Tout ce qui est poussé sur `main` arrive chez l'utilisateur à l'ouverture suivante.** Une erreur fusionnée dans `main` est
  installée sans contrôle : d'où l'importance des tests GitHub avant fusion.
- **`app.ancien`** ne s'efface qu'une fois la nouvelle version en place. Le 30.12.2026, un renommage refusé par Windows avait laissé le PC sans aucune version.
- **Une correction du lanceur agit avec une ouverture de retard** : l'ancien lanceur installe la version qui contient le nouveau, qui sert dès l'ouverture suivante.
- Il est copié par [installer.ps1](installer.md) : une modification de ce fichier n'atteint les installations existantes que par
  la mise à jour elle-même ; une erreur qui l'empêche de démarrer oblige à relancer l'installateur.
- Nouvelle bibliothèque dans `requirements.txt` : installée automatiquement à la prochaine ouverture (connexion requise).
- **Netteté avant « Mise à jour… »** : cette petite fenêtre s'ouvre avant le programme, dans le même processus. Sans le réglage fait juste avant,
  les onglets et les titres du programme sont deux fois trop petits après chaque mise à jour.
- **Le verrou** est gardé jusqu'à la fermeture du programme. Sans lui, un second clic remplace les fichiers pendant que le premier démarre,
  et l'ouverture échoue. Windows le libère seul si le programme plante : il ne faut donc jamais l'effacer à la main.
- **Le titre de la fenêtre** est écrit ici et dans [fenetre](../fenetre.md) : s'il change à un seul endroit, la fenêtre ouverte n'est plus retrouvée.

## Dépendances (automatique)

<!-- debut-auto -->
_Partie générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

- **Fichier :** `windows/demarrer.pyw` (318 lignes)
- **Dépend de :** aucun autre module du programme
- **Utilisé par :** aucun module (point d'entrée)
- **Bibliothèques externes :** aucune

Fonctions et classes publiques :

- `dossier_base`
- `journaliser`
- `lire`
- `requete`
- `dernier_commit`
- `python_console` : pythonw.exe n'a pas de sortie : pip doit tourner avec python.exe, dans le même dossier.
- `installer_bibliotheques`
- `renommer`
- `complet`
- `remettre_l_ancienne` : Une mise à jour s'est arrêtée au milieu : la version d'avant reprend sa place.
- `programme_a_ouvrir` : Le dossier de la version installée ; celui de la version d'avant si elle n'a pas pu être remise à sa place.
- `mettre_a_jour`
- `nettete` : Avant la première fenêtre : Tk garde l'échelle lue à ce moment-là, et le programme s'ouvre ensuite dans le même processus.
- `Ecran` : Petite fenêtre « Mise à jour… », créée seulement si une mise à jour a lieu.
- `verifier_mise_a_jour`
- `ramener_fenetre` : Remet devant la fenêtre de Reconsigliere si elle est ouverte. Faux si elle ne l'est pas.
- `prendre_verrou` : Le fichier verrouillé, à garder ouvert jusqu'à la fin du programme, ou None si une autre ouverture le tient.
- `ouvrir`
- `demarrer`
<!-- fin-auto -->
