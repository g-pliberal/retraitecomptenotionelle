# Étape 1 : la proposition se branche sur le calcul, et s'en débranche

Jusqu'ici, le calcul connaissait la proposition du parti par son nom,
`notionnel_liberal`, en une dizaine d'endroits. La retirer du paquet l'arrêtait : « Cannot
read properties of undefined ». Qui voulait les scénarios théoriques seuls, ou sa propre
proposition à leur place, devait récrire une partie du moteur.

## Ce qui change

- Le moteur reconnaît une proposition à ce qu'elle ajoute au compte : une garantie
  vieillesse, un pilier capitalisé, un âge légal, le passage des caisses au compte, un
  fonds (`propositionBranchee`, `simulateur.js`). Son nom ne compte plus.
- Sans elle, il rend le système actuel et les scénarios 2 à 5. La sortie ne porte alors ni
  garantie, ni rente capitalisée, ni départ reporté.
- Il n'en branche qu'une à la fois, et refuse la seconde en les nommant. Une comparaison
  n'a qu'une place pour un départ reporté, une garantie servie et une fiche de paie
  proposée.
- La comparaison porte les scénarios que le paquet énumère, et non plus une liste écrite
  dans le code. C'est un des deux verrous que l'action 144, les propositions des candidats,
  avait relevés.

## Ce qui a été vérifié

- Sur les 1 076 carrières des témoins, avec la proposition : sortie identique à l'octet
  avant et après le changement, pour les six scénarios.
- Sur les mêmes, sans elle : les scénarios 1 à 5 sont identiques au dernier bit, et la
  sortie ne la nomme plus.
- Ce que chaque système verse et sert, année par année et après impôt, sur une carrière
  sur huit : même constat.
- La proposition sous un autre nom : mêmes montants.

`tests/js/proposition-branchee.test.js` le tient sur la première carrière de chaque
famille de témoins, et `tests/test_moteur_a_part.py` refuse qu'un module du calcul nomme
la proposition.

## Ce qui reste à l'étape 1

1. La fiche de paie. `remunerationDeLaCarriere` (`remuneration.js`) écrit toujours deux
   fiches, celle du droit en vigueur et celle de la proposition, à 18 %. Sans proposition,
   la seconde ne devrait pas exister, et `contexte.js` devrait s'en passer.
2. Les réglages de la proposition (18 %, 65 ans, la garantie) sont au milieu des autres,
   dans `config.js`. Ils ne servent à rien sans elle, mais un tiers les y trouverait.

Hors de l'étape : le coût (`cout.py`, `agregats.js`) et les demandes du pont qui portent
sur la proposition, à l'étape 5 ; les pages, à l'étape 4.
