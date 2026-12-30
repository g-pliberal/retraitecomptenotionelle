# Que prévoit la grille quand les dépenses du COR servent uniquement à la validation ?

> Cette première expérience reste reproductible avec `--part-fixe`.
> Le [calcul de la réversion](2026-12-30-reversion-autonome.md) lui succède
> puis [les dates d’effet et les ex-conjoints](2026-12-30-reversion-differee.md)
> complètent le calcul par défaut.

**L’écart absolu moyen passe de 0,0861 à 0,7075 point de PIB sur 2025–2070.**
La nouvelle projection autonome utilise les cotisants par secteur et le chômage
pour pondérer les carrières. Elle dépasse le COR de **0,630 point en 2038**,
de **0,681 en 2040** et de **1,466 en 2070**. L’ancien écart mesurait un
accord en partie imposé par la pondération des pensions.

En 2070, le calage sur les actifs explique **+0,0107 point** sur les
**+1,3342 point** qui séparent les deux calculs. La principale hypothèse
à réexaminer est la réversion. Maintenir sa part de 2024 ajoute **0,8151
point**, à droits directs identiques, par rapport à la projection du COR
utilisée précédemment.

![Écarts au COR par année et décomposition du changement de méthode en 2070](../../mesures/197/2026-12-30-calage-activite.svg)

[46 comptes annuels et effets](../../mesures/197/2026-12-30-calage-activite.csv) ·
[Origine des marges](2026-12-30-marges-activite.md) ·
[21 197 transitions](../../mesures/197/2026-12-30-transitions-activite.csv) ·
[Audit de TRAJECTOiRE](2026-12-30-audit-trajectoire.md)

## Quelles séries compare-t-on ?

La [commande de projection](../../../scripts/projection_activite.py) produit
avec `--part-fixe` les 46 comptes à législation actuelle, sans comparaison. Elle utilise
les 529 dossiers de la grille nationale, les 19 profils, les mêmes pyramides,
les mêmes règles de droit, les calendriers de liquidation et le même PIB.
La commande avec `--part-fixe --valider` calcule ensuite les témoins et les écarts.
La page Coût et ses six scénarios restent inchangés.

Le témoin est le **comparatif propre du modèle** sur le champ du COR,
`cout.avenir.parts_pib_champ_cor` dans le [bilan publié](../../../data/derive/agregats.json).
On le recalcule et on vérifie chacun des 46 résultats à 10⁻¹⁰ point près.
Prendre la dépense du scénario 1 de la page Coût donnerait par construction
un écart nul. L’écart signé ci-dessous est la part du modèle moins celle du COR.

| Année | COR, % du PIB | Témoin, % du PIB | Autonome, % du PIB | Écart du témoin, points | Écart autonome, points |
|---|---:|---:|---:|---:|---:|
| 2025 | 14,1164 | 14,1134 | 14,1340 | −0,0030 | +0,0176 |
| 2030 | 14,0744 | 14,1177 | 14,3103 | +0,0433 | +0,2359 |
| 2038 | 14,0372 | 14,3170 | 14,6670 | +0,2798 | +0,6298 |
| 2039 | 14,0427 | 14,3305 | 14,7049 | +0,2878 | +0,6622 |
| 2040 | 14,0439 | 14,3205 | 14,7250 | +0,2766 | +0,6811 |
| 2050 | 14,3652 | 14,3498 | 15,0762 | −0,0154 | +0,7110 |
| 2070 | 15,3000 | 15,4314 | 16,7656 | +0,1314 | +1,4656 |

Le maximum absolu se déplace de 2039 à 2070. Les 46 années ont le même
poids dans la moyenne. Celle-ci donne une mesure de distance à la référence
du COR. Les années projetées ne permettent pas de mesurer une erreur de
prévision contre des dépenses effectivement constatées.

## Décomposer l’écart

Chaque ligne change une hypothèse du calcul précédent. Les chiffres sont
en points de PIB. L’ordre compte, notamment pour le RCI, dont la correction
est conditionnée par le calage sur les six groupes.

