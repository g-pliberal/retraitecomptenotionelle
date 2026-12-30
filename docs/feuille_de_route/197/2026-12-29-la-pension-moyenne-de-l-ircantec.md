# La pension moyenne de l’Ircantec

Après la [correction des effectifs](2026-12-29-les-beneficiaires-de-l-ircantec.md),
la grille attribuait 164,15 € par mois en 2024 aux 2 108 941 retraités de
droit direct de l’Ircantec. La DREES observe 149,50 €. L’excès atteignait
9,80 % en 2024 et 47,35 % en 2005. Corriger le seul niveau de 2024
aurait laissé une grande partie de l’erreur des années anciennes.

L’[étape suivante sur l’Agirc-Arrco](2026-12-29-la-pension-moyenne-de-l-agirc-arrco.md)
sépare les droits directs de la dépense commune. Elle conserve tous les
effectifs et la pension de l’Ircantec décrits ici.

## D’où venait la surestimation

Les contractuels de la grille font toute leur carrière dans le public.
Avant la répartition des bénéficiaires entre les complémentaires, ils
pesaient en 2024 un quart des bénéficiaires de l’Ircantec et trois quarts
de sa masse. Leur pension mensuelle de 585,02 € dépasse de beaucoup les
68,84 € des titulaires passés par un contrat. Le mélange de ces deux
profils changeait avec les poids des autres caisses. En 2013, quand la
grille commence à suivre les bénéficiaires du RCI, sa pension Ircantec
tombait de 134,89 à 122,62 € tandis que l’enquête la voyait monter.

L’étape précédente conservait le rapport des pensions moyennes de
l’Ircantec et de l’Agirc-Arrco. Pour la grille nationale pondérée, on
estime désormais la pension de droit direct de l’Ircantec à partir des
points moyens des retraités. Leurs douze mensualités multipliées par
leur effectif donnent la masse de l’Ircantec. L’Agirc-Arrco reçoit le
reste de la dépense des deux complémentaires. Le modèle refuse une
pension qui épuiserait cette dépense.

## Deux enquêtes pour estimer les points, dix-neuf pour vérifier

La DREES publie dans l’enquête annuelle auprès des caisses de retraite
(feuille A-Cadrage, champ ddir, colonne m1) une pension brute mensuelle
de fin d’année, hors réversion et majoration pour trois enfants. On
utilise les deux extrémités de la série Ircantec de
`data/reference/regimes/pensions_moyennes.csv`. On divise douze mois de
pension par la valeur de service annuelle du point de la Caisse des dépôts
(`valeurs_point.csv` du même répertoire).

* En 2004, 73,90 € par mois à 0,40939 € par point représentent 2 166,15 points.
* En 2024, 149,50 € par mois à 0,54357 € par point représentent 3 300,40 points.

On interpole linéairement les points moyens entre ces deux années. On
valorise ensuite les points au barème de chaque année. Après 2024, le
nombre moyen de points reste constant. Le barème donne 0,55553 € en 2025
et 0,56053 € en 2026. Au-delà, le point conserve son pouvoir d’achat.
Cela suppose une composition stable des droits moyens des nouvelles
générations et des retraités qui sortent du stock. Cette hypothèse ne
permet pas de reconstituer les carrières ni les versements en capital.

Les montants ci-dessous sont en euros courants par mois avant l’ancrage
commun des dépenses. La grille annualise la pension de décembre et
convertit les montants aux prix moyens de l’année. Les deux dates de
calage reproduisent donc la DREES par construction. Pour les nouveaux
départs en cours d’année, douze fois la pension de décembre peut excéder
le versement effectif. La ventilation impute cette différence à
l’Agirc-Arrco. Les sommes réellement versées par la grille aux deux
caisses ensemble continuent de tenir compte des mois de départ.

