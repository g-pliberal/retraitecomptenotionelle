# Les choix de liquidation autour du taux plein

**La grille faisait partir 16 profils sur 19 au premier taux plein.** En
2024, aucun départ du régime général ne portait de décote ni de surcote.
La répartition entre plusieurs dates possibles rapproche les trois motifs
de départ des observations de la DREES. Elle réduit l’écart de dépense
au COR de **0,01719 point de PIB en 2038**. L’écart augmente de **0,01618
point en 2070**.

![Départs du régime général en 2024 et écart de dépense au COR de 2025 à 2070, avant et après correction](../../mesures/197/2026-12-29-les-comportements.svg)

[Écarts au COR et essais séparés](../../mesures/197/2026-12-29-les-comportements-cor.csv)
· [Âges par génération](../../mesures/197/2026-12-29-les-comportements-generations.csv)
· [Flux annuels](../../mesures/197/2026-12-29-les-comportements-flux.csv)
· [Références de la DREES](../../mesures/197/2026-12-29-les-comportements-drees.csv)
· [Étape précédente sur les premiers départs](2026-12-29-les-premiers-departs.md)

## Quels départs la grille manquait

Les deux versions répartissent les naissances sur les douze mois.
Les taux sont des parts des départs de droit direct de **2024** dans chaque
régime. Les taux de la CNAV utilisent les effectifs entiers de l’enquête
annuelle auprès des caisses de retraite pour la décote et la surcote.

| Régime et motif | Avant | Après | DREES |
|---|---:|---:|---:|
| Régime général, carrière longue | 5,96 % | 15,85 % | 17,44 % |
| Régime général, décote | 0 % | 10,50 % | 13,38 % |
| Régime général, surcote | 0 % | 16,38 % | 18,87 % |
| Fonctionnaires civils de l’État, carrière longue | 0 % | 7,81 % | 10,00 % |
| Fonctionnaires civils de l’État, décote | 0 % | 13,83 % | 18,40 % |
| Fonctionnaires civils de l’État, surcote | 0 % | 32,92 % | 37,60 % |
| CNRACL, décote | 0 % | 7,42 % | 9,50 % |
| CNRACL, surcote | 0 % | 20,57 % | 23,30 % |

La grille classe les résidents selon leur métier principal, en incluant
les indépendants et les contractuels dans le régime général. La DREES
compte les liquidants par caisse, y compris les résidents à l’étranger.
Un même assuré peut ouvrir des droits dans plusieurs caisses. Le régime
général représente ainsi 484 490 premiers départs dans la grille corrigée,
contre 648 346 liquidations à la CNAV. On compare les proportions sans
imposer ces effectifs à la grille.

La **génération 1957** sert au réglage. Après pondération à 65 ans, la
décote atteint 12,99 % au régime général pour 13,10 % observés, la
surcote 15,82 % pour 16,10 %. Les carrières longues passent de 0 à
13,66 % chez les fonctionnaires civils de l’État et à 17,47 % à la CNRACL
pour 14 % et 18 % observés. Tous régimes confondus, leur part passe
de 16,54 % à 19,90 % pour 24,50 % observés. Les résultats par génération
sont proches des données utilisées pour les construire. Le contrôle
sur les départs de 2024 mélange plusieurs générations.

## Comment chaque date est retenue

Le [calcul des comportements](../../../src/retraite_notionnelle/comportements.py)
s’applique à la comparaison des dépenses au champ du COR. Il laisse
inchangés les droits individuels à carrière et date données, ainsi que
les soldes et les dettes des scénarios de réforme. Chaque variante de
carrière passe dans le moteur de liquidation. La grille récupère ses
trimestres, son taux, sa majoration et les dates et montants propres
à chacune de ses pensions.

