# Mortalité des bénéficiaires de réversion à partir de 90 ans

**L’excédent prévu fin 2024 passe de 183 292 à 88 431 bénéficiaires
de 90 ans et plus, soit une réduction de 51,8 %.** Il s’explique en
grande partie par les âges attribués aux bénéficiaires dès le départ.
Une fois les autres corrections en place, différencier le risque de
sortie des femmes et des hommes à partir de 90 ans retire environ
6 100 personnes de la prévision.

Sur 2025–2070, l’écart absolu moyen de la dépense totale au COR passe de
**0,3541 à 0,3388 point de PIB**. L’erreur relative absolue moyenne
sur les sorties nationales de 2021 à 2024 augmente toutefois de 5,87 à
5,90 %. Les données disponibles permettent de tester la répartition des
bénéficiaires par âge et les sorties nationales. Il manque le suivi des
décès des bénéficiaires par âge et par sexe pour mesurer directement
leur mortalité.

![Effectifs des 90 ans et plus en 2024, sorties de 2025 à 2030 et effet sur l’écart au COR jusqu’en 2070](../../mesures/197/2026-12-30-mortalite-reversion.svg)

[Contrôle national](../../mesures/197/2026-12-30-mortalite-controle.csv) ·
[Contrôle par âge](../../mesures/197/2026-12-30-mortalite-ages.csv) ·
[Variantes rétrospectives](../../mesures/197/2026-12-30-mortalite-variantes.csv) ·
[Décomposition des écarts](../../mesures/197/2026-12-30-mortalite-attribution.csv) ·
[Flux par âge et régime](../../mesures/197/2026-12-30-mortalite-flux.csv) ·
[Comptes et écarts au COR](../../mesures/197/2026-12-30-mortalite-reversion.csv)

## D’où venait l’excès en 2024 ?

Le [témoin](2026-12-30-reversion-regimes.md) suivait les ex-conjoints
dans les nouvelles attributions. Faute de pyramide DREES à fin 2020, il
répartissait les bénéficiaires de 60 ans et plus déjà présents selon
les seuls veufs et veuves de l’état civil. Cette convention donnait
trop de poids aux âges élevés.

Le [calcul corrigé](../../../scripts/mortalite_reversion.py) estime le
nombre d’ex-conjoints dont l’ancien époux est décédé. À âge et sexe
donnés, il multiplie le nombre de divorcés par la part de veufs parmi
les veufs et les mariés. Il ajoute cette estimation aux veufs, puis
ramène le profil au total initial des 60 ans et plus de chaque sexe.
Les moins de 60 ans conservent leur répartition. Cette hypothèse ne
permet pas de reconstituer les remariages ou les droits individuels.

Pour rejouer 2021–2024, le modèle utilise les données de pension à fin
2020 et la démographie du millésime actuel, y compris les décès observés.
Le dernier profil matrimonial disponible est celui du 1er janvier
2020. Le contrôle utilise ensuite la pyramide de fin 2024 de la
[fiche 3 du Panorama DREES 2026](../../../data/reference/macro/reversion_drees.csv).
**Les 704 275 bénéficiaires de 90 ans et plus sont une estimation** obtenue
en ramenant les parts publiées, arrondies, aux effectifs par sexe.

| Hypothèses du calcul à partir de fin 2020 | 90 ans et plus fin 2024 | Excédent |
|---|---:|---:|
| Témoin | 887 567 | +183 292 |
| Correction sans les ex-conjoints dans le stock de départ | 871 644 | +167 369 |
| Correction sans le différentiel de risque à partir de 90 ans | 798 804 | +94 528 |
| Correction sans le détail démographique des 90 ans et plus | 801 417 | +97 142 |
| Correction à l’âge exact au lieu du milieu de l’année d’âge | 793 696 | +89 421 |
| **Toutes les corrections** | **792 706** | **+88 431** |

Chaque variante retire une hypothèse du calcul complet et refait le
calage. Leurs effets ne s’additionnent pas. La décomposition comptable
des **94 861 personnes en moins** est, elle, additive avant arrondi.