| Année | Avant | Après | DREES | Écart après |
|---|---:|---:|---:|---:|
| 2004 | 108,27 € | 73,90 € | 73,90 € | 0 % |
| 2010 | 126,57 € | 93,87 € | 92,90 € | +1,05 % |
| 2012 | 134,89 € | 102,29 € | 102,70 € | −0,40 % |
| 2013 | 122,62 € | 105,86 € | 107,20 € | −1,25 % |
| 2018 | 127,59 € | 118,13 € | 121,80 € | −3,02 % |
| 2020 | 135,73 € | 124,25 € | 127,10 € | −2,24 % |
| 2023 | 153,04 € | 139,54 € | 140,50 € | −0,69 % |
| 2024 | 164,15 € | 149,50 € | 149,50 € | 0 % |

Sur les 19 années intermédiaires, de 2005 à 2023, la moyenne des écarts
relatifs absolus passe de **21,54 % à 1,79 %**. Sur les 21 années avec les
deux dates de calage, elle passe de 22,17 % à 1,62 %. La méthode a été
choisie après examen de l’historique. Le contrôle est rétrospectif.

## Comparaison au COR

La pension relative est la pension moyenne divisée par le salaire moyen.
Pour l’Ircantec, le [relevé du classeur du COR de juin 2024](../../archives/releve_des_autres_modeles/cor_caisses.yaml#L325)
donne 4,5 % en 2023 et 3,3 % en 2070, feuille IRCANTEC. Le relevé
archivé donne ces deux valeurs arrondies. Les dépenses totales du COR
incluent d’autres charges et ne sauraient remplacer la pension de droit
direct. La série 2026 de pension relative du dépôt ne distingue pas
l’Ircantec.

La grille utilise la trajectoire salariale de son scénario central
de 2026. La comparaison mêle donc deux millésimes. Avec 2023 à 100,
le COR de 2024 arrive à environ 73,33 en 2070. La grille
arrivait à 95,68 et arrive à 76,36. L’écart relatif entre ces indices
passe de **+30,47 % à +4,12 %**. Si les deux observations du COR sont
arrondies au dixième de point, l’écart final peut aller de +1,43 % à
+6,90 %. Ces deux chiffres du COR ne servent pas à régler les points.
En euros de 2023, la pension mensuelle simulée en 2070 passe de 202,24 €
à 147,15 €.

## Les contrats publics et les passages dans le privé

En 2024, la grille donne un poids de 1 170 709 personnes au cas type
contractuel public. Leur attribuer à toutes 585,02 € dépasserait déjà
la masse de l’Ircantec. Pour estimer combien représentent réellement
une carrière entière, on cherche le mélange des deux pensions simulées
qui donne 149,50 €. La part des carrières entières parmi les bénéficiaires
vaut (149,50 − 68,84) / (585,02 − 68,84). Avec les valeurs non arrondies,
cela donne 329 545 carrières entières équivalentes, soit **28 % du poids
du cas type contractuel** après arrondi au point de pourcentage.

Quand la DREES fournit un effectif Agirc-Arrco, à partir de 2018, on
réserve cette fraction des contractuels à l’Ircantec seule. Les autres
peuvent aussi avoir des droits dans le privé. Le cumul reste déduit
des deux effectifs et du nombre de personnes du groupe. Avant 2018,
faute d’effectif Agirc-Arrco unifié, on garde la convention antérieure.
En 2024, les deux caisses gardent leurs effectifs observés. La part
de l’Ircantec dans la dépense commune passe de 3,87 % à 3,53 %.
La pension moyenne Agirc-Arrco de la grille passe en contrepartie de
671,66 à 674,07 € par mois, au-dessus des 542 € du panorama de la DREES.

Cette fraction de 28 % est une hypothèse constante du modèle. La grille
ne connaît pas les affiliations croisées individuelles. La sensibilité à
cette hypothèse se lit sur les bénéficiaires de l’Agirc-Arrco et l’écart
de sa pension relative au COR de juin 2026, de 2025 à 2070.

| Part réservée | Bénéficiaires Agirc-Arrco en 2070 | Écart de trajectoire |
|---|---:|---:|
| 0 % | 20 342 609 | +15,61 % |
| 28 % | 20 098 626 | +17,01 % |
| 50 % | 19 906 924 | +18,14 % |
| 100 % | 19 471 239 | +20,78 % |

Avant les deux changements, cet écart était de +18,11 %. En 2070, les
effectifs de l’Agirc-Arrco restent 7,08 % sous le COR contre 9,98 % avant.
Les effectifs de l’Ircantec restent à +0,84 % du COR après 2024. Les
écarts de la pension relative tous régimes (+1,77 %) et de la masse
des pensions (+2,08 %) restent identiques. Les 81 années conservent
la dépense des deux complémentaires réunies, les effectifs et les
masses des autres caisses et les recettes. Aucun droit individuel ni
aucune cotisation ne change.

## Contrôles

Avec Catala dans le chemin et le complément Python `[z3]`, lancer
`python scripts/verifier_pension_ircantec.py`. Catala calcule les
mensualités en fractions exactes à partir des deux enquêtes et des
barèmes. La commande compare la grille à ces montants puis à leur
prolongement sur les prix, avec un seuil d’un demi-centime par mois.
Z3 vérifie les bornes des points et la conservation des masses.
`python scripts/verifier_effectifs_rci.py` vérifie le partage des
personnes et les deux séries de bénéficiaires. Les contrôles du
mélange des contrats et de l’écart au COR se trouvent dans
`tests/test_pension_ircantec.py`.

Après régénération, les 1 064 simulations et les 175 valeurs témoins
sont identiques à celles de l’étape précédente. Sur les 86 pages témoins,
seules les cinq variantes de la page Coût ont changé.

## Temps de calcul

Le point de départ inclut le calage des bénéficiaires de l’Ircantec.
Deux calculs répétés ont été simplifiés. Le régime qui paie les droits
après fusion est mémorisé pendant le calcul annuel. Pour les cohortes nées
tout au long de l’année, on calcule directement la somme des mois servis
aux douze mois de naissance. Pour les personnes nées en janvier, si le
départ remonte à n mois, cette somme est celle de n à n − 11, chaque
terme borné entre zéro et douze. Dès que n atteint 23, les douze
sous-groupes touchent leur année complète. Le test vérifie l’égalité
avec le décompte mois par mois.

Les mesures utilisent CPython 3.12.14 sur la même machine. Pour le
temps processeur, les deux versions de `cout.py` reçoivent les mêmes
carrières, poids de départ, population, comptes et assiette. On alterne
l’ordre sur un cœur fixe, avec un tour d’échauffement et six passages
chronométrés par version. Les deux premières opérations sont incluses
dans la troisième. À cache vide, on mesure le temps écoulé au premier
appel à `memoire.cout()`, simulation des carrières comprise. On repart
à chaque fois d’un processus neuf et d’un dossier temporaire vide pour
`memoire.DOSSIER`, trois fois par version.

| Opération | Médiane avant | Médiane après | Variation |
|---|---:|---:|---:|
| Masses et effectifs par caisse, 81 ans | 0,611 s | 0,563 s | −7,9 % |
| Pondération des 81 années | 0,861 s | 0,816 s | −5,1 % |
| Six scénarios avec carrières déjà simulées | 6,893 s | 6,666 s | −3,3 % |
| Calcul complet à cache vide | 42,14 s | 41,21 s | −2,2 % |

Les durées des six scénarios vont de 6,81 à 7,46 s avant et de 6,65 à
6,76 s après. À cache vide, les plages se recouvrent, de 39,91 à
43,04 s avant et de 40,33 à 41,42 s après. Ces trois mesures par
version ne suffisent pas à établir un gain durable sur le calcul complet.
La relecture du résultat prend environ 4 ms dans les deux versions.
Avant répartition des complémentaires, les 81 décomptes bruts par
régime donnent exactement les mêmes masses et effectifs.
