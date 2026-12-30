# Entrées et sorties de réversion par âge et par régime

La [vérification de la mortalité à partir de 90 ans](2026-12-30-mortalite-reversion.md)
prolonge ce travail. Elle prend le calcul présenté ici comme témoin.

**Le modèle retrouve mieux les flux nationaux sur 2021–2024.** L’erreur
relative absolue moyenne baisse de 5,16 à 4,01 % sur les entrées et de
6,42 à 5,87 % sur les sorties. En 2024, il manque encore **25 203 entrées**
et le modèle prévoit **10 700 sorties de trop**. Les deux erreurs se
cumulent cette année-là.

L’écart absolu moyen des dépenses de retraite au COR **augmente de
0,2689 à 0,3541 point de PIB** sur 2025–2070. Les droits ouverts plus
jeunes restent servis plus longtemps. La ventilation des euros entre
caisses explique une faible part de la hausse. Les droits directs et le
PIB sont identiques dans les deux calculs.

![Entrées et sorties simulées par âge et par caisse en 2025, puis écarts annuels des dépenses au COR](../../mesures/197/2026-12-30-reversion-regimes.svg)

[Contrôle national](../../mesures/197/2026-12-30-controle-flux-reversion.csv) ·
[Contrôle par âge](../../mesures/197/2026-12-30-controle-ages-reversion.csv) ·
[Contrôle des caisses](../../mesures/197/2026-12-30-controle-caisses-reversion.csv) ·
[Flux par âge et régime](../../mesures/197/2026-12-30-flux-reversion.csv) ·
[46 comptes et variantes](../../mesures/197/2026-12-30-reversion-regimes.csv)

## Ce que l’on peut vérifier

La [DREES](../../../data/reference/macro/reversion_drees.csv) publie les
stocks nationaux et les premières attributions. On déduit les sorties en
ajoutant les attributions au stock de départ et en retranchant le stock de
clôture. Ce solde peut inclure des révisions statistiques, des suspensions
et des pertes de droits. Il ne donne pas une série de décès individuels.

La fiche 3 du [Panorama 2026](https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse/panoramas-de-la-drees/261014-les-retraites-et-les-retraites-edition-2026)
donne aussi la pyramide des bénéficiaires fin 2024 et les
[stocks de 19 régimes](../../../data/reference/regimes/stocks_reversion.csv).
Ces séries ne croisent pas l’âge, la caisse et les deux flux bruts.
**Les cellules de ce croisement sont des estimations.** Une hausse identique
des entrées et des sorties laisse le même stock final. Cette indétermination
demeure même quand le bilan est exact.

### Quatre années à partir de fin 2020

Le [contrôle](../../../scripts/diagnostic_flux_reversion.py) utilise les
attributions, les stocks et les montants disponibles à fin 2020, sans la
pyramide ni les caisses de 2024. Les deux modèles utilisent la démographie
du millésime actuel, y compris les décès observés, et une pension d’entrée
de référence constante en euros réels. Le témoin est le
[modèle avec reports et ex-conjoints](2026-12-30-reversion-differee.md).

| Année | Entrées DREES | Avant | Après | Sorties déduites | Avant | Après |
|---|---:|---:|---:|---:|---:|---:|
| 2021 | 243 600 | 241 066 | 242 334 | 253 570 | 225 535 | 234 851 |
| 2022 | 245 400 | 241 735 | 244 271 | 240 760 | 240 182 | 246 905 |
| 2023 | 246 600 | 230 073 | 233 453 | 254 010 | 228 443 | 231 967 |
| 2024 | 258 600 | 229 126 | 233 397 | 220 110 | 229 649 | 230 810 |
| **Cumul** | **994 200** | **942 000** | **953 454** | **968 450** | **923 809** | **944 533** |

Les cumuls sont calculés avant arrondi. L’erreur sur les sorties diminue
en 2021 et en 2023, augmente en 2022 et en 2024. Sur les quatre clôtures,
l’erreur relative absolue moyenne passe de 0,497 à 0,363 % sur les stocks
et de 2,405 à 2,162 % sur les masses annualisées de décembre. Fin 2024,
l’erreur de stock se creuse de −7 558 à −16 829 personnes. Le modèle avait
déjà 19 074 bénéficiaires de trop au début de cette année.

### Pyramide nationale à la clôture de 2024