| Changement successif | 2038 | 2040 | 2070 |
|---|---:|---:|---:|
| Garder la part de réversion de 2024 | +0,109054 | +0,137225 | +0,815117 |
| Retirer la cible de bénéficiaires RCI et le réalignement associé | +0,100418 | +0,111257 | +0,271484 |
| Retirer les six parts de dépenses, raccord initial compris | +0,167542 | +0,184256 | +0,324656 |
| Fixer les poids de départ des retraités à ceux de 2024 | −0,026121 | −0,027194 | −0,087751 |
| Introduire les cotisants par secteur à chômage constant | −0,000924 | −0,001011 | +0,010981 |
| Faire évoluer le chômage à emploi donné | ≈ 0 | +0,000003 | −0,000312 |
| **Variation totale** | **+0,349970** | **+0,404537** | **+1,334175** |

Le retrait de la cible du RCI retire aussi la correction finale des
parts servies après réalignement des survies. Cet effet ne mesure donc
pas une erreur de pension imputable aux seuls artisans. Le gel des
poids des retraités inclut les poids utilisés pour distribuer les choix
de départ et calculer la durée moyenne des profils. La population INSEE
et les survivants évoluent dans tous les cas.

À pondération de départ autonome mais sans modification des expositions
de 2024, l’écart absolu moyen vaut **0,7039 point**. Il atteint **0,7075**
après le calage sur les actifs. En 2038, ce dernier réduit l’écart de
0,0009 point. Avec cette grille, la recomposition sectorielle des carrières
explique très peu de la hausse autour de 2038.

## Ce que reprend le calcul

