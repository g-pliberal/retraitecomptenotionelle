# Les points des libéraux invalides, ou malades plus de six mois (action 193, 28 décembre 2026)

Suite de `2026-12-28-les-veufs-des-medecins-et-le-plafond-des-clercs.md`, dont les restes valent encore.

**Ce qui était faux.** Les années d'invalidité ou de maladie d'un libéral comptaient à sa durée d'assurance, mais ne lui donnaient aucun
point, donc aucun euro, à aucun de ses régimes. Deux fiches le déclaraient pour la base ; rien ne le disait pour les médecins.

**Ce que disent les textes.**

- La retraite de base exonère depuis 1949 « les personnes reconnues atteintes d'une incapacité d'exercice de leur profession pour plus
  de six mois » (décret n° 49-456, article 16, puis L. 642-3). L'année exonérée vaut 400 points depuis 2004 (D. 643-1). Avant, ses
  trimestres sont de l'assurance, cent points chacun ou un soixantième de l'allocation, pour une pension prise depuis 1983 (décret
  n° 83-677, puis R. 643-12) ; de juillet 1978 à 1982, la majoration ne va qu'au trimestre « de cotisation versé », et le modèle n'en
  donne pas. L'invalide qui cotise la même année à un autre métier n'a pas ces points (statuts de la CNAVPL, article 36).
- La complémentaire des médecins donne quatre points par an à l'invalide comme au malade (statuts de la CARMF de 2010 et de 2014,
  décret n° 49-579, article 4-1, depuis juillet 2026) ; à une pension prise depuis 1991, 5,32 pour les années d'avant.
- L'ASV des médecins assimile les années de l'allocation d'invalidité « à des années d'exercice et de cotisations » (arrêtés du 11 mars
  1981 et du 10 juillet 2026) : 30,16 points par an jusqu'en 1993, 27 depuis, à une pension prise depuis 1981, si le médecin y cotisait
  avant de cesser, et jusqu'au trimestre civil qui suit l'âge où l'allocation fait place à la retraite. Le médecin malade, lui, doit
  encore cette cotisation (« restent dues même en cas d'arrêt de travail », La CARMF en 2025, p. 57) : son année compte.
- L'accouchement d'une année exonérée ajoute ses cent points aux quatre cents (L. 643-1).

**Comment.** Le champ `points_invalidite` des fiches de régime, qui servait les artisans et les commerçants, apprend le trimestre
d'assurance, la maladie, la date d'effet, la cotisation d'avant, l'âge où l'allocation s'arrête et le métier exercé à côté ; deux fiches
de règles naissent,
`cnavpl_points_d_incapacite` et `carmf_points_d_invalidite`.

**Ce qui bouge**, en euros bruts par an ; tous se sont installés à 30 ans et ont toujours gagné deux fois le salaire moyen :

| | avant | après |
|---|---:|---:|
| médecin né le 10 mai 1950, invalide de 1995 à 2002, parti à 65 ans en juin 2015 | 28 111,15 | 35 228,27 |
| médecin né le 10 mai 1938, invalide de 1990 à 1997, parti à 65 ans en juin 2003 | 25 392,01 | 32 733,03 |
| médecin né le 10 mai 1956, invalide depuis 2012, parti à 62 ans en juin 2018 | 22 926,31 | 27 827,84 |
| le même, malade | 21 742,97 | 26 422,53 |
| libéral de la Cipav né le 10 mai 1956, invalide depuis 2012, parti à 62 ans en juin 2018 | 18 761,10 | 19 824,60 |

**Ce qui reste.**

- Les autres sections donnent aussi des points à leurs invalides à la complémentaire, chacune à sa manière, Cipav comprise : la ligne du
  tableau n'en compte aucun. La liste est dans `2026-12-28-les-ecarts-connus-et-non-corriges.md`.
- Le compte notionnel ne porte pas la cotisation d'ASV du médecin malade ; le modèle l'étend aux années d'avant 2025, et n'ôte pas les
  points de qui en est dispensé sur un revenu faible.
- Les 200 points de qui exerce avec l'aide d'une tierce personne : la saisie ne le déclare pas.
- Les statuts de la CARMF d'avant 2010 ne sont pas lus : les quatre points y sont supposés.
