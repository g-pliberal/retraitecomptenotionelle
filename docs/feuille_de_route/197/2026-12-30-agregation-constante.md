# À population constante, le calcul par lots retrouve les six bilans

**Avec les mêmes 529 dossiers, l’écart de dépense et de solde entre le
calcul par lots et le calcul national est exactement nul pour chacun des
six systèmes de 2025 à 2070.** Avant correction, l’écart de dépense
atteignait 0,18211 point de PIB en 2069 pour le scénario 3.

La correction porte sur la grille utilisée pour les études de population.
La page Coût et les règles de liquidation restent inchangées. Sur la série
propre du système actuel, l’erreur absolue moyenne du calcul par lots au
COR passe de 0,09687 à 0,08607 point de PIB, soit **−11,15 %**.
Le calcul national de référence avait déjà cette dernière valeur.

![Écarts avant et après correction pour les six scénarios et comparaison annuelle au COR](../../mesures/197/2026-12-30-agregation-constante.svg)

[Résultats détaillés des 276 comptes](../../mesures/197/2026-12-30-agregation-constante.csv)
· [Audit initial de la population](2026-12-30-trajectoire-population.md)
· [Audit de TRAJECTOiRE](2026-12-30-audit-trajectoire.md)

## Ce qui faussait la comparaison

La grille détaillée crée une caisse fictive par variante pour distribuer
les effectifs entre les carrières. Dans le témoin, elle attribuait bien à
chaque profil ses parts des retraités et des cotisants. Mais elle transmettait
ces caisses fictives au calcul budgétaire même lorsque la population et les
parts étaient identiques à celles du calcul national.

