# Les générations et la croissance des dépenses de retraite

La grille associait la pension de chaque génération à l'effectif de celle
née un an plus tôt. Le suivi de la même génération pendant l'année réduit
l'écart au COR de **0,140 point de PIB en 2040** et de **0,179 point en 2070**.
La comparaison reprend le [calcul des mois dus et du minimum vieillesse](2026-12-29-les-mois-de-pension.md).
Le calendrier des départs, les pensions individuelles, la réversion, le PIB
et le périmètre restent les mêmes dans les deux calculs.

## Pourquoi la grille surestimait la croissance

La [pyramide de l'Insee](../../../data/reference/macro/population_par_age.csv)
donne les âges révolus au 1er janvier. Les cas types donnent l'âge atteint
dans l'année. Ainsi, les personnes nées en 1946 atteignent 79 ans en 2025.
La grille leur attribuait les **461 740** personnes de 79 ans au 1er janvier
2025, nées en 1945. Le saut des naissances de l'après-guerre rend l'erreur
particulièrement visible. La projection de l'Insee compte **622 803** personnes
de 78 ans au début de 2025 et **605 982** de 79 ans au début de 2026.

Pour l'âge atteint *a* et l'année *t*, on lit donc *P(a − 1, t)* et
*P(a, t + 1)*. Ce sont aussi les deux relevés du
[calcul des arrivées tardives](../../../scripts/fetch/insee_projections_population.py).
Le second donne le stock de clôture. La moyenne des deux approche l'effectif
exposé aux versements. On lui applique une seule fois les mois dus. Par
exemple, un départ en novembre compte pour deux mensualités et une personne
au 31 décembre si elle est encore en vie. Les poids par groupe et le nombre
de bénéficiaires du RCI sont recalculés en distinguant ces deux usages.

**La correction relève davantage le niveau de départ.** Avant le raccord aux
comptes, la masse simulée augmente de 3,32 % en 2024 et de 3,33 % en 2025,
contre 2,31 % en 2040 et 2,13 % en 2070. La grille sous-évaluait donc plus
fortement la masse initiale. Comme les comptes fixent le niveau de 2024,
cette différence gonflait la croissance projetée. Changer les seules années
futures aurait donné le mauvais sens à la correction.

## Jusqu'où va la pyramide

L'Insee projette la population jusqu'au 1er janvier 2070. Pour estimer la
clôture de 2070, on prolonge d'un an la tendance des deux derniers rapports
de passage au même âge. Chaque rapport divise le stock d'arrivée par le
stock de départ d'une même génération. On applique le double du rapport le
plus récent moins le précédent au stock du 1er janvier 2070. Les migrations
peuvent porter un rapport au-dessus de un. Si un dénominateur ou le rapport
prolongé est nul ou négatif, on utilise la probabilité de survie à un an.

On a masqué successivement les 40 clôtures de 2030 à 2069 pour comparer les
méthodes. On additionne les écarts absolus par âge atteint, de 49 à 104 ans,
puis on prend la moyenne annuelle. La survie seule donne 48 871 personnes
d'écart, le dernier rapport maintenu constant 7 125, et le prolongement de
la tendance **1 143**. Ce test mesure la continuité avec la projection de
l'Insee. Ces années restent des projections.

La série commence à 48 ans. Pour cet âge, on utilise la clôture aux deux
dates. En 2070 seulement, à 48 ans, les deux relevés manquent. On reprend
alors l'effectif de 48 ans au 1er janvier 2070, né un an plus tôt.

## Dépenses comparables au COR de juin 2026

Les dépenses sont exprimées en pourcentage du PIB.
Les deux dernières donnent le modèle moins le COR en points de PIB.

| Année | Avant | Après | COR | Écart avant | Écart après |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2025 | 14,1074 | 14,1087 | 14,1164 | −0,0090 | −0,0077 |
| 2030 | 14,0751 | 14,0504 | 14,0744 | +0,0007 | −0,0240 |
| 2040 | 14,4024 | 14,2621 | 14,0439 | +0,3585 | +0,2182 |
| 2050 | 14,4565 | 14,3113 | 14,3652 | +0,0913 | −0,0539 |
| 2060 | 14,8732 | 14,7019 | 14,7366 | +0,1366 | −0,0347 |
| 2070 | 15,5815 | 15,4028 | 15,3000 | +0,2815 | +0,1028 |

Sur 2025–2070, l'écart absolu moyen passe de **0,1417 à 0,0789 point**
(−44,3 %) et le biais moyen de +0,1281 à +0,0088 point. Ce dernier chiffre
masque des écarts de sens opposés. La grille passe sous le COR 30 années sur
46. L'écart absolu s'aggrave notamment en 2030. Le plus grand écart restant
atteint +0,238 point en 2038. La [décomposition de ce pic](2026-12-29-le-pic-de-2038.md)
sépare les effectifs, la pension moyenne relative et les autres facteurs.

Pour mesurer la croissance réelle, on multiplie chaque part par le même
PIB en euros constants et on rapporte la dépense obtenue à celle de 2025
dans chaque série. La colonne COR se déduit de ses parts de PIB.

| Hausse cumulée depuis 2025 | Avant | Après | COR |
| --- | ---: | ---: | ---: |
| Dépenses en euros constants en 2040 | +19,68 % | +18,50 % | +16,63 % |
| Dépenses en euros constants en 2070 | +43,68 % | +42,02 % | +40,99 % |
| Part du PIB en 2040 | +2,09 % | +1,09 % | −0,51 % |
| Part du PIB en 2070 | +10,45 % | +9,17 % | +8,38 % |

Le changement de génération explique une partie de la surestimation. En
2040 le modèle prévoit encore une hausse de la part depuis 2025 quand le
COR prévoit une légère baisse. Répartir les naissances sur les douze mois
avec le calendrier prévu pour cette variante donne encore +0,223 point
d'écart en 2040 et +0,114 en 2070. On conserve les naissances en janvier.

Pour les dix secteurs des comptes de la protection sociale, la même correction
ramène l'écart absolu moyen de 0,261 à 0,218 point de PIB sur 1990–2024,
et de 0,211 à 0,162 point sur 2000–2024. C'est une reconstitution avec les
structures par groupe connues. En projection, les poids des groupes utilisent
toujours des données du COR, mais aucune dépense totale du COR après 2024
ne sert à régler le niveau de la grille.

## Vérifications et temps de calcul

Avec Catala dans le chemin et le complément Python `z3` installé, lancer
depuis la racine du dépôt les deux commandes suivantes.

```sh
python scripts/diagnostic_perimetre.py
python scripts/verifier_perimetre.py
```

La première compare les trois estimations des clôtures masquées. La seconde
rejoue l'ancienne lecture de la pyramide avec la même grille. Elle confronte
[Catala](../../../catala/perimetre/depenses.catala_fr) et le moteur sur
4 617 couples âge-année, les 36 cas de départ et les 46 parts de PIB. Z3
vérifie notamment l'identité des générations aux deux dates, les conventions
aux bornes, l'encadrement de la moyenne et l'application unique du raccord.

Le calcul complet de `memoire.cout()` suivi des 46 parts de PIB prend
**42,12 s contre 42,23 s** en médiane sur trois processus à mémoire de calcul
vide par version. Les plages se recouvrent (40,86 à 42,23 s après, 41,57 à
43,61 s avant). La lecture des 46 parts sur les résultats déjà calculés
prend 68,90 µs contre 68,83 µs de temps processeur, en médiane sur 21 paires
de 2 000 appels alternés.

Avec les mêmes carrières déjà simulées, six paires alternées après
échauffement donnent 13,29 s avant et 12,08 s après pour le temps processeur
Python de l'agrégation et du calcul des parts. Cette mesure réalisée pendant
la régénération du site varie fortement (8,36 à 15,02 s avant et 7,82 à
16,25 s après). Les mesures ne permettent pas de conclure à un gain de vitesse.

La correction porte sur la trajectoire propre comparable au COR. Les
81 lignes annuelles du bilan, les soldes et les dettes des six systèmes
restent identiques. La page Coût continue d'utiliser le compte officiel
pour le système actuel.
