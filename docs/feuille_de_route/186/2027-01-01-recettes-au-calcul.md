# Les recettes au calendrier des caisses : au calcul et sur le site

**Fait, au 1er janvier 2027.** La proposition baissait les cotisations d'un coup en
2026 et les pensions en cinq ans. Elle suit maintenant un seul calendrier, caisse
par caisse (décisions 154, 155 et 156 ; les mots du propriétaire sont dans
`2026-12-31-recettes-au-rythme-des-caisses.md`) :

- *En 2026*, la retraite de base devient le compte, et l'argent de l'État est coupé
  d'un coup, la TVA de l'Agirc-Arrco comprise. Les pensions de base déjà servies y
  passent par cinquièmes, de 2026 à 2030.
- *Une caisse qui a des réserves* garde ses pensions et ses cotisations jusqu'à
  leur épuisement : 2030 pour l'Agirc-Arrco, 2042 pour les avocats, 2055 pour
  l'Ircantec, après 2070 pour les indépendants, les libéraux et les navigants. Qui
  part d'ici là touche sa base du compte et sa complémentaire de sa caisse.
- *À son entrée*, on cotise 18 % en tout, et ses pensions passent au compte par
  cinquièmes, sur cinq ans. Les 5 % épargnés commencent là.
- *Au compte*, on porte ce qui est vraiment cotisé : pour un salarié du privé,
  25,83 % sous le plafond et 24,10 % au-dessus jusqu'en 2029, puis 18 %.

La règle est écrite une fois, dans `moteur/js/transition.js`, et ses années dans la
fiche `transition_des_pensions_en_cours.yaml`. Les scénarios 1 à 5 ne bougent pas.

## Avant et après

Solde du régime, en points de PIB (30 Md€ d'aujourd'hui), la garantie vieillesse à
part :

| La proposition | avant | après |
| --- | --- | --- |
| 2026 | − 3,35 | − 1,88 |
| 2027 ; 2028 ; 2029 | − 2,56 ; − 1,90 ; − 1,31 | − 1,12 ; − 0,50 ; + 0,02 |
| 2030 | − 0,81 | − 1,21 |
| 2040 | − 0,84 | − 1,40 |
| 2050 | − 0,50 | − 1,15 |
| 2070 | + 1,58 | + 0,77 |
| Solde moyen, 2026-2070 | − 0,30 | − 0,77 |
| À l'équilibre pour de bon | 2056 | 2063 |
| Dette en 2070, en part du PIB | 31 % | 58 % |

Le système actuel a un solde moyen de − 1,13 et 66 % de dette en 2070. La dette de
la proposition dépasse la sienne jusqu'en 2067.

Il manque 56 Md€ en 2026 au lieu de 100, et l'Agirc-Arrco en paie environ 27 par an
de ses réserves jusqu'en 2029 : il resterait une trentaine de milliards à emprunter
en 2026, 7 en 2027, puis rien jusqu'en 2030. Ensuite il manque davantage
qu'avant, 42 Md€ en 2040 au lieu de 25 : la TVA n'est plus là (0,36 point), et les
comptes ont reçu 25,83 % quatre ans de plus.

Au simulateur, nets par mois, en euros de 2026 :

| Carrière | système actuel | proposition, avant | maintenant |
| --- | --- | --- | --- |
| Salarié du privé au salaire moyen, parti en 2028 | 2 389 € | 1 677 € | 1 791 € en 2028, 1 809 € en 2034 |
| Le même, né en 1975, parti en 2040 | 2 411 € | 1 661 € | 1 680 € |
| Fonctionnaire au salaire moyen, parti en 2030 | 3 091 € | 2 478 € | 2 478 € |
| Contractuel public au salaire moyen, parti en 2040 | 2 434 € | 1 547 € | 1 925 € en 2040, 1 730 € en 2059 |
| Avocat à 2 salaires moyens, parti en 2035 | 2 461 € | 1 564 € | 1 936 € en 2035, 1 519 € en 2046 |
| Salarié du privé à 1,2 salaire moyen, parti en 2017 | 2 250 € | 1 613 € | 2 149 € en 2026, 1 763 € en 2034 |

Sur la fiche de paie, le salarié au salaire moyen né en 1975 gagnait 212 € nets par
mois dès 2026. Il en gagne 98 jusqu'en 2029, puis 229. L'avocat perdait 490 € par mois dès
2026 : il en gagne 89 tant que sa caisse est à part. Le fonctionnaire ne change pas.

## Le contrôle

Refait avec les hypothèses de la mesure du 31 décembre — la seule Agirc-Arrco à
part, sans le fonds —, le calcul la retrouve : − 2,08 en 2026 des deux côtés, − 1,35
contre − 1,25 en 2040, + 1,06 contre + 1,07 en 2070, − 0,65 contre − 0,61 en
moyenne. Le reste de l'écart vient des autres caisses à part, l'Ircantec surtout :
leurs pensions ne baissent plus avant leur entrée.

## Ce que cela déplace ailleurs

- *La baisse de CSG grandit* : l'État reprend la TVA de l'Agirc-Arrco, qui entre
  donc dans les impôts abandonnés par la retraite, 62 Md€ partagés en deux.
- *Les 5 % obligatoires* ne portent que sur qui verse 18 % : 8 Md€ en 2026 et 53 en
  2030, au PIB de 2025. Le chiffrage pour un projet de loi de finances les comptait
  sur tout le monde, 66 Md€ dès 2026 : corrigé.
- *Une phrase fausse du simulateur* : « 28 % en tout, comme aujourd'hui » se lisait
  aussi chez l'avocat, qui en verse 17.
- *Le fonds de 1 %* ne bouge presque pas : 13 Md€ fin 2030, 357 fin 2070, en euros
  de l'année. Il couvre un recul de 10 % à partir de 2037.

## Ce que le calcul laisse de côté

- *Les réserves des caisses* ne sont pas dans la dette : le déficit de l'Agirc-Arrco
  jusqu'en 2029 y est compté comme emprunté.
- *Les avocats et les navigants* n'ont pas de carrière type sur la page Coût (0,05
  point de PIB de cotisations), et les contractuels publics y pèsent 2,5 fois trop,
  ce qui vaut au plus 2 Md€ par an jusqu'en 2055.
- *L'année d'entrée* est une donnée de la fiche : un réglage de la page Coût ne la
  refait pas.
- *Les réversions déjà versées* restent sur les prix (16).
- *La variante prospective du chiffrage* garde 18 % dès 2026 : elle ne perd que la
  TVA.

## Ce qui revient au propriétaire

- Que devient le fonds de 1 %, qui ne sert jamais sur les hypothèses du COR ? La
  piste : cesser de prélever quand il couvre un recul de 10 %.
- Les réversions déjà versées suivent-elles les salaires (153), ou les prix (16) ?

*Suite, le même jour* : la retenue ne s'arrête pas (décision 158), et ces réversions
suivent les prix (159). Le calcul ne change pas.
