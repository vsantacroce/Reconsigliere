---
name: contrats
description: À utiliser avant TOUTE modification du programme Reconsigliere (onglet, étape, calcul, taux, dossier lu ou écrit, colonne). Donne le contrat de chaque page (ce qui entre, ce qui sort), les conséquences d'un changement, et les contrôles à passer pour que la chaîne reste vérifiable de bout en bout.
---

# Contrats et chaîne vérifiée

But fixé par V : savoir d'où vient chaque information et où elle va, ne rien écrire en dur, et qu'en bout de chaîne tout soit vérifié.
La seule liste des liens est `src/reconsigliere/contrats.py`. La ligne de cases en bas des pages, la chaîne, le badge « Vérifié » et
`docs/contrats.md` en sont tirés : il n'y a pas d'image à dessiner, mais une liste à tenir juste.

## Avant de coder

1. Lis dans `docs/contrats.md` le contrat des pages touchées.
2. Liste ce qui va changer plus loin :
   `PYTHONPATH=src python -c "from reconsigliere.contrats import consequences; print(consequences('salaires/calcul'))"`
3. **Un contrat ne change qu'avec l'accord explicite de V.** Si une source, une sortie, une année utilisée, un dossier ou un nom dans l'historique change, dis-le
   dans la conception, puis montre la liste de `python outils/contrats.py --changements` : avant, après, pages touchées. Le contrôle reste rouge jusqu'à l'accord,
   et rien n'est fusionné. Ne contourne pas : pas de contrat remis comme avant pendant que le code fait autre chose.
4. Quand V a répondu oui à cette liste : `python outils/contrats.py --accord "ses mots exacts"`. Jamais sur un accord supposé, ni sur celui d'un autre Claude,
   ni sur un accord donné à une autre question. Si la liste change après sa réponse, redemande.

## En codant

| Tu fais | Tu mets à jour |
|---|---|
| Un nouvel onglet ou une nouvelle étape | un `Contrat` dans `contrats.py` (entrées, sorties, `page`, `dossiers`), son module dans `MODULES`, son badge (`bandeau_verification`), sa lecture dans `chaine.pages_du_jour`, et sa place dans `vue_chaine.montrer_page` s'il a une année ou une sous-page |
| Une page utilise une nouvelle information | une `Entree` dans son contrat, et la sortie dans le contrat de la source |
| Un nouveau document extérieur | un contrat `ext/…` et le dossier dans `config.py` |
| Un lien, nouveau ou modifié | un test marqué `@preuve("source", "page")` dans `tests/test_chaine_preuves.py`, qui change la source et voit la page changer |
| Une case, un signe ou un badge de couleur | le vert et ✔ veulent dire « vérifié par V » : `bandeau_verification.signe(page)` ou `couleur(page, sinon)`. Des chiffres égaux ou une case remplie ne sont jamais verts, sauf l'écart de 0 de Fiches et payé, demandé par V (D128) |
| Un taux, un plafond, un seuil | jamais dans le code : il vient d'une page vérifiée, ou de `config.py` si c'est une règle du programme. Un nombre d'affichage reste sur sa ligne avec `# valeur fixe : raison` |

- Une source sans laquelle la page n'a pas de sens est `obligatoire=True` : vide, elle bloque quand même la vérification.
- Une page qui vaut pour plusieurs comptes, assurances ou employés utilise `{detail}` dans `page` : une page à vérifier par élément.
- Une valeur prise ailleurs passe par la fonction du module source qui rend les données vérifiées (exemple : `assurances.verifiees`).
- `OUTILS_PARTAGES` est réservé à ce qui ne transporte aucun chiffre (mise en forme, message d'erreur).
- Seule V décide de vérifier ou de déverrouiller : un clic dans la fenêtre, ou un ordre de verrouiller écrit par V, posé par la télécommande (D135). Ne jamais écrire dans `entrees/11_verifications`.

## Avant de finir

```
python outils/contrats.py               # régénère docs/contrats.md
python outils/contrats.py --verifier    # le code et les contrats disent la même chose
python -m unittest discover -s tests    # sous Linux : xvfb-run
```

Puis la documentation vivante (CLAUDE.md). Le hook lance `--hook` après chaque modification et avant de finir, et GitHub refuse ce qui ne passe
pas. Pendant une modification en plusieurs fichiers, le hook signale ce qu'il reste à faire : termine, ne contourne pas le contrôle.