| Contribution à la différence de clôture des 90 ans et plus | Personnes |
|---|---:|
| Déjà présentes fin 2020 | −66 829 |
| Bénéficiaires qui atteignent 90 ans de 2021 à 2024 | −40 681 |
| Premières attributions à 90 ans ou plus | +788 |
| Effet des sorties moins nombreuses sur un stock réduit | +11 861 |

Sur les dix tranches, la somme des écarts absolus fin 2024 passe de
579 093 à 332 321 personnes. Le modèle prévoit encore 42 913 personnes
de trop entre 85 et 89 ans et environ 52 900 de moins entre 75 et 79 ans.

## Comment estimer le risque de sortie ?

Les [états matrimoniaux de l’Insee](../../../data/reference/macro/etat_matrimonial.csv)
permettent de suivre les 89 ans et plus d’un 1er janvier aux 90 ans
et plus du 1er janvier suivant. Le calcul ajuste le total de clôture des
quatre états à la survie attendue de la population. Il répartit la
baisse du nombre de mariés entre décès propre et décès du conjoint avec
survie du titulaire, selon les risques des deux époux et leur différence
d’âge moyenne de 2,6 ans.

Les pertes implicites correspondent aux veufs de départ augmentés des
nouveaux veuvages et diminués des veufs de clôture ajustés. On retranche
les décès attendus à 89 ans des pertes et des décès théoriques, car le
différentiel s’applique à partir de 90 ans à l’ouverture. Le rapport des
deux sommes donne un facteur par sexe. Ce calcul reste sensible aux
migrations, aux remariages et aux révisions des recensements. Les veufs
légaux résidant en France ne couvrent qu’une partie des profils de
bénéficiaires, qui incluent aussi des ex-conjoints et des résidents à
l’étranger.

Le [contrôle des 28 transitions](../../mesures/197/2026-12-30-mortalite-veufs.csv) estime
les rapports sur 2006–2012 puis mesure l’erreur absolue moyenne en
personnes sur 2013–2019. Il s’agit d’un contrôle conditionnel, qui
connaît les autres états matrimoniaux de clôture. Les pertes comparées
restent des soldes estimés.

| Sexe | Rapport 2006–2012 | Erreur sans différentiel | Avec différentiel | Rapport retenu sur 2006–2019 |
|---|---:|---:|---:|---:|
| Femmes | 1,02395 | 2 857 | 1 662 | 1,02982 |
| Hommes | 1,20486 | 3 709 | 1 212 | 1,20162 |

Pour chaque bénéficiaire en paiement, la probabilité de sortie vaut
`min(1, k × R × q)`. Le risque de population `q` se mesure au milieu de
l’année d’âge, car les personnes ayant 90 ans révolus ont en moyenne
90 ans et demi. Le rapport `R` vaut 1 avant 90 ans. Les personnes de
119 ans sortent toutes avant 120 ans. Le même calcul s’applique aux
personnes et aux pensions des 19 caisses. Les conjoints et les dossiers
en attente conservent la mortalité de population.

Le facteur commun `k` préserve le total des sorties nationales déduit de
quatre bilans DREES, en tenant compte des probabilités plafonnées à 1.

| Période de calage | Sorties cumulées | Facteur commun | Usage |
|---|---:|---:|---|
| 2017–2020 | 895 500 | 0,902685 | Contrôle de 2021 à 2024 |
| 2021–2024 | 968 450 | 0,971089 | Projection de 2025 à 2070 |

Après ce second calage, le multiplicateur effectif du risque à partir de
90 ans vaut **1,00005 pour les femmes et 1,16688 pour les hommes**, avant
plafonnement. En 2025, pour les 90 ans révolus, le risque passe de
10,7195 à 10,7201 % chez les femmes et de 14,6495 à 17,0942 % chez les
hommes. L’estimation ne justifie donc pas une hausse uniforme de 20 %.

## Deux autres effets aux âges élevés

