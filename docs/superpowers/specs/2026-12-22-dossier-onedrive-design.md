# Dossier de travail sur le OneDrive de l'entreprise

## Pourquoi

Demande de V (22.12.2026) : le dossier de Reconsigliere (sa « base de données ») doit être sur « Vincent – MinWave », le OneDrive
professionnel, pour que le programme utilise les mêmes données quel que soit le PC. Conception approuvée par V le 22.12.2026.

## Approches envisagées

1. Le dossier de travail reste un dossier Windows ordinaire, placé dans le dossier OneDrive synchronisé. **Retenu** : le programme
   lit et écrit comme avant, sans mot de passe ni connexion à programmer, et fonctionne sans internet.
2. Accès direct à OneDrive par internet. Écarté : autorisation d'administrateur nécessaire, rien ne marche sans connexion.
3. Données en local et copie régulière vers OneDrive. Écarté : deux versions des données, donc des écarts.

## Conception

1. **Choix du dossier.** `nuage.dossier_onedrive()` : variable Windows `OneDriveCommercial`, puis dossiers `OneDrive - *` du profil ;
   celui qui contient déjà `Reconsigliere` passe avant les autres. Jamais le OneDrive personnel. Au premier lancement, le dossier
   `Reconsigliere` de ce OneDrive est utilisé sans question. Sans OneDrive : `Documents`, avec la question actuelle.
2. **Ancien PC.** Si le dossier mémorisé est hors du OneDrive, la fenêtre propose d'y passer. Les fichiers manquants sont copiés.
   Un fichier différent n'écrase rien : la version de l'ancien PC va dans `versions_ancien_pc/<PC>/…`, que le programme ne lit pas
   (à côté de l'original, elle serait lue en double). Une année comptable (`exercices/AAAA`) est traitée en bloc, car son empreinte
   ne vaut que pour l'ensemble. L'ancien dossier n'est jamais modifié. Au moindre fichier illisible, le programme reste sur
   l'ancien dossier et le dit. Un refus est retenu : la question n'est posée qu'une fois.
3. **Deux PC.** Un fichier par PC dans `presence/`, rafraîchi toutes les 5 minutes, effacé à la fermeture, ignoré après 15 minutes.
   Avertissement à l'ouverture, et plus tard si un autre PC arrive. Ce n'est pas un verrou : OneDrive met un moment à synchroniser.
4. **Sans connexion et fichiers bloqués.** `attrib +P -U` sur le dossier (« Toujours conserver sur cet appareil »). Chaque
   enregistrement est réessayé pendant deux secondes environ si Windows répond que le fichier est occupé.
5. **Chemins.** `sorties/imports/index.json` garde des chemins relatifs : le chemin complet change d'un PC à l'autre.

## Non-buts

Verrou strict entre PC, fusion de deux classeurs différents, déplacement des réglages (la clé API reste sur chaque PC).
