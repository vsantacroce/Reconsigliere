# Contrôle canton

Demande de V (28.12.2026) : entre « Données de l'employé » et « Salaires », une case de contrôle qui dit si les contrats et la fiche du canton (IS-P2) sont identiques :
salaires, bonus et dates. Réponse de V à la carte : « Oui, mais garde aussi les carrés ».

## Ce qui est construit

- Un onglet « Contrôle canton » pour l'année choisie en haut. Une ligne par employé qui a un montant au canton, ou qui est soumis à l'impôt selon ses contrats.
- Quatre cases par ligne : Salaire, Bonus, Début, Fin. « égal » en bleu, « différent » en rouge, vide s'il n'y a rien à comparer. « ✔ égal » en vert seulement si V a vérifié
  l'impôt et la page de l'employé. Un clic montre les mois différents : contrat, canton, différence.
- Personne d'un seul côté : « pas au canton », « pas soumis » ou « pas de contrat », en rouge.
- Salaire et bonus : les totaux de janvier au dernier mois comparé (D65). Bonus du contrat : la partie « Primes » de Données de l'employé.
- Dates : la fiche du canton n'a que des mois. Premier et dernier mois avec un salaire, contre premier et dernier mois sous contrat et soumis.
- Le badge de la page attend ses deux sources et l'absence d'écart. 6. Calcul est bloqué par un écart, mais n'attend pas ce badge.

## Approches

1. Nouvel onglet, carrés gardés dans Impôt à la source : choisie par V.
2. Nouvel onglet, carrés déplacés : un seul endroit, mais V veut garder les carrés.
3. Bloc dans l'onglet Salaires : pas ce que V a demandé (« entre Données de l'employé et Salaires »).
