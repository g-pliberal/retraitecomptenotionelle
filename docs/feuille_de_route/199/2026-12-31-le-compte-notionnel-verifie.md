# Le compte notionnel, vérifié de bout en bout

Au 31 décembre 2026. « Sur les calculs en eux-mêmes, je ne souhaiterais aucune
erreur. J'ai aujourd'hui des doutes sur ce que je t'avais dit au début du
projet ; notamment sur le calcul du compte notionnel » (le propriétaire). Les
consignes passées n'ont donc pas valu preuve. Chaque étape du compte a été
refaite dans un calcul séparé, puis confrontée aux systèmes réels et aux travaux
publiés.

**Le verdict.** Les opérations sont justes. Onze règles étaient fausses : elles
sont corrigées, les neuf premières dans un envoi, les deux dernières ensuite.
Trois points sont des choix, que le propriétaire tranche.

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
montants sont des pensions annuelles au départ, sauf la première ligne, en euros
de 2026, comme sur le site.

| Ce que le modèle faisait | Exemple | Avant | Après |
|---|---|---|---|
| Il passait aux prix, en 2026, les pensions servies des scénarios 2 et 4, dont le compte a pourtant toujours existé | Scénario 2, né en 1950, parti en 2010 : pension de 2040 | 6 711 € | 7 727 € |
| Il faisait cotiser le statut « sans activité » à partir de 2026 | Scénario 4, né en 1990, sans activité toute sa vie | 14 867 € | 0 € |
| Il prêtait aux scénarios 3 et 5 l'âge de 65 ans du parti | Scénario 3, salarié moyen né en 1975 | 23 178 € | 23 972 € |
| Il refondait dans le compte une pension déjà servie | Scénario 3, militaire de 20 à 40 ans, puis salarié | 24 713 € | 27 151 € |
| Il comptait dans les droits acquis des années que personne n'a cotisées, contre la règle écrite | Scénario 3, le même salarié, malade de 2005 à 2008 | 22 609 € | 20 645 € |
| Il gardait le système actuel à qui part en 2026, quand la réforme commence le 1er janvier | Scénario 3, né en 1963, parti en juillet 2026 | 29 279 € | 28 426 € |
| Il convertissait à l'âge de référence les droits de qui l'a dépassé | Scénario 3, né en 1940, parti à 88 ans | 125 812 € | 71 511 € |
| Il perdait la date d'entrée dans un régime | Scénario 3, agent de la RATP recruté en octobre 2023 | 9 445 € | 9 107 € |
| Il perdait le mois de naissance | Né en novembre 1961 : 168 trimestres requis au lieu de 169 | | |

La première est la plus lourde. Diviser un capital par l'espérance de vie
suppose que la pension suive ensuite l'indice du compte : le COR le dit
(septième rapport, janvier 2010, annexe 8), et la fiche `indexation_du_compte`
aussi. Avec les prix à partir de 2026, le retraité de l'exemple récupérait
115 154 € d'un capital de 117 618 €, en euros de 2010. Garder les prix aux pensions en cours est
une règle de la proposition : elle n'a rien à faire dans la théorie.

Une surcote déjà acquise reste désormais dans les droits figés : le jour de la
bascule, qui a passé l'âge légal retrouve sa pension du système actuel.

**Sur la page Coût**, la dépense du scénario 4 passe de 9,4 à 9,7 % du PIB en
2030, de 10,2 à 10,8 en 2040, et reste à 10,5 en 2070. La grille sert aussi, aux
scénarios 3 et 5, la pension du système actuel à toute cohorte partie avant
2026. L'accueil disait que les 18 % coûtent 2,6 points de PIB par an face au
taux du privé : 2,4, les prix gardés aux pensions servies compris.

## La dixième : les cotisations de 1941 à 1944

