# Que reprendre du modèle TRAJECTOiRE de la DREES ?

> **Mise à jour du 30 décembre.** La [correction à population constante](2026-12-30-agregation-constante.md)
> rétablit l’équivalence sur les six systèmes. La [projection sur les actifs](2026-12-30-calage-activite.md)
> traite ensuite la deuxième priorité en réservant les dépenses futures du
> COR à la validation. Les chiffres ci-dessous
> conservent le diagnostic antérieur, reproductible avec `--temoin-avant`.

**Le premier travail est de fiabiliser la pondération des carrières.** Avec les
mêmes 529 dossiers, changer de méthode d’agrégation suffit à déplacer la
dépense de 2070 de **0,0964 point de PIB**. Ensuite, il faut tester le calage
des cotisants et du chômage utilisé par TRAJECTOiRE. Notre calcul utilise
déjà les parts relatives des dépenses futures du COR pour pondérer les
carrières. L’écart moyen de **0,0861 point** mesure donc un accord en partie
conditionné par la référence.

Les trois essais de départ autour du taux plein augmentent tous l’écart en
2038. Aucun ne donne une amélioration conjointe de la dépense et des taux
observés par âge. **La projection publiée reste inchangée.**

![Écart au COR avant et après gel des parts entre régimes, puis effet de trois hypothèses de liquidation](../../mesures/197/2026-12-30-trajectoire.svg)

[Population, carrières et salaires](2026-12-30-trajectoire-population.md)
· [Droits individuels par caisse](2026-12-30-trajectoire-droits.md)
· [Paiements, pondération et comptes](2026-12-30-trajectoire-agregats.md)
· [Inventaire du code R](../../mesures/197/2026-12-30-trajectoire-inventaire.csv)

## Les effets mesurés dans notre modèle

On compare les dépenses du système actuel sur le champ du COR avec le
même PIB pour tous les essais. On soustrait la part du COR à celle
du modèle, toutes deux exprimées en pourcentage du PIB. Une valeur positive
indique une dépense plus élevée dans le modèle. La dernière colonne est la
moyenne des valeurs absolues sur les 46 années, chacune de même poids.

| Variante isolée | 2025 | 2038 | 2039 | 2040 | 2070 | Moyenne absolue |
|---|---:|---:|---:|---:|---:|---:|
| Référence du 29 décembre | −0,0030 | +0,2798 | +0,2878 | +0,2766 | +0,1314 | 0,086070 |
| Mêmes dossiers via les pseudo-caisses | +0,0038 | +0,2883 | +0,2946 | +0,2814 | +0,2278 | 0,096874 |
| Parts relatives des six groupes figées en 2025 | −0,0030 | +0,6981 | +0,7224 | +0,7345 | +1,2285 | 0,647816 |
| Taux plein imposé dans la fonction publique civile | −0,0101 | +0,2925 | +0,2983 | +0,2847 | +0,1229 | 0,090461 |
| Départ immédiat avec décote réparti selon le sexe | −0,0028 | +0,2799 | +0,2883 | +0,2775 | +0,1328 | 0,086056 |
| Décotes intermédiaires réparties par trimestre | −0,0031 | +0,2850 | +0,2927 | +0,2814 | +0,1328 | 0,087187 |

[Les deux modes d’agrégation](../../mesures/197/2026-12-30-trajectoire-population.json)
· [Les six parts de dépenses](../../mesures/197/2026-12-30-trajectoire-ancrage.csv)
· [Les trois essais de dates](../../mesures/197/2026-12-30-trajectoire-departs.csv)
· [Calcul précédent](2026-12-29-les-comportements.md)

La série comparée est `parts_pib_champ_cor`. Le tableau principal du scénario
actuel reprend le compte du COR par construction. Sa comparaison au COR
donnerait toujours zéro. La série propre retrouve les 46 valeurs du
[contrôle précédent](../../mesures/197/2026-12-29-les-comportements-cor.csv). Ainsi en 2038,
**14,3170 % du PIB** sont simulés pour **14,0372 %** au COR. L’écart absolu
maximal est désormais en **2039**. Les essais sont séparés et leurs effets
ne s’additionnent pas.

