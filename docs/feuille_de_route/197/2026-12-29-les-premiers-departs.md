# Les premiers départs par génération et âge de liquidation

**Le nombre de premiers départs baisse de 2035 à 2041, alors que l’écart de
dépenses atteint son maximum en 2039.** La grille concentrait artificiellement
les naissances en janvier. Les répartir sur douze mois donne 842 664 premiers
départs en 2038, soit 654 de plus. L’écart de dépenses de 2038 diminue de
0,00685 point de PIB. Cette correction explique peu du pic.

Les séries examinées donnent l’âge moyen projeté par génération et les
départs observés par âge jusqu’en 2024. Elles ne donnent pas les effectifs
de premiers départs par âge en 2038. On peut donc tester la concentration
dans le temps et mesurer le biais d’âge, mais on ne peut pas chiffrer un
excédent de personnes par rapport à une cible officielle de 2038.

![Les départs baissent de 2035 à 2041, l’écart culmine en 2039 et la répartition des départs de 2038 change selon l’âge](../../mesures/197/2026-12-29-les-premiers-departs.svg)

[Flux annuels par âge et génération](../../mesures/197/2026-12-29-les-premiers-departs-flux.csv)
· [Dépenses des 46 années](../../mesures/197/2026-12-29-les-premiers-departs-cor.csv)
· [Diagnostic précédent sur les poids et la démographie](2026-12-29-les-poids-et-les-generations.md)
· [Étape suivante sur les choix autour du taux plein](2026-12-29-les-comportements.md)

## Qui part en 2038

Une personne compte au premier droit direct de montant positif, même si
plusieurs caisses ouvrent ses droits le même mois. Le tableau donne l’âge
atteint le 31 décembre. Un assuré né en décembre et parti en janvier après
son anniversaire de 62 ans atteint 63 ans à la fin de l’année du départ.

| Génération | Âge atteint | Avant | Après |
|---|---:|---:|---:|
| 1976 | 62 ans | 229 521 | 210 648 |
| 1975 | 63 ans | 0 | 19 517 |
| 1974 | 64 ans | 179 361 | 164 457 |
| 1973 | 65 ans | 135 401 | 139 119 |
| 1972 | 66 ans | 99 618 | 102 646 |
| 1971 | 67 ans | 160 648 | 155 878 |
| 1970 | 68 ans | 0 | 13 113 |
| **Tous âges, départs précoces compris** | | **842 010** | **842 664** |

Le décompte utilise les résidents au 31 décembre et les poids de l’année.
Les 842 864 de la note précédente servaient à isoler la démographie avec
les poids de 2035 et la population moyenne de l’exercice. À convention
constante, la variation de 2038 vaut +0,078 %. Sur 2035–2045, la moyenne
annuelle passe de 838 230 à 838 088. Les années 2036–2038 gardent une
avance de 28 325 départs par an sur 2039–2045, contre 27 747 auparavant.

### Ce que change le mois de naissance

La [grille du comparatif](../../../src/retraite_notionnelle/cout.py) reprend
les dates des droits calculées pour une naissance en janvier. Elle attribue
un douzième de chaque génération à chaque mois et décale chaque ouverture
d’autant. Pour une première ouverture au mois *m*, la fraction partie au
31 décembre vaut (13 − *m*) / 12. Le reste part l’année suivante. Pour
février, 11/12 des assurés partent dans l’année et touchent ensemble
(11 + 10 + … + 1) / 144, soit 66/144 d’une pension annuelle par assuré
de la cohorte. Le douzième restant part en janvier suivant.

Pour calculer le flux, on soustrait les fractions déjà parties de **la même
génération**, puis on applique la population, les poids et les survies de
l’année. Soustraire deux effectifs de retraités inclurait les décès et les
changements de composition. Pour la dépense, chaque caisse conserve sa date
relative et les mois dus sont appliqués à la population moyenne de l’exercice.

La répartition uniforme est une approximation. Elle conserve l’âge exact à
l’ouverture du cas de janvier, sans simuler douze carrières ni les effets des
seuils de trimestre propres à chaque date de naissance. Le modèle recalcule
les poids et les durées avec ce calendrier, sans utiliser le pic du COR
comme cible. Les droits individuels, les 81 lignes de la trajectoire de
référence, les soldes et les dettes restent identiques.

## Les âges de liquidation face au COR et à la DREES

### Le modèle fait partir les générations 1971 à 1976 trop tôt

