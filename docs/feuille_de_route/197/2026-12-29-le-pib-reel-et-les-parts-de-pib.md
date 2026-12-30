# Le PIB réel et la dépense de retraite en part de PIB

Dans le scénario de référence, la croissance cumulée du PIB réel de
2025 à 2070 passe de **27,91 % à 30,08 %**. Le modèle retrouve les trois
jalons du rapport du COR de juin 2026. La progression de la dépense
rapportée au PIB se rapproche de celle du COR. Son niveau final s'en
éloigne, car la grille part d'une dépense plus faible.

## D'où venaient les 27,62 points de différence ?

Le [contrôle de la ventilation entre l'Agirc-Arrco et l'Ircantec](2026-12-29-la-ventilation-agirc-arrco-ircantec.md)
comparait la grille au classeur des régimes de **juin 2024**. Deux grandeurs
permettent de retrouver le dénominateur de ce classeur. On divise les
ressources de la complémentaire de la CNAVPL en euros de 2023
(`regimes/comptes_regimes.csv`) par leur part du PIB
(`regimes/comptes_complementaires.csv`). Le RCI et les deux complémentaires
des salariés donnent le même indice aux arrondis près.

- **25,455 points** séparent ce PIB implicite (+55,538 %) du PIB en volume
  du rapport de **juin 2026** (+30,084 %). Les données ne permettent pas
  d'isoler, dans cette différence, les révisions d'hypothèses et les effets
  des conventions de prix. Utiliser +55,538 % dans la projection nationale
  mélangerait deux exercices.
- **2,170 points** séparaient le modèle (+27,914 %) du rapport de 2026.
  Le PIB nominal suivait la masse salariale, soit +2,45 % à emploi constant
  dès 2026. Déflaté de 1,75 %, ce taux donne 0,688 % par emploi. L'emploi
  recule de 6,04 % sur les 45 ans. Composer exactement 0,7 % et les prix
  aurait porté la croissance à 28,604 %, un rattrapage de 0,690 point.
  Il manquerait encore 1,480 point avec ce rythme uniforme.

## La règle de projection

Les deux séries proviennent de `data/reference/macro/`. Le tableau 2.1
du COR de juin 2026 donne les taux annuels moyens de croissance du PIB
en volume dans `croissance_depense_retraite.csv`. Les variations de l'emploi
dans `emploi_projete.csv` proviennent de la population active et du chômage
du même scénario (figures 1.6 et 1.11).

| Période | Taux annuel moyen du COR | Taux réel par emploi retenu | Cumul depuis 2025 avant | Cumul corrigé et COR |
|---|---:|---:|---:|---:|
| 2025–2030 | 1,13386 % | 0,82293 % | 5,093 % | 5,799 % |
| 2030–2045 | 0,90501 % | 0,72825 % | 19,580 % | 21,108 % |
| 2045–2070 | 0,28638 % | 0,70457 % | 27,914 % | 30,084 % |

Le taux du COR inclut l'emploi. Pour une période de durée `n`, le modèle
divise le facteur annuel `1 + taux du COR` par la racine n-ième du produit
des facteurs annuels d'emploi de référence. Il multiplie ensuite le résultat
par le facteur d'emploi de chaque année et par celui des prix. Le modèle
suppose donc une croissance réelle par emploi uniforme dans chaque période.
Les années intermédiaires sont des estimations. L'inflation des prix à la
consommation tient lieu de déflateur du PIB, une approximation.

Python transmet les facteurs de correction au moteur JavaScript. Les
variantes de productivité du COR conservent leurs écarts relatifs et chaque
trajectoire garde son emploi propre. Le calcul conserve les observations
jusqu'en 2025, les taux du scénario après 2070, les hypothèses de l'OCDE,
les salaires et la masse salariale. L'indexation des comptes sur le PIB,
les conversions de parts en euros et la dette utilisent le PIB corrigé.

## La dépense nationale et le COR de juin 2026

Les niveaux ci-dessous isolent l'effet du seul changement de PIB, avant le
[rapprochement des périmètres de dépenses](2026-12-29-le-perimetre-des-depenses.md).

La part propre de la grille est sa masse de pensions de droit en vigueur
divisée par le PIB de la même année, les deux en euros constants. La série
officielle affichée pour le système actuel reste celle du COR. La grille
part d'un champ de dépenses plus étroit. En 2025, elle représente 13,750 %
du PIB, contre 14,116 % au COR, soit −0,366 point.

