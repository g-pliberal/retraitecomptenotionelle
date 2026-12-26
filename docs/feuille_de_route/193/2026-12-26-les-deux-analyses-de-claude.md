# Les deux analyses de Claude : deux règles d'outre-mer étaient fausses (26 décembre 2026)

Le propriétaire a donné deux listes des régimes de retraite faites par Claude. Même méthode
que pour les autres IA : chaque ligne cherchée dans les fiches, chaque écart vérifié dans un
texte ou un document officiel.

**Ce qu'elles avaient, et nous non** : aucun régime obligatoire. La première nomme 58 de nos
67 régimes en cours, la seconde 64. Mais la seconde compte parmi ceux qui paient encore
l'ancien régime local d'Alsace-Moselle, que notre inventaire disait éteint en 1946, et elle a
raison.

**Ce que la vérification a fait corriger.**

| | Le dépôt disait | Les textes disent |
|---|---|---|
| Retraite complémentaire en Nouvelle-Calédonie et à Saint-Pierre-et-Miquelon | réduite selon l'âge, comme en métropole | entière, si la caisse locale sert sa pension sans abattement et si la moitié de l'activité s'est faite sur place |
| Mayotte, de 1987 à 2002 | les seuls trimestres travaillés | en plus, de 5 à 60 % de ceux qui manquent, aux pensions prises depuis 2022 |
| Ancien régime local d'Alsace-Moselle | éteint en 1946 | qui y a cotisé garde le choix de sa pension |
| Cantonniers de l'État | en cours | éteint : la Caisse des dépôts ne le nomme plus dans sa liste d'octobre 2025 |

**Ce qui bouge dans le simulateur**, pour un salarié payé au salaire moyen sans interruption :

| | Pension par an, avant | après |
|---|---|---|
| Nouvelle-Calédonie, né en janvier 1964, au travail à 32 ans, parti à 62 ans | 20 832 € | 22 150 € |
| Saint-Pierre-et-Miquelon, né en janvier 1955, au travail à 22 ans, parti à 60 ans | 16 349 € | 17 946 € |
| Mayotte, né en janvier 1963, au travail à 30 ans, parti à 62 ans | 4 350 € | 7 238 € |
| Nouvelle-Calédonie, né en janvier 1966, au travail à 26 ans, parti à 60 ans | 20 950 € | 19 421 € |

La dernière ligne baisse : la pension de la caisse calédonienne y est réduite, donc la
complémentaire l'est aussi, au taux de la métropole ; le modèle comptait à tort la durée
demandée en Nouvelle-Calédonie. Des départs d'avant 2007, et d'avant octobre 2012 dans
l'archipel, baissent pour la même raison. Aucun cas témoin ne bouge.

**Deux lectures retenues pour Mayotte**, que la caisse n'a pas confirmées. Les trimestres vont
d'office à qui remplit les deux conditions de durée du décret, quand l'ordonnance vise ceux qui
ne peuvent pas prouver leurs emplois ; si la caisse exige cette preuve, un salarié né en 1963 et
embauché en 2002 en reçoit trente-six de trop. La maladie et le chômage indemnisé comptent dans
la durée depuis 2003, comme l'écrit le décret. Les deux questions sont dans la lettre à la
caisse (`questions-aux-caisses.md`, au dossier du projet).

**Une seconde session a relu les deux règles** sans en avoir écrit une ligne. Elle a trouvé que
les années d'avant 1987 manquaient à Saint-Pierre-et-Miquelon, et que la maladie et le chômage
d'avant 2003 comptaient à tort comme du travail à Mayotte : corrigé, chacun avec son test.

**Le compte** : 107 fiches, 67 régimes en cours dont 58 calculés, 23 fermés, 17 annexes.

**Reste.**

- Les circulaires de l'Agirc-Arrco 2006-12-DRE, 2013-10-DRJ et 2016-4-DRJ, introuvables en
  ligne, et la décision qui prolonge la mesure calédonienne jusqu'en 2030 : demandées dans la
  même lettre.
- En Nouvelle-Calédonie, les contributions d'équilibre de l'Agirc-Arrco sont prélevées au taux de
  métropole ; le CLEISS dit leurs hausses suspendues jusqu'à la fin de 2030. La fiche
  `contributions_equilibre_agirc_arrco` le déclare déjà.
- Les listes de la Cnav : son site de textes était toujours en maintenance.

Le détail, les sources, ce que les deux listes disent de faux et ce qu'elles oublient :
`docs/regimes.md`, « les deux analyses de Claude ». Règles : `agirc_arrco_taux_plein_outre_mer`
et `mayotte_trimestres_1987_2002`. Tests : `tests/test_agirc_arrco_outre_mer.py`,
`tests/test_mayotte_trimestres_1987_2002.py`, `tests/test_listes_officielles.py`,
`tests/test_page_caisses.py`.
