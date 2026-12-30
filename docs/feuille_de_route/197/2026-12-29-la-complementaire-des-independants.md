# La complémentaire des indépendants dans le calcul du coût

De fin 2013 à fin 2024, prix déduits, la pension moyenne baisse de 6,35 %
dans l'enquête de la DREES. La grille la faisait monter de 49,09 %. Avec
une carrière commencée dans le commerce ou le salariat, elle baisse de 5,78 %.

| Pension mensuelle brute de droit direct en euros de 2024 | Ancienne grille | Nouvelle grille | DREES |
|---|---:|---:|---:|
| 2013 | 259,57 | 158,01 | 157,93 |
| 2024 | 387,00 | 148,88 | 147,90 |

## Ce que l'on connaît

L'enquête annuelle auprès des caisses (feuille A-Cadrage, champ ddir,
colonne m1) compte tous les bénéficiaires d'une rente, même après un bref
passage chez les indépendants. La grille les représentait par un artisan
installé à 24 ans pour toute sa carrière. Les premiers artisans avaient peu
cotisé au régime complémentaire créé en 1979. À mesure que les départs
suivants les remplaçaient, la moyenne montait. Modifier le seul poids de
l'artisan ne suffit pas, il multiplie les pensions et les effectifs ensemble.

En 2013, année de création du RCI, la DREES relève 131,40 € par mois.
Au tarif ordinaire de 1,177 € par point et par an, cela représente
1 339,68 équivalents de points. Conserver cette moyenne et appliquer le
tarif de 2024, 1,327 €, donne 148,15 €. Le barème vient de la Cnav,
repris dans `regimes/valeurs_point.csv`. Les anciens points des artisans
ont plusieurs valeurs de service (articles 49 et 50 du règlement du RCI).
Cette équivalence ne dit donc pas combien de points les assurés ont acquis.

## Ce que l'on suppose pour la page Coût

`catala/rci/stock.catala_fr` applique ce calcul à chaque année. Seule la
pension de 2013 sert à le régler. Le choix de la stabilité des points a
été suggéré par l'examen de la série entière. La confrontation aux onze
années suivantes est rétrospective.

`python scripts/calibrer_rci.py`, avec Catala dans le chemin et le complément
Python `[z3]`, vérifie la série `entree_independants` des hypothèses de
projection. Le contrôle a tourné avec Catala 1.2.0+git20260822r08832f46b
et Z3 5.5.0. Le moteur simule de zéro à 35 années avant
l'installation, à revenu relatif et âge de départ inchangés. Chaque délai
laisse des droits complémentaires. Le calcul du réglage pèse les cohortes
selon la pyramide de l'Insee, avec leur fraction de carrière accomplie.

Z3 cherche trois durées entières croissantes au sens large. La génération
1935 est la première de la grille dont la carrière artisanale entière
dépasse la cible. Celle de 1950 est la première dont le départ central
suit la fusion. Celle de 1960 est la dernière qui contribue au stock de
2024. Entre elles, on interpole à l'année la plus proche. On minimise le
plus grand écart relatif annuel à la cible, puis les durées, dans l'ordre
des générations. Chaque contribution à l'écart est arrondie au
dix-millionième. Le pire écart du réglage est de 0,96 %.

| Génération | 1930 et avant | 1935 | 1940 | 1945 | 1950 | 1955 | 1960 et après |
|---|---:|---:|---:|---:|---:|---:|---:|
| Années avant l’artisanat | 0 | 18 | 22 | 27 | 31 | 32 | 33 |

Le premier métier ne doit pas déjà constituer les droits que l'on cherche
à mesurer. La grille conserve un début de carrière indépendante dans le
commerce quand toute cette période précède le 1er janvier 2004. C'est à
cette date que la complémentaire des commerçants est devenue obligatoire
(loi du 21 août 2003, décret 2004-848, fiche `nric.yaml`). Si la période
dépasse cette date, la grille suppose un début de carrière salarié dans le
privé. Le premier choix vaut pour les générations 1935 à 1945, le second à
partir de 1950. Sans ce partage, en supposant tous les débuts salariés,
l'écart au COR en 2070 sur la pension relative de l'Agirc-Arrco passerait
de +25,53 % à +28,58 %. Avec ce partage, il est de +25,30 %.