| Mesure | Avant | Après |
|---|---:|---:|
| Part propre de la grille en 2070, COR à 15,300 % | 15,213 % | 14,959 % |
| Écart en 2070 en points de PIB | −0,087 | −0,341 |
| Écart absolu moyen en points de PIB | 0,255 | 0,422 |
| Écart relatif d'évolution en 2070 | +2,077 % | +0,374 % |
| Écart relatif absolu moyen d'évolution | 0,925 % | 0,637 % |
| Écart relatif d'évolution des complémentaires en 2070 | +2,091 % | +0,388 % |

Les moyennes portent sur les 46 années de 2025 à 2070 incluses. L'écart
relatif d'évolution divise l'indice de la part de PIB de la grille par
l'indice de la part du COR, chacun en base 1 en 2025, puis retranche 1.
Le PIB plus faible compensait une partie de l'écart de niveau initial.
Le calage laisse cet écart visible. Il ne valide pas indépendamment la
croissance du PIB, désormais imposée aux bornes des trois périodes.

Les deux lectures de la page Coût attribuent l'écart soit à tous les
systèmes, soit au seul droit en vigueur. Dans ce dernier cas la dépense
de la proposition est plus basse 32 années sur 45, puis plus haute en
2070. L'écart de dette finale entre les deux lectures passe de +5,22 à
−1,76 point de PIB. Avec la première lecture, la dette de la proposition
passe de −4,84 à −5,05 % du PIB. Une dette négative représente des réserves.

Le contrôle européen de l'Ageing Report (AWG) mesure la pension moyenne
rapportée au PIB par emploi. Sur 2022–2070, l'effet de ce facteur sur la
dépense vaut −3,40 points de PIB chez l'AWG. La référence s'en rapproche,
de −2,95 à −3,14 points, tandis que la variante de productivité haute
s'en éloigne, de −3,84 à −4,02 points. Pour cette variante l'écart
dépasse désormais un demi-point. Le test reconstitue aussi l'ancienne
convention à pensions constantes pour vérifier l'origine de ce changement.

## Les deux complémentaires et les comptes de juin 2024

La ventilation est identique dans les deux calculs. Pour chaque caisse,
avec le PIB de chaque source, l'écart relatif d'évolution de la part du PIB
en 2070 passe de **+22,98 % à +20,93 %**. L'écart absolu moyen passe de
8,52 % à 7,26 %. La différence de millésime subsiste.

Si on rapporte les deux séries de charges au même PIB, le dénominateur
s'annule. L'écart d'évolution reste **+1,14 %** en 2070 et l'écart absolu
moyen reste 0,90 %. On retrouve ainsi les écarts en euros constants.
Ces chiffres ne mesurent aucun gain lié au calage. La ventilation utilise
elle-même la croissance des charges de chaque caisse dans ce classeur.

## Vérification et temps de calcul

Avec Catala dans le chemin et la dépendance Python `z3-solver`, lancer

```sh
python scripts/verifier_pib.py --impact
python scripts/verifier_ventilation_complementaires.py
node tests/js/indexation.test.js
```

[Catala](../../../catala/pib/projection.catala_fr) recompose les indices
des deux exercices en fractions exactes. Z3 vérifie l'unicité du facteur
positif par emploi, la composition sans double compte de l'emploi et
la conservation des montants lors du changement de PIB. La première
commande isole le changement de dénominateur à droits identiques. La
seconde isole le changement de ventilation à PIB identique.

Les deux calculs complets ont donné les mêmes lignes jusqu'en 2025 et,
pour les 81 années de 1990 à 2070, les mêmes masses et effectifs par
régime du droit en vigueur, recettes relatives et enveloppes des deux
complémentaires. Les mesures comparent les versions de part et d'autre
du seul changement de PIB, sous Python 3.12.14 sur la même machine.

| Mesure médiane | Avant | Après | Variation |
|---|---:|---:|---:|
| Calcul complet à froid, trois processus et caches neufs par version | 39,081 s | 40,883 s | +4,6 % |
| Coût sur grille simulée, six paires alternées | 6,437 s | 6,336 s | −1,6 % |

À froid, les temps écoulés vont de 38,38 à 39,26 s puis de 39,27 à
41,30 s. Le second essai mesure le temps processeur sur un cœur après
une chauffe, de 6,26 à 7,44 s puis de 6,12 à 7,22 s. Les mesures à froid
sont peu nombreuses et les temps sur grille se recouvrent. On ne peut
pas conclure à un gain de vitesse.
