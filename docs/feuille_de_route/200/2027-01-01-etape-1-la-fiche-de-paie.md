# Étape 1, fin : sans proposition, la fiche de paie s'arrête au droit en vigueur

L'étape 1 laissait une chose en suspens : `remunerationDeLaCarriere`
(`remuneration.js`) écrivait toujours deux fiches, celle du droit en vigueur et celle de la
proposition, à 18 %, même quand le moteur n'avait pas de proposition.

## Ce qui change

- Le simulateur dit à la fiche de paie s'il porte une proposition (`proposee`). Sans elle,
  chaque année s'arrête au droit en vigueur : `proposition` est nulle, comme la fiche de la
  réforme finie (`cible`) et l'année où l'assuré y entre (`entree`).
- Le rapport du net au brut de la proposition (`Montants`, `contexte.js`) vaut alors zéro :
  il ne se lit que pour elle.

## Ce qui a été vérifié

- Le test d'abord : sans la proposition, le moteur rendait un net de 84 % du brut pour une
  réforme qui n'existait pas (`tests/js/proposition-branchee.test.js`).
- Sur les 1 076 carrières des témoins, dont 436 ont une fiche de paie : avec la proposition,
  fiches et sorties identiques avant et après ; sans elle, la fiche du droit en vigueur est
  la même, année par année.
- Les dix pages du site et seize carrières d'essai : aucun caractère ne change.

## Ce qui reste hors de l'étape

Les réglages de la proposition (18 %, 65 ans, la garantie) sont toujours au milieu des
autres, dans `config.js`. Le coût (`cout.py`, `agregats.js`) et les demandes du pont qui
portent sur elle vont à l'étape 5.