Le [classeur du COR de juin 2026](https://www.cor-retraites.fr/sites/default/files/2026-06/Donn%C3%A9es_RA2026_P4_0.xlsx)
donne à la figure 4.5 l’âge moyen observé par la DREES jusqu’à la génération
1954 puis projeté avec TRAJECTOiRE. La comparaison utilise l’[extrait
archivé](../../../tests/temoins/cor_age_depart_generations_2026.json)
et les [65 générations publiées de 1930 à 2000](../../mesures/197/2026-12-29-les-premiers-departs-generations.csv),
sans interpoler les générations absentes.

| Génération | Grille après correction, ans | COR, ans | Grille moins COR, mois |
|---|---:|---:|---:|
| 1971 | 63,972 | 64,187 | −2,58 |
| 1972 | 63,980 | 64,222 | −2,90 |
| 1973 | 63,986 | 64,322 | −4,04 |
| 1974 | 63,994 | 64,417 | −5,08 |
| 1975 | 64,002 | 64,496 | −5,93 |
| 1976 | 64,010 | 64,511 | −6,02 |

Le COR réintègre les liquidants décédés avant 66 ans. La grille fixe la
composition des profils à 65 ans, sans ajouter de pondération par la
survie. Le classeur indique les résidents de France, le texte du rapport
inclut aussi l’étranger. La comparaison garde cette réserve de champ.
L’avance moyenne des six générations reste de **4,42 mois**, avant comme
après étalement. Seul le recalcul des poids modifie légèrement la moyenne.
L’avance atteint 5,91 mois pour les générations 1975 à 2000.

Le [panorama DREES 2026](https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse/panoramas-de-la-drees/261014-les-retraites-et-les-retraites-edition-2026)
donne aussi la [distribution des âges révolus de première liquidation pour
13 générations](../../mesures/197/2026-12-29-les-premiers-departs-classes.csv) dans la fiche 16,
graphique 5 et tableau 1. Pour les personnes nées en 1953, la grille donne
62,13 ans en moyenne contre 61,3 ans dans l’EIR 2020. Elle place 24,26 %
des départs à 61 ans contre 38 % et 42,27 % entre 63 et 65 ans contre 13 %.
Les neuf classes publiées totalisent 102 % après arrondis, conservés tels
quels. La comparaison pondère les survivants à 67 ans, âge de la génération
1953 en 2020. Pour les générations plus anciennes, ce choix ne reconstitue
qu’approximativement la sélection par les décès. Le biais change donc de
sens entre la génération 1953 et celles qui partent autour de 2038.

La figure 4.7 du COR permet de croiser directement [l’âge atteint et la
génération avant l’âge légal](../../mesures/197/2026-12-29-les-premiers-departs-anticipes.csv).
Sur les 109 parts cumulées publiées pour les générations 1942 à 1960,
l’erreur absolue moyenne passe de 4,97 à 5,30 points de pourcentage.
À 61 ans, la grille sous-estime systématiquement la part déjà partie
des générations 1955 à 1960. Pour celle de 1960, elle en compte 20,51 %
contre 26,07 % au COR. Retarder tous les départs aggraverait ce biais.

### Un report uniforme de l’entrée dans l’emploi va trop loin

La [médiane du premier trimestre cotisé](../../../data/reference/macro/premier_trimestre.csv)
de l’EIC 2017 concerne les affiliés avant 23 ans. Pour les cas du même
champ qui liquident au taux plein, on décale l’entrée selon la variation
de cette médiane depuis la génération 1960, par sexe. Le moteur individuel
recalcule ensuite les dates de départ.

À composition fixe de chaque génération à 65 ans, la génération 1974
passerait de 63,99 à 64,69 ans contre 64,42 ans au COR. Avec ces mêmes
poids, les départs de 2038 passeraient de 840 862 à 850 547 et ceux de
2039 de 832 816 à 725 022. Les poids sont fixes dans les deux colonnes de
cette expérience, d’où les différences avec les flux annuels du graphique.
Appliquer une médiane à tous les assurés concernés crée un creux en 2039.
Cette variante reste un test de sensibilité, hors calcul des dépenses.

### Les départs observés entre 2004 et 2024

La fiche 16, graphique 2, contient [441 taux de première liquidation](../../mesures/197/2026-12-29-les-premiers-departs-drees.csv).
Le dénominateur est la population résidente de **chaque âge** de 50 à 70 ans
au 31 décembre. Pour comparer les effectifs, on applique chaque taux à la
même pyramide de résidents de l’Insee que la grille, puis on additionne les
personnes. Les 683 862 de 2024 sont donc une estimation à champ commun.
Cette série ne couvre ni les autres âges ni les résidents à l’étranger.

| Erreur absolue moyenne face à la DREES | Avant | Après |
|---|---:|---:|
| Total annuel de 2004 à 2024, personnes | 91 462 | 61 376 |
| 441 taux par âge, points de pourcentage | 2,825 | 2,695 |
| Total annuel de 2017 à 2024, personnes | 68 572 | 38 748 |
| Taux par âge de 2017 à 2024, points de pourcentage | 2,119 | 2,328 |

En 2024, les départs passent de 672 134 à 650 041. À 62 ans, la grille
passe de 24,08 % à 17,89 % pour 24,52 % à la DREES. À 64 ans, elle passe
de 11,14 % à 14,78 % pour 5,53 %. L’amélioration des totaux sur l’ensemble
de la période ne s’étend donc pas à tous les âges ni à la dernière année.

Le [contrôle transversal de 2024](../../mesures/197/2026-12-29-les-premiers-departs-2024.csv)
distingue les nouveaux retraités de l’année (DREES, graphique 1) des personnes
déjà retraitées à la clôture (COR, figure 4.6). Il garde les poids de chaque
génération à 65 ans, ce qui explique les légères différences avec les flux
calculés aux poids annuels. La part déjà partie est de 37,27 % à 62 ans
contre 48,12 % au COR et de 97,82 % à 66 ans contre 86,69 %.

## Effet sur la dépense et le temps de calcul

Le flux de l’année augmente légèrement en 2038, mais la grille compte
19 224 940 bénéficiaires en fin d’année contre 19 301 290 auparavant.
Les mois dus représentent 19 185 181 années de pension contre 19 572 474.
Le décalage modifie aussi les pensions déjà ouvertes et le point de départ
de la projection. Avant raccord aux comptes, la masse des droits directs
passe de 506,77 à 496,03 milliards d’euros en 2038 et de 418,25 à 409,59
milliards en 2024. Le raccord de 2024 absorbe donc une grande partie de
la baisse brute.

Les écarts ci-dessous sont les dépenses comparables du modèle moins celles
du COR, en points de PIB. En 2038, la part du modèle passe de 14,34107 %
à 14,33422 % du PIB pour 14,03720 % au COR.

| Année | Écart avant | Écart après | Variation |
|---|---:|---:|---:|
| 2025 | +0,00820 | −0,01708 | −0,02528 |
| 2035 | +0,22384 | +0,19855 | −0,02530 |
| 2038 | +0,30387 | +0,29702 | −0,00685 |
| 2039 | +0,30090 | +0,30168 | +0,00079 |
| 2040 | +0,27619 | +0,28564 | +0,00945 |
| 2045 | +0,04885 | +0,05435 | +0,00550 |
| 2070 | +0,10012 | +0,11522 | +0,01511 |

En 2038, deux effets se compensent en partie. En gardant les anciens poids
annuels et les anciennes durées, étaler les naissances porte les départs
de 842 009,6 à 842 688,5 et l’écart de +0,30387 à +0,30513 point.
Recalculer ensuite les poids et les durées donne 842 663,6 départs et
+0,29702 point. Dans cet ordre, le calendrier seul ajoute **0,00126 point**
et le recalage retire **0,00812 point**. Chaque étape recalcule le raccord
de 2024. Le résultat intermédiaire sert uniquement à isoler les effets.
Les variations sont calculées avant arrondi.

L’écart absolu moyen sur 2025–2070 passe de **0,09007 à 0,08944 point**
(−0,70 %). Il passe de 0,21528 à 0,21432 sur 2035–2045 et de 0,04335 à
0,03646 sur 2046–2070. L’écart signé moyen augmente de +0,04208 à +0,04428.
Le maximum passe de 2038 à 2039. La hauteur de 2038 au-dessus de la droite
reliant les écarts de 2035 et 2045 augmente de 0,13253 à 0,14173 point.
L’explication du pic local reste donc ouverte.

Le calcul complet de `memoire.cout()` suivi de `parts_pib_champ_cor`
prend **48,71 s avant et 49,24 s après** en médiane (+1,09 %). Trois
processus neufs par version, cache applicatif vide, donnent respectivement
48,49 à 49,37 s et 48,50 à 49,74 s. Ces plages se recouvrent. On ne peut
pas conclure à un ralentissement reproductible. Avec les résultats déjà
calculés, la lecture des 46 parts passe de 63,13 à 63,72 µs de temps
processeur médian par appel, sur 21 séries alternées de 1 000 appels.

## Reproduire les contrôles

Depuis la racine du dépôt, avec les dépendances Python de vérification,
Catala et Z3 disponibles, les commandes suivantes lisent les références
locales. Seule la dernière peut télécharger l’archive DREES. On peut
aussi lui passer `--fichier classeurs.zip`.

```sh
python scripts/diagnostic_departs.py
python scripts/diagnostic_departs.py --calendrier
python scripts/diagnostic_departs.py --entree
python scripts/diagnostic_departs.py --csv generations
python scripts/diagnostic_departs.py --csv anticipes
python scripts/diagnostic_departs.py --csv classes
python scripts/diagnostic_departs.py --csv 2024
python scripts/diagnostic_departs.py --csv flux
python scripts/diagnostic_ponderation.py --cor
python scripts/diagnostic_ponderation.py --controles
python scripts/verifier_departs.py
python scripts/fetch/drees_primo_liquidants.py --verifier
```

Le [contrôle Catala](../../../catala/representativite/departs.catala_fr)
retrouve la première date parmi les droits de 19 profils pour 71 générations,
les moyennes pondérées et le calendrier des 144 couples de mois de naissance
et d’ouverture. Le [contrôle Z3](../../../scripts/verifier_departs.py)
vérifie l’unicité du premier départ, les fractions de service et la
pondération des âges. Ces contrôles portent sur le calcul. La représentativité
des âges se juge séparément avec les observations de la DREES et les
projections du COR.
