# Les durées de carrière et les interruptions expliquent-elles le pic de 2038 ?

**Très peu.** La correction de la durée moyenne relève l’écart au COR en
2038 de **0,07247 point de PIB**, mais elle le relève aussi en 2035 et en
2045. Le surcroît propre à 2038 ne change que de **+0,00329 point**, dont
**+0,00091** pour les trois profils comportant des interruptions explicites.
Le pic était présent avant cette correction.

[Les 1 159 carrières en CSV](../../mesures/197/2026-12-29-les-durees-et-les-interruptions.csv)
· [Étape précédente sur les pensions à la liquidation](2026-12-29-les-pensions-a-la-liquidation.md)
· [Méthode de décomposition de l’écart](2026-12-29-le-pic-de-2038.md)

Ces mesures précèdent la [vérification des salaires et des points](2026-12-29-les-salaires-et-les-points.md).

## Ce que la grille comptait deux fois

Pour traduire les pensions des cas types en une dépense représentative,
la grille multipliait les montants d’une génération par le rapport de sa
durée moyenne publiée à la durée requise. Elle supposait ainsi que tous
les profils, pris ensemble, validaient exactement la durée requise. Or
certaines pensions reflètent déjà une carrière courte, tandis que des
majorations et des périodes assimilées peuvent porter la durée au-delà
de la durée requise.

La génération 1974 illustre cet écart. Son profil de salarié au salaire
moyen part en 2038. Pour cette génération, les trois profils suivants
pèsent 23,86 % de la grille de référence. Leurs départs ne se produisent pas
tous en 2038.

| Profil | Périodes représentées | Poids | Trimestres validés | Contribution à l’écart aux 172 trimestres |
| --- | --- | ---: | ---: | ---: |
| Carrière interrompue | Cinq ans pour enfants, AVPF et majorations | 13,30 % | 188 | +2,129 |
| Inapte | Chômage indemnisé puis inactivité | 5,16 % | 116 | −2,890 |
| Ancien invalide | Invalidité avant la retraite | 5,40 % | 176 | +0,216 |
| **Ces trois profils** | | **23,86 %** | | **−0,545** |
| Autres profils | | 76,14 % | | −0,594 |
| **Ensemble** | | **100 %** | **170,861 en moyenne** | **−1,139** |

La contribution est le poids du profil multiplié par ses trimestres
validés en écart au requis. Déduire vingt trimestres à la personne qui
interrompt son travail pendant cinq ans pour élever ses enfants reviendrait
à ignorer leur validation. L’inaptitude, au contraire, laisse ici une partie
de la carrière sans validation.

## La correction du calcul comparable au COR

Le moteur individuel transmet les validations tous régimes de chaque
génération avec ses droits à la liquidation. Les 19 profils sont observés
à **67 ans**, âge atteint par la génération 1953 dans l’EIR 2020. Toutes
les carrières de la grille de janvier ont alors liquidé. Les poids sont
ceux des effectifs des caisses, corrigés de la survie relative du profil,
avant le calage sur les dépenses. Ils sont normalisés dans la génération.
Le choix d’un âge commun évite de confondre la part des carrières courtes
avec la proportion de personnes déjà parties à une date donnée.

Le facteur appliqué aux masses devient **durée moyenne du COR divisée par
durée moyenne validée de la grille**. Le calcul conserve la moyenne des
deux sexes retenue dans le modèle. Il inclut les majorations et ne plafonne
pas les durées, selon le champ de la [figure 3.22 du COR de juin 2026](../../../data/reference/macro/duree_assurance_generations.csv).
Les durées de 1940 à 1953 viennent de l’EIR 2020, avec interpolation de
trois générations non publiées. Celles de 1954 à 2000 sont projetées par
TRAJECTOiRE. Le rapport entre les deux dénominateurs reste fixé aux bords
en dehors de cette plage. L’hypothèse migratoire conserve son écart au
scénario central.

| Génération | Requis | Grille | Durée cible | Ancien facteur | Nouveau facteur |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1940 | 157 | 158,64 | 147,50 | 0,9395 | 0,9298 |
| 1953 | 165 | 164,01 | 160,50 | 0,9727 | 0,9786 |
| 1965 | 170 | 168,54 | 162,76 | 0,9574 | 0,9657 |
| 1970 | 172 | 170,69 | 161,83 | 0,9409 | 0,9481 |
| 1974 | 172 | 170,86 | 159,19 | 0,9255 | 0,9317 |
| 1975 | 172 | 170,87 | 158,89 | 0,9238 | 0,9299 |
| 1980 | 172 | 170,89 | 158,72 | 0,9228 | 0,9288 |
| 2000 | 172 | 170,76 | 156,88 | 0,9121 | 0,9187 |

