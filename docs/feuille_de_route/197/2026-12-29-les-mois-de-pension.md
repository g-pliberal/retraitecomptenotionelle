# Les mois de pension dus et le minimum vieillesse

En 2025, la dépense estimée au champ du COR passe de **14,0324 à
14,1074 % du PIB**, contre **14,1164 %** au COR. Sur les 2 513 M€
qui restaient à expliquer après le [rapprochement des périmètres](2026-12-29-le-perimetre-des-depenses.md),
le calendrier des départs réduit l'écart de **2 125 M€** et l'estimation
du minimum vieillesse de **119 M€**. Il manque encore **269 M€**.

L'amélioration est surtout visible au départ. En 2070, la grille dépasse
désormais le COR de **0,2815 point** de PIB. Le décompte des mois révèle
combien le niveau de la dernière année observée conditionne la projection.

Le [contrôle suivant](2026-12-29-les-generations-et-la-depense.md) reprend
ce calcul en suivant une même génération dans les deux pyramides qui
encadrent son année de pension. Il compare les résultats à ceux de cette note.

## Pourquoi retirer des mois augmente la projection

La grille fait naître ses cas types en janvier. Elle connaît l'année **et**
le mois où chaque cohorte liquide ses droits. Elle comptait une année entière
de pension même pour un départ en novembre. Ainsi, le cadre né en janvier
1960 liquide en novembre 2024. Il compte pour une personne retraitée au
31 décembre et pour deux mensualités dans la dépense de 2024.

La comparaison compte les mois à partir du premier mois dû. Elle conserve
les têtes de fin d'année pour déterminer les poids initiaux. Elle recalcule
ensuite les poids des cas types sur les masses proratisées des groupes de
régimes, avec la même contrainte d'effectif du RCI. Les parts des groupes
publiées par le COR interviennent toujours dans cette opération. La
dépense totale du COR de 2025 et des années suivantes sert uniquement à
mesurer l'écart.

On note `r(t)` la masse obtenue après prorata et recalcul des poids,
divisée par la masse en années entières. La masse de référence doit être
traitée de la même façon que celle de chaque année projetée. En millions
d'euros courants, la grille donne donc

```text
X(t) = base_modele(t) / coefficient_constants(t) × r(t) / r(2024)
```

| Année | Masse après prorata en % de la masse annuelle |
|---|---:|
| 2024 | 97,6231 |
| 2025 | 98,1174 |
| 2030 | 98,1812 |
| 2040 | 99,5973 |
| 2070 | 99,6133 |

La correction retire proportionnellement plus à l'année de référence.
La grille est toujours mise à l'échelle des 398 759,7 M€ des dix secteurs
de la DREES en 2024. En 2025, sa masse passe de 411 278,1 à 413 360,5 M€.
Avec le rapport des périmètres de 2024, cela porte le montant comparé à
421 841,5 M€, contre 419 716,4 M€ auparavant.

En reconstituant les dix secteurs de 1990 à 2024, l'écart absolu moyen
tombe de 0,2976 à 0,2610 point de PIB. De 2000 à 2024, il passe de 0,2643
à 0,2108 point. Les poids utilisent la structure observée et le niveau
de 2024 est commun par construction. Ce test mesure la reconstitution
historique de la dépense.

## Ce que le financement du minimum permet d'estimer

Les [prestations des CPS](../../../data/reference/macro/prestations_non_contributives.csv)
donnent 4 941,15 M€ de minimum vieillesse en 2024. Les
[transferts de la Commission des comptes de la Sécurité sociale](../../../data/reference/macro/transferts_retraite.csv)
donnent les prises en charge de prestations du Fonds de solidarité
vieillesse (`fsv_prestations`), soit 4 325 M€ en 2024 et 4 625 M€ en 2025.
La différence de 616,15 M€ entre prestation et financement est supposée
stable pendant un an. Le minimum de 2025 est ainsi estimé à 5 241,15 M€.

| Année | Minimum des CPS en M€ | Variation du financement en M€ | Erreur d'estimation du minimum en M€ |
|---|---:|---:|---:|
| 2021 | 4 058,47 | −4 | −54,26 |
| 2022 | 4 261,78 | −132 | −335,31 |
| 2023 | 4 521,08 | +269 | +9,70 |
| 2024 | 4 941,15 | +417 | −3,07 |
| 2025 | Indisponible | +300 | Indisponible |

En 2022 les deux séries évoluent en sens opposé. Sur les quatre variations
connues, le financement donne une erreur absolue moyenne de 100,6 M€,
contre 50,1 M€ en suivant les dix secteurs. Sur les deux variations après
la rupture de 2022, ces erreurs sont de 6,4 et 78,2 M€. L'estimation de
2025 repose sur la continuité récente de ce financement. Son incertitude
peut être du même ordre que le gain mesuré sur ce poste.

Le compte consolidé du COR en 2024 vaut 406 941,119 M€ sur le PIB de
l'Insee. On en retire le minimum avant de faire croître le reste comme
la grille. On ajoute le minimum estimé une seule fois, puis on maintient
sa part dans la dépense à partir de 2025. En millions d'euros courants,

```text
D(t) = (406 941,119 − 4 941,15) × X(t) / X(2024)
       + 5 241,15 × X(t) / X(2025)
part(t) = D(t) / PIB(t)
```

Sans les deux transferts observés ou sans prestation initiale, le calcul
conserve le rapport global après prorata. Cette sensibilité donne
−0,0130 point en 2025 et +0,2771 en 2070. La correction du minimum améliore
donc la comparaison en 2025 et augmente légèrement l'écart absolu moyen
sur la projection, de 0,1385 à 0,1417 point.

## Résultats au champ du COR