Les parts du graphique 3 sont arrondies. Elles sont ramenées aux
effectifs de chaque sexe. Les âges de sortie sont les âges à l’ouverture
de l’exercice, les âges d’entrée ceux à la clôture.

| Âge | Stock DREES reconstitué | Stock avant | Stock après | Entrées simulées | Sorties simulées |
|---|---:|---:|---:|---:|---:|
| Moins de 50 ans | 17 620 | 0 | 4 038 | 4 038 | 7 |
| 50–54 | 17 597 | 0 | 37 333 | 4 507 | 85 |
| 55–59 | 114 450 | 4 374 | 118 410 | 23 621 | 434 |
| 60–64 | 255 342 | 108 067 | 211 307 | 16 976 | 1 185 |
| 65–69 | 435 850 | 429 937 | 398 864 | 26 045 | 3 110 |
| 70–74 | 647 176 | 609 248 | 566 427 | 34 851 | 6 532 |
| 75–79 | 792 444 | 719 539 | 701 297 | 37 468 | 11 885 |
| 80–84 | 704 344 | 731 301 | 672 882 | 34 503 | 22 846 |
| 85–89 | 717 542 | 857 916 | 791 686 | 31 488 | 52 017 |
| 90 ans et plus | 704 275 | 938 700 | 887 567 | 19 899 | 132 709 |

La somme des écarts absolus des dix tranches baisse de **811 070 à
579 093** (−28,6 %). Cette mesure compte deux écarts si une personne
change de tranche. L’excès reste de **183 292** chez les 90 ans et plus.
Le déficit se creuse notamment entre 65 et 79 ans. Pour projeter
2025–2070, le calcul repart de la pyramide DREES de fin 2024. Les erreurs
de la rétrospective ne sont donc pas reportées sur le stock de départ.

### Variation nette par caisse

Le [contrôle conditionnel](../../../scripts/diagnostic_caisses_reversion.py)
compare deux répartitions, à entrées et sorties nationales 2024 connues.
La première applique à tous le taux national de +0,881 %. La seconde
utilise la croissance cumulée du stock de chaque régime entre 2019 et
2023 et un taux de sortie commun. Les évolutions publiées à un dixième
de point près permettent de reconstituer le facteur de croissance 2019–2023
par division des facteurs 2019–2024 et 2023–2024. L’ENIM n’a pas de
variation depuis 2019 et reste hors des deux moyennes.

Pour un facteur de survie national cumulé S, un facteur de croissance du
stock national T et celui d’une caisse G, le poids relatif de la caisse
parmi les entrants est estimé par `max(0, 1 − S/G) / (1 − S/T)`.
S est le produit des quatre taux nationaux de maintien de 2020 à 2023.
On applique ce poids au taux d’entrée national 2024, puis on retranche
le taux de sortie national. Ce diagnostic simplifié isole l’intérêt de
distinguer les régimes. Il dépend des flux nationaux de l’année testée et
des arrondis de la même publication.

Sur les 18 caisses, l’erreur absolue moyenne sur le taux de variation
baisse de 3,593 à 1,450 points, ou **de 1,516 à 1,107 point** en pondérant
par le stock estimé de fin 2023. L’Ircantec passe de +0,88 % à −0,46 %
pour −1,0 % observé. L’Agirc-Arrco s’éloigne de la cible avec +1,01 %
pour −0,6 % observé. La RAFP, encore en montée en charge, est sous-estimée
de 9,83 points. Il faudrait des attributions et extinctions ventilées par
âge, sexe et caisse pour départager les explications.

## Comment les deux flux sont construits

Le [nouveau module](../../../scripts/reversion_regimes.py) conserve les
dates d’effet, la file d’attente et les droits des ex-conjoints. Une
pension en attente ne fait partie ni du stock ni des sorties en paiement.

1. **Dater les stocks.** En rétrospective, le recensement des veufs au
   1er janvier était traité comme une clôture. Le modèle applique les
   sorties, le passage à l’âge suivant et les entrées de 2020 avant de
   retrouver les effectifs de décembre par sexe. Le calage des sorties
   utilise désormais quatre profils d’ouverture. En base 2024, la
   pyramide publiée est transposée à chaque ouverture au prorata de la
   population de la tranche d’âge.
