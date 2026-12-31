# Le compte notionnel, vérifié de bout en bout

Au 31 décembre 2026. « Sur les calculs en eux-mêmes, je ne souhaiterais aucune
erreur. J'ai aujourd'hui des doutes sur ce que je t'avais dit au début du
projet ; notamment sur le calcul du compte notionnel » (le propriétaire). Les
consignes passées n'ont donc pas valu preuve. Chaque étape du compte a été
refaite à la main, puis confrontée aux systèmes réels et aux travaux publiés.

**Le verdict.** Les opérations sont justes. Neuf règles étaient fausses : elles
sont corrigées. Quatre points sont des choix, que le propriétaire tranche.

## Les opérations sont justes

Un calcul indépendant du moteur, écrit sur les seules données brutes, refait
trois salariés nés en 1960, 1975 et 2000 : cotisations de chaque année,
revalorisation, diviseur, pension. Les capitaux coïncident à 0,01 % près
(712 256,85 € des deux côtés pour la génération 1975, les deux parts), les
diviseurs de la table commune au centième (23,43 ; 24,91 ; 27,03). Les taux
annuels de l'artisan, de l'État, de la CNRACL, du libéral et de l'exploitant
sont ceux des textes.

## Neuf règles fausses, corrigées

Le scénario 1 ne bouge dans aucune des 1 064 carrières témoins. La proposition,
le scénario 6, ne bouge que pour trois d'entre elles, « sans activité ». Les
montants sont des pensions annuelles au départ, sauf la première ligne.

| Ce que le modèle faisait | Exemple | Avant | Après |
|---|---|---|---|
| Il passait aux prix, en 2026, les pensions servies des scénarios 2 et 4, dont le compte a pourtant toujours existé | Scénario 2, né en 1950, parti en 2010 : pension de 2040 | 8 556 € | 9 852 € |
| Il faisait cotiser le statut « sans activité » à partir de 2026 | Scénario 4, né en 1990, sans activité toute sa vie | 24 165 € | 0 € |
| Il prêtait aux scénarios 3 et 5 l'âge de 65 ans du parti | Scénario 3, salarié moyen né en 1975 | 29 042 € | 30 037 € |
| Il refondait dans le compte une pension déjà servie | Scénario 3, militaire de 20 à 40 ans, puis salarié | 30 965 € | 34 020 € |
| Il comptait dans les droits acquis des années que personne n'a cotisées, contre la règle écrite | Scénario 3, le même salarié, malade de 2005 à 2008 | 28 329 € | 25 868 € |
| Il gardait le système actuel à qui part en 2026, quand la réforme commence le 1er janvier | Scénario 3, né en 1963, parti en juillet 2026 | 29 279 € | 28 426 € |
| Il convertissait à l'âge de référence les droits de qui l'a dépassé | Scénario 3, né en 1940, parti à 88 ans | 130 254 € | 74 036 € |
| Il perdait la date d'entrée dans un régime | Scénario 3, agent de la RATP recruté en octobre 2023 | 18 375 € | 17 608 € |
| Il perdait le mois de naissance | Né en novembre 1961 : 168 trimestres requis au lieu de 169 | | |

La première est la plus lourde. Diviser un capital par l'espérance de vie
suppose que la pension suive ensuite l'indice du compte : le COR le dit
(septième rapport, janvier 2010, annexe 8), et la fiche `indexation_du_compte`
aussi. Avec les prix à partir de 2026, le retraité de l'exemple récupérait
115 154 € d'un capital de 117 618 €. Garder les prix aux pensions en cours est
une règle de la proposition : elle n'a rien à faire dans la théorie.

Une surcote déjà acquise reste désormais dans les droits figés : le jour de la
bascule, qui a passé l'âge légal retrouve sa pension du système actuel.

**Sur la page Coût**, la dépense du scénario 4 passe de 9,4 à 9,7 % du PIB en
2030, de 10,2 à 10,8 en 2040, et reste à 10,5 en 2070. La grille sert aussi, aux
scénarios 3 et 5, la pension du système actuel à toute cohorte partie avant
2026. L'accueil disait que les 18 % coûtent 2,6 points de PIB par an face au
taux du privé : 2,4, les prix gardés aux pensions servies compris.

## Ce qui est une convention, et qui reste

- L'indice est la masse salariale, comme dans les simulations du COR ; la Suède
  prend le revenu moyen, l'Italie le PIB.
- Le diviseur est l'espérance de vie sans taux d'avance, les deux sexes
  confondus, sur la table de la génération. La Suède avance 1,6 %, l'Italie
  1,5 % : première pension plus forte, puis revalorisée moins.
- Les comptes des morts ne reviennent pas aux survivants, et la réversion n'est
  pas servie. Seule la Suède partage ces comptes (Boado-Penas, Haberman et Naka,
  2022). Les deux effets se compensent en gros : 4 à 10 % de capital en plus
  d'un côté, un dixième des pensions de l'autre.