Le compte ne recevait rien de ce que les salariés du privé ont versé de 1941 à
1944 : leurs assurances sociales étaient rangées avec la capitalisation. Elles
n'en étaient plus. « Les retraites et pensions de vieillesse des assurances
sociales sont constituées sous le régime de la répartition », au 1er janvier
1941 (loi du 14 mars 1941, articles 9 et 22, lue au Journal officiel et
transcrite dans `data/reference/textes/apportes/`). La question n'était donc pas
au propriétaire. Le compte reçoit désormais leur part vieillesse, 4 % du salaire
sous le plafond : la moitié d'une cotisation de 8 %, comme l'écrit la loi du
5 avril 1928 (article 2, paragraphe 3). Depuis 1936, un arrêté annuel faisait ce
partage ; aucun n'est lu, et la moitié reste une hypothèse.

| Salarié du privé, parti à 65 ans | Scénario 2 | Scénario 4 | Proposition |
|---|---|---|---|
| Né en 1905, au salaire moyen | 1 270 → 1 421 € | 3 506 → 3 808 € | 12 600 €, sa garantie |
| Né en 1915, au salaire moyen | 2 663 → 2 853 € | 7 449 → 7 830 € | 13 175 → 13 365 € |
| Née en 1920, au salaire moyen | 3 088 → 3 267 € | 8 546 → 8 903 € | 13 723 → 13 901 € |
| Cadre né en 1925, à deux fois ce salaire | 5 182 → 5 332 € | 16 115 → 16 415 € | 17 507 → 17 658 € |

Ce sont des pensions annuelles, en euros de 2026.

Les scénarios 1, 3 et 5 ne bougent pas, ni personne qui soit né après 1930. Sur
1 064 carrières témoins, quatorze montent, de 0,7 % au plus.

## La onzième : la durée requise dans les droits acquis

Les scénarios 3 et 5 figent au 1er janvier 2026 la pension acquise, au prorata de
la durée requise. Ils lisaient cette durée à ce jour fictif, dans la table de
2023. Or la loi du 30 décembre 2025, déjà en vigueur, l'a abaissée pour toute
pension qui prend effet à compter du 1er septembre 2026 : 170 trimestres pour qui
est né de janvier 1964 à mars 1965, et non 171 puis 172 ; 171 d'avril à décembre
1965. La durée lue est désormais celle de la pension à venir.

| Départ à 64 ans | Scénario 3 | Scénario 5 |
|---|---|---|
| Agent de l'État né en janvier 1965 | 35 543 → 35 953 € | 36 588 → 36 997 € |
| Salarié moyen né en janvier 1965 | 27 664 → 27 898 € | 28 620 → 28 854 € |
| Salarié moyen né en janvier 1964 | 28 118 → 28 238 € | 28 761 → 28 881 € |

Les autres générations et les autres scénarios ne bougent pas.

## À part, une erreur d'affichage : la courbe de survie de la page Simuler

La page dit combien de ceux qui partent sont encore en vie à tel âge, « d'après la
même table » que celle du diviseur, et ce que les comptes paieront vraiment d'une
pension servie aussi longtemps. Depuis le 21 septembre, où le diviseur suit le niveau
de vie, elle ne lisait plus cette table : le nom de la population, écrit au bout de
son libellé, la faisait retomber sur la population générale, et sur la table d'une
seule année. La somme de la courbe doit rendre le diviseur ; pour une salariée
moyenne née en 1975, elle rendait 23,52 au lieu de 25,74. Un test le tient désormais
(`tests/js/courbe-du-diviseur.test.js`). Aucune pension ne bouge.

| Née en 1975, partie à 64 ans | En vie à son espérance de vie | En vie à 100 ans | « Vraiment payé », système actuel, net par mois | Proposition |
|---|---|---|---|---|
| Au Smic | 62 → 56 % | 5 → 3 % | 1 141 → 1 143 € | 1 244 → 1 240 € |
| Au salaire moyen | 46 → 57 % | 5 → 11 % | 2 177 → 2 170 € | 1 785 → 1 796 € |
| Cadre, à deux fois ce salaire | 40 → 58 % | 5 → 15 % | 3 491 → 3 476 € | 3 143 → 3 170 € |

## À part aussi, quatorze phrases fausses sur le compte

Le calcul corrigé, les phrases qui l'expliquaient restaient fausses, sur le site, au
README et dans `docs/`. Elles ont été relues une à une ; aucune pension ne bouge.

