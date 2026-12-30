# Les liquidations différées et les ex-conjoints en réversion

**En 2024, la simulation retrouve 9 436 des 38 910 entrées qui manquaient,
soit 24,3 % de l’écart.** En partant de fin 2020, elle prévoit 229 126
attributions pour 258 600 observées par la DREES. Elle en manque encore
29 474. Sur les quatre années de contrôle, l’erreur absolue relative
moyenne sur les entrées passe de **8,12 % à 5,16 %**.

Le résultat sur la dépense totale va dans l’autre sens. L’écart absolu
moyen au COR passe de **0,2167 à 0,2689 point de PIB** sur 2025–2070.
Le calcul précédent sous-estimait la part des réversions, ce qui
compensait une partie de la surestimation du reste des dépenses.
Les deux projections partagent les mêmes pensions directes et le même PIB.

![Entrées simulées face à la DREES sur quatre ans et écarts de dépenses au COR jusqu’en 2070](../../mesures/197/2026-12-30-reversion-differee.svg)

[Contrôle sur 2021–2024](../../mesures/197/2026-12-30-reversion-differee-retrospective.csv) ·
[46 comptes annuels et six variantes](../../mesures/197/2026-12-30-reversion-differee.csv) ·
[Calcul précédent](2026-12-30-reversion-autonome.md)

## Entrées prévues à partir de fin 2020

Les deux calculs utilisent les droits et les entrées de 2017 à 2020 pour
le calage. Le module utilise la démographie du millésime actuel, y compris
la mortalité observée. La pension réelle de référence des entrants reste
constante. Les observations de pensions, d’âges de départ et de
bénéficiaires postérieures à 2020 sont exclues de la prévision. Il
s’agit d’un test rétrospectif conditionnel à la démographie.

| Année | DREES | Avant | Avec délais et ex | Écart avant | Écart après |
|---|---:|---:|---:|---:|---:|
| 2021 | 243 600 | 236 339 | 241 066 | −2,98 % | −1,04 % |
| 2022 | 245 400 | 235 364 | 241 735 | −4,09 % | −1,49 % |
| 2023 | 246 600 | 221 035 | 230 073 | −10,37 % | −6,70 % |
| 2024 | 258 600 | 219 690 | 229 126 | −15,05 % | −11,40 % |

### D’où vient la correction de 2024 ?

| Calcul successif, recalé sur les mêmes années | Entrées | Variation sur l’étape précédente |
|---|---:|---:|
| Droit immédiat au décès, sans distinction des ex | 219 690 | — |
| Ex-conjoints distingués, toutes les prises d’effet immédiates | 228 095 | +8 404 |
| Ajout du report de décembre | 228 834 | +739 |
| Ajout de l’attente de la retraite propre des ex encore jeunes | 229 126 | +293 |

Les variations sont calculées avant arrondi. L’effet attribué à chaque
étape dépend de l’ordre des changements. Le report de décembre seul,
sans ex-conjoints distincts, donne 220 432 entrées.

Parmi les 229 126 personnes, le modèle attribue **35 691 entrées à
des ex-conjoints** et **19 772 à des décès antérieurs**. Ces deux
ensembles se recoupent pour 4 185 personnes. L’ancien coefficient global
couvrait déjà une partie des deux populations. On ne peut donc pas ajouter
ces effectifs au calcul initial.

### Le stock masque des erreurs sur les flux

Sur quatre ans, le modèle prévoit 942 000 entrées pour 994 200 observées.
Il donne aussi 923 809 sorties pour un solde implicite de 968 450, calculé
avec les stocks et les attributions de la DREES. Les 44 641 sorties
manquantes compensent en partie les 52 200 entrées manquantes. La cohérence
du stock final ne suffit donc pas à valider les entrées.

| Erreur absolue relative moyenne sur 2021–2024 | Avant | Après |
|---|---:|---:|
| Nouvelles attributions | 8,12 % | 5,16 % |
| Bénéficiaires fin décembre | 0,46 % | 0,50 % |
| Masse annualisée fin décembre | 2,27 % | 2,41 % |

Fin 2024, l’écart sur le stock passe de −0,87 % à −0,17 % et celui sur
la masse de −0,34 % à +0,21 %. Les écarts plus élevés en 2021–2023
expliquent la dégradation des moyennes. En 2024, les entrées observées
augmentent de 12 000 par rapport à 2023, alors que le modèle prévoit
une baisse de 946. Les séries agrégées ne permettent pas d’attribuer
cette divergence aux seuls délais. Le prochain contrôle utile consiste
à comparer les nouvelles attributions et les sorties par âge et par
caisse, en distinguant première réversion et nouvelle caisse d’un
bénéficiaire déjà compté.

