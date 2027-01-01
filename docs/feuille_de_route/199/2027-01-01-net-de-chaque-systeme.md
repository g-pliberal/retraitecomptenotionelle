# Le net de chaque système, à la tranche de CSG de sa propre pension

Suite de `2027-01-01-cotisations-de-tiers.md`. Le propriétaire a répondu le 1er janvier 2027
à « Calculer le net de chaque système avec son propre taux de CSG ? » : « Oui, chacun à son
taux ». La décision du 4 octobre 2026 (action 138, étape 2), qui gardait partout le taux du
système actuel, est remplacée.

## Ce qui était faux

L. 136-8 fixe la CSG d'une pension sur le revenu fiscal du foyer. Une réforme qui change la
pension change donc la tranche. Les systèmes notionnels gardaient pourtant le taux de la
personne au système actuel : une pension de 754 € par mois, que la loi exonère, y perdait
9,4 %.

## Ce que fait le modèle

`Montants.duSysteme` (`contexte.js`) lit, pour chaque système, la tranche du revenu présumé
fait de sa pension, avec les ressources du conjoint et les pensions étrangères. Le revenu
fiscal que la personne dit contient sa pension du système actuel : il suit l'écart des deux.
La garantie vieillesse de la proposition n'est, comme l'ASPA, ni comptée ni prélevée : une
convention, que le programme ne dit pas. La proposition a deux nets, avec l'épargne volontaire et
sans elle ; la courbe année par année suit la tranche de chaque année. L'écart au système
actuel et le taux de remplacement se lisent sur ces nets. Qui réside hors de France garde son
taux, qui ne dépend pas du revenu.

Restent au taux d'un seul : les indicateurs de cycle de vie, au taux plein pour tous comme le
COR (rapport de juin 2026, figure 3.A), et la dépense nette de la page Coût, au taux effectif
des retraités d'aujourd'hui.

## Ce qui bouge

Née en 1975, salariée du privé de 21 à 64 ans, sans interruption, net par mois.

| | Scénario 2 | Scénario 4 | Proposition, sans l'épargne volontaire |
|---|---:|---:|---:|
| Salaire moyen | 683 → 754 € | 1 690 → 1 722 € | 1 739 → 1 771 € |
| Smic | 412 → 431 € | 1 019 → 1 065 € | 1 255 → 1 311 € |

Aucun brut ne bouge, ni aucun montant du système actuel.
