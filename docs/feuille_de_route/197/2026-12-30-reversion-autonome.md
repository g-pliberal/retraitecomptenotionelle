# La réversion projetée à partir des bénéficiaires et des nouveaux veuvages

> Cette étude attribue les droits l’année du décès. La [projection suivante](2026-12-30-reversion-differee.md)
> distingue la date d’effet et les droits des ex-conjoints.

**L’écart absolu moyen de dépense au COR passe de 0,7075 à 0,2167 point
de PIB sur 2025–2070, soit une baisse de 69,4 %.** En 2070, la dépense
atteint 15,855 % du PIB pour 15,300 % au COR. La projection des réversions
retire 0,911 point à la dépense de cette année par rapport à la part
fixée en 2024. Les droits directs, les départs, la population et le PIB
sont identiques dans les deux calculs.

![Variation des écarts de dépenses au COR et des parts de réversion entre 2025 et 2070](../../mesures/197/2026-12-30-reversion-autonome.svg)

[46 comptes annuels](../../mesures/197/2026-12-30-reversion-autonome.csv) ·
[Prévisions vérifiées sur 2021–2024](../../mesures/197/2026-12-30-reversion-retrospective.csv) ·
[Données extraites de la DREES](../../../data/reference/macro/reversion_drees.csv) ·
[Calcul précédent à part fixe](2026-12-30-calage-activite.md)

## Dépenses sur le champ du COR

Les trois premières colonnes de chiffres mesurent la dépense en pourcentage
du PIB. Les écarts, en points de PIB, sont positifs quand la dépense simulée
dépasse celle du COR. Chaque année pèse autant dans la moyenne.

| Année | COR | Part fixe | Réversion simulée | Écart avant | Écart après |
|---|---:|---:|---:|---:|---:|
| 2025 | 14,1164 | 14,1340 | 14,1227 | +0,0176 | +0,0063 |
| 2030 | 14,0744 | 14,3103 | 14,1955 | +0,2359 | +0,1211 |
| 2038 | 14,0372 | 14,6670 | 14,3667 | +0,6298 | +0,3295 |
| 2039 | 14,0427 | 14,7049 | 14,3813 | +0,6622 | +0,3386 |
| 2040 | 14,0439 | 14,7250 | 14,3795 | +0,6811 | +0,3356 |
| 2050 | 14,3652 | 15,0762 | 14,4997 | +0,7110 | +0,1345 |
| 2060 | 14,7366 | 15,7208 | 14,9632 | +0,9842 | +0,2266 |
| 2070 | 15,3000 | 16,7656 | 15,8549 | +1,4656 | +0,5549 |

**Pourquoi l’écart se réduit-il ?** À part fixe, les réversions augmentaient
au rythme des droits directs, soit +58,8 % en euros constants entre 2024
et 2070. La simulation donne une baisse de 24,2 % des réversions servies
sur la même période. Cette divergence vient surtout des effectifs.

Le nombre de bénéficiaires culmine à 4,458 millions fin 2028. Dès 2029,
les sorties dépassent les entrées chaque année. En 2038, on compte
286 474 sorties pour 254 250 attributions. Entre les clôtures de 2024
et de 2070, la pension mensuelle moyenne passe de 725 à 782 € constants
(+7,8 %), tandis que le nombre de bénéficiaires baisse de 30,9 %.
La masse en clôture diminue donc de 25,5 %. Le calcul de la dépense
annuelle tient compte des deux clôtures qui encadrent chaque exercice.

Le **+0,815 point** mesuré lors de l’étude précédente en 2070 isolait
le gel de la part de réversion sur les droits directs de l’ancien témoin.
Ici, on remplace le gel par une projection sur les droits directs de la
grille calée sur les actifs. Ni les droits de départ ni la trajectoire de
réversion ne sont communs aux deux expériences.

La [projection autonome](../../../scripts/projection_activite.py) reproduit
cette méthode avec `--immediate`. L’option `--part-fixe` reproduit le calcul
précédent. Les six systèmes de la page Coût et la règle de maintien des
réversions du scénario 6 conservent leurs conventions publiées.

## Une dépense totale encore trop élevée, une part de réversion trop faible

| Année | Bénéficiaires fin décembre, millions | Nouvelles attributions, milliers | Part simulée des réversions | Part dans les compléments du COR |
|---|---:|---:|---:|---:|
| 2024 | 4,407 | 258,6 | 10,398 % | 10,398 % |
| 2025 | 4,450 | 247,6 | 10,325 % | 10,319 % |
| 2038 | 4,307 | 254,2 | 8,524 % | 9,714 % |
| 2040 | 4,228 | 252,6 | 8,244 % | 9,538 % |
| 2050 | 3,637 | 238,8 | 6,834 % | 8,153 % |
| 2070 | 3,045 | 234,7 | 5,250 % | 5,664 % |