Ces durées décrivent un cas type équivalent. Plusieurs histoires de
carrière peuvent donner la même pension. Il faudrait les durées réelles
par génération, avec le partage des artisans et des commerçants, pour
juger la répartition des cotisations, de la base et de l'Agirc-Arrco. Le
dernier délai est reconduit en projection. En particulier, les poids des
cotisants de la caisse restent ceux du RCI, y compris aux âges où l'artisan
type est encore salarié. Les six systèmes comparent
les mêmes carrières. Le simulateur individuel et les exemples de la page
Cas types gardent leurs propres carrières.

## Les contrôles

Dans la grille complète, après prise en compte des mortalités et réglage
des poids, l'écart maximal à la DREES est de 2,69 % en 2022. Le coût emploie
l'indice moyen annuel, l'enquête celui de décembre. Si on ramène les deux
séries aux prix de décembre, le modèle passe de +49,44 % à −5,56 %, à
comparer aux −6,35 % de la DREES. Le plus grand écart annuel est alors
de 1,17 % en 2015. Les 819 635 bénéficiaires
que la grille attribue au RCI en 2024 restent moins nombreux que les
1 202 469 de l'enquête. La correction de la moyenne seule laisse cet écart ouvert.
La [seconde étape](2026-12-29-les-beneficiaires-du-rci.md) corrige les
effectifs et remesure les écarts et le temps de calcul.

Depuis 2000, le pire écart de dépense totale passe de −6,69 à −5,66 % en
2009. Le seuil du test passe de 7 à 6 %. La pension moyenne tous régimes,
rapportée à celle de 2024, s'écarte davantage en 2004, de +1,07 à +2,37 %.
La grille antérieure surestimait surtout la complémentaire de 2024.
En 2070, l'écart de la pension relative tous régimes au COR passe de
+2,70 à +2,95 %. Les deux contrôles gardent leurs seuils, 2,5 et 3 %.
Les réserves de la proposition en 2070 passent de 9,97 à 8,76 % du PIB.

## Temps de calcul

Le calcul des poids ignore les cases nulles à chaque passe et garde l'ordre
des additions. Le banc `python tests/test_calage_creux.py` compare les
deux calculs sur les 81 mêmes matrices de 1990 à 2070. Les 1 539
coefficients et les 1 539 poids sont identiques au bit près. La médiane de
douze passages alternés par version sur la nouvelle grille passe de 547 à
130 ms de temps processeur (−76 %, soit 4,19 fois plus vite). D'autres
calculs tournaient sur cette machine. Sur la grille d'origine, la médiane
passait de 281 à 69 ms (−75 %). La mesure exclut la préparation des données
et le contrôle des résultats. Elle porte uniquement sur le calcul des poids.

Pour mesurer aussi l'agrégation des six scénarios, on appelle
`cout.calculer_cout` avec la même grille déjà simulée, les comptes et
l'assiette par défaut. Après un premier passage, six appels par version
alternent l'ordre des deux calculs de poids. Les résultats sérialisés
sont identiques. La médiane du temps processeur Python passe de 15,13 à
14,29 secondes (−5,5 %). Les durées varient de 12,56 à 15,85 secondes
pour le calcul initial et de 11,24 à 15,64 secondes pour le nouveau.
La dispersion dépasse le gain mesuré. Ce test exclut la simulation
des carrières en JavaScript et la fabrication du site.

En incluant les carrières, un appel à `memoire.cout()` à cache vide sur la
même machine prend 43,39 secondes avant et 38,98 secondes après, sans
fabrication simultanée du site. Un seul passage par version, avec des
carrières différentes, ne suffit pas à attribuer ce gain à l'optimisation.

Après régénération, `python scripts/resumer_temoins.py` retrouve les
1 064 simulations individuelles à l'identique. Les montants des agrégats
et leur présentation changent dans 68 des 86 rendus de pages.
