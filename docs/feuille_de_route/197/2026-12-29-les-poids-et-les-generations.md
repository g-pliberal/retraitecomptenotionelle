# Quel rôle jouent les poids et le renouvellement des générations en 2038 ?

**Les poids annuels des profils expliquent 0,0191 point sur les 0,1325 point
de PIB du pic local de 2038.** La grille compte davantage de départs en
2036–2038 qu’en 2039–2045, pour des pensions d’entrée très proches.
L’écart au COR atteint son maximum en 2038 alors que les départs ont déjà
commencé à diminuer.

Le contrôle a révélé une erreur de comptage. En 2038, le réglage du RCI
ajoutait involontairement 19 316 bénéficiaires à la Cnav dans le calcul
au mois. Une fois ce défaut corrigé, **l’écart de 2038 augmente** de
0,0193 point. L’erreur absolue moyenne diminue de 7,2 % sur 2025–2070.

[Les 46 écarts annuels au COR](../../mesures/197/2026-12-29-les-poids-et-les-generations-cor.csv)
· [Les 209 départs par profil et génération](../../mesures/197/2026-12-29-les-poids-et-les-generations-entrees.csv)
· [Étape précédente sur les salaires et les points](2026-12-29-les-salaires-et-les-points.md)

![Écarts au COR avant et après correction des poids, de 2025 à 2070](../../mesures/197/2026-12-29-les-poids-et-les-generations.svg)

Les résultats de cette étape précèdent la [comparaison des premiers
départs au COR et à la DREES](2026-12-29-les-premiers-departs.md).
Cette dernière compte les premiers départs à la clôture avec les poids
de chaque année. Le relevé ci-dessus garde les effectifs moyens à poids fixes.

## Ce que le réglage déplaçait

Chaque année, la grille répartit les dépenses entre groupes de régimes,
puis ajuste le poids de l’artisan au nombre de bénéficiaires du RCI.
Les premières opérations utilisent des survies relatives fixes. Au moment
de verser les pensions, le moteur recalcule la survie moyenne de chaque
génération avec les nouveaux poids des profils. Ce changement de
dénominateur déplaçait les effectifs et les parts que l’on voulait conserver.

| Contrôle au 31 décembre 2038 | Avant correction | Après correction | Référence |
|---|---:|---:|---|
| Retraités distincts | 19 301 109 | 19 301 290 | Grille avant réglage du RCI |
| Bénéficiaires de la Cnav | 17 414 250 | 17 394 934 | Grille avant réglage du RCI |
| Bénéficiaires du RCI | 1 860 483 | 1 860 483 | Cible du RCI |

Les deux premières références sont internes au modèle. Une même personne
peut toucher la Cnav et le RCI. Les comptes des caisses ne s’additionnent
donc pas. La part des complémentaires s’écartait de sa cible de −0,00299
point de **répartition des dépenses**, une unité différente du point de PIB.

Pour chaque génération, on note `T = Σ wᵢ` la somme des poids et
`V = Σ wᵢ sᵢ` celle des poids multipliés par les survies. Si V est positif,
le facteur relatif est `rᵢ = sᵢ T / V`. Sinon les poids restent inchangés.
Pour une quantité individuelle aᵢ, le total A de la génération vaut
`Σ wᵢ aᵢ rᵢ`. Sa dérivée par rapport au poids du profil i vaut
`aᵢ rᵢ + (A / T) (1 − rᵢ)`. Le second terme tient compte des autres profils,
y compris ceux qui n’ont pas encore liquidé.

Le [calcul des poids](../../../src/retraite_notionnelle/calage_cohortes.py)
part du premier réglage, RCI compris. À chaque itération, il minimise la
somme des variations de poids au carré divisées par les poids du premier
réglage, sous les contraintes linéarisées. Il recalcule les survies jusqu’à
retrouver la somme des poids, les trois effectifs et les parts de dépense.
Les cibles de répartition viennent du premier réglage sur les comptes de la
DREES jusqu’en 2024, puis des six groupes du COR. La masse totale reste libre.

De 2013 à 2070, une seconde lecture des pensions effectivement servies
retrouve les trois effectifs à moins de 0,001 personne et chaque part à
moins de 0,00000003 point de répartition. La correction porte sur la
comparaison au mois de service. Les pensions individuelles, la série
officielle du COR et le bilan des six systèmes restent inchangés.