La tranche ouverte des 90 ans et plus était répartie comme si toutes les
générations avaient la même taille au départ. Le modèle utilise désormais
les [effectifs de chaque âge](../../../data/reference/macro/population_par_age.csv)
de 90 à 104 ans au 1er janvier. Il estime leur ventilation par sexe à
partir de celle des 89 ans et des survies relatives, puis prolonge chaque
sexe par sa survie jusqu’à 119 ans. En projection, **le calcul repart
de la pyramide DREES fin 2024**, en préservant les marges par sexe et par
tranche. Il ne reporte donc pas l’excédent de la rétrospective.

En 2025, entre [les observations de 2024](../../../data/reference/mortalite/quotients_periode.csv)
et [la première projection de 2026](../../../data/reference/mortalite/quotients_projetes.csv),
la loi de Gompertz-Makeham abaissait le risque féminin à 90 ans exacts
à 8,45 %, contre 10,25 % en 2024 et 9,89 % en 2026. Pour la réversion,
le calcul prend désormais la moyenne géométrique des deux survies, puis
ajuste leur exposant par sexe pour retrouver les
[espérances de vie à 60 ans](../../../data/reference/mortalite/esperances_vie.csv)
de 2025, soit 28,0 ans pour les femmes et 23,9 pour les hommes. À 90 ans
exacts, les risques de population obtenus sont de 9,99 % et 13,76 %.
Cette correction concerne aussi les conjoints et les droits en attente.

Le [test d’interpolation](../../mesures/197/2026-12-30-mortalite-raccord.csv) masque à tour
de rôle les quotients et l’espérance à 65 ans de 2007 à 2023. Il garde
l’espérance à 60 ans et exige un quotient observé pour les trois années
à l’âge testé. Les erreurs sont des moyennes absolues en points de
probabilité de décès. La seconde année voisine est observée dans ce
test, alors qu’elle est projetée pour le raccord de 2025.

| Âges | Cas | Loi antérieure | Interpolation brute | Ajustée à l’espérance à 60 ans |
|---|---:|---:|---:|---:|
| 60–98 ans | 1 318 | 2,211 | 0,217 | 0,125 |
| 90–98 ans | 298 | 7,494 | 0,689 | 0,413 |

## Sorties nationales et par régime

La DREES permet de calculer les sorties par différence entre le stock
initial augmenté des premières attributions et le stock final. Le solde
peut comprendre des suspensions, des pertes de droits et des révisions
statistiques. En 2021–2024, le modèle prévoit **950 217 sorties cumulées**
contre 944 533 auparavant et 968 450 déduites des séries DREES.

| Année | Sorties déduites | Avant | Après |
|---|---:|---:|---:|
| 2021 | 253 570 | 234 851 | 236 281 |
| 2022 | 240 760 | 246 905 | 248 562 |
| 2023 | 254 010 | 231 967 | 233 362 |
| 2024 | 220 110 | 230 810 | 232 012 |

Le cumul se rapproche de la référence, mais les écarts se creusent en
2022 et 2024. En moyenne annuelle, l’erreur relative absolue passe de
5,868 à 5,899 % sur les sorties, de 4,014 à 3,995 % sur les entrées, de
0,363 à 0,343 % sur les effectifs et de 2,162 à 2,140 % sur les masses.
Il manque au total 22 320 bénéficiaires fin 2024, malgré l’excédent aux
grands âges.

En 2025, les sorties nationales de tous âges passent de 205 857 à
232 073. Sans le raccord des tables de 2025, elles seraient de 205 299.
Le creux de 2025 venait donc surtout du changement de table. Dès 2026,
les sorties des 90 ans et plus passent de 133 073 à 128 701, sur une
population initiale réduite par les sorties de 2025.

| 90 ans et plus en 2025 | Sorties avant | Sorties après | Stock final avant | Stock final après |
|---|---:|---:|---:|---:|
| Agirc-Arrco | 64 340 | 84 115 | 519 770 | 501 526 |
| CNAV | 61 274 | 79 626 | 495 833 | 478 890 |
| RCI | 7 924 | 10 229 | 64 669 | 62 618 |
| Ircantec | 5 361 | 7 096 | 42 756 | 41 103 |
| **Personnes tous régimes** | **94 202** | **123 556** | **759 992** | **732 584** |