Pour la dépense totale, la référence est le [rapport du COR de juin 2026](../../../data/reference/macro/comptes_retraite.csv).
La [part de réversion](../../../data/reference/macro/part_droits_derives.csv)
est reconstituée à partir des compléments de **juin 2024**. Pour dix régimes,
elle est obtenue par solde et comprend un petit résidu d’autres prestations.
Le premier chiffre de la colonne simulée est le point de raccord. Les
valeurs suivantes du COR sont réservées à la validation.

L’écart de part atteint −1,294 point des pensions en 2040 et −0,414 point
en 2070. La baisse de la réversion compense donc en partie d’autres écarts
de dépense. Pour départager les causes, il faut vérifier les entrées en
réversion par âge, puis comparer séparément les bénéficiaires et les
montants des droits directs. Il serait trompeur de régler les veuvages
pour effacer l’écart total au COR.

## Méthode de calcul

Le code public de TRAJECTOiRE [exclut la réversion de son champ](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/docs/en-bref.qmd#L123)
faute de liens individuels entre époux. Le [module de projection](../../../scripts/reversion_autonome.py)
est une extension de notre grille. Il suit des groupes par âge et sexe.
Il n’attribue pas un conjoint fictif à chacun des 19 cas types.

### Bénéficiaires et droits à la clôture

Le Panorama de la DREES, édition 2026, fiche 3, tableaux et graphiques 1 et 3,
compte **4 406 640 personnes** fin 2024, en France ou à l’étranger,
hors versements forfaitaires uniques. Les **886 130** qui ne touchent
qu’une réversion sont incluses. Une personne peut aussi recevoir une
pension propre. On additionne les euros des deux droits sans additionner
leurs effectifs pour en déduire un nombre de retraités.

La pyramide publiée totalise 100,1 % après arrondis. On la ramène aux
effectifs de chaque sexe puis au total publié. Les classes de cinq ans sont
réparties uniformément, les moins de 50 ans placés à 49 ans et les 90 ans
ou plus répartis selon les probabilités de survie jusqu’à 119 ans inclus.
La [masse de clôture EACR](../../../data/reference/macro/droits_derives.csv)
est de 38 343 M€ annuels. La clé de ventilation entre les sexes provient
des montants bruts de droit dérivé de la fiche 5 du Panorama, tableau
3 complémentaire de 2020, soit 707 € mensuels pour les femmes et 377 €
pour les hommes. Ces montants déterminent un rapport, leur niveau est
ramené à la masse totale.

### Sorties et nouvelles attributions

Chaque année, les rentes déjà servies restent constantes en pouvoir d’achat.
Le nombre de bénéficiaires et leur masse sont réduits au même rythme
dans chaque cellule. Le modèle mesure les sorties observées en ajoutant
les entrées au stock initial puis en retirant le stock final. Le rapport
entre les sorties observées et celles calculées par les tables de mortalité
est de **1,0183** sur 2021–2024. Il multiplie les probabilités de sortie,
plafonnées à un. Les tables évoluent ensuite avec l’espérance de vie.

Les couples mariés sont comptés une fois, par âge du mari, d’après
[l’état matrimonial légal de l’INSEE](../../../data/reference/macro/etat_matrimonial.csv).
La dernière observation est celle de janvier 2020. L’écart d’âge du
[modèle](../../../src/retraite_notionnelle/config.py) est de 2,6 ans,
réparti entre deux ans pour 40 % des couples et trois ans pour les autres.
Pour un couple, avec probabilités de survie annuelles h et f, les deux époux
survivent avec probabilité hf. Une femme reste seule avec probabilité
(1−h)f et un homme avec probabilité h(1−f). Le décès des deux au cours de
l’année ne donne aucune entrée en stock au 31 décembre. Cela suppose
l’indépendance des décès conditionnellement à l’âge et au sexe.

Après 2020 on fait vieillir les couples survivants. À 60 ans, les hommes
mariés entrants représentent par hypothèse la même fraction de la
population de cet âge qu’en 2020. Les unions et séparations ultérieures
ne sont pas simulées. Les entrées DREES couvrent un champ plus large
que ces veuvages, dont les droits différés et les ex-conjoints.
Pour retrouver les flux moyens de 2021–2024, on répartit les sorties
observées selon les décès estimés par sexe puis on ajoute la variation
de stock de chaque sexe. Les rapports entre ces entrées et les veuvages
modélisés valent **1,2401 pour les femmes et 0,6614 pour les hommes**.
Ce sont des coefficients d’extension de champ. Le premier peut donc dépasser un.

Le montant affecté aux nouvelles attributions est estimé sur le même
intervalle de quatre ans. Le solde des masses après sorties détermine
l’échelle des montants par sexe de la DREES. Le coefficient commun vaut
1,0419. Les rentes entrantes évoluent avec la pension directe moyenne
réelle de la grille, calculée par année de service. Une hausse agit
uniquement sur les nouveaux droits. Les données disponibles ne permettent
pas de reconstituer les ressources de chaque ménage, le partage entre
ex-conjoints, les décalages de liquidation ou les conditions propres à
chaque caisse. Le modèle estime des dépenses agrégées.

### De la clôture au PIB

La [série de décembre de l’INSEE](../../../data/reference/macro/ipc_decembre.csv)
met les deux stocks de clôture dans les mêmes euros. Pour chaque exercice,
on prend la moyenne du stock initial et du stock final, en montant. Les
entrées et sorties donnent donc lieu à une demi-année de service en moyenne.
En 2024, cette approximation vaut **37 687,76 M€**. Elle donne un indice
d’évolution, sans substituer une masse de l’EACR au compte national.

Soient D et R les indices réels de service direct et dérivé depuis 2024
et r la part de réversion de 2024, soit 0,103978. Le nouvel indice vaut
`T = (1 − r) × D + r × R`. La part de réversion est `r × R / T`. Le modèle
applique T à la dépense de 2024 hors minimum vieillesse. Il reprend la
[variation observée du transfert du FSV](2026-12-29-le-perimetre-des-depenses.md)
en 2025 et calcule à nouveau la part de ce minimum à conserver ensuite.
L’indice des prix annuels et le PIB courant sont ceux de la projection des actifs.
C’est pourquoi seul le calcul des stocks de décembre utilise l’IPC de décembre.

## Contrôle sur des années observées

Le [test rétrospectif](../../../scripts/diagnostic_reversion.py) s’arrête à
2020 pour les entrées, les stocks et les montants de calibration. Les veufs
de l’INSEE remplacent la pyramide des bénéficiaires de 2024, inconnue à
cette date. Le montant réel des nouveaux droits reste au niveau estimé
en 2020. Les résultats utilisent les données démographiques du millésime
actuel et l’inflation observée pour présenter les masses en euros courants.
L’exercice évalue donc le module conditionnellement à la démographie.
Les quatre clôtures de 2021 à 2024 restent hors calibration.

| Année | Nouvelles entrées prévues | DREES | Écart des entrées | Écart du stock | Écart de masse en clôture |
|---|---:|---:|---:|---:|---:|
| 2021 | 236 339 | 243 600 | −2,98 % | +0,48 % | +2,26 % |
| 2022 | 235 364 | 245 400 | −4,09 % | +0,25 % | +2,75 % |
| 2023 | 221 035 | 246 600 | −10,37 % | +0,24 % | +3,71 % |
| 2024 | 219 690 | 258 600 | −15,05 % | −0,87 % | −0,34 % |

La moyenne des écarts absolus relatifs vaut 0,46 % sur les bénéficiaires,
2,27 % sur la masse et **8,12 % sur les nouvelles attributions**. Le modèle
manque près de 39 000 entrées en 2024. Il faut distinguer droits nouvellement
ouverts et décès du conjoint dans l’année. Le changement de source à la
vague EIR de 2020 peut aussi affecter le calibrage rétrospectif des sorties.

### Sensibilité aux mariages

Le calcul central maintient le taux de mariage masculin à 60 ans au niveau
de 2020 pour les générations entrantes. Une variante extrapole la pente
2006–2020 des logarithmes des chances de mariage à 60 ans, à partir de la
dernière observation. Les cohortes déjà présentes continuent de vieillir.

Dans cette variante, la dépense de 2070 est de 15,495 % du PIB et l’écart
absolu moyen du total tombe à 0,1032 point. Mais la part des réversions
atteint seulement **3,05 %** en 2070, contre **5,66 %** dans les compléments
du COR. Extrapoler sur cinquante ans la baisse observée sur quatorze ans
accentue donc le désaccord sur la composante étudiée. La variante figure
dans le CSV pour les deux grandeurs, sans servir à choisir le réglage central.
La projection centrale rapproche la dépense totale du COR sur 44 des 46
années. Les exceptions sont 2026 et 2027.

## Vérification des calculs

L’[extracteur](../../../scripts/extraire_reversion_drees.py) contrôle
l’empreinte de l’archive des classeurs du Panorama 2026 indiquée dans le
[manifeste](../../../data/sources.yaml). Le CSV extrait reproduit les
144 observations de la fiche 3 du témoin indépendant du dépôt. Les quatre
montants supplémentaires viennent de la fiche 5.

[Catala](../../../catala/representativite/reversion_autonome.catala_fr)
recalcule les clôtures, le service moyen, les deux raccords, les parts
et les écarts au COR sur 46 exercices. Le [contrôle](../../../scripts/verifier_reversion_autonome.py)
relit aussi les droits directs du témoin et les références publiées.
Z3 écarte les contre-exemples à onze propriétés de la répartition des
couples, de la survie, des effectifs, des montants et du raccord de dépense.
Catala part des flux de survivants et d’entrants exportés. Les tests Python
couvrent le passage par âge et la sensibilité aux pensions des entrants.
Ces contrôles vérifient les identités de calcul, sans prouver la validité
démographique des hypothèses.

Le [recalcul indépendant](../../../scripts/tester_independance_activite.py)
refait les carrières et les droits dans deux processus sans cache. La copie
de contrôle est privée des agrégats du site et de **5 614 lignes**, dont
les comptes futurs, les parts de droits dérivés et les effectifs projetés
de retraités. Le test vérifie les données transmises au moteur de droits.
Les 46 prévisions restent strictement identiques, tous champs compris.
Les hypothèses de PIB, d’activité et de durée du COR sont toujours utilisées.

## Temps de calcul

Chaque méthode est exécutée sept fois dans le même processus après
échauffement. L’ordre est inversé d’un passage au suivant. Chaque résultat
est comparé à celui de l’échauffement. Le premier chronométrage inclut
le calage des actifs, la pondération des carrières, le service des droits
directs et le calcul des dépenses en part de PIB sur 46 ans. La génération
initiale des carrières, la lecture de la grille, la comparaison au COR,
la variante sur les mariages et l’écriture du CSV sont hors mesure.

Le second chronométrage réutilise exactement les mêmes droits directs
pour les deux méthodes. Il isole le calcul qui passe des droits directs
aux dépenses totales, avec ou sans projection des réversions.

| Passage | Projection à part fixe, s | Projection avec réversion, s | Raccord fixe seul, ms | Raccord avec réversion seul, ms |
|---|---:|---:|---:|---:|
| 1 | 2,6772 | 2,7717 | 3,9 | 96,9 |
| 2 | 2,2068 | 2,1723 | 1,7 | 84,3 |
| 3 | 2,2215 | 2,8861 | 1,8 | 93,5 |
| 4 | 2,7603 | 2,6012 | 4,3 | 111,2 |
| 5 | 2,4841 | 2,4235 | 2,7 | 232,3 |
| 6 | 2,9489 | 2,4801 | 2,0 | 120,1 |
| 7 | 2,6942 | 2,6165 | 1,6 | 91,7 |
| **Médiane du temps écoulé** | **2,6772** | **2,6012** | **2,0** | **96,9** |
| Médiane du temps processeur | 2,6699 | 2,5842 | 2,1 | 96,9 |

**Le surcoût isolé est de 94,9 ms pour 46 ans**, soit environ 3,5 % du
temps médian de la projection initiale. La médiane de la projection entière
diminue de 76 ms (−2,8 %), mais les différences entre passages vont de
−469 à +665 ms. Cette dispersion ne permet pas de conclure à une
accélération. Les mesures du tableau ont été prises après la fin des
autres calculs. Un premier essai pendant la régénération des pages,
avec des durées de 5,88 à 11,72 s, a été écarté.

## Reproduction

À la racine du dépôt, avec Python 3.12.14, Node 24.22.3, Catala 1.2.0+git
et le module Python Z3 5.5.0. Les données nécessaires sont dans le dépôt.
Seule la réextraction facultative exige le classeur d’origine.

```sh
note=docs/mesures/197/2026-12-30
python scripts/projection_activite.py --immediate > /tmp/projection.csv
python scripts/projection_activite.py --immediate --valider --chrono 7 > /tmp/reversion.csv
cmp /tmp/reversion.csv "${note}-reversion-autonome.csv"
python scripts/diagnostic_reversion.py > /tmp/retrospective.csv
cmp /tmp/retrospective.csv "${note}-reversion-retrospective.csv"
catala typecheck --no-stdlib catala/representativite/reversion_autonome.catala_fr
python scripts/verifier_reversion_autonome.py
python scripts/tester_independance_activite.py
python -m pytest -q tests/test_*activite.py tests/test_*reversion*autonome.py \
    tests/test_extraire_reversion_drees.py tests/test_somme.py tests/test_reversion_gardee.py
```

La commande suivante compare les données à l’archive des classeurs.
La variable `ARCHIVE_DREES` donne le chemin de cette archive.

```sh
python scripts/extraire_reversion_drees.py "$ARCHIVE_DREES" | cmp - data/reference/macro/reversion_drees.csv
```
