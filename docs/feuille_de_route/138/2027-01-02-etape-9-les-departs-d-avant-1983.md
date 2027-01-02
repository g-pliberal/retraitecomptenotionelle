# Étape 9, suite : les départs d'avant avril 1983, à l'âge où la pension est entière

**Le défaut.** Un cas type de la page Coût part au premier âge où sa pension est
entière. Le modèle tenait la durée d'assurance pour suffisante avant le 1er avril
1983, et faisait partir à 60 ans, sur une demi-pension, les salariés nés de 1896 à
1923. `scripts/cycle_de_vie.py --bilan-vie` faisait de même pour la génération
1915.

**Le droit.**

| Qui | Quand sa pension est entière | Texte |
|---|---|---|
| Salarié du privé ou agricole | 65 ans ; dès 60 ans avec 150 trimestres depuis le 1er avril 1983 | décret n° 45-0179, art. 70 ; ordonnance n° 82-270, art. 8 et 9 |
| Salariée de 150 trimestres | 63 ans en 1978, 60 ans depuis 1979 | décret n° 45-0179, art. 70-2 |
| Artisan, commerçant | 65 ans pour ses droits d'avant 1973 ; 60 ans avec 150 trimestres depuis le 1er juillet 1984 | décret n° 73-937, art. 12-2 |
| Agent non titulaire de 150 trimestres | 63 ans, dès le 1er juillet 1982 | ordonnance n° 82-270, art. 9 |
| Libéral | 65 ans, quelle que soit sa durée, jusqu'en 2003 | décrets n° 49-456, puis n° 84-1112, art. 2 |
| Inapte | 60 ans | décret n° 45-0179, art. 70-1 |

**Ce qui est corrigé.** `ageTauxPleinDroit` (`ouvrir.js`) attend l'âge où la durée
suffit. Le salarié au salaire moyen né en 1920 part le 1er avril 1983, à 63 ans,
avec 23 093 € par an, en euros de 2026 ; il partait en février 1980, à 60 ans, avec
12 256 €, sa pension de base comptée à 25 % de son salaire de référence au lieu de
50 %. Né en 1918, il part à 65 ans. Depuis la génération 1924, rien ne change.

**Un second défaut, dans les mêmes cas.** De 1950 à 1959, l'agent des mairies ou des
hôpitaux parti à 60 ans passait au régime général, faute de quinze ans de services :
le modèle ne les compte que depuis 1945. Or ses décrets lui donnent à cet âge, en
fonctions, une pension « sans condition de durée de services » (n° 49-1416, art. 8,
2° ; n° 65-773, art. 71), comme à l'ouvrier de l'État présent le 1er décembre 1964
(n° 65-836, art. 36). Après dix ans de services, pour un départ en janvier 1970, sa
caisse lui sert deux fois et demie ce que lui donnaient le régime général et
l'Ircantec.

**Relu par un second Opus 5.6**, texte en main. Il a trouvé l'exception des agents non
titulaires, que le modèle déclarait ne pas porter : elle a sa fiche,
`taux_plein_agents_non_titulaires_de_1982`. Né en juin 1919, 150 trimestres, 40 000 F de
salaire moyen, une pension de juillet 1982 : 20 000 F par an au lieu de 16 000 F. Et un
trou d'un mois : l'agent de l'État ou des collectivités de soixante ans, sans quinze ans de
services, perdait sa pension s'il la prenait le 1er décembre 1964, jour où un texte
succède à l'autre. Deux autres relectures ont borné l'exception de 1982 à l'agent encore
en fonctions à son départ : ni l'ancien agent, ni l'élu local, que l'Ircantec n'exonère
plus non plus à ce titre (son article 16, 6° a).

**Ce qui bouge.** Aucun des 1 076 cas de contrôle des pensions. Sur la page Coût, de
1959 à 2024, en milliards d'euros de 2026 :

| Système | Avant | Après | Écart | 1975 | 1980 | 2000 |
|---|---|---|---|---|---|---|
| 2. Compte notionnel, part salariale | 2 512 | 2 457 | −2,2 % | −9,9 % | −9,7 % | −1,8 % |
| 3. Compte notionnel, les deux parts | 6 138 | 6 053 | −1,4 % | −6,2 % | −6,9 % | −1,2 % |
| 4. La proposition libérale | 7 784 | 7 699 | −1,1 % | −4,6 % | −5,2 % | −0,9 % |

La garantie vieillesse de la proposition passe de 3 150 à 3 037 milliards (−3,6 %).
Ces coûts se lisent en proportion des pensions du système actuel, que les départs
trop précoces diminuaient. Depuis 2013 et dans les projections, moins de 0,2 %
d'écart sur les trois systèmes.

**Confronté au COR.** L'âge moyen de départ des cas types, pesés comme sur la page
Coût, contre celui que le COR publie (rapport de juin 2026, figure 4.5) :

| Génération | COR | Avant | Après |
|---|---|---|---|
| 1906 | 64,2 ans | 61,4 | 63,4 |
| 1909 | 64,2 ans | 61,3 | 63,4 |
| 1912 | 63,0 ans | 61,2 | 63,3 |
| 1915 | 62,8 ans | 61,2 | 63,1 |
| 1918 | 62,2 ans | 61,2 | 62,9 |
| 1920 | 62,6 ans | 61,1 | 62,1 |
| 1922 | 62,3 ans | 60,7 | 61,0 |
| 1924 | 62,0 ans | 60,4 | 60,4 |

**La dépense observée, mieux refaite en 1990, moins bien ensuite.** La masse que les
cas types, calés sur 2024, donnent aux années passées, contre ce qui a été versé :

| | 1990 | 1996 | 2000 | 2004 | 2009 | 2020 |
|---|---|---|---|---|---|---|
| Avant | −9,3 % | +0,5 % | −0,6 % | −1,5 % | −5,5 % | +0,1 % |
| Après | +3,5 % | +8,3 % | +4,4 % | +1,6 % | −4,3 % | +0,1 % |

La demi-pension de ces générations cachait un excès : en 2004, la pension par tête du
modèle dépasse de 4,3 % celle de l'enquête de la DREES, contre 1,2 % avant. Cause non
trouvée ; une piste est que les cas types du privé ont une carrière complète, quand
ces générations en avaient souvent une plus courte. Dans `tests/test_cout.py`, le
cliquet de la masse descend de 6 à 4,5 %, celui de la pension par tête remonte de 2,5
à 4,5 %.

**Ce qui reste.** La cause de cet excès de 1990 à 2004. Une carrière de plusieurs régimes
en annuités part encore quand le premier est entier : né en 1915, fonctionnaire de vingt
à vingt-six ans puis salarié, on part à soixante ans, la pension du régime général au
taux de 25 %. Dans la grille, seul l'agent des IEG né avant 1901 est dans ce cas, pour
moins de 100 € par an. Les services des agents des collectivités d'avant 1945, que leurs
décrets comptent (n° 49-1416, art. 11 ; n° 65-773, art. 8) et que le modèle ignore :
né en 1900 et parti en 1960, l'agent a 60 trimestres au lieu d'une carrière entière.
Leurs pensions d'avant décembre 1964, où les services sédentaires ne comptaient que
pour les cinq sixièmes (n° 49-1416, art. 14), et que le modèle compte entiers. Le
droit des ouvriers de l'État de 1949 à 1964 (loi n° 49-1097), dont le texte n'est
pas trouvé. Le travailleur manuel, l'ancien combattant et la mère de trois enfants
ouvrière, qui partaient plus tôt avant 1983, n'ont pas de cas type.