- « L'essentiel de l'écart vient de la règle d'indexation » (Méthode, Coût, README).
  Même la règle la plus sévère n'ajoute que trois à quatorze points à l'écart d'une
  carrière, et la masse salariale le réduit. Salarié moyen né en 1975, les deux parts
  au compte : −30 % sous la masse salariale, −45 % sous la revalorisation réellement
  pratiquée, −55 % sous le triple lock inversé ; −72 % à part salariale seule. Le
  contrôle de cette phrase ne comparait que les règles entre elles.
- « Une incohérence : un rendement collectif sur une cotisation partielle » (Simuler,
  Méthode, README). Un rendement est un taux : il vaut pour chaque euro versé.
- « Des cotisations revalorisées à un taux très inférieur à la hausse des prix »
  (grille du système 2). De 1941 à 1960, l'indice fait ×45 et les prix ×21,5. Les
  générations anciennes perdent le plus parce qu'elles ont cotisé à des taux d'un
  tiers plus bas, pour une pension à peu près aussi élevée au regard du salaire.
- « La fiche de paie prélève exactement ce que le compte encaisse » (Simuler). Il y
  manque la contribution d'équilibre, 1 005 € par an au salaire moyen : le choix 2.
- « Le chômage indemnisé est la seule période que quelqu'un paie » (Coût, README). En
  2025, la branche famille verse 5,0 Md€ pour les parents au foyer, le fonds de
  solidarité 15,9 Md€ pour les chômeurs et les malades.
- « Leur réserve rembourserait la dette plusieurs fois » (Coût) : 535 % du PIB au
  système 2 en 2070, mais 119 % au système 3.
- « 25,83 % aux systèmes 2 et 3 » (Méthode) : le système 2 n'en retient que 10,45 %.
- « Tous les montants du site sont bruts » (pilier capitalisé) : ils sont nets.
- « La seule ligne des cas types qui progresse » (README, indépendants) : aucune ne
  dépasse le système actuel.
- « L'inflation dépasse la productivité presque toute la période 1945-1985 »
  (Simuler, README, méthodologie) : vingt-sept années sur quarante et une.
- « À revalorisation égale, l'écart au système actuel mesure l'effet propre des
  comptes notionnels » (Simuler, Méthode, README, méthodologie). Au système 2, il
  mesure d'abord la part patronale laissée de côté : −78 % sans elle, −45 % avec.
- « Une cotisation de 1950 ne vaut presque plus rien à la liquidation »
  (méthodologie) : sous la règle la plus sévère, elle garde 24 % de sa valeur réelle
  en 1995.
- « La médiane des trois taux est presque toujours l'inflation ou le salaire moyen »
  (README) : 63 années sur 85.
- « Une année de fin de carrière pèse dix à trente fois une année de début »
  (README) : de quatre fois pour la génération 1990 à plus de mille pour 1920.

Un contrôle ne contrôlait plus rien, celui d'« Une carrière hachée n'est plus punie
deux fois » : il interrompait de 2005 à 2007 une carrière qui commence en 2021.

## Le contrôle à l'échelle du pays

Un compte notionnel rend ce qu'il encaisse, aux comptes près de ceux qui meurent
avant la retraite. Le scénario 4 crédite chaque année 26,35 % d'une assiette de
42 % du PIB, soit 11,1 points de PIB. Il en rend 97,5 % en 2040, 100 % en 2050,
98 % en 2060, 94 % en 2070. Un test le tient (`tests/test_solde_fusion.py`) : le
rapport doit rester entre 90 et 102 %. Il borne une erreur d'ensemble, pas celle
d'un cas. Avec des comptes indexés sur les prix, il tomberait entre 67 et 80 % ;
avec les neuf règles fausses, il passait encore, à 92 % en 2040.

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
- Le capital d'ouverture vaut au 1er janvier 2026, après la dernière
  revalorisation de l'ancien droit, et reçoit son premier indice un an plus tard.
  La Pologne a daté le sien de même : l'entrée en vigueur de la réforme, le
  1er janvier 1999, puis un premier indice le 1er juin 2000 (loi du 17 décembre
  1998, article 173).