Le calcul pour 1974 retrouve 159,1932 trimestres. Avec l’ancien facteur,
les 170,861 trimestres de la grille donnaient seulement 158,14 trimestres
équivalents. Le facteur reste commun à la génération. Il ne modifie ni les
trimestres individuels, ni la date d’ouverture d’une pension, ni directement
les effectifs. Les poids des groupes de régimes et le raccord de 2024 sont
ensuite recalculés. L’estimation comparable au COR est la seule à changer.
Le bilan des six systèmes, ses 81 lignes annuelles, les soldes et les
dettes sont inchangés.

## Niveau de l’écart et forme du pic

En 2038, le modèle atteint **14,33181 % du PIB**, contre **14,03720 %**
au COR. Les écarts ci-dessous sont en points de PIB, modèle moins COR.
Les deux colonnes centrales ventilent la révision entre les profils à
interruptions explicites et les autres. Pour chaque groupe on calcule son
effet en le corrigeant en premier puis en dernier, et on prend la moyenne
des deux effets. Les pensions individuelles restent les mêmes dans les
quatre calculs. Cette ventilation inclut toutes les caractéristiques du
profil, notamment ses majorations. Elle ne mesure pas ce que cette personne
aurait gagné sans interruption.

| Année | Avant | Profils avec interruptions | Autres profils | Après |
| --- | ---: | ---: | ---: | ---: |
| 2025 | −0,00201 | +0,00233 | +0,00539 | +0,00571 |
| 2030 | −0,02257 | +0,01443 | +0,02822 | +0,02008 |
| 2035 | +0,14503 | +0,02270 | +0,04327 | +0,21100 |
| 2036 | +0,18281 | +0,02366 | +0,04497 | +0,25144 |
| 2037 | +0,21183 | +0,02453 | +0,04630 | +0,28266 |
| 2038 | +0,22214 | +0,02527 | +0,04721 | +0,29461 |
| 2039 | +0,21881 | +0,02589 | +0,04787 | +0,29258 |
| 2040 | +0,19383 | +0,02640 | +0,04830 | +0,26853 |
| 2041 | +0,15836 | +0,02686 | +0,04858 | +0,23379 |
| 2042 | +0,10954 | +0,02724 | +0,04868 | +0,18546 |
| 2043 | +0,05488 | +0,02758 | +0,04868 | +0,13114 |
| 2044 | +0,00653 | +0,02792 | +0,04860 | +0,08305 |
| 2045 | −0,03176 | +0,02823 | +0,04843 | +0,04490 |
| 2050 | −0,09719 | +0,02974 | +0,04663 | −0,02082 |
| 2060 | −0,08386 | +0,03138 | +0,04279 | −0,00970 |
| 2070 | +0,04103 | +0,03319 | +0,04328 | +0,11750 |

L’écart absolu moyen passe de **0,13959 à 0,20720 point sur 2035–2045**
et de **0,09704 à 0,08354 point sur 2025–2070** (−13,9 %).
Sur 2046–2070, il baisse de 0,09711 à 0,03704 point. La correction
compense une sous-estimation sur de nombreuses années, mais augmente
l’écart final en 2070. Le biais signé moyen sur les 46 ans passe de
−0,02368 à +0,04296 point. La reconstitution des comptes de la protection
sociale sur 1990–2024 se dégrade également de 0,22370 à 0,28036 point
d’écart absolu moyen.

### Pourquoi le pic subsiste

On retranche à la valeur de 2038 la droite reliant 2035 à 2045, soit
70 % de la valeur de 2035 et 30 % de celle de 2045. Cette mesure distingue
une hausse générale de la dépense d’un changement propre au pic.

| Écart à la droite en 2038 | Points de PIB |
| --- | ---: |
| Modèle avant correction moins COR | +0,130150 |
| Révision liée aux profils avec interruptions | +0,000907 |
| Révision liée aux autres profils | +0,002387 |
| **Modèle après correction moins COR** | **+0,133444** |
| Modèle sans aucun facteur de durée moins COR | +0,120546 |

Même si l’on supprime **tout** le facteur de durée, y compris les arrivées
tardives, le pic persiste. Ce test laisse les droits individuels inchangés.
Avec les poids de 2035 conservés pour chaque profil, le surcroît du modèle
atteint encore +0,11510 point, contre +0,12907 avec les poids courants. Le
COR est à −0,00437 point. Ce dernier test fixe seulement les poids des cas
types, il laisse évoluer la pyramide des âges et les pensions.

Dans le modèle corrigé, les cadres (+0,03670), les salariés au salaire
moyen (+0,03450) et le profil interrompu pour enfants (+0,03182)
contribuent ensemble pour +0,10302 point aux +0,12907 du modèle. La
contribution des trois profils interrompus est de +0,02486 point, car
celles des inaptes et anciens invalides sont négatives. Ces contributions
portent sur les dépenses des profils, avec réversion et minimum répartis
proportionnellement aux masses directes. Elles ne donnent pas un écart au
COR par profil, faute de séries comparables.

