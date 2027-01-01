# Le fonds de 1 % pour les mauvaises années, au calcul et sur le site

**Fait, au 31 décembre 2026.** Les pensions de la proposition suivent la masse
salariale. L'année où elle recule, elles baisseraient en euros. Le propriétaire a
décidé d'un fonds, et rien d'autre : « il y a une contribution sur 1% de la pension
qui sert à alimenter un fond en cas de baisse. On utilise seulement l'argent de ce
fond […]. Si cela baisse plus que le montant du fond, cela signifie que c'est une
baisse structurelle » (décision 147). Le modèle l'applique :

- *Ce qu'il reçoit* : 1 % (107) de toutes les pensions (138), dès la bascule (73).
  Une pension du régime général de 1 000 € que le compte servirait 600 € passe à
  920 € en 2026 : le fonds en retient 9,20 €, il en reste 910,80.
- *Ce qu'il paie* : l'année d'un recul, de quoi tenir les pensions à leur montant
  de l'année d'avant, tant qu'il a de quoi. Vide, il laisse la baisse s'appliquer,
  et c'est du nouveau montant que la suite repart. Ni dette, ni cotisation, ni
  impôt.
- *Où il est placé* : au taux de la masse salariale (73).

La règle est écrite une fois, dans `moteur/js/revalorisation.js`
(`menerLeFonds`), et ses choix dans la fiche `fonds_des_mauvaises_annees.yaml`. Les
scénarios 1 à 5 ne bougent pas : comparés sur les 1 064 carrières témoins, seules
changent les lignes de la proposition.

## Avant et après

Le fonds est à côté du régime : dépenses, solde, équilibre en 2056 et dette de la
page Coût sont les mêmes au centime. Seule la garantie vieillesse, qui complète ce
qui reste à chacun, coûte un peu plus.

| Garantie vieillesse, en Md€ de l'année | avant | après |
| --- | --- | --- |
| 2026 | 28,0 | 28,3 |
| 2030 | 38,5 | 38,9 |
| 2050 | 52,1 | 52,7 |
| 2070 | 83,5 | 84,2 |

| Le fonds, en Md€ de l'année | reçoit | contient en fin d'année | en part du PIB | recul qu'il comblerait l'année suivante |
| --- | --- | --- | --- | --- |
| 2026 | 2,6 | 2,6 | 0,08 % | 2,0 % |
| 2030 | 3,2 | 13,9 | 0,40 % | 5,1 % |
| 2040 | 4,5 | 61,7 | 1,36 % | 12,8 % |
| 2050 | 5,7 | 134,7 | 2,36 % | 19,8 % |
| 2070 | 7,0 | 355,7 | 4,19 % | 34,5 % |

Au simulateur, par mois et nets, une fois les étapes faites :

| Carrière | système actuel | proposition, avant | après |
| --- | --- | --- | --- |
| Salarié du privé à 1,2 salaire moyen, parti en 2017 | 2 250 € | 1 630 € | 1 613 € |
| Fonctionnaire à 1,2 salaire moyen, parti en 2017 | 3 525 € | 2 281 € | 2 258 € |
| Salarié du privé à 0,6 salaire moyen, parti en 2017 | 1 296 € | 1 263 € | 1 258 € |
| Salarié du privé au salaire moyen, né en 1975 | 2 650 € | 1 882 € | 1 865 € |

Le petit salaire ne perd que la moitié du centième : la garantie rend l'autre.

**Ce qu'il vaut.** Depuis 1941 la masse salariale n'a reculé qu'en 2020, de 4,0 %,
avant de remonter de 7,9 %. Le fonds couvrirait une telle année à compter de la fin
de 2029. Une crise comme celle des années 1930, cinq reculs de suite, l'aurait vidé.
Sur les hypothèses du COR que suit le site, elle ne recule jamais après 2026 : il
ne sert pas, et grossit.

## Ce que le calcul a dû choisir

- *Une caisse à part n'y verse rien*, et il ne la protège pas : ses pensions
  gardent leur règle. L'Agirc-Arrco y entre en 2030.
- *Les réversions déjà versées n'y versent rien* : elles suivent les prix (16),
  qu'un recul des salaires ne fait pas baisser.
- *La retenue passe avant la garantie*, qui complète la pension qui reste : son
  plancher de 800 ou 1 050 € est entier.
- *La CSG et l'impôt se prennent sur la pension qui reste*, comme sur une pension
  plus basse.

## Ce qui revient au propriétaire

- Que devient un fonds qui ne sert jamais, 356 milliards en 2070 ? Les décisions
  75 (« Rendue au stock en route ») et 133 étaient écrites pour une autre réserve.
  Deux voies simples : cesser de prélever quand il couvre un recul donné, 10 % par
  exemple, atteint en 2036, ou rendre chaque année ce qui dépasse.
- Les réversions déjà versées doivent-elles suivre les salaires (153), et donc y
  verser aussi ?

*Suite, le 1er janvier 2027* : la retenue continue toujours (décision 158), et ces
réversions suivent les prix, sans rien y verser (159).