- Les droits acquis se convertissent à un seul diviseur, celui de l'année de la
  réforme à l'âge légal : la Pologne l'a fait, « en faisant l'hypothèse
  conventionnelle d'un départ à la retraite à l'âge minimum » (COR, 2010).
- Un indice négatif baisse la pension : −4 % en 2020. Aucun plancher.

## Ce que le propriétaire tranche

1. **Le régime unique « au plus défavorable » dans les scénarios purs.** À
   partir de 2026, les scénarios 2 à 5 créditent à tous le taux du privé,
   25,83 %, comme si les régimes avaient fusionné. Avec les taux que chaque
   employeur verse, l'écart du scénario 4 au système actuel passe de −26,5 à
   −10,5 % pour un agent de l'État né en 1975, et de −19,8 à −4,6 % pour un
   agent territorial.
2. **Les contributions d'équilibre de l'Agirc-Arrco**, hors du compte depuis le
   2 octobre (« ce ne sont pas des cotisations »). Elles sont prélevées sur le
   salaire comme les autres, et le compte porte déjà deux prélèvements qui
   n'ouvrent aucun droit, la cotisation déplafonnée et le taux d'appel. Les y
   mettre ramène le salarié moyen né en 1975 de −30,2 à −24,3 %.
3. **Le diviseur selon le niveau de vie.** Aucun pays ne le fait. Avec une table
   commune, le même salarié passe à −27,9 %, un cadre de −24,3 à −17,5, un
   salarié au Smic de −21,8 à −29,2.
4. **Le chiffre qu'on montre.** Le site compare deux premières pensions, dont
   l'une suivra la masse salariale et l'autre les prix. Compté sur toute la
   retraite, en euros constants, l'écart du salarié moyen né en 1975 est de
   −25,9 % et non de −30,2 ; né en 1960, de −23,1 et non de −31,1.

Les trois premiers ensemble, génération 1975, au départ puis sur toute la
retraite : −21,7 et −16,9 % pour le salarié moyen, −10,1 et −4,5 pour le cadre,
−5,9 et −0,1 pour l'agent de l'État, −23,3 et −18,6 au Smic.

## Deux décisions passées, au vu du calcul

- La masse salariale comme indice (décision 10 du programme) tient : c'est
  l'indice qu'un compte peut servir à taux de cotisation constant, celui du COR.
- « Quand l'âge de départ des actifs recule, les pensions des retraités
  baissent » (décision 11) : le calcul fait l'inverse. Des actifs qui partent
  plus tard sont plus nombreux à cotiser, la masse salariale monte, et avec elle
  les pensions servies. Partager l'effort demanderait une règle de plus, que la
  proposition n'a pas.

## Ce qui reste ouvert

- Les cotisations de 1941 à 1944 manquent au compte : le scénario 4 y perd 10 %
  pour qui est né en 1915, 15 % pour 1905. La part patronale de 1941 à 1956
  manque à celui de quelques régimes spéciaux (action 165, points 3 et 4).
- Une bascule réglée avant 2019 fausse le taux du régime unique (action 165,
  point 6). Le choix 1 réglerait ce point pour les scénarios purs.
- Le salaire de référence d'une carrière courte dans les droits figés (action
  166, point 6), et la suspension de 2023, que la liquidation fictive ne lit pas :
  172 trimestres au lieu de 170 pour la génération 1965, soit −1,2 %.
- Les scénarios 3 et 5 cessent de servir les réversions en 2026, y compris
  celles qui sont déjà versées : 1,5 point de PIB cette année-là. C'est la
  décision 28 du programme, mais elle contredit leur définition, « qui a liquidé
  avant la bascule garde sa pension telle quelle ».
- Le scénario 2 ne crédite que la part salariale. Aucun système réel ne le fait :
  il dit ce que vaut cette part, non ce que serait un régime.
- La garantie différée ne se divise pas par 1 + ν sous la variante à taux
  d'avance (action 168, point 8).

## Où c'est écrit

Les règles : `moteur/js/scenario-notionnel.js`, `revalorisation.js`,
`compte.js`, et `cout.py` pour la page Coût. Les tests :
`tests/js/scenarios-purs.test.js`, dix-sept, vus rouges d'abord, et
`tests/test_scenarios_purs.py`. L'audit du 23 octobre avait vu plusieurs de ces
défauts (actions 165, 166 et 168) sans que personne ne les reprenne.

Les sources ouvertes : [COR, septième rapport, 27 janvier 2010](https://www.snamhp.org/fichier-telechargement/1401788300-doc-1276.pdf),
[Pensionsmyndigheten, Orange Report 2020](https://pensionsmyndigheten.se/statistik/publikationer/orange-report-2020/a-calculation-factors.html),
[Boado-Penas, Haberman et Naka, 2022](https://www.cambridge.org/core/product/6FC83D06BB4EB23F1A40DEAFA7EF1ABF/core-reader),
[IZA, document de travail 11193](https://docs.iza.org/dp11193.pdf),
[Agirc-Arrco, circulaire 2025-16](https://www.agirc-arrco.fr/storage/CirculaireAgircArrco2025-16sg-drj.pdf).