La décomposition de la différence de +0,13344 point attribue +0,11585
point à la pension rapportée au revenu moyen, +0,01381 aux effectifs et
environ +0,00379 aux autres facteurs, écart initial inclus. La pension
relative explique **86,8 % de la forme du pic**. Cette identité comptable
ne suffit pas à attribuer l’écart à une cause individuelle.

## Contrôles externes et limites

* L’[EIC 2021 de la DREES](../../../data/reference/macro/durees_validees_actifs.csv)
  mesure 34,5 trimestres validés à 30 ans pour la génération 1970, contre
  32,1 pour 1974. Le cumul de chômage et dispositifs voisins à 45 ans
  évolue de 4,0 à 3,5 trimestres. La grille représente explicitement au
  plus 1,84 et 1,86 trimestre de chômage indemnisé, respectivement.
  L’EIC regroupe aussi la formation, la reconversion et les préretraites.
  La grille agrège plusieurs risques sous l’inaptitude et l’invalidité.
  Le contrôle signale une insuffisance de diversité des motifs. Retrancher
  la différence des pensions déduirait des périodes déjà validées.
* Dans l’[Ageing Report 2024, feuille FRb](../../../tests/temoins/ageing_report_france.json),
  la durée cotisée moyenne des nouveaux retraités passe de 31,88 ans
  sur 2030–2034 à 30,84 sur 2035–2039, puis à 31,83 sur 2040–2044.
  Le taux de remplacement brut passe de 39,47 % à 39,50 %, puis à 39,11 %.
  Ces chiffres précèdent la suspension de 2026 et portent sur des flux
  de cotisants et de nouveaux pensionnés. Ils ne donnent pas la durée
  validée des résidents par génération.
* Le [Panorama DREES 2026, fiche 11](../../../tests/temoins/drees_panorama_2026_confrontations.json)
  donne 63 % de carrières complètes et un coefficient de proratisation
  moyen de 93 % pour les résidents nés en 1953. La durée moyenne de
  160,5 trimestres divisée par 165 vaut 97,27 %. Le facteur corrigé
  de 97,86 % porte sur les montants d’une grille où certaines pensions
  sont déjà proratisées. Il ne représente pas ce coefficient individuel.
  La correction de durée ne reconstitue ni les plafonds, ni les minima,
  ni les points perdus pendant chaque interruption. La grille comprend
  un seul profil féminin explicite. Le poids de celui-ci ne mesure pas
  la part des femmes dans la population.

La référence de 67 ans et le prolongement aux bords sont des choix de
modélisation. Avec une mesure à 68 ou 70 ans, l’écart à la droite passe
respectivement à +0,13340 et +0,13327 point. Sans correction des durées
avant 1940, l’écart de niveau en 2038 serait de +0,27518 point au lieu de
+0,29461, et l’écart à la droite de +0,13254. La valeur de l’ancrage est
plus sensible à ces choix que la forme du pic.

## Vérification et performances

Les durées des 1 159 lignes ont été confrontées aux départs individuels.
Catala recalcule la moyenne pondérée et les deux facteurs de chaque
génération. Z3 vérifie l’unicité du facteur commun, l’invariance à l’échelle
des poids et la conservation de la durée cible lorsque des trimestres
cotisés sont remplacés par des trimestres assimilés à durée validée égale.
Ces contrôles portent sur le calcul, sans valider l’hypothèse économique
de proportionnalité des pensions aux durées.

Le calcul complet avec `memoire.cout()` puis les 46 parts de PIB prend
**48,41 s contre 47,69 s** en médiane sur trois processus par version,
chacun avec un cache de calcul vide. La variation de +1,5 % est du même
ordre que la dispersion des mesures (46,45 à 48,11 s avant, 47,80 à
48,86 s après). La relecture immédiate reste proche de 3,8 ms. Le moteur
transmet les trimestres avec les pensions déjà liquidées. Aucun calcul de
carrière supplémentaire n’est nécessaire.

Les commandes ci-dessous reproduisent les tableaux et les contrôles
principaux depuis la racine du dépôt avec Catala et le module Python Z3.

```sh
python scripts/diagnostic_carrieres.py
python scripts/diagnostic_carrieres.py --csv
python scripts/diagnostic_carrieres.py --eic
python scripts/diagnostic_carrieres.py --pic
python scripts/diagnostic_carrieres.py --cor
python scripts/verifier_carrieres.py
python scripts/diagnostic_ecart.py --cohortes
python scripts/verifier_ecart.py
python scripts/verifier_perimetre.py
```