## Méthode de calcul

Le [module](../../../scripts/reversion_differee.py) distingue l’année du décès,
l’année de prise d’effet et les droits en cours de service. Il prolonge
le [calcul sur les actifs](2026-12-30-calage-activite.md). L’option
`--sans-regimes` de [projection_activite.py](../../../scripts/projection_activite.py)
rejoue ce calcul. La projection courante y ajoute le
[suivi des entrées et sorties par âge et par régime](2026-12-30-reversion-regimes.md). Les six systèmes de la page Coût et la conservation
des réversions déjà servies dans le scénario 6 gardent leurs conventions.

### Date d’effet et survie en attente

Le [dictionnaire EIR, variable ENTDR](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/docs/assets/Variables_EIR_Inaptes.csv#L166-L178)
retient la date d’effet. Une demande traitée tardivement peut donner lieu
à un rappel. Retarder toutes les pensions du délai de traitement de la
caisse déplacerait à tort ces entrées.

- **Mois suivant.** Selon la règle du [régime général](../../../data/reference/regles/reversion.yaml)
  et l’article [R. 353-7](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000020082988),
  une demande présentée à temps peut prendre effet au premier jour du
  mois suivant le décès. Le calcul agrégé retient des décès uniformes
  dans l’année. Un douzième des droits autrement immédiats passe donc
  à l’exercice suivant. Cette approximation mensuelle ne décrit pas
  chaque régime.
- **Demande d’un ex-conjoint.** Faute d’observations de la date à
  laquelle l’ex-conjoint apprend le décès, le calcul central suppose qu’un
  ex-conjoint encore en dessous de l’[âge conjoncturel de départ de son sexe](../../../data/reference/macro/age_conjoncturel_depart.csv)
  découvre son droit à sa retraite. C’est une hypothèse de comportement.
  Les deux âges entiers voisins reçoivent les poids qui reproduisent
  l’indicateur de l’année du décès. Les derniers âges connus sont
  reconduits, soit 62,74 ans pour les femmes et 62,08 ans pour les hommes
  en 2020, puis 63,29 et 62,59 ans pour la projection partant de 2024.
  Le report de décembre ne se cumule pas avec un report déjà acquis.
- **Attente.** Les droits en attente vieillissent par âge et sexe.
  Seuls les survivants à l’échéance entrent dans le stock payé.
  Chaque année, la file de clôture vaut la file initiale augmentée des
  reports et diminuée des décès en attente et des attributions différées.
  Les nouveaux reports sont déjà nets des décès de l’année. Quatre
  exercices avant le premier exercice de calage permettent de reconstituer
  la file initiale. En janvier 2025, elle compte 23 067 dossiers.

Le modèle conserve la convention de service en moyenne des deux clôtures.
Il estime l’année d’entrée et ne reconstitue pas les rappels mensuels.

### Ex-conjoints et partage des montants

L’[INSEE](../../../data/reference/macro/etat_matrimonial.csv) compte les
personnes légalement mariées, divorcées, veuves et célibataires par âge et
sexe jusqu’à janvier 2020. Une personne divorcée peut percevoir un droit
dérivé. Pour les femmes de 60 ans et plus, la [DREES](../../../data/reference/macro/reversion_beneficiaires.csv)
estime la part percevant une réversion à 31,3 % fin 2019, contre 29,23 %
de veuves légales dans le tableau de janvier 2020. Les millésimes des
populations diffèrent. L’écart ne mesure pas directement les droits
des ex-conjointes.

Les fichiers ne relient pas les mariages successifs. Les conventions
suivantes servent à estimer une exposition collective.

1. Le calcul des couples actuels reste inchangé. Pour les unions dissoutes,
   on rapproche les divorcés des deux sexes selon l’écart d’âge du modèle,
   2,6 ans, réparti entre deux et trois ans. Le tableau commence à 60 ans.
   Chaque paire potentielle est supposée en vie au seuil des 60 ans de
   la femme. On réduit chaque effectif de divorcés de la mortalité cumulée
   de l’ex-partenaire depuis ce seuil, avec les taux de l’année pour
   l’initialisation. Après janvier 2020, les deux survivants vieillissent
   ensemble. Les nouveaux effectifs au seuil évoluent selon la population
   des âges concernés, à proportion de divorcés constante.
2. On rapproche autant que possible les divorcés des deux côtés d’une
   même génération de couples. La partie qui ne trouve pas de contrepartie
   sert à estimer les unions où le défunt a pu se remarier. Les concours
   sont plafonnés au nombre de conjoints survivants du même âge et sexe.
   Un écart entre les deux marges peut aussi provenir des écarts d’âge
   réels, de migrations ou de décès antérieurs.
3. En cas de concours, la [règle de partage](../138/2026-10-09-etape-4-partage-et-remariage.md)
   répartit un droit au prorata des durées des mariages. On retient deux
   durées égales en l’absence d’historiques. Un ex isolé reçoit une unité
   de droit. Deux titulaires se partagent une seule unité dès le décès,
   même si leurs prises d’effet diffèrent. Le module distingue le nombre
   de personnes du nombre de droits entiers qui servent au calcul en euros.
4. Le calage commun reprend les quatre derniers exercices connus de
   la [DREES](../../../data/reference/macro/reversion_drees.csv). Il rapporte
   les entrées de chaque sexe, estimées par solde, aux ouvertures après
   reports et décès. Il ramène les montants à la masse observée en tenant
   compte des fractions de droits. Pour 2021–2024, les coefficients de
   champ valent 1,0464 pour les femmes et 0,6001 pour les hommes. Un
   coefficient de champ peut dépasser un. Les montants des nouveaux droits
   suivent la pension directe moyenne réelle à la prise d’effet.

Les droits avant le seuil démographique, les divorcés remariés, les unions
multiples, les réattributions après décès d’un autre titulaire, les
ressources et le non-recours ne sont pas identifiés séparément. Certaines
caisses proratisent aussi le droit de l’ex isolé. Le calage agrégé
absorbe ces différences de champ sans reproduire leurs règles individuelles.

## Projection de la dépense de 2025 à 2070

Le point de départ est fin 2024. La prévision n’emploie aucune dépense ni
part de réversion future du COR. Elle conserve ses hypothèses de PIB,
d’activité et de durée. Chaque version recalcule son raccord au minimum
vieillesse de 2025 et garde les mêmes droits directs, effectifs de
retraités de droit direct et années de service.

| Année | COR, % du PIB | Avant, % du PIB | Après, % du PIB | Écart avant, pt | Écart après, pt | Effet, pt |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 14,1164 | 14,1227 | 14,1233 | +0,0063 | +0,0069 | +0,0006 |
| 2030 | 14,0744 | 14,1955 | 14,2058 | +0,1211 | +0,1314 | +0,0104 |
| 2038 | 14,0372 | 14,3667 | 14,4041 | +0,3295 | +0,3669 | +0,0374 |
| 2040 | 14,0439 | 14,3795 | 14,4239 | +0,3356 | +0,3800 | +0,0444 |
| 2050 | 14,3652 | 14,4997 | 14,5693 | +0,1345 | +0,2041 | +0,0696 |
| 2060 | 14,7366 | 14,9632 | 15,0393 | +0,2266 | +0,3027 | +0,0761 |
| 2070 | 15,3000 | 15,8549 | 15,9301 | +0,5549 | +0,6301 | +0,0752 |

L’écart absolu de la dépense totale ne baisse qu’en 2026 et 2027.
En revanche, la **part des réversions** se rapproche du COR sur 44 des
46 années. Son écart absolu moyen passe de 0,894 à 0,567 point des
pensions. En 2070, la part simulée passe de 5,250 % à 5,698 % pour
5,664 % dans la référence. Les [comptes de dépenses](../../../data/reference/macro/comptes_retraite.csv)
sont ceux de juin 2026. La [ventilation des droits dérivés](../../../data/reference/macro/part_droits_derives.csv)
vient des compléments de juin 2024, en partie reconstitués par solde.
Cette différence de millésime et de périmètre limite la précision de la
comparaison par composante.

### Sensibilité aux hypothèses

Chaque variante est recalée sur les mêmes observations. L’indicateur
sur les entrées est la moyenne des erreurs absolues relatives sur quatre
ans. L’indicateur sur la dépense est la moyenne des écarts absolus en
points de PIB sur les 46 années, toutes de même poids.

| Variante | Entrées en 2024 | Erreur sur les entrées | Écart moyen au COR | Écart au COR en 2070 |
|---|---:|---:|---:|---:|
| Témoin immédiat | 219 690 | 8,12 % | 0,2167 | +0,5549 |
| Mois suivant seul | 220 432 | 7,72 % | 0,2140 | +0,5510 |
| Ex-conjoints seuls, ouverture immédiate | 228 095 | 5,66 % | 0,2711 | +0,6337 |
| Sans attente de la retraite propre des ex | 228 834 | 5,26 % | 0,2684 | +0,6297 |
| Moitié de l’exposition des ex | 225 069 | 6,35 % | 0,2429 | +0,5926 |
| Ex à un quart du droit en concours | 229 126 | 5,16 % | 0,2689 | +0,6301 |
| Ex à trois quarts du droit en concours | 229 126 | 5,16 % | 0,2689 | +0,6301 |
| **Délais et ex-conjoints, durées égales** | **229 126** | **5,16 %** | **0,2689** | **+0,6301** |

La part des personnes exposées change sensiblement les résultats.
Le prorata modifie surtout la répartition des euros entre bénéficiaires.
Le coût total change très peu, car le droit est partagé. Les variantes
ne constituent pas un intervalle de confiance.

## Performances

Chaque version a tourné onze fois à chaud dans le même processus, en
inversant l’ordre d’un passage au suivant. Le programme vérifie l’égalité
des résultats de chaque version d’un passage à l’autre. La projection
inclut le calage des actifs, la pondération, les droits directs servis et
les dépenses rapportées au PIB. La préparation initiale des carrières et
de la grille, les variantes, les contrôles du COR et la sortie CSV restent
hors chronomètre. Le second essai repart de droits directs déjà calculés
et identiques pour isoler la réversion et le raccord au PIB.

| Calcul sur 46 ans | Médiane écoulée | Minimum – maximum | Médiane processeur |
|---|---:|---:|---:|
| Projection avant | 2,8458 s | 2,4750 – 3,4174 s | 2,8453 s |
| Projection après | 2,7500 s | 2,5408 – 3,6564 s | 2,7465 s |
| Réversion et raccord avant | 85,6 ms | 68,9 – 104,4 ms | 85,6 ms |
| Réversion et raccord après | 198,5 ms | 176,4 – 271,5 ms | 198,5 ms |

Le **surcoût isolé est de 112,9 ms**, soit 4,0 % de la durée médiane
de la projection initiale. Il est positif dans les onze paires. Pour la
projection entière, les médianes diffèrent de −95,8 ms (−3,4 %), mais
les différences par paire varient de −740,5 à +928,3 ms et leur médiane
est de +0,5 ms. On ne peut pas conclure à un gain de vitesse global.

## Vérification et reproduction

[Catala](../../../catala/representativite/reversion_differee.catala_fr)
rejoue cinq cas de partage, les quatre années observées et les 46 années
projetées. Le [contrôle](../../../scripts/verifier_reversion_differee.py)
suit les reports, les décès, les quatre catégories d’entrées, les montants
et les deux raccords au PIB. Z3 vérifie 21 propriétés dont dix nouvelles.
Un [recalcul indépendant](../../../scripts/tester_independance_activite.py)
refait les carrières et les droits sans cache. En retirant les agrégats
du site et 5 614 lignes dont les dépenses et les parts de réversion
futures du COR, on retrouve exactement les 46 prévisions, champ par
champ. Le témoin immédiat est reproduit à l’octet près.

Catala et Z3 partent des flux issus du modèle. Ils ne prouvent pas que
les durées de mariage ou la fréquence des demandes tardives sont celles
des ménages réels. Les six variantes sont calculées en Python.

Depuis la racine du dépôt, avec Python, Node, Catala et le module Python Z3
de l’environnement du projet, les commandes suivantes reproduisent les
résultats.

```sh
note=docs/mesures/197/2026-12-30
python scripts/projection_activite.py --sans-regimes > /tmp/projection.csv
python scripts/projection_activite.py --sans-regimes --valider --chrono 11 > /tmp/differee.csv
cmp /tmp/differee.csv "${note}-reversion-differee.csv"
python scripts/projection_activite.py --immediate --valider > /tmp/immediate.csv
cmp /tmp/immediate.csv "${note}-reversion-autonome.csv"
python scripts/diagnostic_reversion.py --differee > /tmp/retrospective.csv
cmp /tmp/retrospective.csv "${note}-reversion-differee-retrospective.csv"
catala typecheck --no-stdlib catala/representativite/reversion_differee.catala_fr
python scripts/verifier_reversion_differee.py
python scripts/tester_independance_activite.py
python -m pytest -q tests/test_*activite.py tests/test_*reversion*autonome.py \
    tests/test_*reversion*differee.py tests/test_extraire_reversion_drees.py \
    tests/test_somme.py tests/test_reversion_gardee.py
```