- **Carrières longues.** Dans le profil au Smic entré à 18 ans, la part
  entrée à 17 ans est estimée par le rapport des proportions ayant déjà
  cotisé à 17 et à 18 ans. Pour les emplois publics sédentaires, une
  variante commence à 19 ans. Les parts de 1957 évoluent comme la
  proportion ayant cotisé à 19 ans. La grille interpole les données
  masculines de l’EIC 2017 entre générations et maintient les valeurs
  aux bornes, dont la dernière en 1994. Elle ne retient la variante que
  si le moteur reconnaît une carrière longue et que la date ne recule
  pas. Elle conserve les départs déjà ouverts à ce titre.
- **Décote.** Il faut un droit ouvert avant le premier taux plein, à
  un taux inférieur et sans majoration. Quand deux dates sont possibles,
  46 % de ces départs ont lieu à l’ouverture du droit et 54 % au milieu
  de la période d’attente, arrondi au trimestre inférieur. Le partage
  vient de l’EIR 2020 pour la génération 1953. On pondère les deux
  fréquences de décote par la taille des classes d’âge, soit
  `31,2 × 13,8 / (31,2 × 13,8 + 26,6 × 19)`. Si la seconde date
  est impossible, seule la première est retenue.
- **Surcote.** La variante prolonge l’activité de deux ans après le plus
  tardif des deux seuils, âge légal de droit commun et premier taux plein.
  La DREES observe 7,7 à 8,4 trimestres moyens de surcote selon les trois
  régimes en 2024. Le moteur doit constater une majoration positive
  et une liquidation effectivement plus tardive. Une limite d’âge peut
  empêcher cette prolongation.

Les fréquences de décote et de surcote par régime et génération proviennent
des graphiques 4 et 5 de la fiche 17 du [panorama DREES 2026](https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse/panoramas-de-la-drees/261014-les-retraites-et-les-retraites-edition-2026).
Après 1957, la grille conserve les dernières observations, respectivement
13,1 % et 16,1 % au régime général, 15,8 % et 28,2 % dans la fonction
publique civile de l’État, 8,1 % et 17,3 % à la CNRACL. Le tableau 1 de
la fiche 18 donne les carrières longues de 1957 dans les deux versants
publics. La fiche 16 permet de vérifier les premiers départs par âge.

Le calcul répartit ces fréquences entre les seuls profils admissibles,
dans la limite de leur poids disponible. Les parts totalisent un par
profil et génération. Le calcul inclut les possibilités de départ après
2070 pour éviter de reporter leur poids sur les seules dates visibles.
Il recalcule les durées, les poids et les mois servis puis raccorde la
dépense au compte de 2024. Une personne conserve sa survie et compte
une seule fois au premier départ, même si plusieurs caisses paient.

L’inaptitude et la sortie d’invalidité conservent leurs règles. La grille
ne transpose pas ces fréquences aux régimes spéciaux ni aux exploitants
agricoles. Leur unique profil représente encore 100 % de carrières longues
en 2024 pour 26,15 % à la DREES. Ces limitations et le maintien des
fréquences après 1957 rendent les résultats lointains sensibles aux
hypothèses de carrière.

### Deux profils nés en janvier 1974

Dans l’EIC, 14,6 % des hommes de cette génération ont déjà cotisé à
17 ans et 32,4 % à 18 ans, parmi les affiliés avant 23 ans. Pour le
profil au Smic, le rapport de ces deux proportions donne 45,06 % de
départs à 60 ans au lieu de 62 ans. Le moteur reconnaît les deux
carrières longues. Pour le cadre, il distingue deux dates avec décote,
le premier taux plein et une prolongation de deux ans.

| Profil et date de première pension | Motif | Part du profil | Trimestres validés | Pension annuelle à l’ouverture en euros de 2026 |
|---|---|---:|---:|---:|
| Smic, février 2034 | Carrière longue | 45,06 % | 172 | 15 927 |
| Smic, février 2036 | Carrière longue | 54,94 % | 176 | 16 156 |
| Cadre, février 2038 | Décote | 16,22 % | 164 | 47 592 |
| Cadre, février 2039 | Décote | 19,04 % | 168 | 51 596 |
| Cadre, février 2040 | Taux plein | 46,42 % | 172 | 55 773 |
| Cadre, février 2042 | Surcote | 18,32 % | 180 | 60 677 |