- Une carrière de moins de vingt-cinq ans se fige sur la moyenne de toutes ses
  années, comme le droit la liquiderait ce jour-là. Ce sont les droits accumulés,
  sans prêter à l'assuré les salaires qu'il aura ensuite : un début mal payé y
  pèse, comme dans un compte (action 166, point 6).
- Un indice négatif baisse la pension : −4 % en 2020. Aucun plancher.

## Ce que le propriétaire tranche

1. **Le régime unique « au plus défavorable » dans les scénarios purs.** À
   partir de 2026, les scénarios 2 à 5 créditent à tous le taux du privé,
   25,83 %, comme si les régimes avaient fusionné. Avec les taux que chaque
   employeur verse, l'écart du scénario 4 au système actuel passe de −26,5 à
   −10,5 % pour un agent de l'État né en 1975, et de −19,8 à −4,6 % pour un
   agent territorial. Certains agents de l'État passent au-dessus de leur
   pension actuelle : l'exemple de `docs/parcours_presentation.md`, né en 1975,
   entré en septembre 1998, parti à 64 ans, va en net de −14,2 à +11,7 %, et à
   +15,4 % avec les trois choix. Son compte ne reçoit pourtant que ce que la Cour
   des comptes rattache à sa propre retraite, 44,1 points sur 78,28 en 2025, le
   déséquilibre démographique du régime mis à part.
2. **Les contributions d'équilibre de l'Agirc-Arrco**, hors du compte depuis le
   2 octobre (« ce ne sont pas des cotisations »). Elles sont prélevées sur le
   salaire comme les autres, et le compte porte déjà deux prélèvements qui
   n'ouvrent aucun droit, la cotisation déplafonnée et le taux d'appel. Le COR
   les compte : ses 27,9 % pour un non-cadre du privé en 2025 (rapport de juin
   2026, figure 3.1) sont 17,87 % au régime général, 7,87 % à l'Agirc-Arrco et
   2,15 % de contribution d'équilibre générale. Les y mettre ramène le salarié
   moyen né en 1975 de −30,2 à −24,3 %.
3. **Le diviseur selon le niveau de vie.** Aucun pays ne le fait. Avec une table
   commune, le même salarié passe à −27,9 %, un cadre de −24,3 à −17,5, un
   salarié au Smic de −21,8 à −29,2. À l'échelle du pays, elle fait servir 3 à
   4 % de plus : les plus gros comptes sont servis plus longtemps. Un point au
   plus en vient de la grille des cas types, qui vit un peu plus longtemps que la
   population.

À part, le chiffre qu'on montre, qui est une affaire de site et non de calcul.
Les pages comparent deux premières pensions, dont l'une suivra la masse
salariale et l'autre les prix. Compté sur toute la retraite, en euros constants,
l'écart du salarié moyen né en 1975 est de −25,9 % et non de −30,2 ; né en 1960,
de −23,1 et non de −31,1.

Les trois choix ensemble, génération 1975, au départ puis sur toute la
retraite : −21,7 et −16,9 % pour le salarié moyen, −10,1 et −4,5 pour le cadre,
−5,9 et −0,1 pour l'agent de l'État, −23,3 et −18,6 au Smic. À l'échelle du
pays, la dépense du scénario 4 passe de 11,1 à 12,5 % du PIB en 2050, et de 10,5
à 12,0 en 2070 ; il rend alors 98 % de ce qu'il crédite en 2040, 103 en 2050,
99 en 2070. Les scénarios 1 et 6 ne bougent sur aucune des 1 064 carrières de
contrôle.

Les trois sont prêts sur la branche `attente/scenarios-purs`, calcul, tests,
textes et chiffres compris. Les textes les supposent acceptés tous les trois : un
refus se retire du calcul et des textes.

## Deux décisions passées, au vu du calcul

- La masse salariale comme indice (décision 10 du programme) tient : c'est
  l'indice qu'un compte peut servir à taux de cotisation constant, celui du COR.