2. **Renouveler les couples.** Le témoin ne faisait que vieillir les
   couples dont le mari avait dépassé 60 ans. Sur 2006–2020, on rapporte
   le nombre d’hommes mariés recensés une année plus tard au nombre
   attendu après survie des deux conjoints. Les rapports sont 1,00251
   à 61–69 ans, 1,00285 à 70–79 ans, 1,00317 à 80–89 ans et 1,03324
   à 90 ans et plus. Ces corrections nettes mêlent unions, migrations,
   sélection de mortalité et erreurs de structure. Elles s’appliquent aux
   couples exposés au risque suivant. Elles ne multiplient pas la
   probabilité individuelle de survie d’un bénéficiaire.
3. **Réintroduire les âges mal couverts.** Le recensement des couples
   commence à 60 ans pour le mari. Les [prévalences de l’EIR 2020](../../../data/reference/macro/reversion_beneficiaires.csv)
   fournissent une approximation de la répartition des entrées. Avant
   50 ans, on retient 0,5 % pour les générations 1966–1970, regroupées
   à 49 ans. Pour les 50–54 et 55–59 ans, on répartit sur cinq ans les
   hausses de 0,7 à 1,2 % et de 1,9 à 4,7 % à génération identique.
   Le cumul de ces taux complète aussi le stock jeune en base 2020.
   On fait varier les poids d’entrée avec la taille des générations et
   le risque de décès du conjoint relativement à 2020. Chaque sexe garde
   ses totaux de personnes et de fractions de droits. La prévalence parmi
   les survivants ne mesure pas directement l’incidence. Le regroupement
   à 49 ans explique une partie de l’excès à 50–54 ans.
4. **Distinguer le stock ancien des nouvelles affiliations.** Pour chaque
   sexe, le stock de la caisse en 2024 moins les survivants estimés de
   2019 donne ses entrées encore présentes. On divise ce solde par son
   équivalent national, en bornant la part entre zéro et un. L’ENIM
   utilise 2023 comme départ. On suppose la structure par sexe stable
   pour reconstituer les stocks antérieurs et une survie par sexe et âge
   commune aux caisses. Les droits ouverts de 2021 à 2024 encore en
   paiement permettent de distinguer la proportion de droits récents par
   âge. Elle est plafonnée à 100 % chez les hommes de 55–59 ans.
   Le complément de droits anciens est calculé pour conserver chaque
   marge de caisse. Les cohortes gardent leur répartition en vieillissant.
5. **Appliquer les seuils ordinaires connus.** Avant 50 ans, on attribue
   une seule caisse parmi les [fonctionnaires](../../../data/reference/regles/reversion_fonction_publique.yaml),
   le FSPOEIE, la RAFP, les IEG, la CRPCEN et la SNCF. L’[Ircantec](../../../data/reference/regles/reversion_ircantec.yaml)
   rejoint cette liste à 50 ans. À 55 ans, les ouvertures peuvent
   relever de plusieurs caisses. Les dérogations liées aux enfants et
   à l’invalidité, les conditions de ressources et les ouvertures
   ultérieures dans une autre caisse restent hors du calcul individuel.
   Pour les caisses sans règle détaillée, le seuil de 55 ans est une
   hypothèse de ventilation.

Les sorties suivent la mortalité par sexe et âge, multipliée par un
facteur commun estimé sur le solde de quatre exercices, soit 1,02562 en
base 2024. Les sorties annuelles sont retranchées du stock d’ouverture.
Les survivants changent ensuite d’âge. Les nouveaux bénéficiaires de fin
d’année n’ont pas à subir une seconde fois les décès de l’exercice.

## Exemple de lecture du compte 2025

| Régime | Stock initial | Entrées | Sorties | Stock final |
|---|---:|---:|---:|---:|
| CNAV | 2 846 750 | 157 549 | 132 351 | 2 871 948 |
| Agirc-Arrco | 2 997 480 | 168 049 | 140 233 | 3 025 296 |
| Ircantec | 249 530 | 11 476 | 11 804 | 249 202 |
| RCI | 374 710 | 24 238 | 17 093 | 381 854 |
| CNRACL | 196 310 | 14 025 | 9 135 | 201 201 |
| MSA exploitants | 311 060 | 5 894 | 15 089 | 301 865 |
| **Personnes distinctes, toutes caisses** | **4 406 640** | **254 071** | **205 857** | **4 454 854** |

Le stock initial des 19 caisses totalise **8 463 970 affiliations**.
Le compte national suit séparément les bénéficiaires. Les entrées par
caisse représentent des affiliations à la première attribution nationale.
Une caisse absente de la liste des 19 n’a pas de cellule propre.

