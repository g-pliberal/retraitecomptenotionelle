# Pourquoi la dépense de la grille part sous celle du COR

En 2025, la grille donne **13,750 % du PIB** et le COR **14,116 %**.
L'écart atteint 0,366 point de PIB. Si le rapport entre les deux champs
de dépense reste celui de 2024, on en explique **0,282 point**. Il reste
**0,084 point**, soit 2,51 milliards d'euros. Cette estimation conserve
la masse de pensions de la grille et sa croissance. Elle permet de lire
séparément la différence de niveau initial et la divergence des trajectoires.

Cette première estimation sert de référence au [calcul par mois de
pension](2026-12-29-les-mois-de-pension.md), qui distingue aussi le minimum
vieillesse à partir de 2025. Les contrôles de périmètre comparent désormais
les deux estimations.

## Ce que chaque source compte en 2024

La grille prend pour référence la répartition obligatoire reconstituée
par organisme dans les Comptes de la protection sociale (CPS) de la DREES.
Le COR consolide les comptes des régimes légalement obligatoires, FSV
compris et RAFP exclu. Il publie ses dépenses en part de PIB. Pour les
rapprocher des montants de la DREES, on applique cette part au PIB courant
de l'Insee, soit 2 935 236 M€ en 2024. Les montants obtenus pour le COR
dépendent donc de ce PIB et de la précision de la part publiée.

| Champ en 2024 | Millions d'euros courants | Part du PIB de l'Insee |
|---|---:|---:|
| Répartition obligatoire des CPS, ancrage de la grille | 398 759,700 | 13,5853 % |
| Pensions de retraite des régimes légalement obligatoires français (PRRO) | 395 338,730 | 13,4687 % |
| PRRO et minimum vieillesse | 400 279,880 | 13,6371 % |
| Dépenses du système de retraite selon le COR | 406 941,119 | 13,8640 % |

Le risque vieillesse-survie des CPS représente 426 665,3 M€. La grille
retient dix secteurs. Elle écarte la retraite supplémentaire
(15 731,4 M€), l'aide sociale locale (10 748,8 M€) et la solidarité de
l'État (1 425,3 M€). L'arrondi des secteurs explique le dixième de million
qui sépare cette soustraction de la somme des dix secteurs retenus.

Le panorama *Les retraités et les retraites* de la DREES, édition 2026,
fiche 10, graphique 1, permet de suivre le passage d'un champ à l'autre.
Dans la feuille `F10_Graphique1`, les 354 243,97 M€ de droits directs
(AL6) et les 41 094,76 M€ de droits dérivés (AL7) donnent les
395 338,73 M€ de pensions obligatoires (AL5). Le [témoin du classeur](../../../tests/temoins/drees_panorama_2026_solde.json)
conserve ces cellules sous `valeurs.10_graphique_1`. Le PIB du panorama,
2 919,9 Md€ (AL9), donnerait 13,5395 % (AL15). Employer le même PIB de
l'Insee partout évite de confondre une révision du dénominateur avec une
différence de pensions.

En partant des 398 759,700 M€ de la grille, le rapprochement se lit en
trois étapes.

1. **−3 420,970 M€** pour passer du regroupement par organisme des CPS au
   champ des PRRO. Ces deux façons de délimiter les pensions obligatoires
   donnent des totaux différents.
2. **+4 941,150 M€** de minimum vieillesse, isolé par la DREES hors des
   pensions du graphique. On l'ajoute aux PRRO après le changement de
   champ. Les transferts internes du FSV aux régimes financent des
   prestations déjà comptées.
3. **+6 661,239 M€** pour rejoindre le total du COR. Les sources utilisées
   ici ne ventilent pas ce solde. On ne peut donc pas l'attribuer aux seuls
   frais de gestion.

Ces trois termes donnent l'écart net de **8 181,419 M€**, soit 0,279 point
de PIB. Seul leur total intervient dans le rapprochement. Le minimum
vieillesse et le solde ne s'ajoutent à aucune pension individuelle.

