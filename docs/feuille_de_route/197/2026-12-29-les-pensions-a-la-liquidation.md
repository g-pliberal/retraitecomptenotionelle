# Les pensions à la liquidation de 2035 à 2045

> Cette note isole l’effet des dates et des montants à la liquidation.
> L’[analyse des durées et des interruptions](2026-12-29-les-durees-et-les-interruptions.md)
> donne les écarts au COR après le contrôle suivant.

L’ancienne grille anticipait la pension du régime général pour **33 départs
sur 209**. Elle reprenait aussi, pendant cinq générations, le montant de la
génération centrale. Les deux erreurs pouvaient se compenser. Au premier
départ, 102 pensions étaient trop élevées, 72 trop faibles et 35 inchangées
à un millionième d’euro mensuel près. L’écart moyen était de **+36,24 €
bruts par mois** pour les 19 profils équipondérés.

En pondérant les 209 cas par leurs effectifs estimés et en appliquant
la complétude des carrières, la pension brute du premier mois passe de
**2 234,31 € à 2 222,30 €**, soit **−12,01 € par partant** (−0,54 %).
Ces moyennes en euros de 2026 comptent chaque personne une seule fois.
Les poids sont fixés à leur valeur avant correction.

[Les 462 lignes par profil, génération et régime en CSV](../../mesures/197/2026-12-29-les-pensions-a-la-liquidation.csv)
· [Décomposition du pic avant correction](2026-12-29-le-pic-de-2038.md)

## Ce que l’on peut vérifier

Le point de comparaison individuel est le calcul de droit du simulateur,
rejoué séparément pour chaque carrière. Le COR de juin 2026 publie une
dépense agrégée. Il ne donne pas les pensions des 209 partants de la grille.
Le [témoin TRAJECTOiRE 3](../../../tests/temoins/trajectoire_3/ecarts.json)
comprend quatre cas dans cette fenêtre. Au-delà de 2026, les hypothèses
économiques diffèrent et [la confrontation](../../../tests/test_trajectoire.py)
porte sur les durées, les âges et les taux. Cette vérification corrige la
transmission des droits à la grille. Elle laisse ouverte la question de la
représentativité des carrières, notamment leur durée et leurs interruptions.

Le calcul comparable au COR conserve désormais le montant de chaque droit
direct en répartition, son mois d’effet et sa propre date de début
d’indexation. Une personne entre une fois dans l’effectif total. Une caisse
ne la compte que lorsque son droit s’ouvre. La RAFP capitalisée reste
hors du champ. La correction s’applique à toutes les générations de la
projection, y compris au stock de référence de 2024. Quatre départs anciens,
de 1941 à 1949, restent hors du domaine du simulateur individuel et gardent
la convention centrale. Aucun ne relève de la fenêtre étudiée.

* Pour l’agent territorial ou hospitalier actif né en 1975, la CNRACL et
  l’Ircantec commencent en février 2037. La CNAV doit **132,76 €/mois**
  à partir de février 2039. Ces deux années de décalage se retrouvent pour
  les actifs de l’État. Le décalage atteint sept ans pour les super-actifs.
  La part CNAV différée moyenne vaut respectivement 139,59 €, 261,23 € et
  308,18 € par mois pour ces trois profils.
* Pour le conducteur SNCF né en 1988, recruté en 2008, l’ancienne grille
  prenait la pension de la génération 1990, recrutée en 2010. Le premier
  garde 20 trimestres de bonification, le second n’y a plus droit depuis
  la fermeture aux recrutements de 2009 ([décret 2008-639, art. 9](../../../data/reference/regles/bonification_conduite_sncf.yaml)).
  Au départ de 2042, la pension passe de 29 272,04 à 36 041,80 € par an.
  En 2043, la génération 1989 perçoit 29 072,04 €. La rupture est réglementaire.

## Écarts par caisse et par carrière

Les montants mensuels sont en euros constants de 2026, avant le coefficient
de complétude. Un écart positif signifie que l’ancienne grille versait trop
au premier départ. Chaque moyenne porte sur les cas concernés. On ne peut
donc pas additionner ces moyennes entre caisses. Les écarts sont calculés
avant arrondi.

La colonne de droite donne la **variation de dépense**, corrigée moins
ancienne, cumulée sur les seules années civiles de premier départ. Elle
tient compte des mois dus, de la complétude et des effectifs estimés à
poids antérieurs fixes. Elle exclut le raccord aux comptes de 2024 et les
réversions. Les deux tableaux ventilent le même total de **−1 221,46 M€**.
Les dates d’effet expliquent −1 121,81 M€ de ce total à montants recalculés.
Les droits différés sont ensuite servis. Ces montants ne mesurent donc
ni une économie annuelle récurrente ni une perte de droits sur la vie entière.