Un bénéficiaire peut avoir plusieurs pensions. Les affiliations des
caisses ne s’additionnent donc pas pour compter les personnes.
Les sorties par âge et par régime restent simulées avec la même loi
de risque par âge et sexe. Le [journal complet](../../mesures/197/2026-12-30-mortalite-flux.csv)
suit les 19 caisses et le compte national séparément.

## Dépenses rapportées au PIB

Les écarts sont signés, modèle moins [COR de juin 2026](../../../data/reference/macro/comptes_retraite.csv).
Chaque année pèse autant dans la moyenne des valeurs absolues. L’écart
absolu diminue pour **44 exercices sur 46**. Il augmente en 2026 et 2027,
quand le modèle était déjà en dessous du COR.

| Année | COR, % du PIB | Avant, % du PIB | Après, % du PIB | Écart avant, pt | Écart après, pt | Effet, pt |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 14,1164 | 14,1232 | 14,1183 | +0,00683 | +0,00191 | −0,00492 |
| 2026 | 14,1262 | 14,1015 | 14,0919 | −0,02469 | −0,03425 | −0,00956 |
| 2030 | 14,0744 | 14,2132 | 14,2032 | +0,13875 | +0,12879 | −0,00996 |
| 2038 | 14,0372 | 14,4415 | 14,4284 | +0,40426 | +0,39115 | −0,01311 |
| 2040 | 14,0439 | 14,4713 | 14,4573 | +0,42743 | +0,41344 | −0,01398 |
| 2050 | 14,3652 | 14,6725 | 14,6538 | +0,30734 | +0,28863 | −0,01871 |
| 2060 | 14,7366 | 15,1849 | 15,1650 | +0,44827 | +0,42835 | −0,01992 |
| 2070 | 15,3000 | 16,0919 | 16,0707 | +0,79192 | +0,77072 | −0,02120 |

| Calcul | Écart absolu moyen en points de PIB | Écart signé en 2070 |
|---|---:|---:|
| Témoin | 0,35413 | +0,79192 |
| Sans le détail démographique des 90 ans et plus | 0,35211 | +0,78551 |
| Sans le différentiel à partir de 90 ans | 0,34012 | +0,77496 |
| Sans le passage à l’âge moyen | 0,33912 | +0,77263 |
| Sans le raccord de 2025 | 0,33880 | +0,77070 |
| Avec le raccord brut de 2025 | 0,33870 | +0,77073 |
| **Toutes les corrections** | **0,33876** | **+0,77072** |

Sur le gain moyen de 0,01537 point de PIB, la comparaison avec la
variante sans différentiel isole **0,00136 point**. L’effet le plus
important en projection vient de la taille des générations dans la
tranche des 90 ans et plus. En 2070, leur nombre passe de 1 423 917 à
1 352 769. Le choix du raccord de 2025 suit le test démographique et
les espérances de vie publiées. L’interpolation brute obtiendrait un
écart au COR très légèrement inférieur.

Pour la réversion seule, l’écart absolu moyen rapporté au PIB passe de
0,06875 à 0,06823 point. Celui de sa part dans les pensions remonte de
0,472 à 0,482 point. Cette comparaison est indicative, car elle combine
les [parts du COR de juin 2024](../../../data/reference/macro/part_droits_derives.csv)
et les dépenses totales de juin 2026. Les droits directs, le PIB et les
six scénarios publiés de la page Coût restent inchangés.

## Coût du calcul

Les [44 mesures](../../mesures/197/2026-12-30-mortalite-temps.csv) correspondent à onze
paires à chaud par périmètre, dans un même processus Python 3.12. La
version qui passe en premier alterne à chaque paire. La projection inclut
les droits directs servis, le calage sur les actifs, la réversion et le
raccord au PIB. Le second essai réutilise les droits directs déjà calculés.
Les temps excluent la préparation des carrières, les variantes de
validation, l’export détaillé et les contrôles Catala et Z3. Le programme
vérifie l’identité des résultats à chaque passage.

