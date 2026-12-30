# Les bénéficiaires de l’Ircantec

En 2024, la grille issue du [calage du RCI](2026-12-29-les-beneficiaires-du-rci.md)
comptait 4 549 648 bénéficiaires de droit direct de l’Ircantec. La DREES
en relève 2 108 941. L’écart atteignait **+115,73 %**. La nouvelle grille
reprend l’effectif observé sans ajouter ni retirer de personnes dans
l’ensemble des régimes. Elle corrige aussi le sens inverse du biais à la
fin de la projection.

La [reprise de la pension moyenne](2026-12-29-la-pension-moyenne-de-l-ircantec.md)
conserve ces effectifs Ircantec. Elle remplace l’hypothèse sur le rapport
des pensions et réestime les contrats entiers réservés à l’Ircantec.

## D’où venaient les 2,44 millions en trop

Pour reproduire les durées de service des titulaires, la grille simule
des années de contrat public avant leur entrée dans le régime des
fonctionnaires. Une partie de cette durée peut correspondre à un autre
emploi, à du temps partiel ou à une disponibilité. En attribuant aux
titulaires un droit Ircantec dès qu’ils ont cette période, on comptait
déjà 1,76 million de pensionnés de l’État et 1,62 million à la CNRACL.
À eux seuls, ils dépassaient l’effectif de la caisse. Les 1,17 million
de contractuels de carrière venaient en plus. Diminuer uniquement le
poids des contractuels n’aurait donc pas suffi.

Le correctif concerne la décomposition annuelle par caisse de la grille
nationale pondérée par les effectifs. Les carrières, leur liquidation,
les cotisants et les scénarios individuels gardent leurs propres règles.
Cette estimation de stock ne reconstitue pas les périodes réellement
effectuées par chaque retraité, ni les éventuels versements en capital.

## Comment compter une seule fois les personnes du groupe

Après la fusion des anciens régimes, on compte chaque cohorte servie
par l’Ircantec ou l’Agirc-Arrco une fois, même si elle touche les deux.
Les deux caisses figurent ensemble dans les groupes de dépense de la
DREES et du COR. Répartir leurs bénéficiaires et leurs masses entre
elles garde donc la dépense des groupes déjà réglée par la grille.

* La cible **I** de l’Ircantec vient de l’enquête annuelle auprès des
  caisses de retraite (DREES, feuille A-Cadrage, champ ddir) de 2004 à
  2024. Après 2024, on multiplie le niveau de la dernière enquête par le
  rapport entre l’effectif du COR de l’année et celui de 2024. On garde
  ce raccord sous les variantes démographiques.
* Parmi les **N** personnes du groupe, les **C** contractuels de carrière
  qui n’avaient que l’Ircantec la gardent seule. On refuse un effectif I
  inférieur à C ou supérieur à N. L’Agirc-Arrco couvre au moins les N − I
  autres personnes et au plus N − C. Entre ces limites, on retient
  l’effectif **A** le plus proche de la série Agirc-Arrco, raccordée de
  la même manière. La DREES la donne à partir de 2018. Avant, la borne
  haute est une hypothèse. Elle suppose un passage par le privé pour
  toutes les personnes du groupe en dehors des contractuels de carrière.
* Il reste N − A personnes à l’Ircantec seule, N − I à l’Agirc-Arrco seule
  et I + A − N dans les deux. En 2024 cela donne respectivement 1 476 716,
  12 163 523 et 632 225 personnes. Ce cumul est déduit des marges.
  L’enquête ne nous donne pas ici le croisement des affiliations.

Les nouvelles masses sont proportionnelles à ces effectifs de caisse
multipliés chacun par leur pension moyenne initiale. Un même facteur
ramène la somme à la masse des deux caisses avant partage. Le rapport
des pensions moyennes reste ainsi celui de la grille. C’est une
hypothèse sur les montants, distincte du calage des bénéficiaires.
En 2024 la part de l’Ircantec dans la masse des deux caisses passe de
10,26 % à 3,87 %. En euros courants de 2024 avant l’ancrage des dépenses,
la pension mensuelle de droit direct passe de 201,66 € à 164,15 €.
L’enquête relève 149,50 €, soit **+9,80 %** encore dans le modèle.
Sur les 21 années 2004 à 2024, la moyenne des écarts relatifs absolus de
pension passe de 45,75 % à 22,17 %. La série des montants de la DREES
(`pensions_moyennes.csv`) n’a pas servi au réglage.

## Écarts aux publications

| Année | Avant | Après | Référence | Écart avant | Écart après |
|---|---:|---:|---|---:|---:|
| 2004 | 2 068 260 | 1 270 224 | DREES 1 270 224 | +62,83 % | 0 % |
| 2018 | 3 685 122 | 1 822 375 | DREES 1 822 375 | +102,22 % | 0 % |
| 2024 | 4 549 648 | 2 108 941 | DREES 2 108 941 | +115,73 % | 0 % |
| 2025 | 4 600 222 | 2 154 511 | COR 2 136 511 | +115,31 % | +0,84 % |
| 2030 | 5 030 645 | 2 407 048 | COR 2 386 938 | +110,76 % | +0,84 % |
| 2050 | 5 198 080 | 3 929 264 | COR 3 896 437 | +33,41 % | +0,84 % |
| 2070 | 5 034 966 | 5 513 604 | COR 5 467 541 | −7,91 % | +0,84 % |

