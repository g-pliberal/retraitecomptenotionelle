# Les petits fonds de la Caisse des dépôts, à leurs rapports annuels (28 décembre 2026)

La note du 26 décembre, [les effectifs relus sur un second classeur de ChatGPT](2026-12-26-les-effectifs-du-second-classeur.md),
laissait sept nombres à relire à la Caisse des dépôts, dont les sites étaient fermés. Ils ont
rouvert, et ses rapports annuels de 2014 à 2025 sur chaque fonds ont été lus.

**Les nombres du classeur sont ceux des rapports de 2024** : contrôleurs aériens, 1 166 ; air
comprimé de Paris, 70 ; Compagnie générale des eaux, 9 ; Sevesc, 3. L'Imprimerie nationale en a
bien 1 471, mais fin 2025. Les 75 de Fort-de-France sont des versements de capital en 2024, non des
retraités. Seuls les deux premiers fonds ont une fiche à eux ; les ouvriers de l'Imprimerie nationale
sont dans celle des ouvriers de l'État.

**Ce qui entre dans les fiches.** Toutes les années publiées, et non la dernière seule :

| Fonds | Première année lue | Fin 2024 | Fin 2025 |
|---|---|---|---|
| Contrôleurs aériens (ATC-ICNA) | 1 295 (2013) | 1 166 | 1 074 |
| Air comprimé de Paris (SUDAC) | 126 (2014) | 70 | 64 |
| Chemins de fer d'outre-mer | 362 (2002) | 37 | 31, dont 29 réversions |
| Chemin de fer franco-éthiopien | 14 (2014) | 2 | 2, en réversion |

Les deux chemins de fer suivaient les Comptes de la Sécurité sociale, qui ne les comptent que depuis
2023, en moyenne de l'année. La moyenne de deux 31 décembre retrouve leurs nombres un à un : 46, 40 et
34 à l'outre-mer. Un test le tient.

**D'où vient l'argent.** Le fonds des contrôleurs a payé 25,8 millions d'euros en 2025 pour 17,7 de
retenues, et l'aviation civile n'a rien versé : il lui en restait 34,4, contre 54,1 fin 2020. La Ville
de Paris a versé 289 000 euros à celui de l'air comprimé, dont le complément est l'écart avec ce que
la CNRACL aurait servi à un titulaire de la Ville. Le compte de la retraite des mines dit qui paie
le personnel de la caisse des mines : ses cotisations couvrent un huitième de 9,2 millions de
pensions, et la caisse porte le reste, 103,6 millions en tout.

**Deux nombres pour une même date.** Le rapport de 2024 sur les contrôleurs écrit 1 166 dans son
texte et son graphique, 1 184 dans ses notes comptables : la fiche suit le premier. Le COR donne au
personnel des mines 72 cotisants fin 2022 ; le rapport de la Caisse, relu, les compte fin 2021, comme
la fiche.

**Un tableau de fiche compte en personnes jusqu'à dix mille.** En milliers, à une décimale, les 1 338
contrôleurs de 2022 et les 1 285 de 2023 se lisaient tous deux « 1,3 ». Huit autres fiches y gagnent,
dont la SEITA, l'Opéra de Paris et Saint-Pierre-et-Miquelon.

**Reste introuvable** : combien de contrôleurs paient la retenue ; les effectifs du personnel des
mines après 2021, dont la Caisse ne publie plus de rapport ; ceux des anciens conseils généraux et
de la Compagnie générale maritime et financière, que leurs pages ne donnent pas. Le rapport 2025 de
l'IEOM sur la Nouvelle-Calédonie ne répond toujours pas.

Tests : `tests/test_page_caisses.py`, `tests/test_chiffres_observes.py`, `tests/test_bloc_caisse.py`.