| Calcul sur les 46 exercices | Médiane écoulée | Minimum – maximum | Médiane processeur |
|---|---:|---:|---:|
| Projection avant | 3,0798 s | 2,4629 – 3,6658 s | 3,0749 s |
| Projection après | 3,2058 s | 2,3551 – 4,0762 s | 3,2054 s |
| Réversion et raccord avant | 297,2 ms | 221,6 – 420,2 ms | 297,1 ms |
| Réversion et raccord après | 328,3 ms | 271,6 – 524,2 ms | 327,7 ms |

La différence des médianes atteint **+126 ms (+4,1 %)** sur la projection
et **+31,1 ms (+10,5 %)** sur la réversion avec raccord. La projection
est plus lente dans six paires sur onze. La différence médiane par paire
est de +199,6 ms, avec des extrêmes de −788,5 à +689,8 ms. La réversion
avec raccord est plus lente dans huit paires sur onze, avec une différence
médiane de +31,6 ms. La dispersion limite la précision de la mesure,
en particulier pour la projection complète.

## Vérification et reproduction

Le [module Catala](../../../catala/representativite/mortalite_reversion.catala_fr)
recalcule les pertes implicites de veufs, les risques de sortie plafonnés,
les espérances de vie et les contributions au changement du nombre de
bénéficiaires et des masses. Le [vérificateur](../../../scripts/verifier_mortalite_reversion.py)
contrôle 28 transitions, les deux calages, le raccord de 2025, 40 cellules
rétrospectives, 9 200 cellules projetées, 920 bilans annuels, les 46 écarts
au COR et 200 décompositions annuelles ou cumulées des 90 ans et plus.

Z3 vérifie 47 propriétés, dont 15 supplémentaires. Les preuves portent
sur les identités et les bornes sous les hypothèses du calcul. La
pertinence empirique des hypothèses relève des comparaisons précédentes.
Les 797 tests ciblés passent. Le [test d’indépendance](../../../scripts/tester_independance_activite.py)
retire 5 614 lignes de référence du COR puis recalcule les droits.
Les prévisions des 46 exercices restent strictement identiques. L’option
`--mortalite-commune` reproduit également à l’octet près le compte et le
journal de la version précédente.

Depuis la racine du dépôt, avec l’environnement Python du projet, Catala
1.2 et Z3 5.5 disponibles, les commandes suivantes reproduisent les
contrôles et les résultats numériques. Les durées dépendent de la machine.

```sh
n=docs/mesures/197/2026-12-30
python scripts/diagnostic_mortalite_reversion.py --ages /tmp/ages.csv \
  --transitions /tmp/veufs.csv --variantes /tmp/variantes.csv > /tmp/controle.csv
for fichier in ages veufs variantes controle
do
  cmp "/tmp/$fichier.csv" "${n}-mortalite-$fichier.csv"
done
python scripts/diagnostic_raccord_mortalite.py > /tmp/raccord.csv
cmp /tmp/raccord.csv "${n}-mortalite-raccord.csv"
python scripts/projection_activite.py --mortalite-commune --valider --flux /tmp/avant-flux.csv > /tmp/avant.csv
cmp /tmp/avant.csv "${n}-reversion-regimes.csv"
cmp /tmp/avant-flux.csv "${n}-flux-reversion.csv"
python scripts/projection_activite.py --valider --flux /tmp/flux.csv > /tmp/comptes.csv
cmp /tmp/comptes.csv "${n}-mortalite-reversion.csv"
cmp /tmp/flux.csv "${n}-mortalite-flux.csv"
python scripts/projection_activite.py --valider --chrono 11 > /tmp/chrono.csv
cmp /tmp/chrono.csv /tmp/comptes.csv
catala typecheck --no-stdlib catala/representativite/mortalite_reversion.catala_fr
python scripts/verifier_mortalite_reversion.py --attribution /tmp/attribution.csv
cmp /tmp/attribution.csv "${n}-mortalite-attribution.csv"
python scripts/tester_independance_activite.py
PYTEST_SANS_XDIST=1 python -m pytest -q tests/test_*activite.py tests/test_*reversion*.py \
  tests/test_somme.py tests/test_diagnostic_raccord_mortalite.py tests/test_mortalite_population.py
```
