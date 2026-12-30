# Les salaires de référence et les points expliquent-ils le pic de 2038 ?

**L’écart de 2038 baisse de 0,0100 point de PIB, mais le pic subsiste.**
La grille estime la dépense à **14,3218 % du PIB**, contre 14,0372 % au
COR. Le salaire annuel moyen (SAM) était légèrement surestimé en projection.
Les trois profils avaient acquis le bon nombre de points Agirc-Arrco.
Le calcul des versements décalait la hausse de novembre.

[Les 33 départs en CSV](../../mesures/197/2026-12-29-les-salaires-et-les-points.csv)
· [Les 46 écarts annuels et leurs variations](../../mesures/197/2026-12-29-les-salaires-et-les-points-cor.csv)
· [Étape précédente sur les durées et les interruptions](2026-12-29-les-durees-et-les-interruptions.md)

Les chiffres de cette étape précèdent le [contrôle des poids et des générations](2026-12-29-les-poids-et-les-generations.md).

## Ce que les trois assurés liquident en février 2038

Les salaires annuels sont en euros courants de 2038. Les deux dernières
colonnes sont en euros constants de 2026, avant les facteurs de durée et de
pondération propres à la comparaison macroéconomique.

| Profil et génération | SAM avant | SAM corrigé | Points unifiés | Agirc-Arrco par mois à l’ouverture | Supplément versé en 2038 |
|---|---:|---:|---:|---:|---:|
| Cadre, 1972 | 59 174,50 | 58 955,52 | 23 096,77 | 2 625,16 | +83,48 |
| Salarié au salaire moyen, 1974 | 57 695,90 | 57 483,66 | 6 112,54 | 694,75 | +22,10 |
| Carrière interrompue, 1974 | 52 595,25 | 52 405,66 | 4 890,34 | 555,83 | +17,68 |

Le cadre liquide à 66 ans, les deux autres à 64 ans. Pour chaque départ
de 2035 à 2045, le contrôle reconstitue la rémunération brute à partir du
salaire moyen, du profil par âge et catégorie et de la fraction travaillée.
Il compare chaque année au moteur. Le salaire moyen et le plafond projetés
progressent au même rythme à partir de 2027. Leur rapport reste proche de
89,34 % en 2038. Les profils de salaire reposent sur des observations par
âge, sans suivi longitudinal de ces générations. Le COR ne fournit pas de
cible de salaire pour chacun de ces trois profils en 2038.

### Salaire de référence de la Cnav

On plafonne le salaire de chaque année avant sa revalorisation. On retire
l’année du départ et on classe les années validées. En 2038, le cadre
atteint le plafond pour les 25 années retenues, le salarié moyen pour 7 sur
25 et la mère de deux enfants pour aucune des 23 années retenues. Les cinq
années d’assurance vieillesse des parents au foyer (AVPF) sont inscrites au
compte et restent hors de la sélection. **Aucune des 33 sélections ne
change.** La pension de base mensuelle à taux plein baisse respectivement de
9,12 €, 8,84 € et 8,20 € en euros de 2038, surcote parentale comprise.

La différence vient du cumul des revalorisations. Les dix colonnes de
[coefficients publiés](../../../data/reference/legislation/revalorisation_salaires.csv)
d’octobre 2017 à janvier 2026 donnent 769 observations communes à deux
colonnes successives. Tronquer le produit au millième à chaque hausse
reproduit les 769 coefficients. Arrondir au plus proche en manque 369.
Ainsi le salaire de 2023 passe de 1,076 à 1,085 en janvier 2026, car
1,076 × 1,009 vaut 1,085684. La hausse de janvier 2023 s’applique après
celle de juillet 2022, à raison de 0,8 % supplémentaires.

Les colonnes publiées restent prioritaires. Pour la suite, les moteurs
Python et JavaScript conservent le taux de prix du scénario et prolongent
la troncature annuelle. À 1,75 %, deux hausses donnent 1,017 puis 1,034.
**Il s’agit d’une convention de projection.** Les futurs coefficients
officiels et leurs taux ne sont pas connus. Le calcul conserve la pleine
précision des prix, des salaires et des points eux-mêmes.

### Droits acquis et mois payés par l’Agirc-Arrco

Le contrôle indépendant reprend les tranches, les plafonds proratisés,
les taux d’acquisition, les prix d’achat, la garantie minimale de points
et les conversions Arrco et Agirc. Il vérifie le relevé par année et
par lignée avant de comparer les pensions à l’ouverture. Les cinq années
d’AVPF n’apportent pas de points. L’écart maximal entre le calcul Catala
et le moteur sur les 33 droits annuels est inférieur à 0,000001 €.

Le [scénario de projection](../../../data/reference/macro/hypotheses_projection.yaml)
distingue le prix d’achat en janvier de la valeur de service en novembre.
En 2038, la hausse de service passe de 1,29 % à 1,59 %. Le point vaut
1,679571 € en février puis 1,706276 € en novembre, en euros de 2038.
Un départ en février ouvre neuf mensualités au premier tarif et deux au
second. Le calcul annuel conservait le premier tarif onze mois, puis
enchaînait les variations de fin d’année. Deux personnes détenant le même
nombre de points pouvaient donc percevoir des montants différents des
années après leur départ.

La comparaison au COR remplace désormais la valeur du mois d’ouverture
par celle de chaque mois payé. Elle reprend aussi les valeurs historiques,
les changements d’unité et les fusions. À points égaux, les 33 liquidations
retrouvent la même pension sur les douze mois de 2046. Le calcul annuel
du bilan des six systèmes conserve sa convention en années entières.
La correction du SAM s’applique au moteur individuel et au bilan dès
qu’un salaire utilise les coefficients projetés.

