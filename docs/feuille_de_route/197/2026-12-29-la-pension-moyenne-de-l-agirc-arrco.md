# La pension moyenne de l’Agirc-Arrco

Après la [correction de la pension de l’Ircantec](2026-12-29-la-pension-moyenne-de-l-ircantec.md),
la grille attribuait tout le reste de la dépense des deux complémentaires
aux droits directs de l’Agirc-Arrco. Pour les 12 795 748 bénéficiaires
de 2024, cela donnait **674,07 € bruts par mois**, soit 24,32 % de trop.
La DREES observe **542,20 €** en décembre. Ce montant sert désormais à
caler la pension moyenne du régime sur la grille nationale.

L’[étape suivante](2026-12-29-la-ventilation-agirc-arrco-ircantec.md) décompose les
20,25 Md€ et répartit la dépense entre les deux caisses. Les résultats
ci-dessous décrivent la situation avant ce partage.

## La pension de droit direct

L’enquête annuelle de la DREES auprès des caisses de retraite (EACR,
feuille A-Cadrage, champ `ddir`, colonne `m1`) compte les retraités
vivants au 31 décembre, quel que soit leur pays de résidence. La pension
exclut la réversion, la majoration pour trois enfants et les versements
forfaitaires uniques. Les montants qui suivent précèdent l’ancrage
commun des masses de la page Coût.

Une seule observation de `regimes/pensions_moyennes.csv` entre dans le
calcul. Avec la valeur de service de 2024, la moyenne équivaut à
12 × 542,20 / 1,4386 = 4 522,73 points. De 2018 à 2026 on garde ce
nombre, sans l’arrondir, et on le multiplie par la valeur de service de
chaque année dans `regimes/valeurs_point.csv`. En 2018 la DREES réunit
déjà les deux caisses. On utilise le point Arrco à 1,2588 €, converti
à un pour un à la fusion du 1er janvier 2019. Avant 2018 on conserve le
partage antérieur. Il y a donc une rupture entre 2017 et 2018.

| Décembre, en euros de l’année | DREES | Avant | Après |
|---|---:|---:|---:|
| 2018 | 469,70 | 587,46 | 474,43 |
| 2019 | 474,10 | 596,61 | 479,18 |
| 2020 | 473,60 | 605,00 | 479,18 |
| 2021 | 477,60 | 604,55 | 483,97 |
| 2022 | 501,90 | 615,66 | 508,73 |
| 2023 | 529,40 | 646,08 | 533,64 |
| 2024, année de calage | 542,20 | 674,07 | 542,20 |

Sur les six années hors calage, l’écart relatif absolu moyen passe de
24,99 % à **1,13 %**. La grille reste un peu haute les six années.
L’écart le plus grand après correction est de 1,36 % en 2022.

## La projection et le contrôle au COR

Le dernier barème donne 549,78 € par mois en 2026. Pour les années
suivantes on prend les charges totales de l’Agirc-Arrco en euros de
2023 et ses effectifs de droit direct dans le même classeur du COR de
juin 2024 (`regimes/comptes_regimes.csv` et `regimes/retraites_projetes.csv`).
On prolonge la mensualité de 2026 en euros constants par la formule

    pension(t) = pension(2026) × [charges(t) / effectif(t)]
                               / [charges(2026) / effectif(2026)].

Seule la variation des charges par retraité intervient. On suppose donc
stable la part des droits directs dans les charges, y compris dans les
variantes démographiques. Les effectifs propres à la grille continuent
de déterminer sa masse de droits directs. En 2070, la pension mensuelle
en euros de 2023 passe de 607,84 à 424,49 €.

La figure 2.7 du COR de **juin 2026** rapporte la pension au revenu
d’activité moyen, sur le champ des résidents en France. On ramène chaque
série à 100 en 2025 et on mesure l’écart par le rapport des deux indices
moins un. La figure n’entre pas dans la formule. Elle a servi à comparer
les méthodes de projection, ce qui limite la portée du contrôle. À points
moyens constants au-delà de 2026, la seule revalorisation des droits
aurait laissé 6,49 % d’écart absolu moyen sur ces mêmes années.

| Année | Indice COR | Avant | Après | Écart avant | Écart après |
|---|---:|---:|---:|---:|---:|
| 2025 | 100,00 | 100,00 | 100,00 | 0,00 % | 0,00 % |
| 2030 | 93,74 | 91,19 | 92,67 | −2,72 % | −1,15 % |
| 2040 | 81,61 | 81,36 | 80,09 | −0,30 % | −1,86 % |
| 2050 | 72,94 | 75,49 | 71,44 | +3,50 % | −2,05 % |
| 2060 | 65,40 | 71,80 | 64,12 | +9,78 % | −1,96 % |
| 2070 | 58,10 | 67,98 | 59,21 | +17,01 % | +1,91 % |

