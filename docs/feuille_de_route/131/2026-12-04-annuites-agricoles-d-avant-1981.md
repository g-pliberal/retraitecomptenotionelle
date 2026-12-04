# Les annuités du chef agricole d'avant 1981 : quinze points au moins, et 1968 à 1970 doublées

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. La part du dossier du
projet `architecture/droits-agricoles-avant-1981/` qui ne dépend d'aucune
décision du propriétaire.

**Lu.** Chaque barème d'avant 1981 commence à quinze points par annuité :
décret n° 67-570, article 3 (1952 à 1966) et article 4 (1967 à 1972) ;
décret n° 74-443, article 1er (1973 et après), limites relevées par le décret
n° 75-97. R. 732-69 (rédaction de 2005) les garde « pour les années
antérieures à 1981 ». Décret n° 68-571, article 1er : en 1968, 1969 et 1970,
une annuité supplémentaire égale à celle de l'année, au chef non retraité.
Décret n° 86-1084, article 2 (LEGIARTI000006769405, jusqu'au 22 avril 2005) :
la majoration des points de 1952 à 1972 exclut « les années pour lesquelles
des points supplémentaires ont été accordés [...] ainsi que les points
afférents » ; D. 732-77, ensuite, ne les exclut plus.

**La correction.** La version `avant_1981` de la fiche
`points_agricoles_au_revenu_cadastral` porte `points_au_moins: 15`,
`annuite_supplementaire: [1968, 1969, 1970]`, `sans_plancher_du_bareme:
[1952]` et `part_de_l_annee: {1952: 0.5}`. `acquerir.annuitesDuChefDAvant1981`
lit les années de chef ; `liquider.pensionsDesAnneesAgricoles` porte la
pension de chaque année au moins au plancher, puis aux seize points de
R. 732-73 pour une pension de 1994 à 2025 (1952 pour une demi-année), et y
ajoute l'annuité supplémentaire, celle du barème. Les années restent au
rendement quand il passe le plancher. La majoration de 1952 à 1972 lit ces
pensions, et écarte 1968 à 1970 avant mai 2005
(`anneesDeLaMajorationDe1952A1972`) ; la pension de 2026 les lit dans ses
points d'avant 2016.

**Ce qui bouge**, chef né le 15 janvier 1930, chef de 1952 à 1989, parti à
soixante ans en 1990, revenu égal chaque année à une part du plafond :

| Revenu | Avant | Après |
|---|---|---|
| quart du plafond | 3 217,54 € | 4 004,01 €, + 24,4 % |
| moitié du plafond | 4 084,41 € | 4 489,84 €, + 9,9 % |
| plafond | 5 138,18 € | 5 341,71 €, + 4,0 % |

Né en 1940, chef dès 1960 au quart du plafond, parti en 2002 : rien ne
bouge, les plans de revalorisation le portaient déjà au minimum vieillesse.

**Les tests repris.** Seize tests posaient des chefs dont les années d'avant
1981 valaient presque rien : `test_minima_agricoles.py` (durée reconstituée,
plans de 1997 à 2008, PMR de 2009, veufs, révisions), deux tests de la
majoration de 1952 à 1972 dans `test_simulateur.py`, un de la façade. Leur
moyenne n ne vaut plus seize pour une carrière entière de chef : elle se lit
au détail, ou la carrière commence comme aide familial (`_aide_familial`).

**La relecture sur Fable 5.2** a retiré 1952 du plancher de quinze (ses
points au barème attendent la décision n° 2 du dossier) et noté, à la fiche :
1952 compté pour une année entière dans la moyenne de la majoration ; le
plancher de seize, servi de 1994 à 2025 seulement, quand R. 732-66 de 2026
pourrait le garder ; le plafond de trente annuités du décret n° 68-571, lu
ici sur les annuités de 1970 et non à la liquidation ; l'annuité
supplémentaire ajoutée avant le plancher de seize (31 points au lieu de 30
ou 32).

**Reste**, dans l'ordre du dossier : les barèmes eux-mêmes, après la décision
du propriétaire sur la convention du revenu cadastral et les points de 1952
(correction A) ; le conjoint et l'aide familial sans droit proportionnel
avant 1994 (correction B, sûre au texte) ; le plan de 1994 (correction C).