Les [masses EACR](../../../data/reference/macro/droits_derives.csv) des
19 caisses représentent 37 536,4 M€ sur 38 343 M€ à fin 2024. Le solde
de 806,6 M€ est ventilé au prorata pour assurer l’additivité. Les
montants par caisse incluent donc cette imputation. Le rapport des
montants moyens féminins et masculins de l’EIR est commun aux caisses.
Une seule échelle de pension des nouveaux droits est recalée sur les
masses historiques. Le service annuel est la moyenne des deux clôtures
en euros constants. Les séries de contrôle par âge sont en euros de 2020,
le journal projeté en euros de 2024.

## Dépenses rapportées au PIB

Les colonnes d’écart sont signées, modèle moins COR. La moyenne porte
sur les valeurs absolues des 46 exercices avec un poids égal pour chacun.

| Année | COR, % du PIB | Avant, % du PIB | Après, % du PIB | Écart avant, pt | Écart après, pt | Effet, pt |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 14,1164 | 14,1233 | 14,1232 | +0,00686 | +0,00683 | −0,00003 |
| 2030 | 14,0744 | 14,2058 | 14,2132 | +0,13145 | +0,13875 | +0,00731 |
| 2038 | 14,0372 | 14,4041 | 14,4415 | +0,36691 | +0,40426 | +0,03735 |
| 2040 | 14,0439 | 14,4239 | 14,4713 | +0,38002 | +0,42743 | +0,04741 |
| 2050 | 14,3652 | 14,5693 | 14,6725 | +0,20406 | +0,30734 | +0,10328 |
| 2060 | 14,7366 | 15,0393 | 15,1849 | +0,30269 | +0,44827 | +0,14559 |
| 2070 | 15,3000 | 15,9301 | 16,0919 | +0,63009 | +0,79192 | +0,16183 |

En 2038, le modèle prévoit **284 818 entrées** et **285 064 sorties**.
Les 139 169 bénéficiaires supplémentaires par rapport au témoin à la
clôture résultent des années précédentes. En 2070, le stock atteint
3 908 128 bénéficiaires contre 3 313 429 avant correction.

| Calcul | Écart absolu moyen, pt de PIB | Écart en 2070, pt de PIB |
|---|---:|---:|
| Témoin avec reports et ex-conjoints | 0,2689 | +0,6301 |
| Sans répartition EIR des entrées avant 60 ans | 0,2926 | +0,6691 |
| Sans renouvellement net des couples | 0,3304 | +0,7516 |
| Avec les nouveaux âges et un tarif national par sexe | 0,3502 | +0,7853 |
| **Calcul complet** | **0,3541** | **+0,7919** |
| Avec la part des entrées jeunes figée à celle de 2020 | 0,3976 | +0,9085 |

Chaque variante change une hypothèse du calcul complet. Les écarts ne
s’additionnent pas. En 2070, la prise en compte des ouvertures jeunes
explique **0,1228 point** par rapport au calcul qui les omet. À démographie
identique, le passage aux montants par caisse ajoute 0,0066 point.
La variation de l’exposition des jeunes avec la population et les décès
évite de prolonger jusqu’en 2070 une proportion constante d’ouvertures
précoces.

La [part des réversions dans les pensions](../../../data/reference/macro/part_droits_derives.csv)
se rapproche du COR en moyenne, de 0,567 à 0,472 point d’écart absolu.
Rapportée au PIB, la seule composante réversion passe de 0,0666 à
0,0688 point d’écart absolu moyen, en multipliant chaque dépense totale
par sa part de réversion. En 2038, l’écart estimé de cette composante
reste négatif (−0,0642 point), puis atteint +0,2029 point en 2070.
Ce calcul est indicatif, car les parts par composante proviennent des
compléments du COR de juin 2024 et les [dépenses totales](../../../data/reference/macro/comptes_retraite.csv)
du rapport de juin 2026.

La projection autonome conserve les hypothèses démographiques et
macroéconomiques. Les dépenses futures du COR interviennent uniquement
lors de la validation. La page Coût et ses six scénarios restent inchangés.

## Coût du calcul

Les [36 mesures](../../mesures/197/2026-12-30-temps-reversion-regimes.csv) proviennent de
neuf paires alternées à chaud pour chaque périmètre, dans un même
processus Python 3.12. La projection inclut les droits directs servis, le
calage des actifs, la réversion et le raccord au PIB. Le second essai
réutilise les droits directs déjà calculés. La préparation initiale des
carrières, les variantes de validation, les preuves et l’export détaillé
du journal restent hors du chronomètre. Le programme contrôle l’égalité
des résultats à chaque répétition.