### Ce que la pondération explique

Dans [notre calcul](../../../src/retraite_notionnelle/cout.py#L4661),
le rapport des dépenses de six groupes du COR, réversion comprise, sert
chaque année à répartir les poids qui déterminent les droits directs.
Le niveau total reste libre. Le gel conserve les proportions de 2025,
tout en laissant évoluer les personnes, les droits et les poids effectivement
servis. Il accroît l’écart de **0,4182 point en 2038**, dont 0,0477 dû au
nombre de retraités et 0,3706 à la dépense par personne, et de **1,0971
point en 2070**. La dépense par personne inclut les mois
payés et les changements de composition du stock.

Pour isoler la forme de la courbe, on soustrait à l’écart de 2038 le niveau
interpolé entre 2035 et 2045. Cette hauteur passe de 0,1397 à 0,1477 point.
Le gel agit donc surtout sur la pente. Il ne rend pas compte à lui seul
du relief local de 2038. Il maintient aussi des hypothèses du COR sur les
effectifs, la réversion et le cadre macroéconomique. **0,6478 point n’est
ni une estimation de l’erreur indépendante, ni une borne.** La fermeture
de certains régimes suffit à rendre des parts constantes peu plausibles.

## Mécanismes à reprendre, par ordre de priorité

| Ordre | Ce que montre la comparaison | Première réalisation et critère de contrôle |
|---|---|---|
| **1. Unifier l’agrégation** | [La grille élargie](../../../scripts/grille_large.py#L4955) crée une caisse par variante. Elle perd les coefficients par génération dans le calcul budgétaire. L’identité de la grille commande aussi les corrections de durée, du RCI et des départs. | Conserver une clé distincte pour personne, variante, génération et caisse réelle. Rendre explicites les trois corrections. Retrouver les 529 dossiers, refus, poids, masses et résultats des six systèmes au seuil historique avant d’introduire une carrière. |
| **2. Caler en amont et réserver les dépenses au contrôle** | TRAJECTOiRE ajuste les probabilités de transition sur les cotisants par secteur et le chômage. Il contrôle la faisabilité des marges et la somme des probabilités. | Produire une série parallèle sur les 19 profils, à hypothèses macroéconomiques communes. Répertorier les données futures encore utilisées. Retirer les six parts, puis isoler les contraintes de bénéficiaires. Publier marges impossibles, résidus et poids déplacés. Tester sur des années et générations extérieures au réglage. |
| **3. Séparer retraités présents et nouveaux droits** | L’agrégation R joint les pensions observées dans l’EIR jusqu’à la génération 1950 et les projections EIC ensuite. Notre calcul reconstruit aussi les anciennes pensions. | Rapprocher un stock initial observé des entrées, décès et revalorisations par caisse. Identifier les résidents à l’étranger. Réconcilier personnes payées, stock au 31 décembre, mois servis, capitaux et masses. Suivre séparément réversion, minimum vieillesse et financement. |
| **4. Détailler les carrières** | Le R représente deux états dans l’année, leur durée, les interruptions, la mobilité salariale et la mortalité différentielle. Les 19 profils donnent peu de diversité en entrée. | Passer d’abord aux 1 043 variantes intermédiaires, puis aux 20 711 variantes pondérées. Vérifier par sexe, génération et régime les durées, épisodes continus, derniers états, rangs de salaire et affiliations multiples. Mesurer les droits effectivement servis et le coût mémoire par lot. |
| **5. Estimer les départs conditionnels** | Le R estime par trimestre la probabilité de partir parmi les personnes qui attendent encore. Notre modèle répartit des fréquences entre quelques dates admissibles. | Construire les périodes à risque avec les non-partants, mesurer séparément l’éligibilité et le recours, tester par régime et sexe. Évaluer les départs par âge, les décotes et surcotes, puis le coût des pensions à leur date réelle. |
| **6. Tester les droits restants, en parallèle** | Les différences de statut, d’assiette et de date empêchent souvent d’attribuer un désaccord au barème. | Rejouer les années mixtes et les points de chômage à entrées égales. Isoler les minima agricoles, primes, reports et capitaux. Ajouter des cas RCI et Ircantec, absents des 85 cas, avant de chiffrer un effet national. |

Le [test d’équivalence existant](../../../tests/test_grille_large.py#L1856)
échoue déjà sur la référence. L’écart maximal entre deux calculs de la page
atteint **−0,182024 point en 2070 au scénario 3**. Le seuil reste fixé à
10⁻⁶. Cette différence entre systèmes de calcul est distincte de l’écart
au COR du système actuel. Les [contrôles de population](2026-12-30-trajectoire-population.md)
isolent le problème sans changer les pensions.

Le coût du calcul sur la grille élargie dépendra des filtres et du nombre de
dates admissibles. Les 20 711 variantes donnent 600 619 couples avec les
29 générations centrales avant filtre. Sur les poids d’entrée de 2020,
la part des profils féminins passe de 13,18 % à 53,74 %, pour 52,78 % de
femmes parmi les retraités de l’EIR. Une partie des données de l’EIR sert
déjà à construire les variantes. Seule une comparaison des sorties sur
d’autres observations permettra de juger la représentativité.

### Où les pensions divergent déjà

Le [rejeu sur 85 cas](2026-12-30-trajectoire-droits.md) retrouve **524 accords
et 300 écarts** sur 824 quantités. Les tolérances dépendent de la quantité,
parfois avec des plages très larges. Aucun accord enregistré ne se rompt.
Sur les 35 pensions les mieux comparables après filtrage des dates, capitaux
et conversions, l’écart absolu médian est de 2,44 %. Ces cas n’ont aucun
poids national attribué.

Sur 33 comparaisons de points Agirc-Arrco, passer des taux individuels
minimaux aux taux moyens **déjà appliqués au calcul national** ramène la
médiane absolue de 14,22 % à 0,10 %. Il reste 13 écarts supérieurs à 0,5 %,
sur quatre profils. Les points du cas 3 avec chômage dépassent le témoin
de 14,87 % à 20,07 % selon la génération. Les priorités concrètes sont
les états simultanés, les périodes indemnisées et les points gratuits.
Ce rapprochement ne justifie aucune seconde majoration des taux moyens.

## Les choix de départ dans le code R

Le [paramétrage par défaut](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/gestionParametres.R#L344-L352)
retient les générations 1950 à 1954, la mortalité différentielle, les
non-partants et 5 % pour le test du modèle de départ. Le [premier modèle
configuré](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/_configModele.yaml#L16-L28)
est une régression logistique avec correction de Firth par sexe et caisse
principale. Parmi ses variables figurent l’ouverture des droits, la distance
au taux plein avant et après le seuil, son accessibilité, le plafond d’âge,
le trimestre civil, celui de naissance et la pluralité d’affiliations.

Les lignes suivantes renvoient à [modeleDepart.R](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/modeleDepart.R).

- Les observations d’estimation tiennent compte des personnes encore sans
  liquidation (405–1245). Le calcul déplie les dates possibles par trimestre
  dans une fenêtre bornée à 70 ans (1957–2180). Les régimes spéciaux
  sont rattachés au SRE pour la prédiction, puis la première méthode
  configurée est retenue (1800–1826).
- Si la probabilité conditionnelle au trimestre est `p` et la proportion
  encore en attente `r`, la proportion qui part vaut `r × p`. Le R cumule
  ces départs puis divise par le cumul final avant de sélectionner la
  première date franchissant le tirage individuel (2275–2400). Pour
  comparer des variantes, conserver les mêmes tirages par personne,
  ou sommer les fractions de cohorte si le calcul le permet.
- La correction de la population observée, le non-recours total ou partiel
  et le non-recours à une carrière longue répondent à des questions
  différentes. Voir `R/fonctionsImport.R:3458–3536`,
  `R/fonctionsCalculsPensions.R:962,1328–1500` et
  `_configModele.yaml:470–482`. Notre [grille de départs](../../../src/retraite_notionnelle/comportements.py)
  borne les fréquences par les droits ouverts et prolonge celles de 1957.
  Elle ne peut identifier seule le comportement de chaque assuré.

### Ce que les exécutions R ont vérifié

Le [contrôle R](../../../scripts/audit_trajectoire.R) charge des fonctions
de la révision identifiée et impose des entrées connues.

1. `estimerLogitFirth` retrouve 10 % et 90 % sur deux groupes fictifs de
   quatre observations avec respectivement zéro et quatre départs. Cette
   correction évite les coefficients infinis en cas de séparation complète.
2. Avec un modèle logistique constant à 50 % sur trois trimestres, les masses
   brutes sont 1/2, 1/4 et 1/8. Après normalisation par 7/8, sept quantiles
   régulièrement espacés produisent exactement **4, 2 et 1 départs** aux âges
   de 834, 837 et 840 mois. Ce test isole le prédicteur et son calendrier.
3. Avec des prédictions prescrites en 2038, 2039 et 2042 pour Cnav, SRE et
   CNRACL et le taux plein en 2040, `fonctionnaireAuTP = TRUE` renvoie
   **2038, 2040, 2040**. Cette option active par défaut remplace la date
   prédite dans le public (1861–1875). La variable `nbTrimAuTauxplein`
   calculée auparavant conserve −4 et +8 trimestres pour les deux agents.
   Aucune autre occurrence explicite dans les fichiers R inventoriés.
   On ne peut en déduire un effet financier. Recalculer toute distance
   à partir de la date définitive lors d’une reprise.
4. Le générateur d’identifiants produit 606 et 966 personnes fictives selon
   le mode. Les deux univers couvrent 19 générations. Leur fonction est de
   tester le logiciel, leurs fréquences ne décrivent pas la France.

### Trois transpositions sur notre grille

Chaque essai reprend la même grille, puis recalcule les durées, les poids,
les mois payés, le raccord de 2024 et les dépenses annuelles. Les essais
isolent des choix du modèle de départ. Aucun ne réestime les coefficients
de la DREES.

- **Fonction publique.** Reporter au premier taux plein les branches
  ordinaires des fonctionnaires civils de l’État et de la CNRACL. Conserver
  les variantes ayant commencé tôt et les autres régimes. Dans cette
  transposition, décote et surcote publiques tombent à zéro. En 2024, la
  DREES observe 18,4 % et 37,6 % de ces motifs pour l’État civil, 9,5 %
  et 23,3 % pour la CNRACL. Les populations comparées diffèrent, notamment
  pour les affiliations secondaires.
- **Sexe.** Remplacer la part de 46,00 % de départs immédiats parmi les
  décotes par 36,75 % chez les hommes et 51,46 % chez les femmes, calculées
  sur la génération 1953 de l’EIR 2020, si deux dates sont disponibles.
  Les profils portant effectivement des décotes sont ici masculins.
  Cette grille est insuffisante pour évaluer la branche féminine.
- **Trimestres.** Garder les 46,00 % à l’ouverture quand une alternative
  existe. Répartir uniformément le solde entre trimestres admissibles
  avant le taux plein au lieu de le concentrer au milieu. Sur 5 409 demandes,
  5 208 dates pour 625 couples profil-génération vérifient les conditions de
  date, de droit servi et de minoration sans majoration. Chaque date reçoit
  les droits calculés pour elle. La répartition uniforme est une hypothèse
  d’essai, distincte du modèle logistique estimé.

| Variante | Erreur des taux par âge, points | Erreur annuelle des effectifs, personnes | Premiers départs 2038 | Écart moyen d’âge 1971–1976, mois | Erreur absolue des dépenses 2035–2045, points de PIB |
|---|---:|---:|---:|---:|---:|
| Référence | 2,3352 | 65 263 | 844 391 | −4,46 | 0,20580 |
| Taux plein public | 2,3675 | 63 155 | 843 605 | −5,78 | 0,21639 |
| Décote selon le sexe | 2,3717 | 64 988 | 844 727 | −4,31 | 0,20609 |
| Décote par trimestre | 2,3177 | 65 134 | 844 088 | −4,46 | 0,21096 |

Les taux sont confrontés aux 441 observations de la DREES, de 50 à 70 ans
sur 2004–2024. Les deux premières colonnes sont des moyennes absolues.
Pour la seconde, on applique les écarts de taux aux résidents de chaque
âge puis on somme avant de prendre la valeur absolue annuelle. L’âge est
pondéré au sein de chaque génération à 65 ans et comparé au COR. Les
effectifs de 2038 sont des calculs du modèle. La dispersion trimestrielle
améliore les taux par âge mais augmente l’écart de dépense en 2038 de
0,00515 point. La distinction par sexe réduit la moyenne absolue de
seulement 0,000013 point sur 46 ans et détériore l’accord par âge.

## Performance et organisation du calcul

Les durées ci-dessous mesurent **notre calcul** sur la machine partagée.
Chaque passage reprend les droits déjà calculés, transforme si nécessaire
les calendriers, puis recalcule les durées, les poids et la projection.
L’ordre des quatre variantes est inversé au deuxième passage. Les contrôles
DREES, la création initiale des dossiers et les écritures sont hors mesure.

| Essai | Branches de départ explicites | 1, s | 2, s | 3, s | Médiane, s | Variation |
|---|---:|---:|---:|---:|---:|---:|
| Référence | 3 236 | 25,651 | 14,668 | 15,860 | 15,860 | — |
| Taux plein public | 2 097 | 12,510 | 12,946 | 13,998 | 12,946 | −18,4 % |
| Décote selon le sexe | 3 236 | 16,247 | 14,753 | 16,531 | 16,247 | +2,4 % |
| Décote par trimestre | 7 829 | 20,412 | 22,279 | 19,995 | 20,412 | +28,7 % |

Le calcul préalable des droits des **5 409 dates supplémentaires** a pris
193,66 s sur un processus et 86,06 s sur trois, soit un temps divisé par
2,25 sur ces deux passages. Ce coût s’ajoute à l’essai trimestriel.
Les exécutions ont subi des charges concurrentes différentes. Une seule
paire de mesures ne garantit pas un gain en production. La réduction du
temps dans l’essai public tient aussi à la suppression de dates possibles.

Dans la [mesure distincte du calage des six groupes](2026-12-30-trajectoire-agregats.md),
à droits et poids bruts déjà préparés, les médianes de trois passages
après chauffe passent de 12,62 à 14,58 s (+15,6 %). Ce périmètre plus
restreint interdit de comparer ces secondes à la première table ou de
les additionner. L’audit n’ajoute aucune étape au calcul des pages.

Pour élargir le calcul, le [lanceur de TRAJECTOiRE](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/lancerModele.R#L68)
sépare les étapes et les scénarios. Le paquet conserve la provenance des
rapports et vérifie séparément la complétude du cache par étape
(`R/cacheProvenance.R:5–22`). Il prévoit un budget de parallélisme lié
aux ressources (`R/utils-parallelisme.R`), des contrôles d’effets de bord
et un contrôle des données publiées dans les graphiques
(`R/controlerEffetsDeBord.R`, `R/confidentialiteSorties.R`). Notre
[mémoire de calcul](../../../src/retraite_notionnelle/memoire.py) et le
[pont vers le moteur](../../../src/retraite_notionnelle/pont.mjs) peuvent
être conservés. Les priorités techniques sont de terminer et agréger les
lots sans accumuler tous les dossiers, de conserver les identifiants des
entrées et des règles avec chaque résultat, puis de comparer temps à froid,
temps avec cache et mémoire maximale à résultats identiques.

## Portée de la comparaison et reproduction

Le [dépôt public de la DREES](https://git.drees.fr/drees_code_public/modeles/trajectoire)
a renvoyé un refus HTTP 403 depuis cet environnement. Le [miroir consulté](https://github.com/benbel/drees_trajectoire/tree/ce13fe743f138388d6944589033bb7f3f99e8700)
contient exactement la révision 3.3.2 du 20 novembre 2026 épinglée par notre
comparateur, `ce13fe743f138388d6944589033bb7f3f99e8700`, arbre Git
`9ef3f948c3d8ba3c9d20fe85d5e75414e0f6a353`. Le paquet déclare une
licence EUPL à partir de la version 1.1. Le script charge les sources
externes sans les recopier dans le moteur.

Les **67 fichiers R**, soit 72 766 lignes et 877 fonctions directement
déclarées au premier niveau, ont été analysés par le parseur R. La lecture
des mécanismes porte sur la chaîne de projection, ses paramètres, les
tests et les fonctions citées ici et dans les annexes. La comparaison
concerne cette révision précise. Les cas historiques à 1 % de progression
du salaire moyen et la configuration nationale COR 2026 à 0,7 % sont
distincts.

Les microdonnées individuelles EIC et EIR sont soumises à habilitation.
Plusieurs objets Git LFS du miroir sont restés à l’état de pointeurs,
dont le PIB annuel 2026 et le prédicteur de non-recours aux carrières
longues. L’exécution nationale de TRAJECTOiRE et le rapprochement de son
PIB annuel avec le nôtre restent donc ouverts. Les 85 pensions ont été
confrontées aux sorties R conservées dans le dépôt. Les cinq essais en
points de PIB ont été calculés **uniquement avec notre moteur**. Le COR
agrège les projections d’organismes différents. Une reproduction de ce
modèle de la DREES ne garantirait pas à elle seule une égalité avec le COR.

### Vérification indépendante des identités

Le [programme Catala](../../../catala/representativite/audit_trajectoire.catala_fr)
recalcule 3 645 calendriers, dont l’exemple R à trois dates. Le
[vérificateur](../../../scripts/verifier_audit_trajectoire.py) transforme
les poids absolus des branches en probabilités conditionnelles. Catala
retrouve la masse couverte, la date moyenne et la pension moyenne à
l’ouverture, et recalcule les **230 écarts et effets** des cinq essais
sur 46 ans. Le témoin est relu dans le bilan publié. Pour le contrôle de
population, le niveau de la variante est reconstitué à partir de l’écart
archivé. Le contrôle arithmétique complète le rejeu des simulations.

Z3 écarte les contre-exemples à sept propriétés algébriques sous leurs
hypothèses de domaine. Elles couvrent la conservation des personnes à
chaque trimestre, la conversion des poids, la normalisation des départs
dans la fenêtre, le regroupement au taux plein, l’invariance des parts
sous changement d’échelle commun, la décomposition entre stock et montant,
et la différence des écarts à PIB commun. Ces contrôles ne prouvent ni
la représentativité des profils ni l’exactitude des choix de comportement.

### Commandes

Depuis la racine du dépôt, avec l’environnement Python du projet, Node,
Catala et le module Python Z3. Les commandes R demandent un dépôt Git local
sur la révision épinglée, indiqué par `DEPOT_TRAJECTOIRE`, R, data.table et logger.
Les contrôles sans données individuelles d’enquête ont utilisé
Python 3.12.14, Node 24.22.3, R 4.5.0, data.table 1.18.6.1,
Catala 1.2.0+git20260822r08832f46b et Z3 5.5.0.

```sh
python scripts/confronter_trajectoire.py --epingle
Rscript scripts/audit_trajectoire.R "$DEPOT_TRAJECTOIRE" /tmp/inventaire.csv
python scripts/confronter_trajectoire.py --temoin
python scripts/diagnostic_droits_trajectoire.py
python scripts/audit_population_trajectoire.py
python scripts/audit_population_trajectoire.py --temoin-avant > /tmp/population.json
python scripts/audit_ancrage_trajectoire.py --chrono 3 --csv > /tmp/ancrage.csv
python scripts/audit_trajectoire.py --processus 3 --chronos 3 --csv > /tmp/departs.csv
note=docs/mesures/197/2026-12-30-trajectoire
cmp /tmp/inventaire.csv "${note}-inventaire.csv"
cmp /tmp/population.json "${note}-population.json"
cmp /tmp/ancrage.csv "${note}-ancrage.csv"
cmp /tmp/departs.csv "${note}-departs.csv"
catala typecheck --no-stdlib catala/representativite/audit_trajectoire.catala_fr
python scripts/verifier_audit_trajectoire.py --processus 3
python -m pytest -q tests/test_audit*trajectoire.py tests/test_diagnostic_droits_trajectoire.py
```