## Niveau de l’écart et forme du pic

Les écarts sont signés, modèle moins COR, en points de PIB. Le raccord de
2024 et les mois servis sont recalculés pour chacune des deux séries.

| Année | COR, % du PIB | Modèle corrigé, % du PIB | Écart avant | Écart après |
|---|---:|---:|---:|---:|
| 2025 | 14,1164 | 14,1246 | +0,0060 | +0,0082 |
| 2035 | 13,9888 | 14,2126 | +0,2042 | +0,2238 |
| 2038 | 14,0372 | 14,3411 | +0,2846 | +0,3039 |
| 2040 | 14,0439 | 14,3201 | +0,2553 | +0,2762 |
| 2045 | 14,1647 | 14,2136 | +0,0229 | +0,0489 |
| 2065 | 15,0374 | 14,9406 | −0,1373 | −0,0968 |
| 2070 | 15,3000 | 15,4001 | +0,0568 | +0,1001 |

| Erreur absolue moyenne en points de PIB | Avant | Après |
|---|---:|---:|
| 2035–2045 | 0,19339 | 0,21528 |
| 2046–2070 | 0,06862 | 0,04335 |
| 2025–2070 | 0,09705 | 0,09007 |

L’erreur signée moyenne sur les 46 années passe de +0,01503 à +0,04208 point.
La correction relève la série, ce qui réduit beaucoup des sous-estimations
après 2045 et accentue les surestimations autour de 2038.

Pour mesurer le **pic local**, on retranche de l’écart de 2038 la droite
entre 2035 et 2045, soit `e₂₀₃₈ − 0,7 e₂₀₃₅ − 0,3 e₂₀₄₅`. Cette distance
passe de +0,13480 à +0,13253 point. L’écart en 2045 augmente plus qu’en
2038, ce qui relève la droite. La courbure du modèle vaut +0,12816 point
et celle du COR −0,00437 point.

### Les poids annuels et les survies relatives

À chaque date, on conserve la population de chaque génération, les
liquidations, les revalorisations et la conversion en points de PIB de
l’année. On fait varier séparément les poids des profils et les survies
propres à chaque profil dans sa génération. Les survies sont toujours
normalisées avec les poids de la variante.

| Courbure du modèle en points de PIB | Survies de 2035 | Survies de l’année |
|---|---:|---:|
| Poids de 2035 | +0,08673 | +0,10900 |
| Poids de l’année | +0,10578 | +0,12816 |

En prenant la moyenne des deux ordres d’introduction, la variation des
poids ajoute **0,01910** point et celle des survies **0,02233** point.
Avec les deux facteurs fixes, **0,08673** point subsiste. Cette composante
inclut le renouvellement des générations, les changements de droits et
d’indexation ainsi que le PIB. On ne peut pas l’attribuer entièrement à
la démographie. Les 0,01910 point représentent 14,4 % du pic local.
Ce calcul mesure le rôle des poids une fois le modèle corrigé. La variation
de 0,01929 point du niveau en 2038 mesure l’effet de la correction.

### Ce que les départs apportent à la courbure

Une autre décomposition prend comme poids effectif w le produit du poids
du profil par sa survie relative. Avec m la masse avant pondération, les
variations depuis 2035 se répartissent exactement en
`w₀ Δm + m₀ Δw + Δw Δm`. Ces trois contributions sont une autre lecture
de la même courbure. Elles ne s’ajoutent pas au tableau précédent.

| Première liquidation | Masse à poids fixes | Poids à masse fixe | Interaction | Total en points de PIB |
|---|---:|---:|---:|---:|
| Au plus tard en 2035 | −0,07659 | −0,01568 | +0,05879 | −0,03348 |
| 2036–2038 | +1,36747 | 0 | +0,00148 | +1,36895 |
| 2039–2045 | −1,20415 | 0 | −0,00316 | −1,20731 |
| Ensemble | +0,08673 | −0,01568 | +0,05710 | +0,12816 |

Les entrées postérieures à 2038 relèvent le niveau de 2045, d’où leur
signe négatif. Les trois profils déjà étudiés contribuent ensemble pour
+0,10363 point à la courbure du modèle. Le cadre apporte +0,04713,
le salarié au salaire moyen +0,02958 et la carrière interrompue +0,02691.

