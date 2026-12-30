# Les bénéficiaires de la complémentaire des indépendants

La [carrière mixte](2026-12-29-la-complementaire-des-independants.md)
rapprochait la pension moyenne du RCI de celle de l'enquête. En 2024,
la grille comptait encore 819 635 bénéficiaires sur les 1 202 469 relevés
par la DREES. Elle manquait donc 31,84 % des bénéficiaires de droit direct.
Une pension moyenne juste ne suffisait pas à reconstituer la dépense.

## Deux séries en personnes

La série `effectifs_retraites.csv` vient de l'enquête annuelle auprès des
caisses de retraite (EACR, DREES). On conserve les douze observations
depuis la fusion de 2013. Pour chaque année suivante, on multiplie le
nombre de bénéficiaires en 2024 par le rapport des effectifs du RCI de
l'année et de 2024 dans `retraites_projetes.csv`. Ce sont les compléments
par régime du rapport de juin 2024 du COR. Le rapport de juin 2026 sert
aux comparaisons d'ensemble.

Le COR retenait 1 175 071 bénéficiaires pour 2024, soit 27 398 de moins
que l'enquête. Prendre le dernier niveau observé évite un saut de série.
L'écart de +2,33 % au niveau du COR persiste par construction. De 2025 à
2070, la moyenne des écarts relatifs absolus annuels au COR passe de
53,21 % à 2,33 %. Ce résultat mesure le calage sur une source déjà utilisée.

| Année | Avant | Après | Source de comparaison | Écart avant | Écart après |
|---|---:|---:|---|---:|---:|
| 2013 | 563 054 | 879 725 | DREES 879 725 | −36,00 % | 0 % |
| 2024 | 819 635 | 1 202 469 | DREES 1 202 469 | −31,84 % | 0 % |
| 2025 | 796 101 | 1 238 408 | COR 1 210 191 | −34,22 % | +2,33 % |
| 2030 | 854 654 | 1 450 279 | COR 1 417 235 | −39,70 % | +2,33 % |
| 2050 | 980 115 | 2 395 940 | COR 2 341 349 | −58,14 % | +2,33 % |
| 2070 | 1 090 519 | 2 856 458 | COR 2 791 374 | −60,93 % | +2,33 % |

## Comment le calcul affecte les personnes aux carrières

Le poids de départ de l'artisan résultait d'un partage entre caisses.
Un même retraité peut avoir des droits dans plusieurs caisses. De plus,
le réglage sur la dépense de chaque groupe de régimes modifie les poids.
La série relative qui sert au partage ne donne donc pas le nombre de
personnes que la grille finit par attribuer au RCI.

Sur la grille complète de la page Coût, seul l'artisan touche le RCI.
Après le réglage de la dépense, on déplace son poids en changeant le
moins possible les autres. Le critère est la somme des carrés des
variations de poids divisés par les poids initiaux, ou distance du
chi-deux. On conserve la somme des poids, le nombre de personnes de la
pyramide, les bénéficiaires du régime général et les parts de dépense
des groupes dans la matrice du premier réglage. Un changement du poids
de l'artisan seul compterait deux fois une partie des polypensionnés.

La projection orthogonale donne la direction de ce déplacement.
Son amplitude dépend du nombre de personnes déjà parties et encore
vivantes. Chaque itération recalcule la survie moyenne des cohortes
en fonction des nouveaux poids. Le calcul refuse une pondération négative
ou une absence de convergence. Le dernier coefficient de chaque carrière
est reconduit après 2070 pour les engagements acquis. Avant la création
du RCI, le calcul garde les poids antérieurs.

Une fois les survies réalignées, l'effectif tous régimes varie de moins
de 0,002 % chaque année. En 2024 il passe de 16 840 411 à 16 840 412.
La conservation des bénéficiaires de la Cnav est exacte dans la matrice
initiale. Après réalignement, ils passent de 14 872 293 à 14 864 767 en
2024 et de 20 307 777 à 20 342 609 en 2070, soit au plus 0,18 % d'écart.
Le poids des cotisants et les rapports de recettes restent identiques.
Les autres complémentaires portent aussi une part de l'ajustement.
L'Ircantec passe de 4,75 à 4,55 millions de bénéficiaires en 2024, encore
loin des 2,11 millions de la DREES. En 2070, elle passe de 6,14 à
5,03 millions pour 5,47 millions au COR. Le choix de la carrière type,
la répartition des polypensionnés et l'application de la cible centrale
aux variantes démographiques restent des hypothèses.
L'[étape suivante](2026-12-29-les-beneficiaires-de-l-ircantec.md) corrige
les effectifs de l'Ircantec et réexamine le partage des complémentaires.