| Régime | Cas | Avant (€/mois) | Après (€/mois) | Écart initial (€/mois) | Dépense (M€) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Régime général | 154 | 995,44 | 944,12 | +51,32 | −1 172,65 |
| Fonction publique de l’État | 44 | 2 104,05 | 2 099,76 | +4,29 | −42,10 |
| Agirc-Arrco | 77 | 772,81 | 772,38 | +0,44 | −34,60 |
| CNRACL | 33 | 1 336,94 | 1 336,21 | +0,73 | −7,92 |
| Ircantec | 77 | 241,37 | 241,22 | +0,15 | −3,82 |
| CIPAV complémentaire | 11 | 1 674,32 | 1 672,04 | +2,28 | −3,50 |
| MSA non-salariés | 11 | 1 012,34 | 1 011,07 | +1,27 | −3,40 |
| RCI | 11 | 195,03 | 194,77 | +0,26 | −2,58 |
| CNAVPL | 11 | 1 127,26 | 1 125,92 | +1,34 | −2,46 |
| RCO agricole | 11 | 347,66 | 347,22 | +0,44 | −1,18 |
| Industries électriques et gazières | 11 | 4 077,01 | 4 079,29 | −2,28 | +2,35 |
| SNCF | 11 | 2 741,40 | 2 798,11 | −56,71 | +50,40 |

| Carrière, 11 départs par profil | Avant (€/mois) | Après (€/mois) | Écart initial (€/mois) | Dépense (M€) |
| --- | ---: | ---: | ---: | ---: |
| Fonction publique territoriale ou hospitalière, actif | 1 756,85 | 1 615,58 | +141,26 | −449,16 |
| État, super-actif | 2 477,66 | 2 160,59 | +317,07 | −352,94 |
| État, actif | 2 568,23 | 2 299,02 | +269,21 | −344,48 |
| Cadre | 4 667,01 | 4 663,44 | +3,58 | −39,00 |
| État, sédentaire | 2 755,96 | 2 751,72 | +4,25 | −23,35 |
| Artisan | 2 474,05 | 2 472,19 | +1,86 | −19,01 |
| Contractuel public | 2 544,09 | 2 541,56 | +2,53 | −15,44 |
| Smic, carrière complète | 1 373,09 | 1 371,77 | +1,32 | −15,08 |
| Smic, ancien invalide | 1 550,78 | 1 549,43 | +1,35 | −6,44 |
| Profession libérale | 2 801,58 | 2 797,96 | +3,62 | −5,96 |
| Exploitant agricole | 1 360,00 | 1 358,29 | +1,71 | −4,58 |
| Smic, inaptitude | 783,75 | 783,20 | +0,55 | −2,50 |
| Fonction publique territoriale ou hospitalière, sédentaire | 1 960,42 | 1 960,26 | +0,16 | −1,31 |
| Carrière interrompue | 2 428,09 | 2 428,00 | +0,09 | −0,74 |
| CNRACL, au minimum | 1 805,00 | 1 805,11 | −0,11 | +0,21 |
| Militaire | 1 837,70 | 1 838,08 | −0,38 | +0,31 |
| Industries électriques et gazières | 4 077,01 | 4 079,29 | −2,28 | +2,35 |
| Salarié au salaire moyen | 2 674,87 | 2 675,35 | −0,48 | +5,26 |
| Conducteur SNCF | 2 741,40 | 2 798,11 | −56,71 | +50,40 |

Dans le CSV, `ancien` est le montant annuel de la génération `centre`,
`annuel` celui de la génération simulée à sa propre date d’effet et
`ouverte` la part annuelle déjà ouverte au premier départ. Les deux colonnes
d’erreur sont les parties positives des différences dans chaque sens.
`effet` est exprimé en euros, le mois d’ouverture est inclus. Les moyennes
par profil additionnent d’abord les pensions des caisses de la personne.

## Écart de dépense au COR après raccord en 2024

Chaque variante recalcule les poids des régimes et le raccord de 2024,
puis suit toutes les pensions en service. Les écarts sont signés, modèle
moins COR, en points de PIB. À partir de l’écart initial, on remplace
d’abord les montants à date commune, puis les dates par caisse. Les deux
effets dépendent de cet ordre. Aucune valeur future du COR ne sert à
corriger les montants individuels.

| Année | COR (% du PIB) | Écart avant | Effet génération | Effet dates | Écart après |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2025 | 14,1164 | −0,00771 | +0,00248 | +0,00323 | −0,00201 |
| 2035 | 13,9888 | +0,15801 | +0,01117 | −0,02415 | +0,14503 |
| 2036 | 14,0024 | +0,19592 | +0,01074 | −0,02385 | +0,18281 |
| 2037 | 14,0278 | +0,22630 | +0,00921 | −0,02368 | +0,21183 |
| 2038 | 14,0372 | +0,23761 | +0,00882 | −0,02428 | +0,22214 |
| 2039 | 14,0427 | +0,23605 | +0,00980 | −0,02704 | +0,21881 |
| 2040 | 14,0439 | +0,21820 | +0,00592 | −0,03029 | +0,19383 |
| 2041 | 14,0548 | +0,18511 | +0,00573 | −0,03248 | +0,15836 |
| 2042 | 14,0693 | +0,13926 | +0,00532 | −0,03504 | +0,10954 |
| 2043 | 14,0976 | +0,08651 | +0,00457 | −0,03620 | +0,05488 |
| 2044 | 14,1327 | +0,03712 | +0,00542 | −0,03602 | +0,00653 |
| 2045 | 14,1647 | +0,00192 | +0,00206 | −0,03575 | −0,03176 |
| 2050 | 14,3652 | −0,05393 | −0,00159 | −0,04166 | −0,09719 |
| 2060 | 14,7366 | −0,03466 | −0,00958 | −0,03963 | −0,08386 |
| 2070 | 15,3000 | +0,10284 | −0,01350 | −0,04831 | +0,04103 |