Les sources sont `data/reference/regimes/effectifs_retraites.csv` et
`retraites_projetes.csv` dans le même répertoire. Le classeur par caisse
du COR de juin 2024 retient 2 091 322 bénéficiaires pour 2024, soit
17 619 de moins que la DREES. Cela explique l’écart de +0,84 % à tous
les horizons suivants. La moyenne des écarts relatifs absolus annuels
au COR de 2025 à 2070 passe de 49,32 % à 0,84 %. La croissance est
reprise de la projection et ne la valide donc pas indépendamment.

La borne haute de l’Agirc-Arrco est atteinte en 2018 puis à partir de
2030. En 2070 la grille atteint 19,47 millions de bénéficiaires, encore
9,98 % sous les 21,63 millions du COR, contre 29,23 % avant. On ne peut
pas en attribuer davantage sans modifier le nombre de personnes du groupe
ou supposer d’autres passages entre privé et public.

Pour les évolutions de 2025 à 2070, l’écart de pension moyenne relative de
l’Agirc-Arrco au COR de juin 2026 passe de +19,13 % à +18,11 %. Le seuil
du test passe de 20 % à 19 %. Les écarts de pension relative tous régimes
(+1,77 %) et de masse des pensions (+2,08 %) restent identiques. Les 81
années de la trajectoire gardent les mêmes effectifs totaux, les mêmes
recettes et les mêmes effectifs et masses de toutes les autres caisses,
dont le RCI. Le montant des pensions de l’Ircantec et la fréquence du
cumul avec l’Agirc-Arrco restent à confronter à des données de carrière.

## Vérification

`python scripts/verifier_effectifs_rci.py` contrôle les deux régimes avec
Catala et le complément Python `[z3]`. La règle Catala reçoit les séries
sources, indépendamment de la lecture des poids du modèle. Z3 vérifie le
raccord et cherche une répartition admissible plus proche de la série
Agirc-Arrco, ainsi qu’un contre-exemple à la conservation des personnes.
Il vérifie ensuite la borne d’une demi-personne pour chacune des 67 années
Ircantec et des 58 années RCI. Les tests de `tests/test_effectifs_ircantec.py`
contrôlent aussi le partage des montants et les deux sens de correction.

Après régénération, les 1 064 simulations individuelles et les 175 valeurs
témoins sont identiques à celles obtenues après le calage du RCI. Sur les
86 pages témoins, seules les cinq variantes de la page Coût ont changé.

## Temps de calcul

Le point de départ inclut les corrections précédentes du RCI. Pour
isoler le coût du partage, on peut lancer
`python tests/test_effectifs_ircantec.py`. La commande reprend les mêmes
poids de 1990 à 2070, compare les résultats à la série du COR et mesure
la durée avec et sans partage dans le code optimisé. Sur deux séries de
six passages par version, le partage ajoute de 5 à 29 ms aux 81 années
(de 0,527 à 0,532 s et de 0,566 à 0,595 s).

Le calcul réutilise maintenant le coefficient de revalorisation pour les
carrières d’un même régime liquidées la même année. La table est libérée
à la fin de chaque année de calcul. Avant de répartir les bénéficiaires,
les masses et les effectifs bruts sont identiques à ceux de l’ancien calcul
sur les 81 années.

Pour comparer les deux versions de la grille, on fixe le processus sur
un même cœur, sous CPython 3.12.14. On alterne l’ordre des versions,
avec un passage d’échauffement puis six par version. Voici les médianes
de temps processeur sur la machine libre. Les deux premières opérations
sont incluses dans la dernière.

| Calcul | Avant | Après | Variation |
|---|---:|---:|---:|
| Masses et effectifs par régime, 81 ans | 0,703 s | 0,540 s | −23,2 % |
| Pondération des 81 années | 0,941 s | 0,772 s | −17,9 % |
| Six scénarios sur les carrières déjà simulées | 6,51 s | 6,19 s | −5,0 % |

Le dernier temps est celui de `cout.calculer_cout` avec la même grille
de carrières, la même population, la même assiette et les mêmes comptes.
Il varie de 6,48 à 6,59 s avant et de 6,11 à 6,21 s après. Pendant la
régénération du site, une première série donnait des baisses respectives
de 18,4 %, 16,4 % et 1,8 %, avec des durées beaucoup plus dispersées.

Pour mesurer le temps écoulé à cache vide, on lance chaque calcul dans
un processus séparé avec un nouveau répertoire temporaire pour
`memoire.DOSSIER`. Le premier appel à `memoire.cout()` comprend la
simulation des carrières. Sur trois passages par version, sa médiane
passe de **39,27 à 39,56 s (+0,7 %)**. Les plages se recouvrent, de
39,09 à 39,95 s avant, de 39,13 à 39,65 s après. Ces mesures ne
montrent pas de gain net à cache vide. Relire le résultat en cache
prend environ 4 ms dans les deux versions.