Les autres séries proviennent de [`data/reference/macro`](../../../data/reference/macro).
Il s'agit de `depenses_retraite.csv` pour le risque vieillesse-survie,
de `depenses_retraite_regimes.csv` pour la somme des organismes
que `DepensesRetraite.repartition` retient, de
`prestations_non_contributives.csv` pour le minimum vieillesse, de
`comptes_retraite.csv` pour le poste `depenses` du rapport du COR de juin
2026 et de `pib_courant.csv` pour le PIB de l'Insee (série 011779992).

## Une hypothèse de proportionnalité à partir de 2024

La dernière année commune observée dans les deux séries est 2024.
On suppose que le rapport entre le total du COR et la répartition
obligatoire des CPS reste stable à partir de cette année. Le facteur
vaut **406 941,11904 / 398 759,7 ≈ 1,0205171662**. Il capte aussi les
différences de mesure entre les deux sources. L'écart en euros évolue
donc avec la masse de pensions. La grille ne fournit pas de projection
distincte de chaque poste du rapprochement.

Dans [`cout.py`](../../../src/retraite_notionnelle/cout.py),
`Avenir.facteur_perimetre_cor(comptes)` calcule le facteur et
`Avenir.parts_pib_champ_cor(comptes)` donne les parts de PIB estimées
sur ce champ pour les années projetées. La masse propre de la grille
(`base_modele`) est en millions d'euros constants. On la divise par le
PIB nominal de l'année remis aux mêmes prix, puis on multiplie cette part
par le facteur.

Le calcul du facteur laisse **2025 hors du calage de niveau**. Le COR
classe déjà 2025 parmi ses comptes observés, alors que la dernière
ventilation des CPS s'arrête en 2024. C'est donc la première année
projetée pour la grille. La [pondération des cas types](2026-12-26-chaque-annee-dans-le-modele.md)
emploie déjà les parts des six groupes de régimes publiées par le COR
pour 2025 et les années suivantes. Les poids de 2025 servent aussi au
raccord avec les groupes des CPS. La confrontation de la grille au COR
ne constitue donc pas une validation indépendante de sa structure.

En 2025, sur un PIB de 2 991 056 M€, les pensions de la grille représentent
411 278,106 M€. Le facteur relève le montant comparé de 8 438,261 M€,
à 419 716,367 M€. Le compte du COR donne 422 229,429 M€. Les 2 513,062 M€
restants correspondent à la différence de progression des dépenses en
euros courants depuis 2024. La grille progresse de 3,139 % et le compte
du COR de 3,757 %. L'écart peut tenir à l'évolution du champ comme à
celle des pensions simulées.

Dans la grille, la hausse de 12 518,406 M€ se décompose en appliquant
successivement les variations des prix (+3 760,304 M€), des effectifs
(+2 275,987 M€), de la masse réelle de droits directs par tête
(+6 845,647 M€) et de la part de réversion (−363,532 M€).
Ces contributions dépendent de l'ordre retenu. Les comptes du COR ne
permettent pas d'attribuer le solde de 2025 à l'un de ces facteurs.

## Les écarts de niveau et de croissance

Les parts sont en pourcentage du PIB et les écarts signés en points de PIB,
dans le sens grille moins COR. La colonne « champ estimé » applique le
même facteur à toutes les années.

| Année | Grille | Champ estimé | COR | Écart brut | Écart après rapprochement |
|---|---:|---:|---:|---:|---:|
| 2024 | 13,5853 | 13,8640 | 13,8640 | −0,2787 | 0,0000 |
| 2025 | 13,7503 | 14,0324 | 14,1164 | −0,3661 | −0,0840 |
| 2030 | 13,7098 | 13,9911 | 14,0744 | −0,3646 | −0,0833 |
| 2040 | 13,8292 | 14,1130 | 14,0439 | −0,2147 | +0,0691 |
| 2050 | 13,8805 | 14,1653 | 14,3652 | −0,4847 | −0,1999 |
| 2060 | 14,2795 | 14,5724 | 14,7366 | −0,4571 | −0,1642 |
| 2070 | 14,9590 | 15,2659 | 15,3000 | −0,3410 | −0,0341 |

Sur les **46 années de 2025 à 2070**, l'écart absolu moyen passe de
**0,4217 à 0,1455 point** de PIB. L'écart signé moyen passe de −0,4217
à −0,1345 point. Après rapprochement, la grille reste sous le COR
40 années sur 46. Le plus grand écart absolu atteint 0,2463 point en
2065. L'égalité en 2024 est imposée par le calcul et ne figure dans
aucune de ces moyennes.

