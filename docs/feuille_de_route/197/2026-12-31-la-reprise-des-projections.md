# Le travail de Codex repris sur le site, après trois corrections

Codex avait laissé son travail sur les dépenses futures dans une branche,
`revue/projections-retraites-2026-12-30`. Le propriétaire a choisi, le 30
décembre 2026, de tout reprendre après correction. Tout y est, avec trois
choses changées : le réglage du nombre d'indépendants, l'effectif de chaque
génération, et le temps de calcul.

## Le nombre d'indépendants ne déforme plus les autres métiers

La DREES compte 1 202 469 retraités de la complémentaire des indépendants en
2024. Pour les retrouver, il faut donner plus de poids à l'artisan de la
grille, donc en reprendre à d'autres carrières. Le réglage de Codex tenait en
même temps le nombre total de retraités et celui des pensionnés de la Cnav.
Or l'artisan part tard. Pour garder ces deux nombres, le calcul gonflait les
carrières qui partent tôt : +25,7 % de policiers et de surveillants en 2024,
+101,6 % en 2070. Ils passaient de 8,0 à 10,1 % des départs de l'État en
2025, quand la part publiée est de 8,0 %.

Le nombre d'anciens artisans n'apprend rien sur le partage entre policiers et
administratifs. Une caisse où l'artisan n'a aucun droit garde donc désormais
ses profils dans les mêmes proportions. La somme des poids et les parts de
dépense de chaque groupe de régimes tiennent toujours, chaque année de 2013 à
2070. Huit réglages ont été comparés, qui diffèrent par ce qu'ils gardent. Le
retenu est le seul qui ne vide aucune carrière : la plus touchée y garde
81,5 % de son poids, contre 6 à 45 % avec les autres. En échange, le nombre
total de retraités n'est plus tenu à l'unité : il recule de 0,42 à 1,13 %
selon l'année.

## Chaque génération pèse son propre effectif

La pyramide de l'Insee compte des âges révolus au 1er janvier. Au 1er janvier
2025, les personnes de 78 ans sont nées en 1946. Le modèle les prenait pour
celles de 1947, et chaque génération recevait ainsi l'effectif de celle née un
an avant elle. L'erreur est ancienne. Codex l'avait trouvée, et ne l'avait
corrigée que dans la comparaison au COR. Elle se voit le mieux au bord du
baby-boom : les personnes nées en 1946 étaient comptées 461 740 en 2025 au
lieu de 614 393.

Le bilan des six systèmes, les contrôles et les scripts de mesure lisent
maintenant la bonne génération. Les masses de l'année prennent l'effectif
moyen de l'année, les nombres de retraités celui du 31 décembre. Un compte de
retraités de 65 ans et plus prend pour moitié la génération qui atteint 65 ans
dans l'année, faute de quoi il dépassait la population de cet âge.

Les années de métier d'avant l'artisanat, réglées sur la seule pension
complémentaire de 2013, ont suivi : 33 au lieu de 32 pour la génération
1955, 34 au lieu de 33 pour celle de 1960. En 2024, le modèle donne 146,31
euros par mois, et la DREES 147,90.

## Le calcul retrouve sa vitesse

Comparer la dépense au COR demande de suivre chaque génération au mois près,
ce que Codex faisait à chaque calcul du coût. Seule la page Coût et quelques
mesures le lisent. La comparaison se demande donc à part
(`memoire.cout(comparaison=True)`).

| Calcul du coût, sans mémoire | Secondes |
|---|---:|
| `main` avant la reprise | 43 |
| branche de Codex | 86 |
| après la reprise | 46 |
| la comparaison au COR, là où elle sert | +35 |

## Ce que cela change

| | `main` avant | branche | reprise |
|---|---:|---:|---:|
| Solde moyen de la proposition, 2026-2070, % du PIB | +0,25 | +0,16 | +0,13 |
| Sa réserve en 2070, % du PIB | 10,0 | 4,6 | 2,5 |
| Retraités de 2025 à 2070, écart à la croissance du COR | +1,7 % | +1,6 % | −0,3 % |
| Pension relative au revenu d'activité, écart au COR | +2,7 % | +1,4 % | +3,4 % |
| Plus grand écart aux dépenses passées, depuis 2000 (en 2009) | −6,7 % | −5,9 % | −5,4 % |
| Écart moyen de la dépense au COR, 2025-2070, points de PIB | sans mesure | 0,09 | 0,16 |

La dernière ligne est moins bonne que sur la branche. Remettre le seul réglage
de Codex dans le modèle du jour rend ses 0,09 point : l'accord plus serré
tenait tout entier aux policiers et surveillants ajoutés. La dépense du
modèle part de 14,10 % du PIB en 2025, contre 14,12 au COR, et arrive à 15,62
en 2070, contre 15,30. L'écart le plus grand est de 0,355 point, en 2039. En
2070, il vient de la pension moyenne rapportée aux revenus d'activité, et
presque pas du nombre de retraités.

La règle de la Cnav reprise de Codex, qui tronque au millième chaque
coefficient de revalorisation à venir, a été relue par un second Opus, qui la
trouve juste. Un salarié au salaire moyen, né en 1975 et parti à 64 ans en
2039, touche 3 303,47 euros de 2039 par mois au lieu de 3 312,95. L'entrée du
journal de veille est datée du même jour.

## Trois conclusions des notes de Codex qui ne tiennent plus

Les notes des 29 et 30 décembre gardent les chiffres de leur date, comme le
paragraphe « Résultats des contrôles » de la feuille de route.

- Les générations 1971 à 1976 partaient quatre mois et demi avant ce que
  prévoit le COR. Elles partent deux mois et demi avant.
- Donner à chaque génération ses durées de carrière réduisait l'écart moyen de
  dépense au COR, de 0,101 à 0,089 point de PIB. Cela l'augmente, de 0,076 à
  0,134.
- Répartir les départs autour du taux plein le réduisait de 3,77 %. Cela
  l'augmente, de 0,134 à 0,159.

Ces deux dernières corrections restent : elles suivent les durées du COR et les
départs observés par la DREES, et non l'écart qu'elles laissent.

## Les tests

Vingt-quatre tests de la branche comparaient le modèle du jour, au chiffre
près, à des relevés datés ou à des nombres copiés de sa sortie. Chaque
correction les aurait fait rougir. Les relevés de `docs/mesures/197/` gardent
les chiffres de leur date. Les tests vérifient qu'ils se refont ligne pour
ligne (`tests/outils_releves.py`), puis les égalités, les ordres et des
valeurs arrondies.

## Ce qui reste

- L'écart de 2039, et la pension moyenne qui baisse moins vite qu'au COR :
  commencer par les durées et par les départs autour du taux plein, qui
  l'augmentent désormais.
- La projection qui n'emprunte rien aux dépenses du COR après 2024 ne sert
  toujours pas au site. Son écart moyen est de 0,34 point.
- Les coefficients de la Cnav servent aussi, sans texte lu, aux navigants et à
  la Polynésie ; et par supposition aux parlementaires, au Conseil économique,
  social et environnemental, au Sénat et à Wallis-et-Futuna. L'effet est de
  0,46 % au plus.
- Un scénario où les prix baisseraient ferait baisser ces coefficients, ce que
  l'article L. 161-25 du code de la sécurité sociale interdit. Aucun scénario
  du site n'en est là.