Ce sont les pensions calculées avant pondération et correction collective
de durée. Les droits différés n’entrent qu’à leur propre date d’effet.
Les parts par profil sont des hypothèses du modèle, la DREES fournissant
les fréquences par régime et génération.

## Les départs par âge et par génération

Les [441 taux de première liquidation de la DREES](../../mesures/197/2026-12-29-les-premiers-departs-drees.csv)
couvrent les âges de 50 à 70 ans de 2004 à 2024. On applique les taux de
la DREES à la même population que les taux de la grille. L’erreur absolue
moyenne par âge baisse de 2,695 à 2,335 points (−13,36 %), mais l’erreur
absolue moyenne des totaux annuels augmente de 61 376 à 65 263 personnes
(+6,33 %). Des erreurs de signe opposé aux différents âges peuvent se
compenser dans le total. En 2024, on passe de 650 041 à 668 952 départs,
pour 683 862 sur la même pyramide.

Les départs précoces et les prolongations se compensent presque dans la
moyenne d’âge. Pour les générations 1971 à 1976, la grille donne 63,991
ans avant correction et 63,987 après, contre 64,359 au COR. L’avance
moyenne passe de 4,42 à **4,46 mois**. Pour la seule génération 1974,
elle passe de 5,08 à 5,10 mois. On utilise l’[extrait archivé](../../../tests/temoins/cor_age_depart_generations_2026.json)
de la figure 4.5 du [rapport du COR de juin 2026](https://www.cor-retraites.fr/sites/default/files/2026-06/Donn%C3%A9es_RA2026_P4_0.xlsx)
sans interpoler les générations manquantes.

En projection, tous âges compris, le modèle compte 842 664 puis
**844 391 premiers départs en 2038**. L’avance moyenne des années
2036–2038 sur 2039–2045 diminue de 28 325 à 22 845 départs par an.
Les séries examinées ne donnent pas de cible officielle de premiers
départs pour 2038.

## Pourquoi la dépense baisse en 2038

Malgré 1 727 entrées supplémentaires, le nombre de bénéficiaires à la
clôture diminue de 19 224 940 à 19 213 331. Les choix des générations
précédentes jouent aussi. Les mois dus représentent 19 172 469 années de
pension contre 19 185 181 auparavant. Avant raccord aux comptes, la masse
des pensions directes passe de 496,03 à 491,75 milliards d’euros en 2038,
et celle de 2024, qui sert de référence, de 409,59 à 406,54 milliards.
La hausse entre les deux années passe donc de 21,10 % à 20,96 %.
Après raccord, le modèle donne **14,31702 % du PIB en 2038** pour
**14,03720 % au COR**.

Les écarts sont calculés dans le sens modèle moins COR, en points de PIB.
La variation est calculée avant arrondi.

| Année | Avant | Après | Variation |
|---|---:|---:|---:|
| 2025 | −0,01708 | −0,00305 | +0,01404 |
| 2035 | +0,19855 | +0,17533 | −0,02321 |
| 2038 | +0,29702 | +0,27982 | −0,01719 |
| 2039 | +0,30168 | +0,28780 | −0,01388 |
| 2040 | +0,28564 | +0,27659 | −0,00905 |
| 2045 | +0,05435 | +0,05790 | +0,00354 |
| 2070 | +0,11522 | +0,13140 | +0,01618 |

**Le maximum reste en 2039.** Sur 2025–2070, l’écart absolu moyen passe
de 0,08944 à 0,08607 point (−3,77 %) et l’écart signé moyen de +0,04428
à +0,04486. L’erreur absolue moyenne baisse sur 2035–2045, de 0,21432 à
0,20580 point, puis augmente sur 2046–2070, de 0,03646 à 0,03669.

Chaque essai séparé repart de la grille initiale, recalcule les poids
et refait le raccord à 2024. Les effets ne s’additionnent donc pas.

| Choix introduit | Écart en 2038 | Écart en 2070 | Erreur absolue moyenne 2025–2070 |
|---|---:|---:|---:|
| Carrières longues seules | +0,29279 | +0,13036 | 0,08844 |
| Décote seule | +0,24852 | +0,03683 | 0,10005 |
| Surcote seule | +0,32881 | +0,18213 | 0,10779 |
| Ensemble | +0,27982 | +0,13140 | 0,08607 |

La décote réduit le plus l’écart en 2038. La surcote en compense une
partie. La [décomposition de l’écart](../../../scripts/diagnostic_ecart.py)
distingue deux questions.

- **Le niveau de 2038.** Sur +0,27982 point de PIB, la croissance du
  nombre de retraités contribue pour +0,18164, la pension moyenne
  rapportée au revenu d’activité pour −0,00050, le niveau de départ pour
  −0,00303 et les autres facteurs pour +0,10171. Entre les bornes du
  tableau 2.1 du COR, on estime les effectifs à partir de l’emploi et
  du rapport entre cotisants et retraités.
- **Le pic local.** La hauteur de 2038 au-dessus de la droite joignant
  2035 à 2045 passe seulement de 0,14173 à 0,13972 point. La pension
  relative explique encore 93 % de cette hauteur. Sa contribution à
  l’écart est proche de zéro en 2038, mais nettement négative en 2035
  et 2045. Cette décomposition comptable ne permet pas à elle seule de
  conclure à une erreur de calcul des pensions individuelles.

## Temps de calcul et contrôles

Trois processus indépendants par version ont exécuté `memoire.cout()`
puis `avenir.parts_pib_champ_cor(comptes)` en partant d’un répertoire
de cache vide. La médiane du temps écoulé passe de **49,01 s à 81,57 s**
(+32,56 s, soit **+66,4 %**). Les extrêmes sont 48,57–49,21 s puis
80,73–82,13 s. Le calcul des dossiers de liquidation et la pondération
des dates supplémentaires ont donc un coût important.

Avec le résultat en cache, la médiane de la seconde lecture de
`memoire.cout()` passe de 4,29 à 3,92 ms. À partir du résultat déjà
chargé, extraire les 46 parts de PIB prend 68,56 puis 68,02 µs de temps
processeur par appel (21 séries alternées de 1 000 appels, après chauffe).
Ces petites différences ne permettent pas de conclure à un gain.
Le site lit les résultats précalculés.

Le [programme Catala](../../../catala/representativite/comportements.catala_fr)
énumère les douze mois de naissance. Pour 8 738 comparaisons entre
une option et sa date de référence sur les exercices d’ouverture et
les exercices suivants, il retrouve le flux, le stock, la date moyenne,
les mois dus, les droits annuels à l’ouverture et les versements avant
revalorisation. [Z3](../../../scripts/verifier_comportements.py) vérifie
la conservation des parts, le décompte unique des entrées et les effets
du déplacement d’une date. Ces contrôles portent sur l’agrégation des
droits calculés. Ils ne valident pas les hypothèses de comportement.

Sur les 58 années de 2013 à 2070, les écarts résiduels de calage des
effectifs sont inférieurs à 0,00001 personne, ceux des parts de dépenses
à 0,00000003 point de pourcentage. Les 81 lignes du bilan, les soldes
et les dettes restent identiques.

### Reproduire les mesures

À la racine du dépôt, avec l’environnement Python du projet, Node,
Catala et le module Python de Z3, les commandes suivantes utilisent
les données locales.

```sh
python scripts/diagnostic_comportements.py
python scripts/diagnostic_comportements.py --csv profils
python scripts/diagnostic_comportements.py --csv generations
python scripts/diagnostic_comportements.py --csv flux
python scripts/diagnostic_comportements.py --csv cor
python scripts/diagnostic_ponderation.py --controles-comportements
python scripts/diagnostic_ecart.py --cohortes
python scripts/verifier_comportements.py
python scripts/verifier_ecart.py
python scripts/verifier_perimetre.py
```

Pour vérifier les 192 observations des fiches 17 et 18 à partir des
classeurs originaux, lancer `python scripts/fetch/drees_comportements.py --verifier`.
L’option `--fichier classeurs.zip` permet d’utiliser une archive locale.