L’écart absolu moyen sur **2035–2045 passe de 0,15655 à 0,13959 point
de PIB**, soit une baisse de 10,8 %. Le calcul par génération seul le
porterait à 0,16371 point. Le respect des dates d’effet explique donc
l’amélioration. En 2045 la correction dépasse l’écart initial et la grille
passe sous le COR.

Sur **2025–2070**, l’écart absolu moyen augmente de **0,07893 à 0,09704**
point. La dépense était déjà sous-estimée sur une grande partie de la
seconde moitié de la projection. De 2046 à 2070, l’écart absolu moyen
passe de 0,05470 à 0,09711 point, malgré le rapprochement de 2070.
Le biais moyen signé sur les 46 ans passe de +0,00877 à −0,02368 point.
La croissance réelle des dépenses de 2025 à 2070 passe de 42,02 % à
41,39 %, pour 40,99 % au COR. Sur les comptes de la protection sociale
de 1990 à 2024, l’écart absolu moyen passe de 0,21844 à 0,22370 point.

## Ce qui reste du pic de 2038

En 2038, la dépense estimée atteint **14,25934 % du PIB**, contre
14,03720 % au COR. La décomposition du niveau de l’écart donne −0,00200
point au départ, +0,03677 pour les effectifs, +0,08586 pour la pension
relative et +0,10151 pour les autres facteurs. Ces derniers comprennent
les différences de champ, la réversion et le poids des revenus dans le PIB.
Les effectifs annuels du COR entre les bornes du tableau 2.1 sont estimés
à partir de l’emploi et du ratio cotisants sur retraités.

La forme du pic est une autre question. En 2038, l’écart est supérieur de
0,13015 point à la droite entre 2035 et 2045. La pension relative contribue
pour 0,11266 point à cette bosse, soit 86,6 %. La décomposition ne permet
pas d’attribuer ce reste à une erreur de droit particulière.

| Pension par année servie, contributions à la croissance réelle en points | 2035–2038 | 2038–2045 |
| --- | ---: | ---: |
| Entrées | +0,64822 | +1,06224 |
| Sorties | +0,00323 | +0,01208 |
| Variation du poids des cohortes communes | +0,63358 | +0,80061 |
| Revalorisation et passage en année pleine | −0,22078 | −0,19173 |
| Ouverture ultérieure de droits des cohortes communes | +0,04205 | +0,06003 |
| **Croissance totale** | **+1,10630** | **+1,74323** |

La ligne des ouvertures isole les droits ouverts après l’année de début,
hors indexation. La ligne précédente inclut le passage en année pleine des
droits différés ouverts en cours d’année initiale.

## Vérification et temps de calcul

Le contrôle individuel retrouve les montants et dates des 209 départs.
Catala recalcule les mois dus, les pensions ouvertes et les effets sur les
462 lignes. Z3 prouve l’unicité de la génération centrale, le début et la
durée du service et l’additivité des masses. Ces contrôles ne valident
pas les hypothèses économiques du COR.

Trois processus distincts par version, cache de calcul vide, ont exécuté
`memoire.cout()` puis calculé les 46 parts de PIB. La médiane passe de
**40,02 s à 48,17 s** (+20,4 %). Les plages sont de 39,12 à 44,03 s avant
et de 46,65 à 50,65 s après. La relecture immédiate prend environ 3,8 ms
dans les deux cas. Les carrières déjà construites servent au calcul des
cohortes voisines. Seul le système actuel est liquidé pour ces cohortes.
Le bilan des six systèmes, ses 81 lignes annuelles, les soldes et les
dettes sont inchangés.

Depuis la racine du dépôt, avec Catala et le module Python Z3 disponibles,
les commandes suivantes reproduisent les contrôles et les tableaux.

```sh
python scripts/diagnostic_liquidations.py
python scripts/diagnostic_liquidations.py --csv
python scripts/diagnostic_liquidations.py --cor
python scripts/verifier_liquidations.py
python scripts/diagnostic_ecart.py --cohortes
python scripts/verifier_ecart.py
python scripts/verifier_perimetre.py
python scripts/confronter_trajectoire.py --temoin
```