| Calcul sur les 46 exercices | Médiane écoulée | Minimum – maximum | Médiane processeur |
|---|---:|---:|---:|
| Projection avant | 3,1849 s | 2,6815 – 4,1817 s | 3,1579 s |
| Projection après | 3,3834 s | 2,4794 – 4,0410 s | 3,3719 s |
| Réversion et raccord avant | 208,7 ms | 150,8 – 373,5 ms | 208,8 ms |
| Réversion et raccord après | 311,1 ms | 271,8 – 503,5 ms | 311,1 ms |

L’écart entre les médianes de la projection est de **+198,5 ms (+6,2 %)**.
Le nouveau calcul est plus lent dans cinq paires sur neuf. La différence
médiane par paire est de +145,2 ms, avec des extrêmes de −1,506 à +0,856 s.
Le surcoût est plus régulier pour la réversion isolée, avec **+102,4 ms**
entre médianes (+49,1 %) et sept paires sur neuf plus lentes. Ces durées
dépendent de la charge de la machine.

## Contrôles et reproduction

Le [programme Catala](../../../catala/representativite/flux_reversion.catala_fr)
recalcule les clôtures et les bilans à partir des mouvements. Le
[vérificateur](../../../scripts/verifier_flux_reversion.py) contrôle
40 cellules rétrospectives, 9 200 cellules projetées, 920 bilans de
régime ou de compte national et les 46 écarts au COR. Il compare les
entrées et sorties de tranche voisines, le report des stocks, les
marges initiales, les bornes sur les affiliations et l’additivité des
masses. Z3 contrôle 32 propriétés, dont 11 sur les flux et leur
ventilation. Ces preuves portent sur les identités comptables et les
bornes sous hypothèses. Elles ne valident pas les probabilités estimées.

Le [test d’indépendance](../../../scripts/tester_independance_activite.py)
recalcule les droits en supprimant 5 614 lignes de référence du COR.
Les 46 prévisions restent identiques. Un [test complémentaire](../../../tests/test_reversion_regimes.py)
vérifie l’identité de toutes les cellules du journal avec les données
expurgées. Le témoin reste disponible avec `--sans-regimes`. Les 743 tests
ciblés sur l’activité, la réversion et les sommes passent.

Depuis la racine du dépôt, avec l’environnement Python du projet, Catala
1.2 et Z3 5.5 disponibles, la suite ci-dessous reproduit les fichiers.
La première commande suppose que la variable `ARCHIVE_DREES` désigne
l’archive des classeurs du Panorama 2026 identifiée dans le
[manifeste](../../../data/sources.yaml).

```sh
n=docs/mesures/197/2026-12-30
python scripts/extraire_stocks_reversion.py "$ARCHIVE_DREES" > /tmp/stocks.csv
cmp /tmp/stocks.csv data/reference/regimes/stocks_reversion.csv
python scripts/diagnostic_flux_reversion.py --ages /tmp/ages.csv > /tmp/controle.csv
cmp /tmp/ages.csv "${n}-controle-ages-reversion.csv"
cmp /tmp/controle.csv "${n}-controle-flux-reversion.csv"
python scripts/diagnostic_caisses_reversion.py > /tmp/caisses.csv
cmp /tmp/caisses.csv "${n}-controle-caisses-reversion.csv"
python scripts/projection_activite.py --sans-regimes --valider > /tmp/avant.csv
cmp /tmp/avant.csv "${n}-reversion-differee.csv"
python scripts/projection_activite.py --mortalite-commune --valider --flux /tmp/flux.csv > /tmp/comptes.csv
cmp /tmp/flux.csv "${n}-flux-reversion.csv"
cmp /tmp/comptes.csv "${n}-reversion-regimes.csv"
python scripts/projection_activite.py --mortalite-commune --valider --chrono 9 > /tmp/chrono.csv
cmp /tmp/chrono.csv /tmp/comptes.csv
catala typecheck --no-stdlib catala/representativite/flux_reversion.catala_fr
python scripts/verifier_flux_reversion.py
python scripts/tester_independance_activite.py
python -m pytest -q tests/test_*activite.py tests/test_*reversion*.py tests/test_somme.py
```