Les trois premières colonnes de résultats et celle du COR sont en % du PIB.
Les deux dernières montrent l'estimation moins le COR en points de PIB.
La première colonne reprend le seul rapport des périmètres de 2024.

| Année | Avant | Avec les mois | Avec les mois et le minimum | COR | Écart avant | Écart après |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 14,0324 | 14,1034 | 14,1074 | 14,1164 | −0,0840 | −0,0090 |
| 2030 | 13,9911 | 14,0711 | 14,0751 | 14,0744 | −0,0833 | +0,0007 |
| 2040 | 14,1130 | 14,3984 | 14,4024 | 14,0439 | +0,0691 | +0,3585 |
| 2050 | 14,1653 | 14,4525 | 14,4565 | 14,3652 | −0,1999 | +0,0913 |
| 2060 | 14,5724 | 14,8690 | 14,8732 | 14,7366 | −0,1642 | +0,1366 |
| 2070 | 15,2659 | 15,5771 | 15,5815 | 15,3000 | −0,0341 | +0,2815 |

Sur les 46 années, **l'écart absolu moyen passe de 0,14555 à 0,14172
point**. La moyenne signée passe de −0,13454 à +0,12811 point. La grille
se situe sous le COR 4 années sur 46, contre 40 auparavant. Le plus grand
écart absolu atteint 0,35853 point en 2040.

Entre 2025 et 2070 la part du PIB augmente de 10,449 % après correction,
de 8,790 % avant correction et de 8,385 % au COR. Le rapport des indices
de croissance de la grille et du COR s'écarte donc de l'unité de +1,905 %
après correction, contre +0,374 % auparavant. L'essentiel de la différence
vient de la baisse de la fraction de l'année non servie aux nouveaux
retraités, visible dans le tableau des masses.

La [variante qui répartit les naissances dans l'année](../138/2026-10-24-etape-3-les-naissances-de-l-annee.md)
modifie aussi les têtes au 31 décembre. Ses pensions étant déjà proratisées,
on applique seulement le rapprochement des champs et le minimum. Elle donne
−0,0325 point en 2025, +0,2989 en 2070 et 0,1501 point d'écart absolu moyen.

## Le solde de 2024 reste à ventiler

Après les pensions obligatoires et le minimum, **6 661,239 M€** du compte
du COR reconstitué sur le PIB Insee restent sans attribution précise. Le
rapport de 2024 les contient déjà. Les ajouter à la dépense une seconde
fois surestimerait celle-ci. Le calcul conserve pour ce solde la même
croissance que les pensions.

Appliquer la part publiée par le COR au PIB du Panorama DREES ramènerait
ce montant à 4 535,056 M€. Les 2 126,183 M€ de différence mesurent la
sensibilité au choix du PIB. Il faudrait connaître le PIB exact du compte
du COR et ses charges consolidées par nature pour identifier les postes
restants. Les séries disponibles ne permettent pas de les imputer en bloc
aux frais de gestion.

## Périmètre du changement et vérifications

La [grille](../../../src/retraite_notionnelle/cout.py) garde les dates de
liquidation construites par le moteur. `Avenir.parts_pib_champ_cor` utilise
les rapports de service dans la comparaison affichée à la page Coût. Les
six scénarios conservent leur convention commune en années entières. Les
81 lignes annuelles, les soldes et les dettes des deux lectures ont été
comparés et restent identiques. La dérive du bilan se lit sur les masses
annuelles. La croissance de l'encart se lit sur la comparaison corrigée.

```sh
python scripts/diagnostic_perimetre.py
python scripts/verifier_perimetre.py
python -m pytest -q tests/test_perimetre.py tests/test_diagnostic_perimetre.py
```

Le [contrôle Catala](../../../catala/perimetre/depenses.catala_fr) dénombre
les mensualités pour les douze mois de départ avant, pendant et après
l'année de liquidation. Il recalcule ensuite les 46 parts de PIB à partir
des rapports de service du moteur et des séries de référence. Z3 vérifie
la formule du prorata, l'unicité du facteur, la prise en compte unique du
minimum et la conservation de la croissance des masses proratisées après
2025. Les contrôles formels portent sur les règles arithmétiques. Les
hypothèses de financement et de calendrier restent empiriques.

## Temps de calcul

Avec trois processus distincts et des caches vides par version, la médiane
de `memoire.cout()` suivie du calcul des parts passe de **43,59 à 41,46 s**
(−4,9 %). Les plages de temps se recouvrent, de 42,30 à 46,23 s avant et
de 40,65 à 44,56 s après. Ce petit échantillon ne démontre aucun gain de
vitesse. La relecture médiane du cache passe de 4,14 à 4,12 ms.

Une fois la simulation en mémoire, extraire les 46 parts passe de 27,8 à
66,1 µs de temps processeur, soit 38,2 µs de plus par série. On alterne
l'ordre des calculs sur 21 paires de 2 000 appels après une paire de
chauffe. Le navigateur lit la série déjà calculée.

Pour isoler l'agrégation des pensions, on fournit à `calculer_cout` la
même grille de carrières déjà simulée. La médiane du temps processeur du
processus Python passe de **8,51 à 9,58 s** (+12,5 %). La comparaison
recalcule les poids des groupes et la masse du système actuel pour les
81 années. Ce surcoût ne se retrouve pas à chaque affichage de la page.

Deux séries de quatre paires après chauffe alternent l'ancienne et la
nouvelle version, pendant la régénération des fichiers. Les médianes de
la première série passent de 7,74 à 9,58 s et celles de la seconde de
9,01 à 9,52 s. Le temps des sous-processus est exclu. La dispersion est
importante, de 7,09 à 12,15 s avant et de 7,68 à 13,10 s après.