On garde maintenant les poids et les survies relatives de 2035 pour
comparer les premiers départs. Chaque personne compte une fois, avec
l’effectif moyen de sa génération pendant l’année. La pension mensuelle
brute inclut les droits directs ouverts au premier départ, après prise en
compte de la durée. La masse du premier exercice tient compte des mois
dus et des revalorisations. Les moyennes de pension sont pondérées par
les effectifs.

| Période | Départs par an | Pension mensuelle en euros 2026 | Premier exercice, points de PIB par an |
|---|---:|---:|---:|
| 2036–2038 | 855 885 | 2 238,12 | 0,59919 |
| 2039–2045 | 827 466 | 2 236,13 | 0,55293 |

La première période compte **28 419 départs de plus par an** pour une
pension supérieure de 1,99 € par mois. Les trois profils représentent
18 190 de ces départs supplémentaires, soit 64 %. Leur pension moyenne
est même plus basse sur la première période, à 3 043,37 € contre 3 056,15 €.
Le volume décroît dès 2036, avec 867 673 départs en 2036, 857 117 en 2037
et 842 864 en 2038. Les pensions déjà ouvertes continuent de peser après
l’année du départ.

Pour chaque profil, l’âge atteint l’année du premier départ reste le même
de 2035 à 2045. Le cadre atteint 66 ans, les deux autres salariés 64 ans.
À poids de 2035, le nombre de départs est le produit de la population
moyenne P de la génération et du poids effectif w. La survie relative
de 2035 varie encore d’une génération à l’autre. On attribue à la population
`(P − P₀) (w + w₀) / 2` et à la survie relative `(w − w₀) (P + P₀) / 2`,
avec 2035 pour origine, puis on compare les moyennes des deux périodes.

Sur les 28 418,59 départs annuels supplémentaires de la grille, **27 640,09
viennent de la taille des générations** et 778,50 de la survie relative.
La proportion de 97,3 % porte sur le nombre de premiers départs à poids
fixes. La valider demande de comparer les flux par génération et âge
aux premiers départs observés ou projetés indépendamment de la grille.

## Sensibilité et contrôles

Les effectifs et les parts des régimes ne déterminent pas les 19 poids.
En repartant directement des poids antérieurs au réglage du RCI, les mêmes
contraintes donnent +0,23621 point en 2038 et une erreur absolue moyenne
de 0,11893 point sur 2025–2070. Le calcul retenu conserve le premier
réglage comme référence pour limiter la correction aux écarts constatés.
Aucun des deux calculs ne prend le niveau de dépense du COR pour cible.

[Catala](../../../catala/representativite/ponderation.catala_fr) retrouve
les trois effets, les niveaux et la courbure pour 1 902 couples profil et
génération aux trois dates, soit 5 706 lignes. Z3 vérifie les identités de
variation et de courbure et la conservation des effectifs lors de la
normalisation des survies. Ces preuves portent sur les identités de calcul.
La représentativité des profils reste une hypothèse empirique.

Sur la même machine, trois processus par version avec cache vide donnent
une médiane de **46,81 s avant et 49,55 s après**, soit +5,85 % pour
`memoire.cout()` suivi du calcul des parts de PIB. Les temps vont de
46,79 à 47,15 s puis de 48,13 à 50,68 s. Sur un résultat déjà en mémoire,
l’extraction des 46 parts prend 64,8 puis 64,4 µs en médiane sur 21 blocs
alternés de 1 000 appels. Les 81 lignes annuelles, les soldes et les dettes
ont été comparés entre les deux versions.

Depuis la racine du dépôt, avec Catala dans le chemin de recherche et
les dépendances Python de vérification installées, les commandes suivantes
reproduisent le diagnostic, les contrôles et les deux relevés.

```sh
python scripts/diagnostic_ponderation.py
python scripts/diagnostic_ponderation.py --survies
python scripts/diagnostic_ponderation.py --controles
python scripts/diagnostic_ponderation.py --entrees
python scripts/diagnostic_ponderation.py --demographie
python scripts/diagnostic_ponderation.py --cor
python scripts/verifier_ponderation.py
python -m pytest -q tests/test_calage_cohortes.py tests/test_verifier_ponderation.py
```