- « Quand l'âge de départ des actifs recule, les pensions des retraités
  baissent » (décision 11) : le calcul fait l'inverse. Des actifs qui partent
  plus tard sont plus nombreux à cotiser, la masse salariale monte, et avec elle
  les pensions servies. Partager l'effort demanderait une règle de plus, que la
  proposition n'a pas.

## Ce qui reste ouvert

- La part patronale des régimes spéciaux est nulle, au scénario 4, de 1941 à
  1946, et faible jusqu'en 1956 : faute de série, le modèle lui prête ce que
  l'effort du privé laisse au-delà de la retenue de l'agent (action 165, point 4).
- Une bascule réglée avant 2019 fausse le taux du régime unique (action 165,
  point 6). Le choix 1 réglerait ce point pour les scénarios purs.
- Les scénarios 3 et 5 cessent de servir les réversions en 2026, y compris
  celles qui sont déjà versées : 1,5 point de PIB cette année-là. C'est la
  décision 28 du programme, mais elle contredit leur définition, « qui a liquidé
  avant la bascule garde sa pension telle quelle ».
- Le scénario 2 ne crédite que la part salariale. Aucun système réel ne le fait :
  il dit ce que vaut cette part, non ce que serait un régime.
- La garantie différée ne se divise pas par 1 + ν sous la variante à taux
  d'avance (action 168, point 8).
- Le net des scénarios 2, 4 et 6 reprend le taux de CSG de la pension du scénario
  1 : c'est la décision du 4 octobre, « la réforme ne change pas vos
  prélèvements ». La loi fixe ce taux sur le revenu du foyer (L. 136-8), donc sur
  la pension servie. À son propre taux, le salarié moyen né en 1975 toucherait
  1 699 € nets par mois au scénario 4, et non 1 667, et 1 857 au scénario 6, et
  non 1 823. À soumettre au propriétaire.
- Les scénarios 2 à 5 ne créditent rien des cotisations que la branche famille verse
  pour les parents au foyer (R. 381-3 : 169 heures de Smic par mois, aux taux du régime
  général) et que le fonds de solidarité versait pour les chômeurs (R. 135-16 : 90 % de
  1 820 heures) et les malades : 20,9 Md€ en 2025, 0,70 % du PIB. C'est la consigne de
  départ. La Suède, la Pologne et la Lettonie les créditent, et la proposition les garde
  (décisions 57, 97 et 99). Mesuré au scénario 4, pension brute par mois, né en 1975,
  parti à 64 ans : trois ans au foyer au salaire moyen, 2 149 € et 2 212 avec elles ;
  deux ans de chômage, 2 214 et 2 248 ; dix ans au foyer au Smic, deux enfants, 1 022 et
  1 259, soit un écart au système actuel de −37,1 % et de −22,5 %, contre −24,8 % sans
  interruption. À l'échelle du pays, 6 % de la dépense du scénario 4 à terme. À
  soumettre au propriétaire.

## Où c'est écrit

Les règles : `moteur/js/scenario-notionnel.js`, `revalorisation.js`,
`compte.js`, et `cout.py` pour la page Coût. Les tests :
`tests/js/scenarios-purs.test.js`, vus rouges d'abord, et
`tests/test_scenarios_purs.py`. L'audit du 23 octobre avait vu plusieurs de ces
défauts (actions 165, 166 et 168) sans que personne ne les reprenne.

Les sources ouvertes : [COR, septième rapport, 27 janvier 2010](https://www.snamhp.org/fichier-telechargement/1401788300-doc-1276.pdf),
[Pensionsmyndigheten, Orange Report 2020](https://pensionsmyndigheten.se/statistik/publikationer/orange-report-2020/a-calculation-factors.html),
[Boado-Penas, Haberman et Naka, 2022](https://www.cambridge.org/core/product/6FC83D06BB4EB23F1A40DEAFA7EF1ABF/core-reader),
[IZA, document de travail 11193](https://docs.iza.org/dp11193.pdf),
[Agirc-Arrco, circulaire 2025-16](https://www.agirc-arrco.fr/storage/CirculaireAgircArrco2025-16sg-drj.pdf).