## Ce qui change par rapport au COR

Les écarts ci-dessous comparent les évolutions de 2025 à 2070 dans le
scénario de référence. La mesure de la masse utilise le calcul interne
avant que la page applique les dépenses publiées du COR. Les pensions
relatives sont rapportées aux revenus d'activité.

| Écart au COR en 2070 | Avant | Après |
|---|---:|---:|
| Nombre de retraités tous régimes | +1,63 % | +1,63 % |
| Pension moyenne relative tous régimes | +2,95 % | +1,77 % |
| Masse des pensions | +3,26 % | +2,08 % |
| Pension relative Agirc-Arrco | +25,30 % | +19,13 % |
| Pension relative Cnav | +1,16 % | −0,01 % |
| Pension relative des fonctionnaires de l'État | +0,42 % | −0,32 % |
| Pension relative CNRACL, depuis 2027 | −1,87 % | −0,42 % |

La pension moyenne du RCI baisse de 5,80 % entre 2013 et 2024, contre
5,78 % avant, aux prix moyens annuels de la page Coût. Avec le même
indice de décembre que l'enquête, elle baisse de 5,58 % contre 5,56 %
avant et 6,35 % dans l'enquête. Le plus grand écart de pension
moyenne tous régimes rapportée à celle de 2024 passe
de +2,37 % en 2004 à +2,20 % en 2019. Le pire écart de dépense depuis
2000, en 2009, se creuse en revanche de −5,66 % à −5,88 % car l'ancrage
de 2024 change. La dette cumulée de la proposition en 2070 passe de
−8,76 % à −4,84 % du PIB. C'est un résultat du scénario proposé, distinct
de la comparaison avec le COR à droit en vigueur.

## Contrôles

Avec Catala dans le chemin et le complément Python `[z3]`, lancer
`python scripts/verifier_effectifs_rci.py`. Catala lit les deux séries
en un appel et calcule les 58 cibles en fractions exactes. Z3 cherche
des contre-exemples à l'unicité du raccord, à sa stabilité et au sens
de ses variations. Il vérifie ensuite chaque écart à la demi-personne
près, après fusion des droits dans la grille. Le plus grand écart
absolu est de 0,000822 personne en 2025. La preuve concerne le raccord.
La répartition des carrières fait l'objet de tests numériques.

## Temps de calcul

Le point de départ inclut déjà la carrière mixte et le calcul des poids
sur les seules cases non nulles. Pour chaque comparaison, on alterne
l'ordre des versions et on retient la médiane de six passages par
version après échauffement, en temps processeur Python 3.12.14.

* Avec le même calcul de survie optimisé, la contrainte du RCI seule coûte
  146 ms pour les 81 pondérations annuelles, de 1,580 à 1,726 s (+9,3 %).
  On peut refaire cette mesure avec `python tests/test_effectifs_rci.py`.
* La survie de chaque cas type est désormais lue une fois par cohorte et
  par alignement. À poids identiques, les 81 tables de survie de 1990 à
  2070 sont inchangées. Sur un même cœur, le calcul complet des poids
  passe de 1,815 à 1,765 s (−2,8 %) entre les deux versions du code.
  Sur la machine chargée, sans fixer le cœur, la première mesure donnait
  1,103 et 1,516 s. On ne peut pas en déduire un gain stable sur les poids.
* Pour les six scénarios, `cout.calculer_cout` reçoit les mêmes carrières
  déjà simulées, la même pyramide, les mêmes comptes et la même assiette.
  L'agrégation passe de 8,08 à 7,58 s (−6,2 %). Les temps individuels vont
  de 7,68 à 11,53 s avant et de 7,26 à 13,30 s après. La fabrication du
  site tournait aussi. Le gain mesuré reste indicatif.
* À cache vide, en incluant la simulation des carrières, trois passages
  par version dans des processus séparés donnent une médiane de 38,57 s
  avant et 38,69 s après (+0,3 % de temps écoulé). Les plages se recouvrent,
  de 37,21 à 38,87 s avant et de 37,50 à 39,06 s après. Aucun gain net
  n'est établi pour le calcul complet. Pour chaque passage, on affecte un
  dossier temporaire vide à `memoire.DOSSIER` et on chronomètre le premier
  appel à `memoire.cout()`.

Les 1 064 simulations individuelles et les 175 valeurs témoins sont
inchangées par cette étape. Les tableaux de financement collectif affichés
sur les pages de simulation évoluent avec les dépenses agrégées.
