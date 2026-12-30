# Population, carrières et salaires de TRAJECTOiRE et du dépôt

> **Mise à jour du 30 décembre.** La [correction à population constante](2026-12-30-agregation-constante.md)
> rétablit l’équivalence sur les six systèmes. Les chiffres ci-dessous
> conservent le diagnostic antérieur, reproductible avec `--temoin-avant`.

**Avec les mêmes 19 profils, le passage par les pseudo-caisses augmente l’erreur absolue moyenne de 0,0108 point de PIB.** Cette différence précède tout élargissement de la population. La grille expérimentale contient déjà 20 711 variantes de carrière. Avant de projeter leurs pensions, il faut préserver les poids par génération et les conventions de la comparaison nationale.

Cette annexe se rapporte au [code public de TRAJECTOiRE 3.3.2](https://git.drees.fr/drees_code_public/modeles/trajectoire/-/tree/ce13fe743f138388d6944589033bb7f3f99e8700). Les numéros de lignes des fichiers R et de la configuration renvoient à cette révision. Les contrôles locaux se lancent avec [le script d’audit](../../../scripts/audit_population_trajectoire.py).

## Les deux populations de la DREES

La projection sur données d’enquête exploite des historiques individuels. Le fichier `R/fonctionsImport.R` lit les cotisations de base et complémentaires de l’échantillon interrégimes de cotisants (EIC, lignes 471 et 634), les retraites de l’échantillon interrégimes de retraités (EIR, ligne 796) et les rémunérations de la fonction publique (1646). Il calcule les pondérations (2571) et rapproche les deux échantillons (2700). L’accès aux microdonnées est soumis au secret statistique et exige une habilitation. Les [conditions d’accès](https://git.drees.fr/drees_code_public/modeles/trajectoire/-/blob/ce13fe743f138388d6944589033bb7f3f99e8700/docs/composants/alerte-casd.md) sont distinctes de la licence du logiciel. Le calcul sur cas types reste possible hors du Centre d’accès sécurisé aux données (CASD).

Hors du CASD, le package fournit un générateur de fichiers fictifs. J’ai exécuté la fonction qui construit les identifiants, `construireUnivers`, dans un processus R séparé, avec la graine 20260611 du générateur. Chaque identifiant apparaît une fois dans cet univers initial. Les deux modes couvrent 19 générations différentes, de 1926 à 1994.

| Niveau du générateur | EIC 2013 | EIC 2017, cas particuliers inclus | Anciens retraités EIR | Identifiants | Femmes | Profils distincts |
|---|---:|---:|---:|---:|---:|---:|
| `caisses-principales` | 40 | 374 | 192 | 606 | 308 | 27 |
| `toutes-caisses` | 64 | 710 | 192 | 966 | 488 | 39 |

Ces décomptes de la révision exécutée dépassent les approximations de 470 et 800 de la [notice du générateur](https://git.drees.fr/drees_code_public/modeles/trajectoire/-/blob/ce13fe743f138388d6944589033bb7f3f99e8700/docs/developpement/donnees-synthetiques.qmd#L23). Les trois premières colonnes dénombrent les strates de construction. Les mêmes identifiants fictifs peuvent être présents dans plusieurs fichiers d’enquête. Le [générateur](https://git.drees.fr/drees_code_public/modeles/trajectoire/-/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/genereEchantillonSynthetique.R#L291) ajoute des profils destinés à exercer des cas rares et attribue notamment des âges de départ selon le profil et l’identifiant (lignes 300–389 et 419–447).

La notice avertit que les données fictives ne sont pas représentatives et que l’exercice documenté s’arrête à la pension nette, avant les agrégats de la section 7. Ces fichiers conviennent pour vérifier un enchaînement de calculs et les formats d’échange. Utiliser leurs fréquences pour une projection nationale en points de PIB n’aurait pas de fondement. La mesure ci-dessus ne demande ni fichiers Parquet ni microdonnées et ne constitue pas une exécution du modèle complet.

## Ce que notre grille représente déjà

Les [19 profils](../../../src/retraite_notionnelle/castypes.py#L830) du calcul de référence comprennent six variantes ajoutées aux treize cas de départ. Le [script de population](../../../scripts/grille_large.py#L3384) décline les professions en carrières pondérées. Il contient déjà, au-delà de la 34ᵉ version décrite en octobre, le partage de la surcote par génération et catégorie, documenté à la 37ᵉ version.

| Grille | Variantes distinctes | Variantes à coefficient par génération | Couples avec 29 générations centrales, avant filtres |
|---|---:|---:|---:|
| Référence | 19 | 0 | 551 |
| Ensemble | 1 043 | 0 | 30 247 |
| Population | 20 711 | 20 697 | 600 619 |

Les variantes sont des carrières types pondérées. Elles ne constituent ni autant d’observations indépendantes ni autant de personnes effectivement à la retraite. Les 29 générations centrales espacées de cinq ans vont de 1880 à 2020. Les générations voisines demandent aussi un calcul des droits. Dans la grille nationale, 529 couples restent après les filtres de simulation.

La population compte 18 149 variantes rattachées au groupe régime général, 1 050 aux exploitants agricoles, 1 050 aux professions libérales, 168 à chacun des deux groupes de fonctionnaires civils, 112 aux régimes spéciaux et 14 aux militaires. La répartition des **poids** diffère de celle des variantes. Le premier groupe porte 72,97 % du poids de construction en 2020.

| Indicateur avant liquidation, poids de caisse de 2020 | Référence | Ensemble | Population | EIR 2020 |
|---|---:|---:|---:|---:|
| Profils féminins | 13,18 % | 53,74 % | 53,74 % | 52,78 % |
| Parcours explicitement marqués comme mixtes | 0,00 % | 13,62 % | 13,62 % | 32,60 % de polypensionnés |
| Durée visée des femmes, années | 43,00 | 33,68 | 31,73 | 32,00 |
| Durée visée des hommes, années | 42,10 | 38,62 | 39,06 | 40,00 |
| Moins de trente ans chez les femmes | 0,00 % | 26,34 % | 32,53 % | 32,53 % |
| Moins de trente ans chez les hommes | 1,94 % | 10,35 % | 7,91 % | 7,91 % |

Lecture de [`composition` et `composition_eir`](../../../scripts/grille_large.py#L5124). Ces mesures comparent les **entrées** de la construction aux caractéristiques publiées des retraités. Le script emploie la durée visée ou, à défaut, la différence entre âges conventionnels de sortie et d’entrée. Il ignore à cette étape les dates effectivement liquidées, les interruptions non inscrites dans cette durée, la survie et le calage final. Les parts de carrières courtes servent à la construction, donc leur accord avec l’EIR est attendu. Le marqueur `poly` désigne une variante construite avec deux régimes de base et dix ans de salariat initial. Il ne repère pas tous les droits secondaires calculés ensuite et la référence ne le renseigne jamais. Les 32,60 % de l’EIR portent sur les titulaires de deux ou trois pensions de base. Il faut comparer les droits effectivement servis par assuré avant d’en déduire une insuffisance de couverture.

## Les choix de modélisation qui changent l’interprétation

Les repères R ci-dessous renvoient à [`fonctionsImputations.R`](https://git.drees.fr/drees_code_public/modeles/trajectoire/-/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsImputations.R), sauf indication contraire. Les repères locaux renvoient à [`grille_large.py`](../../../scripts/grille_large.py).

| Étape | TRAJECTOiRE 3.3.2 | Dépôt et conséquence pratique |
|---|---|---|
| Effectifs et mois de naissance | Dans [`fonctionsImport.R`](https://git.drees.fr/drees_code_public/modeles/trajectoire/-/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsImport.R#L2571), la pondération rapporte les effectifs du répertoire national (RNIPP) à ceux de l’EIC par génération, pays de naissance, sexe et trimestre de naissance (2571–2626). | La grille détaillée redistribue les effectifs de retraités par groupe et par caisse (3029–3055). Le [calcul de service](../../../src/retraite_notionnelle/cout.py#L5364) étale les naissances sur douze mois après un calcul des droits en janvier. Vérifier les dates et les trimestres validés pour différentes naissances d’une même génération. |
| Activité, chômage, maladie, inactivité | Le modèle distingue deux états par personne et par an (218–776). Il estime la distribution du couple suivant selon les états présents, le sexe, l’âge, le rang d’entrée en emploi, le pays de naissance et la durée dans l’état (`_configModele.yaml` 185–209). | Les années assimilées et les interruptions sont réparties entre profils (2890–2930, 3092–3130). Une même durée d’assurance peut couvrir des ordres et concentrations d’interruptions très différents. Mesurer aussi la durée continue des épisodes. |
| Choix de la méthode | Les transitions les plus anciennes perdent 10 % de poids par année. En phase de comparaison, 20 % des identifiants sont réservés au test (1367–1381, 1439–1457). | Le dépôt rapproche certaines parts des mêmes tableaux qui les fixent. Réserver des générations, années ou enquêtes distinctes pour le contrôle. Une grille synthétique seule ne permet pas de réestimer les probabilités individuelles. |
| Calage des transitions | Les cibles annuelles portent sur les cotisants par secteur et le chômage (4361–4489). La correction multiplicative renormalise les probabilités dans chaque cellule et suit les marges après tirage (2089–2145, 2668–2736, 5293–5298). | Le dépôt cale notamment les poids sur les dépenses par groupe et sur les bénéficiaires (fonction `_poids_par_groupe` de `cout.py`). Un accord sur la part de dépense d’un groupe apporte peu d’information sur le nombre de nouveaux cotisants ou les assiettes de ce groupe. |
| Fin de carrière | Une table déplace la lecture de la matrice selon la distance à l’ouverture des droits (14–42). Avec les valeurs par défaut, le dernier âge de départ d’une transition calée est 54 ans et le décalage est plafonné à deux ans (4935–4950, `R/gestionParametres.R` 309–318). | Le dépôt propose plusieurs dates pour une carrière donnée et limite ses choix aux droits réalisables. L’activité avant le départ dépend aussi de la proximité du droit. Distinguer une poursuite en emploi d’une attente en chômage ou en inactivité avant de calculer les droits. |
| Revenus d’activité | La méthode par défaut rapporte les salaires au salaire moyen par tête de la caisse. Elle distingue les états de travail, le sexe et, hors régimes spéciaux, un indicateur d’entrée en emploi. Le rang de salaire combine un niveau propre à l’individu et des écarts dont la persistance est estimée. Les scénarios partagent les mêmes aléas (5849–5915, 5964–5971, 6025–6036 et `R/fonctionsSupport.R` 1066–1204). | Le dépôt utilise les centiles par sexe, le rang lié à la durée, la persistance au Smic et le volume travaillé (2185–2350, 3285–3382). Tester la mobilité annuelle des rangs à revenu moyen et assiette globale inchangés. Le salaire des meilleures années et les points sous plafond y réagissent différemment. |
| Fonction publique | Les quotités, les rémunérations en équivalent temps plein et les primes sont traitées séparément (6342–6787 et `R/2-foncEQTP.R` 76–84, 184–188). | La grille détaillée applique ses variantes de temps partiel au salariat privé, les autres salaires suivent leur dispersion autour d’un profil type (3285–3382). Contrôler ensemble traitement, primes et services validés. |
| Survie | L’imputation de l’âge du décès distingue les quartiles de rémunérations relatives cumulées avant 50 ans pour l’EIC et de pension totale par génération pour l’EIR. L’inaptitude et l’invalidité ont un traitement particulier (6854–7037). | Le calcul national [aligne la survie des profils](../../../src/retraite_notionnelle/cout.py#L3296) dans chaque cohorte. Vérifier la répartition des survivants par niveau de pension avant de modifier les tables. |
| Autres droits et sorties | Des fonctions distinctes imputent AVPF, catégorie d’emploi, enfants, trimestres à l’étranger, inaptitude et non-recours (7037–8175). | La grille décline les périodes assimilées et l’inaptitude. Contrôler les corrélations entre ces événements et les revenus, ainsi que l’ouverture des pensions secondaires. |

## Pourquoi la bascule directe change déjà le résultat

Dans [`grille_large.py`](../../../scripts/grille_large.py#L4955), la fonction `pseudo` remplace les caisses réelles par une caisse par variante. Leurs effectifs restent liés aux caisses réelles. Deux difficultés subsistent.

1. **Les coefficients par génération** accompagnent les variantes dans les diagnostics par personne (`en_tetes`, lignes 5386–5415). La fonction `calculer` (5081–5099) transmet les parts de caisse mais omet ces coefficients dans le calcul budgétaire.
2. **L’identité de la grille** commande trois traitements de la comparaison nationale. [`cout.py`](../../../src/retraite_notionnelle/cout.py#L6346) réserve à `GRILLE_DU_COUT` les comportements de liquidation, le calage sur les effectifs réels du RCI et [l’ajustement des durées déjà représentées](../../../src/retraite_notionnelle/cout.py#L5402). La conversion en pseudo-caisses change cette identité. Le coefficient de complétude initial reste dans les dossiers. La méthode de correction collective doit donc être explicitée pour éviter de retrancher deux fois une carrière courte.

### Poids déplacé à effectifs de caisse de 2020 constants

On compare les poids bruts de 2020 à ces mêmes poids multipliés par les coefficients de chaque génération. Dans les quatre cas, la somme est conservée à une précision relative de 10⁻¹⁰. La moitié de la somme des écarts absolus, rapportée au poids initial, mesure la part transférée entre variantes. La division par deux évite de compter deux fois le même transfert.

| Génération | Variantes à poids positif | Part transférée |
|---|---:|---:|
| 1953 | 19 917 | 16,50 % |
| 1957 | 19 917 | 18,28 % |
| 1974 | 20 342 | 8,63 % |
| 2000 | 19 817 | 13,18 % |

Ces pourcentages ne mesurent ni une erreur de pension ni une variation des dépenses. Ils quantifient le changement de composition qu’un calcul ignorant les coefficients laisserait de côté.

### Témoin à population constante

Le témoin reprend la référence dans `grille_large.calculer` et compare les entrées de l’agrégation à celles du calcul national. **Les 529 dossiers de droits individuels et les décomptes de refus coïncident exactement.** Ces 19 variantes n’ont pas de coefficients par génération. On peut donc isoler une différence dans la façon d’agréger les mêmes dossiers.

Pour chaque année, l’écart signé en points de PIB est égal à 100 fois la différence entre la part du modèle à champ comparable (`parts_pib_champ_cor`) et la dépense du COR rapportée au PIB. Le témoin porte sur le système actuel. La moyenne des valeurs absolues donne le même poids aux 46 années de 2025 à 2070.

| Exercice | Calcul national | Pseudo-caisses | Variation |
|---|---:|---:|---:|
| 2025 | −0,003045 | +0,003756 | +0,006801 |
| 2038 | +0,279824 | +0,288335 | +0,008511 |
| 2039 | +0,287804 | +0,294568 | +0,006764 |
| 2040 | +0,276591 | +0,281369 | +0,004778 |
| 2070 | +0,131400 | +0,227831 | +0,096431 |
| Erreur absolue moyenne | 0,086070 | 0,096874 | +0,010804 |

L’erreur moyenne augmente de 12,55 % à population constante. L’écart positif maximal se situe en 2039 dans les deux calculs. Cette expérience ne permet pas de répartir la différence entre les corrections désactivées. Elle montre qu’attribuer l’écart de la grille élargie à la seule composition des carrières serait prématuré.

Le [test historique d’équivalence](../../../tests/test_grille_large.py#L1856) contrôle séparément quatre indicateurs de la page Coût pour chacun des six systèmes. Son seuil est de 10⁻⁶. Le maximum absolu mesuré de **0,18202414** vient de la dépense de 2070 du scénario 3, notionnel dès la bascule avec la seule part salariale (`notionnel_prospectif.part_pib_horizon`). Elle passe de 7,175590 % à 6,993566 % du PIB, soit **−0,182024 point de PIB entre les deux calculs**. Ce test échoue donc avant toute modification de population. La ligne 2070 du tableau compare pour sa part le système actuel au COR.

## Coût et priorités d’intégration

Sur la machine partagée, la construction des 20 711 variantes a pris 111 s lors d’une première mesure exploratoire et 37 s lors du contrôle avec des calculs intermédiaires déjà mémorisés. Les deux temps incluent le repérage des carrières susceptibles de décoter. La charge de la machine, les étapes préparatoires et l’état du cache diffèrent. On ne peut pas en déduire un gain de vitesse.

Le calcul des pensions sur toute la grille reste à mesurer. Sur quatre processus, les 600 619 couples avant filtres se répartiraient en **208 lots**. [Le script](../../../scripts/grille_large.py#L5020) limite la taille de chaque lot à 100 variantes, mais garde tous les résultats en mémoire avant l’agrégation. Les anciennes mesures de 1,7 Go pour un lot de 100 concernent une version antérieure. Le format allégé retire des données utilisées par la page Coût. Il ne suffit donc pas pour chiffrer les scénarios. Un essai complet ferait supporter ce coût sans isoler actuellement l’effet de la population.

1. **Rétablir l’équivalence sur 19 profils.** Conserver la caisse réelle et les identifiants de carrière tout au long du calcul. Rendre explicites l’application des comportements, le décompte des bénéficiaires et l’ajustement des durées. Exiger l’accord des 46 écarts annuels en plus du contrôle des six systèmes.
2. **Propager les pondérations par génération.** Vérifier les masses par caisse, sexe et cohorte avant et après répartition. Mesurer séparément la fréquence des droits secondaires, des épisodes sans emploi et des carrières courtes sur des données réservées à la validation.
3. **Tester les trajectoires d’activité, puis les salaires.** Commencer par un lot de 100 variantes, puis quatre lots stratifiés par régime, sexe, durée et rang de salaire. Conserver les mêmes tirages entre scénarios. Vérifier la stabilité des résultats en augmentant la taille, suivre le temps et la mémoire de chaque étape et contrôler les assiettes par régime avant d’interpréter un changement de pension.
4. **Réserver le chiffrage national aux variantes validées.** Pour chacune, publier les départs, les pensions liquidées, les restes à expliquer par cohorte et l’écart au COR par année. Le générateur fictif permet de vérifier les calculs. L’estimation des transitions et de la mobilité salariale demande des historiques représentatifs ou des statistiques de transition documentées.

## Reproduire les contrôles

Depuis la racine du dépôt, dans l’environnement Python du projet, la première commande reconstruit les grilles et la deuxième ne simule que les 19 profils du témoin. La dernière suppose une copie Git propre du code R à la révision indiquée plus haut, avec `data.table` et `logger`. Le [contrôle R](../../../scripts/audit_trajectoire.R#L100) reprend la graine avant chaque appel à `construireUnivers`. L’exécution de référence utilisait R 4.5.0 et `data.table` 1.18.6.1.

```sh
python scripts/audit_population_trajectoire.py
python scripts/audit_population_trajectoire.py --temoin-avant
PYTEST_SANS_XDIST=1 python -m pytest -q tests/test_audit_population_trajectoire.py
Rscript scripts/audit_trajectoire.R /chemin/vers/trajectoire
```