La [projection nationale](../../../src/retraite_notionnelle/cout.py#L6344)
réserve à la grille complète le calage sur les bénéficiaires du RCI et la
ventilation des complémentaires. Pour la comparaison au COR, elle ajuste
aussi les durées et tient compte des choix de date de liquidation. Les
identifiants fictifs désactivaient ces traitements. En outre, la moyenne
des effectifs qui sert à diviser le poids d’une caisse ne remplace pas
l’effectif propre à chaque profil dans la contrainte du RCI.

La [préparation commune aux deux calculs par lots](../../../scripts/grille_large.py#L5081)
conserve désormais les affiliations réelles à l’agrégation lorsque les
carrières correspondent exactement et que les deux séries de parts
coïncident avec les parts normalisées par caisse. Elle rétablit l’ordre
national des profils. Elle transmet au moteur les dossiers effectivement
calculés par lots et les effectifs réels. La même règle s’applique au
[décompte des personnes](../../../scripts/grille_large.py#L5430).
Le poids de l’artisan dans la répartition des profils pour 2024 passe
ainsi de 5,436 % à 7,979 %. Ce poids sert au calcul des pensions, il ne
mesure pas directement la proportion des titulaires du RCI.

Sur les 551 couples formés par 19 profils et 29 générations centrales, les
529 dossiers retenus et les 22 refus sont identiques. Treize liquidations
précèdent la répartition et neuf dossiers n’ont aucun régime actif sur la
période. Le moteur recalcule entièrement les comptes à partir des lots.
La comparaison au bilan national intervient ensuite.

## Les six scénarios, année par année

Les niveaux et les soldes ci-dessous sont en pourcentage du PIB. Les deux
dernières colonnes donnent les plus grands écarts absolus **de dépense
entre les deux méthodes** sur 2025–2070, en points de PIB.

| Système | Dépense 2070 avant | Dépense 2070 après | Solde 2070 après | Maximum avant et année | Maximum après |
|---|---:|---:|---:|---:|---:|
| 1. Système actuel, compte affiché | 15,30000 | 15,30000 | −2,38950 | 0 | 0 |
| 2. Rétroactif, part salariale | 4,38215 | 4,55396 | +7,38692 | 0,17181 en 2070 | 0 |
| 3. Dès la bascule, part salariale | 6,99357 | 7,17559 | +4,76552 | 0,18211 en 2069 | 0 |
| 4. Rétroactif, part patronale incluse | 10,31033 | 10,41438 | +1,52651 | 0,10405 en 2070 | 0 |
| 5. Dès la bascule, part patronale incluse | 11,17819 | 11,26546 | +0,67565 | 0,08726 en 2070 | 0 |
| 6. Taux de 18 % et garantie vieillesse | 8,07167 | 8,16274 | +1,60328 | 0,09753 en 2055 | 0 |

L’[ancien test de la page](../../../tests/test_grille_large.py#L1856)
couvrait quatre indicateurs par scénario, dont la dépense à l’horizon.
Il retrouvait −0,182024 point en 2070 pour le scénario 3. Le nouveau contrôle
conserve ce seuil de 10⁻⁶ et exige en plus l’égalité stricte du bilan complet.
Il couvre les 66 exercices historiques, les 81 lignes de la trajectoire, les
poids de retraités et cotisants, les pensions par caisse, les personnes, les
mois servis, les soldes et les dettes avec leurs variantes.

## L’écart au COR du système actuel

Le scénario 1 du tableau principal reprend le compte du COR. Pour mesurer
l’erreur de projection, on compare la dépense calculée à partir des pensions,
ramenée au champ du COR par `parts_pib_champ_cor`. Un écart positif indique
une dépense supérieure à celle du COR. Les réformes des scénarios 2 à 6
sont des simulations du dépôt. Le COR ne fournit pas ici cinq projections
équivalentes auxquelles les comparer.

| Année | COR, % du PIB | Calcul corrigé, % du PIB | Écart avant, points | Écart après, points | Variation signée, points |
|---|---:|---:|---:|---:|---:|
| 2025 | 14,1164 | 14,1134 | +0,00376 | −0,00305 | −0,00680 |
| 2030 | 14,0744 | 14,1177 | +0,03228 | +0,04334 | +0,01106 |
| 2038 | 14,0372 | 14,3170 | +0,28833 | +0,27982 | −0,00851 |
| 2039 | 14,0427 | 14,3305 | +0,29457 | +0,28780 | −0,00676 |
| 2040 | 14,0439 | 14,3205 | +0,28137 | +0,27659 | −0,00478 |
| 2050 | 14,3652 | 14,3498 | +0,03316 | −0,01544 | −0,04860 |
| 2060 | 14,7366 | 14,7303 | +0,05340 | −0,00627 | −0,05967 |
| 2070 | 15,3000 | 15,4314 | +0,22783 | +0,13140 | −0,09643 |

La moyenne de la valeur absolue des 46 écarts annuels baisse de
**0,010804 point**. L’écart se réduit en valeur absolue pour 33 années.
En 2065, il passe en revanche de +0,00435 à −0,08224 point. Le maximum
reste en 2039. La correction élimine la divergence entre les méthodes.
Elle laisse à expliquer la forme de la courbe nationale et la dépendance
aux parts relatives des dépenses futures du COR identifiée dans l’audit.

Le CSV donne les PIB et dépenses du bilan en millions d’euros courants,
les soldes en fractions du PIB et les colonnes `*_pct_pib` en pourcentage
du PIB. Les valeurs du COR et du calcul propre au système actuel sont
répétées sur les six lignes de chaque année.

## Vérifications et limites

Le [programme Catala](../../../catala/representativite/agregation_constante.catala_fr)
reconstitue les effectifs bruts de retraités et de cotisants attribués aux
19 profils pour chaque année, soit 874 couples. Il calcule ensuite les parts
de PIB et les écarts des 276 comptes à partir du CSV. Les différences avec
le calcul national doivent valoir exactement zéro en arithmétique rationnelle.
Les arrondis des sources distinctes sont contrôlés séparément. La série
propre est rapprochée du bilan publié, du COR et du témoin antérieur de
l’audit. Pour les deux systèmes prospectifs absents du détail publié, le
contrôle repose sur la série complète du calcul national.

Le [vérificateur Z3](../../../scripts/verifier_agregation_constante.py)
écarte les contre-exemples à cinq propriétés sous leurs hypothèses de
domaine. Elles portent sur le partage d’un effectif, la restitution des
têtes d’une caisse, le diviseur équivalent d’un profil relevant de plusieurs
caisses, la conservation de la masse lorsque l’on fractionne un profil à
droits identiques, et l’effet d’une variation de dépense à PIB commun.
Les [tests de contrôle](../../../tests/test_verifier_agregation_constante.py)
détectent entre autres un solde modifié de 10⁻¹⁴ du PIB sur le seul scénario 5
en 2042.

L’équivalence est établie à population constante. Un changement de
carrière, de parts de cotisants ou de retraités, une grille partielle ou
une modulation par génération maintiennent le calcul propre aux variantes.
Les profils de mêmes codes en double sont refusés. L’intégration des
coefficients de génération dans le budget des 20 711 variantes reste à
faire avant une comparaison nationale sur cette population.

## Temps de calcul

Le [script de mesure](../../../scripts/mesurer_agregation_constante.py)
exécute trois fois chaque agrégation avec les mêmes dossiers en cache
et inverse l’ordre au deuxième passage. Le chronomètre inclut la relecture
des lots, les deux pondérations, les calages, le service et les bilans.
La constitution initiale des dossiers, le bilan national de contrôle, le
contrôle des résultats et l’écriture du CSV sont hors mesure. Le temps
processeur porte sur le processus Python seul. La machine partagée
effectuait aussi des vérifications pendant ces mesures.

| Secondes | Passage 1 | Passage 2 | Passage 3 | Médiane |
|---|---:|---:|---:|---:|
| Écoulées avant | 36,375 | 54,562 | 54,049 | 54,049 |
| Écoulées après | 60,882 | 63,257 | 68,626 | 63,257 |
| Processeur Python avant | 33,576 | 49,013 | 46,700 | 46,700 |
| Processeur Python après | 56,646 | 50,062 | 65,225 | 56,646 |

L’agrégation corrigée prend **9,208 secondes de plus en médiane (+17,0 %)**.
Le temps processeur Python augmente de 21,3 %. Les trois passages corrigés
retrouvent tous les mêmes résultats. La dispersion des mesures limite
la précision du surcoût. Le calcul par lots réexécute désormais les
traitements nationaux dont il se dispensait. Ces durées mesurent cette
étape pour les 19 profils. Le temps de lecture de la page précalculée
et le coût de la population élargie sont hors mesure.

## Reproduire

Depuis la racine du dépôt avec l’environnement Python du projet, Node,
Catala et le module Python Z3. Le calcul des dossiers manquants à la
première exécution précède les mesures. Les commandes de l’audit
[avant correction](../../../scripts/audit_population_trajectoire.py)
restent disponibles avec `--temoin-avant`. L’option `--temoin` emploie
l’agrégation corrigée.

```sh
note=docs/mesures/197/2026-12-30
python scripts/audit_population_trajectoire.py --temoin-avant > /tmp/avant.json
cmp /tmp/avant.json "${note}-trajectoire-population.json"
python scripts/mesurer_agregation_constante.py --tours 3 > /tmp/agregation.csv
cmp /tmp/agregation.csv "${note}-agregation-constante.csv"
catala typecheck --no-stdlib catala/representativite/agregation_constante.catala_fr
python scripts/verifier_agregation_constante.py /tmp/agregation.csv
python -m pytest -q tests/test_verifier_agregation_constante.py tests/test_audit_population_trajectoire.py
python -m pytest -q tests/test_grille_large.py -k 'la_grille_du_depot or la_population_constante or la_grille_modifiee or la_distribution_compte_les_tetes'
```