## Effet sur la dépense comparable

Les écarts sont calculés dans le sens modèle moins COR, en points de PIB.
La trajectoire officielle du système actuel utilisée par le site reste
celle du COR. Le tableau compare la trajectoire propre du modèle à champ
et PIB comparables, avec raccord en 2024.

| Année | Modèle corrigé, % du PIB | COR, % du PIB | Écart avant | Écart après |
|---|---:|---:|---:|---:|
| 2025 | 14,1224 | 14,1164 | +0,0057 | +0,0060 |
| 2035 | 14,1930 | 13,9888 | +0,2110 | +0,2042 |
| 2038 | 14,3218 | 14,0372 | +0,2946 | +0,2846 |
| 2040 | 14,2992 | 14,0439 | +0,2685 | +0,2553 |
| 2045 | 14,1876 | 14,1647 | +0,0449 | +0,0229 |
| 2065 | 14,9001 | 15,0374 | −0,0821 | −0,1373 |
| 2070 | 15,3568 | 15,3000 | +0,1175 | +0,0568 |

Le fichier annuel garde la mesure initiale et les variations successives.
À chaque étape, le calcul refait les pondérations par groupes de régimes
et le raccord sur la même grille.

| Modification appliquée en 2038 | Variation en points de PIB |
|---|---:|
| Calendrier de l’ensemble des pensions Agirc-Arrco | +0,001514 |
| SAM des 33 départs étudiés, dont 12 déjà liquidés | −0,003832 |
| SAM des autres générations des trois profils | −0,003211 |
| SAM des autres profils | −0,004499 |
| **Total** | **−0,010028** |

Le découpage dépend de l’ordre des étapes. Les calculs remplacent
successivement les droits de la grille initiale par les droits corrigés.
La variation du SAM pour l’ensemble des profils atteint −0,011543 point.

### Effet direct des 33 départs à pondérations constantes

Une seconde mesure conserve les poids corrigés, les effectifs et les
autres droits. Elle isole les pensions des 33 départs sans recalage.
Elle ne s’ajoute pas au tableau précédent. Au cours de 2038, seules
les générations parties de 2035 à 2038 ont un versement.

| Profil | SAM | Calendrier Agirc-Arrco | Total en points de PIB |
|---|---:|---:|---:|
| Cadre | −0,000825 | +0,000145 | −0,000680 |
| Salarié au salaire moyen | −0,000760 | +0,000033 | −0,000727 |
| Carrière interrompue | −0,000703 | +0,000026 | −0,000677 |
| **Ensemble** | **−0,002288** | **+0,000204** | **−0,002084** |

### Pourquoi le pic reste présent

L’excès de l’écart en 2038 au-dessus de la droite joignant 2035 à 2045
passe de **0,13344 à 0,13480 point**. La baisse de niveau liée au SAM
s’accentue avec les années. Elle touche davantage 2045 que 2038.
Sur la courbe du modèle, la contribution des trois profils à cet excès
atteint 0,10697 point sur 0,13043. Le COR contribue pour −0,00437 point.
La décomposition de l’écart attribue 0,11809 point à l’évolution de la
pension moyenne relative, soit 87,6 % de l’excès. Le calcul ne permet pas
de ventiler la cible du COR entre les profils ni d’attribuer ce résidu
à une erreur sur leurs salaires.

| Intervalle | Écart absolu moyen avant | Après, en points de PIB |
|---|---:|---:|
| 2035–2045 | 0,2072 | 0,1934 |
| 2046–2070 | 0,0370 | 0,0686 |
| 2025–2070 | 0,0835 | 0,0970 |

Le biais signé sur 2025–2070 se rapproche de zéro, de +0,0430 à +0,0150
point. L’erreur absolue augmente, car la baisse creuse les sous-estimations
après 2045. Le salaire des carrières futures demeure une hypothèse sensible.

## Contrôles et temps de calcul

Avec Catala et Z3, les commandes suivantes contrôlent les deux calculs,
puis produisent le détail individuel, les effets directs à poids constants,
la contribution des profils au pic et les écarts annuels.

```sh
python scripts/verifier_salaires.py
python scripts/verifier_droits_points.py
python scripts/diagnostic_salaires.py
python scripts/diagnostic_salaires.py --impact
python scripts/diagnostic_carrieres.py --pic
python scripts/diagnostic_ecart.py --csv
```

Catala recalcule les reports au compte, la sélection et la moyenne, puis
les points et le montant servi au départ. Z3 contrôle les propriétés de
la troncature et de la sélection, la partition des tranches et les mois
dus avant et après novembre, y compris les naissances étalées. Ces
contrôles ne valident pas la représentativité statistique des profils.

Sur la même machine, trois processus par version partent d’une mémoire
de calcul vide. La mesure comprend le calcul complet de la page Coût
et la comparaison au COR, hors contrôles externes.

| Mesure | Avant | Après |
|---|---:|---:|
| Temps médian à froid | 48,21 s | 47,93 s |
| Minimum et maximum | 47,93 à 48,91 s | 47,61 à 50,42 s |
| Lecture du calcul déjà enregistré, médiane | 3,85 ms | 3,52 ms |
| Extraction des parts de PIB en mémoire, médiane | 39,86 µs | 40,06 µs |

L’extraction en mémoire utilise 21 séries alternées de 1 000 appels et
le temps processeur. La variation de −0,57 % à froid reste dans la
dispersion des mesures. Ces essais ne montrent pas de gain de vitesse
établi.