La [révision publique de TRAJECTOiRE](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsImputations.R#L2089-L2124)
repondère les transitions admissibles en conservant la somme par origine.
Le [solveur Python](../../../scripts/calage_activite.py) applique la même loi.
Pour une origine i et une destination j, la probabilité ajustée est
`q(i,j) = p(i,j) × m(j) / Σₖ p(i,k) × m(k)`. Les multiplicateurs sont
communs aux origines. Les cibles sont atteintes lorsque chaque somme
`Σᵢ effectif(i) × q(i,j)` retrouve le nombre de cotisants ou de chômeurs
attendu. Le total des emplois est déjà imposé par les dix secteurs.

- Les [marges annuelles](2026-12-30-marges-activite.md) combinent les poids des
  caisses du COR de juin 2024 et les hypothèses macroéconomiques de juin 2026.
  Le classeur 2026 de TRAJECTOiRE est un pointeur Git LFS dans le miroir.
  Une personne en emploi appartient ici à un seul secteur. La normalisation
  évite de compter les affiliations multiples comme autant de personnes.
- L’origine est une classe d’âge, de 22 à 62 ans, la dernière ouverte.
  Le [profil EIC des validations de 2020 et 2021](../../../data/reference/macro/durees_validees_actifs.csv)
  donne la clé de répartition des actifs entre âges. Les trimestres cotisés
  et de chômage, avec le même poids pour chaque sexe, donnent une distribution
  initiale. Ces trimestres ne mesurent pas le chômage BIT. L’ajustement impose
  le nombre de chômeurs déduit de l’emploi et du taux BIT.
- En 2024, la part d’emploi à chaque âge se répartit entre les secteurs
  accessibles selon les affiliations et les âges d’entrée des profils.
  Ensuite, chaque génération reporte le rapport de ses probabilités de
  l’année précédente à celles de 2024 au même âge. Ce rapport multiplie
  le profil de référence de l’âge atteint. Les nouvelles entrées partent
  de la référence. Les fermetures de la SNCF et des IEG excluent les
  nouveaux affiliés. La classe ouverte porte le reliquat de ces caisses.
- Le calcul procède par ajustements proportionnels alternés. Une cible
  nulle impose une colonne nulle. Un total incompatible, une marge hors
  du support ou l’absence de convergence des contraintes jointes arrête
  le calcul. **Aucune marge écartée** sur les 517 cibles de 2024 à 2070.
  Le résidu maximal vaut **7,66 × 10⁻⁷ personne au plus**. Sur les 46
  projections, il faut cinq à sept ajustements. La demi-somme des écarts
  absolus de flux mesure un déplacement minimal de 25 363 à 202 283
  équivalents-personnes par an. Ce sont des changements de poids.

Les données individuelles EIC et EIR ne sont pas dans le dépôt. Les cellules
ne distinguent donc ni l’état secondaire ni l’ancienneté, le sexe, le pays
de naissance ou l’âge du premier emploi comme dans les matrices de la DREES.
Le contrôle du solveur porte sur des entrées communes aux deux programmes.

## Comment l’activité intervient dans les pensions

Les probabilités modifient la composition de chaque génération de naissance.
Le poids d’un profil au départ vient des effectifs de retraités de 2024,
corrigés du nombre de personnes déjà parties suivant son calendrier.
Le profil de carrière du secteur sert à convertir une variation d’activité
en variation relative de ce poids.

1. Pour chaque génération et profil, on cumule les probabilités d’emploi
   dans son secteur de 22 à 54 ans au plus, en s’arrêtant avant la première
   ouverture possible du profil. La borne reprend la séparation des
   transitions de la DREES [avant les premiers départs](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsImputations.R#L4935-L4950).
   Les autres âges servent à répartir les marges nationales.
2. Chaque année achevée après 2024 remplace la probabilité de référence du
   même âge. Le rapport du cumul ainsi obtenu au cumul de 2024 multiplie
   le poids initial. Le passé et les années encore inconnues restent à
   la référence. La dépense de l’année t utilise les transitions jusqu’à t−1.
3. On conserve le poids déjà attribué aux profils sortis avant mortalité,
   puis on répartit le reliquat entre les autres. La survie relative
   redistribue les survivants dans la génération sans modifier son effectif.
   Les montants sont ceux des mois effectivement dus.

Cette conversion en poids de carrière est une hypothèse de notre grille.
Une variation proportionnelle de tous les effectifs d’activité à composition
et chômage inchangés ne modifie pas ces poids. La démographie et le PIB
restent communs aux essais. Le chômage agit sur les expositions sectorielles.
Il ne réécrit ni les salaires, ni les trimestres assimilés, ni les points des
profils. Son faible effet isolé ne permet donc pas de conclure que les
interruptions ont peu d’effet sur les pensions individuelles.

## Vérifier l’indépendance

Le dernier montant de retraite utilisé pour le raccord est celui du COR
en 2024, soit **13,864 % du PIB**. Pour chaque année, le rapport des masses
de droits directs en euros constants est converti en euros courants par le
coefficient de prix depuis 2024. En 2025, le minimum vieillesse de 2024
(4 941,15 M€) évolue de 300 M€ selon les transferts observés du FSV.
On reconduit ensuite sa part selon la [convention de périmètre](2026-12-29-le-perimetre-des-depenses.md).
Le PIB courant de 2025 est observé. Il évolue ensuite avec les mêmes
hypothèses de volume, d’emploi et de prix que le comparatif.

Deux dépendances indirectes comptent particulièrement. L’ancien calage
utilisait déjà les six groupes de 2025 pour ventiler 2024. Il projetait
aussi la part des réversions de 10,3978 % en 2024 à 5,6638 % en 2070.
Le nouveau calcul part directement des effectifs de 2024 et garde la part de
réversion constante. Un modèle autonome de réversion devra faire évoluer les
droits dérivés à partir des situations familiales et des droits propres.

Le [test de suppression](../../../scripts/tester_independance_activite.py)
refait deux calculs sans cache, dans des processus distincts. Dans la copie
temporaire, il retire les agrégats publiés et **5 614 lignes** des comptes
du COR, de leurs variantes, des six groupes, des comptes des régimes et des
complémentaires, des parts de réversion, des retraités projetés et des
séries de croissance hors PIB. Il vérifie le paquet transmis à Node pour les
droits et interdit la lecture des tables originales correspondantes.
**Les 46 prévisions sont strictement identiques, tous champs compris.**
L’indépendance concerne les dépenses et les effectifs futurs de retraités.
Les hypothèses d’activité, de durée d’assurance et de PIB du COR restent utilisées.

## Rejeux et preuves

- Le [rejeu R](../../../scripts/confronter_calage_activite.R) extrait directement
  `resoudreCalageMultiplicatif` de la révision Git épinglée. Les 47 lois sont
  recalées par le solveur de TRAJECTOiRE avec la même matrice de départ,
  en retirant les colonnes nulles et la contrainte redondante de la CNAV.
  Sur les 21 197 probabilités, la plus grande différence avec Python vaut
  **2,21 × 10⁻¹²**. Le résidu maximal de R est de 1,28 × 10⁻⁶ personne au plus.
- [Catala](../../../catala/representativite/calage_activite.catala_fr)
  recalcule les 517 cibles, les probabilités et les flux sur 1 927 lignes
  d’origine ainsi que les 46 ratios de dépense, les écarts et les effets
  à partir des masses exportées. Le [vérificateur](../../../scripts/verifier_calage_activite.py)
  confronte les sommes des colonnes à leurs marges à 0,001 personne près.
- Z3 écarte les contre-exemples à dix propriétés algébriques sous leurs
  conditions de validité. Elles couvrent l’emploi et le chômage, la
  normalisation, les zéros, l’échelle et la composition des multiplicateurs,
  les poids des cohortes avant et après survie, le minimum vieillesse,
  l’unité de service et la décomposition de l’écart à référence commune.
  Ces preuves ne portent pas sur la représentativité des carrières.

## Performance

Trois passages après chauffe dans le même processus, en alternant l’ordre.
La préparation commune des dossiers, les droits individuels déjà calculés,
les variantes de décomposition, les vérifications et l’écriture des fichiers
sont hors chronomètre. Chaque passage reprend les poids, les comportements,
les durées, le service de 2024 à 2070 et le raccord au PIB. Le nouveau calcul
inclut la lecture des marges et la résolution des 47 matrices. Les résultats
de chaque passage doivent être identiques à ceux de la chauffe.

| Méthode | Temps écoulés, s | Médiane, s | Médiane processeur, s |
|---|---|---:|---:|
| Témoin publié | 11,6016 · 12,6097 · 13,2264 | 12,6097 | 12,6011 |
| Projection autonome | 2,8326 · 2,5558 · 2,1114 | 2,5558 | 2,5486 |

La durée médiane diminue de **79,7 %** sur ce périmètre, soit un facteur
**4,93**. La nouvelle méthode évite notamment de résoudre chaque année les
contraintes de parts des régimes et de bénéficiaires déjà liquidés. Ce gain
ne s’applique ni à la génération à froid de toutes les carrières ni à
l’exécution nationale de TRAJECTOiRE.

## Reproduire les résultats

Depuis la racine du dépôt avec l’environnement Python du projet, Node,
Catala et le module Python Z3. Mesures sous Python 3.12.14, Node 24.22.3,
Catala 1.2.0+git et Z3 5.5.0. Le contrôle complémentaire sous R 4.5.0
demande un dépôt Git local de TRAJECTOiRE contenant la révision
`ce13fe743f138388d6944589033bb7f3f99e8700`.

```sh
python scripts/projection_activite.py --part-fixe > /tmp/previsions.csv
python scripts/projection_activite.py --part-fixe --valider --chrono 3 \
    --transitions /tmp/transitions.csv > /tmp/comptes.csv
note=docs/mesures/197/2026-12-30
cmp /tmp/comptes.csv "${note}-calage-activite.csv"
cmp /tmp/transitions.csv "${note}-transitions-activite.csv"
catala typecheck --no-stdlib catala/representativite/calage_activite.catala_fr
python scripts/verifier_calage_activite.py
Rscript scripts/confronter_calage_activite.R "$DEPOT_TRAJECTOIRE"
python scripts/tester_independance_activite.py
python -m pytest -q tests/test_*activite.py tests/test_somme.py
```