Sur les 46 années de 2025 à 2070, l’écart absolu moyen passe de 5,24 %
à **1,62 %**. Le maximum passe de 17,01 % en 2070 à 2,38 % en 2054.
Certaines années, dont 2040, se dégradent. L’écart d’effectifs de 2070
reste de −7,08 % avec 20 098 626 bénéficiaires contre 21 629 287 au COR.

## Où passent les 20,25 milliards de 2024 ?

L’ancienne ventilation attribuait 103,50 Md€ à l’Agirc-Arrco. Au montant
de décembre sur douze mois, les droits directs représentent 83,25 Md€.
Pour situer la différence, les comptes de la protection sociale de la
DREES donnent 98,31 Md€ de dépenses pour la caisse, soit 5,20 Md€ de
moins que l’ancienne ventilation. Les droits dérivés estimés à partir de
l’EACR représentent 12,73 Md€. Il reste 2,32 Md€ entre les comptes et les
deux montants annualisés. Les périmètres et les dates diffèrent. On ne
peut donc pas assimiler les 20,25 Md€ à de la réversion ni à une économie.

Le modèle conserve cet écart signé dans `AvenirAnnuel.ecart_complementaires`.
Il le réintègre dans la seule dépense du groupe des deux caisses. Il ne
l’attribue à aucun bénéficiaire. Sa part dans la dépense commune passe de
18,87 % en 2024 à **28,29 % en 2070** (45,11 Md€ de 2024). L’origine de cet
écart croissant reste à expliquer à partir des carrières et des comptes.

Sur les 81 années, la dépense commune, les masses des autres régimes,
les recettes et les effectifs sont inchangés. La pension de l’Ircantec
reste à 149,50 € en 2024. Les écarts au COR en 2070 restent de +2,09 %
pour la dépense des complémentaires, +2,08 % pour la masse tous régimes
et +1,77 % pour la pension relative tous régimes. Les droits individuels
et les calculs sur des sous-ensembles de carrières gardent leurs règles.

## Contrôles et temps de calcul

Avec Catala dans le chemin et le complément Python `[z3]`, lancer
`python scripts/verifier_pension_agirc_arrco.py`. Catala recalcule les
53 mensualités de 2018 à 2070 en fractions exactes. La commande accepte
au plus un demi-centime d’écart par mois. Z3 vérifie la conversion des
points, la positivité, le raccord de 2026, le sens de variation et la
conservation de la dépense avec un solde signé. Les contrôles empiriques
se trouvent dans `tests/test_pension_agirc_arrco.py`.

Après régénération, les 1 064 simulations et les 175 valeurs témoins
sont identiques à celles de l’étape précédente. Sur les 86 pages témoins,
seules les cinq variantes de la page Coût ont changé.

La version de départ inclut la correction de l’Ircantec. On évite
désormais de regrouper les caisses avant le premier départ d’une
génération et on calcule une seule fois les survivants communs aux masses
par système et par caisse. Les 81 décomptes bruts avant ventilation et les
poids de chaque année sont identiques dans les deux versions.

| Opération | Médiane avant | Médiane après | Variation |
|---|---:|---:|---:|
| Masses et effectifs par caisse, 81 ans | 0,533 s | 0,519 s | −2,6 % |
| Pondération des 81 années | 0,779 s | 0,778 s | −0,1 % |
| Six scénarios avec carrières déjà simulées | 6,630 s | 6,408 s | −3,3 % |
| Calcul complet à cache vide | 41,33 s | 39,84 s | −3,6 % |

Les trois premières lignes mesurent le temps processeur sur un même cœur
avec CPython 3.12.14, les mêmes données et les mêmes carrières. Les deux
premières opérations sont comprises dans la troisième. Après un tour
d’échauffement, on alterne l’ordre sur six passages par version. Les six
scénarios prennent de 6,47 à 6,77 s avant et de 6,29 à 6,55 s après.

La dernière ligne mesure le temps écoulé au premier appel à
`memoire.cout()`, simulation des carrières comprise, dans trois processus
neufs par version avec un cache vide. Les plages se recouvrent, de
40,48 à 41,59 s avant et de 39,39 à 43,33 s après. Le gain à cache vide
reste indicatif. Relire le résultat prend environ 4 ms dans les deux cas.
