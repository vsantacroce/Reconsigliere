# Données de l'employé et contrôle de l'impôt à la source : conception

Date : 24.12.2026. Maquette montrée à V, changements demandés par V le même jour et repris ici. Construit sur la version 0.20.0 (contrats et chaîne).

## Pourquoi

L'impôt à la source est calculé sur le salaire brut et les allocations. V veut être sûr que ces montants sont ceux du contrat avant de
vérifier l'impôt et de l'envoyer plus loin dans la chaîne.

## Ce que V voit

- **Données de l'employé, page principale** : une ligne par employé et douze petits carrés pour l'année choisie. Gris : pas dans la société.
  Vert : a travaillé tout ce qui était prévu. Orange : changement ce mois-là (arrivée ou départ en cours de mois, nouveau contrat,
  nouveau salaire, nouveau taux). Blanc : mois à venir.
- **« + »** : ajoute un contrat ou une modification dans l'année choisie.
- **Page d'un employé et d'une année** : seulement ce qui concerne cette année : contrats et modifications, impôt à la source (de quand à
  quand), état civil, enfants, primes, et ce qu'il faut payer chaque mois. Le PDF du contrat est à côté. Badge « Vérifié ».
- **Nouvelle année** : elle reprend ce qui est encore valable ; V contrôle et vérifie.
- **Impôt à la source** : par employé, une case verte ou rouge sous le salaire de chaque mois. Un clic ouvre le détail.

## Règles

1. Une information est écrite une fois, avec ses dates. Une année montre ce qui la touche ; ce qui arrive après n'y change rien.
2. Une modification qui changerait une année vérifiée est refusée, même faite depuis une autre année.
3. Salaire du mois = salaire annuel à 100 % × taux / 12, arrondi à 5 centimes. Mois incomplet : jours sous contrat / jours du mois.
   Allocations : entières dès qu'un jour du mois est couvert. Ce sont les règles du classeur de paie 2025.
4. Un nouveau contrat ferme le précédent la veille s'il n'avait pas de fin. Deux contrats qui se chevauchent sont refusés.
5. Contrôle : total de janvier au mois, côté contrat et côté impôt, pour les mois soumis à l'impôt. Salaire avec allocations (PBI) et primes
   (PNR) sont comparés séparément. Le premier mois rouge est celui où les totaux divergent ; en fin d'année ils doivent être égaux.
6. L'impôt ne peut être vérifié que si toutes les pages d'employés de l'année sont vérifiées et si la dernière case de chacun est verte.

## Façons de faire considérées

- **Un fichier par employé, avec des dates (retenu)** : l'année suivante reprend tout sans recopie.
- Un fichier par employé et par année : simple à verrouiller, mais chaque information recopiée peut diverger.
- Lire les contrats dans le classeur de paie : il ne donne ni les dates de l'impôt ni l'état civil, et V veut les saisir ici.

## Choix de Claude, faciles à inverser

Les primes sont notées et comparées. Les bruts de Salaires viennent encore du classeur de paie ; ils passeront par `employes.verifiees` dans la
livraison 2 de la chaîne. Les absences non payées ne sont pas suivies.