Pour mesurer la croissance, on divise chaque série de parts de PIB par
sa valeur de 2025. Un facteur constant s'annule dans ce rapport. De 2025
à 2070, la part de la grille croît de **8,790 %**, celle du COR de
**8,385 %**. Le rapport des deux indices, diminué de un, reste donc à
**+0,374 %** en 2070. Sa valeur absolue moyenne reste de **0,637 %**.
Ces résultats sont ceux du [calcul du PIB réel](2026-12-29-le-pib-reel-et-les-parts-de-pib.md).
La jonction en 2025 sert à mesurer cette croissance relative
(`AvenirAnnuel.derive`). Prendre cette même année pour ajuster les niveaux
ferait disparaître l'écart initial par construction.

## Le rapport d'une année permet-il d'anticiper celui de la suivante ?

Pour chaque année de 2003 à 2024, on calcule le facteur sur les seuls
comptes de l'année précédente. On l'applique à la répartition des CPS
observée l'année testée, puis on compare le résultat au compte du COR
de cette même année. Le premier calcul utilise 2002 pour estimer 2003,
le dernier 2023 pour estimer 2024.

Sur ces **22 essais hors échantillon**, l'écart absolu diminue chaque
année. Sa moyenne passe de **0,3192 à 0,0534 point** de PIB et l'écart
signé moyen de −0,3192 à +0,0186 point. Le plus grand écart absolu après
rapprochement est de 0,1904 point en 2006. Le calcul utilise les séries
révisées disponibles aujourd'hui. Ce contrôle teste le report du rapport
sur un an, à dépenses des CPS connues. Il ne valide ni une
stabilité jusqu'en 2070 ni la capacité de la grille à prévoir les pensions.

## Ce que le rapprochement laisse intact

La comparaison conserve l'ancrage sur les CPS de 2024, les poids et les
pensions de la grille, la reconstitution du passé et les deux lectures de
la page Coût. La base du bilan projeté reste la dépense publiée par le
COR. La réversion figure déjà dans l'ancrage et le modèle tient compte
de l'évolution de sa part chaque année. La dépense des complémentaires
est déjà répartie entre les caisses. Ajouter une nouvelle fois ces montants
ou la garantie vieillesse fausserait la comparaison.

## Mesure du temps de calcul

Les 81 lignes annuelles de 1990 à 2070, les soldes et les dettes des deux
lectures ont été comparés avant et après correction. Ils sont identiques.
Le rapprochement s'effectue à la production des agrégats, une fois la
simulation terminée. Le navigateur lit directement les 46 parts de PIB.

Sur la même machine, sous Python 3.12.14, la médiane de trois calculs
complets à froid de `memoire.cout()`, dans des processus distincts avec
cache vide, passe de **38,75 à 39,25 s** (+1,3 %). Les intervalles se
recouvrent, de 38,02 à 39,76 s puis de 37,33 à 39,30 s. La variation
de temps du calcul principal ne permet pas de conclure à un effet mesurable
du changement de périmètre.

Pour isoler le travail ajouté, on chronomètre sur les mêmes données en
mémoire deux extractions des 46 années projetées. La première divise la
masse de chaque année par son PIB à prix constants. La seconde appelle
`avenir.parts_pib_champ_cor(comptes)`, calcul du facteur inclus.
La médiane passe de **11,6 à 27,7 µs** par série, soit **16,1 µs**
supplémentaires. La mesure utilise le temps processeur sur un cœur,
21 paires de 2 000 appels, ordre alterné après une paire de chauffe.

## Reproduire les contrôles

```sh
python scripts/diagnostic_perimetre.py
python scripts/verifier_perimetre.py
```

Le [diagnostic de périmètre](../../../scripts/diagnostic_perimetre.py)
reconstitue les montants de 2024 et les 22 essais historiques.
Le [second script](../../../scripts/verifier_perimetre.py) confronte
le calcul de la grille à [Catala](../../../catala/perimetre/depenses.catala_fr)
pour chaque année de 2025 à 2070. Z3 vérifie notamment l'unicité du facteur
positif et la conservation des rapports de croissance. La stabilité future
du rapport entre les deux champs reste une hypothèse.
