# Droits individuels du scénario 1 et de TRAJECTOiRE

**Sur 33 comparaisons de points Agirc-Arrco, l’écart absolu médian
avec TRAJECTOiRE atteint 14,22 % avec le réglage individuel et 0,10 %
avec les conventions déjà utilisées sur la page Coût.** La valeur de
service concorde sur les 33 comparaisons individuelles. Les écarts
d’acquisition qui subsistent avec le réglage de la page Coût se
concentrent sur quatre profils du COR.

[Résultats par cas](../../mesures/197/2026-12-30-trajectoire-droits-cas.csv)
· [Résultats par quantité](../../mesures/197/2026-12-30-trajectoire-droits-quantites.csv)
· [Points sous les deux réglages](../../mesures/197/2026-12-30-trajectoire-droits-points.csv)
· [Script de comparaison](../../../scripts/diagnostic_droits_trajectoire.py)
· [Tests de l’audit](../../../tests/test_diagnostic_droits_trajectoire.py)

## Ce que l’on a effectivement comparé

Le [code public de la DREES](https://git.drees.fr/drees_code_public/modeles/trajectoire)
a été lu à la révision [ce13fe7](https://github.com/benbel/drees_trajectoire/tree/ce13fe743f138388d6944589033bb7f3f99e8700),
obtenue par un miroir de ce même commit. Le [script R du dépôt](../../../scripts/fetch/trajectoire_3.R)
avait enregistré les résultats des cas types du COR à leur premier âge du
taux plein et de onze carrières supplémentaires. Les deux premiers CSV
rejouent **le simulateur individuel du dépôt** sur ces sorties R conservées et sur
celles d’octobre. Le protocole est celui du [comparateur de la version 3](../../../scripts/confronter_trajectoire.py),
y compris pour la version 1. Les effectifs de ce tableau ne sont donc pas
ceux du seul test historique d’octobre.

| Sorties R, licence EUPL-1.2 | Cas COR | Autres cas | Quantités | Dans la tolérance | Hors tolérance ou à une autre date |
|---|---:|---:|---:|---:|---:|
| [1.1.2, 0963b57](../../../tests/temoins/trajectoire.json) | 64 | 11 | 733 | 474 | 259 |
| [3.3.2, ce13fe7](../../../tests/temoins/trajectoire_3/temoin.json) | 74 | 11 | 824 | 524 | 300 |

La première archive indique 1.1.1 dans le fichier DESCRIPTION et 1.1.2
dans le titre du commit. La seconde porte la loi du 30 décembre 2025 et
ajoute les exploitants agricoles et les médecins. Les générations des cas
COR sont 1955, 1960, 1963, 1964 et 1970. L’hypothèse de hausse du salaire
moyen par tête est de 1 % dans les deux témoins. Sur 75 identifiants
communs, 57 dates de liquidation et seulement **deux requêtes complètes**
sont identiques. Les salaires de carrière changent aussi. Une différence
entre lignes ne mesure donc pas l’effet pur d’une version du code.

Le rejeu 3.3.2 prend 13,18 s sur une exécution, lancement de Python et
écriture des résultats inclus. Cela exclut le temps de calcul de R et la
projection macroéconomique. Aucune rupture d’accord par rapport à la
[référence du dépôt](../../../tests/temoins/trajectoire_3/ecarts.json).
Trois valeurs évoluent sans franchir le seuil d’alerte de 0,002 sur l’écart
relatif du médecin né en 1960. Le total mensuel passe de 4 615,14 à
4 615,58 € au dépôt. La référence a été conservée.

## Quelle part des pensions est comparable

Le comparateur additionne les droits mensuels bruts de chaque caisse,
majorations pour enfants incluses dans le total. Cette somme peut réunir
des droits qui prennent effet à des dates différentes. Pour les départs
après 2026, les hypothèses de projection divergent et le comparateur
écarte les montants. Il conserve les diagnostics d’âge, de durée et de
taux là où ils s’appliquent.

| Filtres cumulatifs, version 3.3.2 | Cas restants | Totaux dans la tolérance de 0,5 % | Médiane des écarts absolus relatifs |
|---|---:|---:|---:|
| Départ au plus tard en 2026 | 62 | 5 | 3,765 % |
| Sans report d’une base par le dépôt | 59 | 5 | 3,690 % |
| Sans caisse décalée dans le témoin ni capital RAFP signalé par le dépôt | 46 | 2 | 3,765 % |
| Sans réserve explicite sur la conversion de la carrière | 35 | 2 | 2,440 % |

Le dénominateur est le montant de TRAJECTOiRE. Les médianes partent des
écarts relatifs arrondis au dix-millième et chaque cas a le même poids.
Parmi les 62 cas, 14 ont un RAFP différé, dont un déjà écarté pour report
d’une base. Les cinq capitaux RAFP signalés sont parmi les cas différés.
La dernière sélection retire onze autres cas. Même dans les 35 restants,
les salaires arrondis, les primes ou les conventions de calcul peuvent
encore différer. Ces filtres changent la composition de l’échantillon.
On ne peut pas extrapoler ces pourcentages à la dépense nationale.

## Les vérifications par mécanisme

Dans la dernière colonne, on compte les résultats déjà classés en écart
parce que le dépôt reporte une base. Les colonnes de contrôle ne portent
pas toutes sur les mêmes personnes.

| Quantité, version 3.3.2 | Comparées | Dans la tolérance | Hors tolérance | Dont à une autre date |
|---|---:|---:|---:|---:|
| Âge d’ouverture hors carrière longue | 68 | 65 | 3 | 0 |
| Départ pour carrière longue | 85 | 81 | 4 | 4 |
| Trimestres validés | 85 | 65 | 20 | 0 |
| Durée requise | 75 | 64 | 11 | 4 |
| Taux de liquidation | 75 | 63 | 12 | 4 |
| Minimum | 62 | 55 | 7 | 3 |
| Salaire annuel moyen | 31 | 6 | 25 | 3 |
| Pension du régime général | 31 | 8 | 23 | 3 |
| Traitement de référence | 29 | 6 | 23 | 1 |
| Pension civile | 29 | 4 | 25 | 1 |
| Points du RAFP | 29 | 4 | 25 | 0 |
| Pension du RAFP | 29 | 4 | 25 | 0 |
| Valeurs de service Arrco, Agirc et Agirc-Arrco | 33 | 33 | 0 | 0 |
| Points de ces trois régimes, plages historiques | 33 | 32 | 1 | 0 |
| CNAVPL, complémentaire CARMF, ASV, montants | 6 | 0 | 6 | 0 |
| MSA exploitants, base et RCO, montants | 8 | 0 | 8 | 0 |

Les [tolérances du contrôle](../../../tests/test_trajectoire.py#L336-L371)
admettent 0,34 trimestre de différence pour la durée validée, 0,1 % pour
les valeurs de service Agirc-Arrco et 0,5 % pour les montants. Le contrôle
des points applique ses propres plages, détaillées ci-dessous. Le total
des statuts agrège des unités hétérogènes, plusieurs fois sur le même assuré.
Il mesure la stabilité des comparaisons.

### Le calendrier et les carrières longues

Dans [R/fonctionsCalculsPensions.R, lignes 286–298][regles], la durée
requise dépend de la catégorie et de la date de naissance. Pour les
carrières longues, [les lignes 735–745][longues] utilisent la durée de
droit commun par naissance, avant la vérification des seuils d’entrée et
des cotisations. La transition du 1er septembre 2026 importe pour les
personnes nées en 1964. Une demande en janvier 2026 avec 170 trimestres
n’ouvre pas encore la base soumise à 171 trimestres. La CNAV est différée
de huit mois pour les cas 2 et 2 bis, et de quatorze mois pour le cas 10
parti en juillet 2025. En 1970, le cas 10 présente aussi un report de
24 mois à instruire séparément. Ces quatre cas expliquent les quatre
désaccords de motif. Conserver la date d’effet de chaque droit et la
[distinction entre date demandée et date servie](../137/2026-12-22-trajectoire-les-reports.md).
Ces constats sur l’ouverture du droit ne mesurent pas la probabilité
qu’un assuré choisisse de l’exercer.

### Salaires et états multiples

Le [calcul du salaire annuel moyen][sam] revalorise les rémunérations par
les produits cumulés annuels, ajoute l’AVPF, plafonne et exclut, pour les
régimes alignés, l’année de liquidation et les années sans trimestre cotisé
pour les départs depuis 2004. Dans le dépôt, les [coefficients CNAV
publiés et leur prolongement](2026-12-29-les-salaires-et-les-points.md)
sont contrôlés sur 769 observations. Les conserver et comparer séparément
les années retenues, les bases et les coefficients.

La [conversion vers le formulaire](../../../scripts/fetch/trajectoire.py#L274-L369)
ne peut retenir qu’un statut par année et une part de primes par carrière.
Dix-huit cas v3 comportent une réserve explicite. Pour le cas 3 né en
1964, les années 2007, 2012 et 2023 mêlent salariat et chômage. Le total
atteint 1 444,21 € au dépôt et 1 274,97 € dans le témoin (+13,27 %).
La base seule explique 162,31 € des 169,24 € d’écart. Avant d’en déduire
une anomalie du barème, il faut restituer les épisodes à l’intérieur de
chaque année et les primes année par année. Le [calcul de la référence
publique][fp] utilise notamment la dernière année cotisée positive avant
liquidation, la quotité et le nombre de trimestres.

### Acquisition et service des points

Le [calcul par tranche d’Agirc, d’Arrco et d’Agirc-Arrco][points] emploie
les taux salariés et employeurs de la table des cotisations, la valeur
d’achat et, pour l’Agirc, la garantie minimale. En première tranche Arrco,
le témoin contient 5,4157 % de taux moyen en 1981 et 4 % de minimum. En
2020, il contient 6,61 % et 6,20 %. Les taux minimaux sont ceux du calcul
individuel standard du dépôt. Dans la simulation sur population, le R
[conserve aussi les points observés][eic] lorsqu’ils sont disponibles et
corrige certaines cotisations historiques. On ne peut pas faire cette
vérification individuelle à partir des seules moyennes publiées.

Le comparateur accepte des écarts de −27 à −2 % en Arrco, −21 à −11 %
en Agirc et −30 à +3 % en Agirc-Arrco pour repérer les changements de
convention. D’où 32 accords sur 33 alors qu’aucun des 33 écarts n’est
inférieur ou égal à 0,5 % en valeur absolue. Un [second test](../../../tests/test_diagnostic_droits_trajectoire.py)
reprend la sélection historique des non-cadres de première tranche,
sans chômage, ni AVPF, ni année partagée. Il applique aux rémunérations
CNAV plafonnées les deux séries de taux, puis divise chaque année par
la même valeur d’achat. Les taux moyens retrouvent les **14 comptes sur
14** du témoin et les minima les **14 sur 14** du dépôt à 0,5 % près.
Cette attribution reste limitée à ces profils. Avec les paramètres
individuels, la base du cadre `rg_cadre` diffère de −0,17 % et son total
de −11,71 %.

**La [page Coût applique déjà les taux moyens](../../limites/5-ter-trajectoire.md#L328-L334)**
pour les cotisations et les points. On refait les 33 comparaisons de points
avec chaque [jeu de paramètres](../../../src/retraite_notionnelle/config.py#L695-L705)
et les [taux datés](../../../moteur/js/regimes.js#L3440-L3466), en conservant
le même relevé. On obtient les résultats suivants sur les points acquis.

| Variante de calcul | Écart absolu médian | Écarts d’au plus 0,5 % |
|---|---:|---:|
| Simulateur individuel | 14,22 % | 0 sur 33 |
| Conventions de la page Coût | 0,10 % | 20 sur 33 |

Les quatorze carrières simples se retrouvent dans ces vingt accords. Les
treize désaccords restants portent sur quatre cas types du COR. Pour le
cas 3, avec interruptions pour chômage, le réglage Coût donne de +14,87 %
à +20,07 % de points selon la génération. Il faut comparer les périodes
indemnisées, le salaire antérieur et les points gratuits année par année
avant d’attribuer cet écart à un moteur. Les trois autres profils sont le
cas 1, le cas 4 et le cas 10. Tous comportent des années à plusieurs états
dans le témoin. Les comparaisons de points comptent deux lignes pour un
cadre ayant des points Arrco et Agirc distincts. Le résultat ne mesure
ni une variation de dépense nationale ni un effet de réforme.

L’[ancienne observation sur la minoration temporaire](../../../tests/test_trajectoire.py#L939-L955)
ne s’étend pas à la version 3. Dans les deux témoins, on relève les cas
Agirc-Arrco liquidés depuis décembre 2023. Une modulation est inscrite dans
18 cas sur 18 en version 1 et dans aucun des 19 de la version 3. La
[fonction R][modulation] exclut les nouvelles liquidations à compter de
décembre 2023 et borne la durée des modulations du stock en avril 2024.
Ce constat sur les modulations ne s’ajoute pas aux écarts des pensions
avant modulation.

### RAFP, exploitants et professions libérales

- Le [décalage du RAFP][dates] jusqu’à l’âge d’ouverture des sédentaires
  explique pourquoi il faut comparer les droits à leur date propre. La
  [pension avant minima][rafp] utilise les points, le taux, la valeur de
  service et la surcote. La [forme de paiement du dépôt](../../../moteur/js/droit/liquider.js#L7995)
  dépend aussi du seuil de capital. Le cas 8 de 1955 a une pension civile
  en janvier 2005 et un RAFP daté de janvier 2017 dans le témoin. Un
  total mensuel unique ne décrit pas ses premiers versements.
- Pour l’exploitant de 1960, la base vaut 742,40 € au dépôt contre
  948,98 €, la RCO 325,52 € contre 129,67 €. L’écart du total est de
  −0,99 %. Le [complément différentiel agricole du R][rco] compare les
  deux pensions cumulées au seuil, puis ajoute la revalorisation à la
  ligne de base. Le [dépôt l’attribue à la RCO](../../../moteur/js/droit/completer.js#L2594).
  Rapprocher d’abord les deux lignes, puis isoler les minima, évite
  d’imputer tout le décalage aux points cotisés.
- Pour le médecin de 1960, le dépôt donne 1 062,62 € de CNAVPL contre
  1 069,12 €, 2 058,47 € de complémentaire contre 2 210,02 € et
  1 494,50 € d’ASV contre 1 438,88 €. Le [module des professions
  libérales][liberaux] détermine les cotisations, les trimestres puis
  les points. Ces trois étapes sont à confronter par millésime avant de
  transposer les résultats à d’autres professions.

## Priorités pour les prochains contrôles

1. **Conserver les données de carrière au niveau personne, période et
   caisse.** Le [point d’entrée du R][entree] accepte des dates par caisse,
   des états annuels et des données spécifiques aux fonctionnaires.
   Les [tests du paquet][tests] refusent notamment les clés répétées.
   Tester la conservation de chaque épisode avec ses mois et ses primes
   avant de comparer les formules.
2. **Vérifier les points des années d’interruption.** Garder les taux
   moyens déjà appliqués au calcul agrégé et distinguer les périodes
   couvertes par des points observés des droits reconstitués. Évaluer les
   montants à la liquidation sur des générations extérieures au réglage.
3. **Rapprocher les versements par mois et par nature.** Décomposer la
   base, la complémentaire, les minima et les capitaux avant d’étudier le
   reste. Les [tests COR du R][tests-cor] couvrent entre autres le RAFP
   du policier et l’AVPF. La [suite du dépôt](../../../tests/test_confronter_trajectoire.py)
   couvre le changement de date d’ouverture d’une base.
4. **Élargir les témoins.** Les caisses des 85 cas ne comprennent ni
   l’Ircantec ni le RCI, bien que [leur calcul de points existe en R][rci].
   On n’observe ici ni la réversion, ni le minimum vieillesse, ni les
   effectifs de liquidants de 2038. Le dernier départ de la version 3
   est daté de janvier 2037. Il faut des contrôles de population et de
   dépenses pour juger la trajectoire à 2070.

Ces résultats ne modifient aucune pension. Ils distinguent les données à
mieux restituer, les hypothèses à tester et les règles à vérifier sur les
textes. Les trois CSV portent sur le scénario 1 du dépôt, sur les témoins
issus de TRAJECTOiRE, DREES, bureau des retraites, licence EUPL-1.2. Les
dates, les révisions et le détail des sorties figurent dans les deux
archives citées en début de document.

### Reproduire sans modifier les références

Les commandes utilisent l’environnement Python du projet et Node. Le
rejeu des montants s’appuie sur les deux témoins locaux et ne dépend pas
d’une installation de R. Les sorties CSV sont écrites sur la sortie
standard.

```sh
python scripts/confronter_trajectoire.py --temoin
python scripts/diagnostic_droits_trajectoire.py
python scripts/diagnostic_droits_trajectoire.py --csv cas
python scripts/diagnostic_droits_trajectoire.py --csv quantites
python scripts/diagnostic_droits_trajectoire.py --csv points
python -m pytest -q tests/test_trajectoire.py tests/test_confronter_trajectoire.py tests/test_diagnostic_droits_trajectoire.py
```

[regles]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsCalculsPensions.R#L286-L298
[longues]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsCalculsPensions.R#L735-L745
[sam]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsCalculsPensions.R#L2932-L3000
[fp]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsCalculsPensions.R#L55-L81
[points]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/3-points.R#L592-L664
[eic]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/3-points.R#L817-L865
[modulation]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsCalculsPensions.R#L5221-L5282
[dates]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsCalculsPensions.R#L1835-L1862
[rafp]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsCalculsPensions.R#L4400-L4412
[rco]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsCalculsPensions.R#L5976-L6014
[liberaux]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/3-professions-liberales.R#L1-L40
[entree]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/calculePension.R#L98-L194
[tests]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/tests/testthat/test-calculePension.R#L210-L259
[tests-cor]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/tests/testthat/test-lancerCasTypesCor.R#L286-L303
[rci]: https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/3-points.R#L729-L762
