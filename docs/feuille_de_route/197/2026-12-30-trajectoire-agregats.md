# Des droits par caisse à la part du PIB

**Le choix des poids explique une grande partie de la pente, beaucoup moins la bosse de 2038.**
Quand on garde la répartition des dépenses entre six groupes à son niveau de 2025,
l’écart au COR augmente de 0,418 point de PIB en 2038 et de 1,097 point en 2070.
La hauteur de 2038 par rapport à la droite reliant 2035 à 2045 ne change que de
0,008 point. Il faut donc distinguer la dépendance de la trajectoire à ses cibles
de la recherche d’un excès local de liquidations.

L’audit porte sur [TRAJECTOiRE 3.3.2, révision
ce13fe74](https://git.drees.fr/drees_code_public/modeles/trajectoire/-/tree/ce13fe743f138388d6944589033bb7f3f99e8700).
Les références `R/` et `docs/*.qmd` désignent cette révision. Les chemins Python
et JavaScript sans préfixe désignent `src/retraite_notionnelle/` dans notre dépôt.
Les résultats chiffrés ci-dessous proviennent de deux calculs sur **notre grille nationale**.
Ils ne mesurent ni l’erreur ni la vitesse de TRAJECTOiRE sur les échantillons de la DREES.

## Une expérience sur les six parts de dépenses

Dans TRAJECTOiRE, `R/fonctionsImputations.R:4361–4385,5115–5172` transforme des
cibles de cotisants et de chômeurs du COR en contraintes sur les transitions de
carrière. L’ajustement multiplicatif conserve la somme des probabilités par cellule.
Le code vérifie la faisabilité de chaque marge, traite les marges inatteignables et
contrôle la convergence du système commun (`1943–1962,2089–2138,2246–2269`).
Les masses de prestations sont ensuite calculées sur les droits individuels.
Dans cette chaîne, nous n’avons trouvé aucune contrainte sur les six parts de
dépenses projetées que nous utilisons.

Chez nous, `cout.py:4661–4705,4757–4802` ajuste chaque année les poids de carrière
pour répartir les **droits directs** comme les dépenses **réversion comprise**
de six groupes du COR. Les six valeurs en part de PIB fixent des proportions
entre groupes. Multiplier les six par un même facteur laisse ces proportions
inchangées. Le total de la dépense simulée reste libre de s’écarter du COR.
Le dernier ajustement conserve le poids total, le nombre de personnes déjà parties
et les bénéficiaires de la Cnav obtenus avant la contrainte du RCI, à l’intérieur
de chaque variante (`cout.py:4610–4648`, `calage_cohortes.py:90–129`).
Ces nombres peuvent donc différer **entre** variantes.

| Part de chaque groupe dans la somme des six, en % | 2025 | 2038 | 2070 |
|---|---:|---:|---:|
| Régimes alignés (LURA) | 42,517 | 46,071 | 52,742 |
| Fonction publique de l’État | 15,257 | 12,259 | 8,246 |
| CNRACL | 6,891 | 7,789 | 7,385 |
| Non-salariés, base | 2,311 | 1,779 | 1,399 |
| Régimes spéciaux | 4,506 | 3,484 | 1,441 |
| Complémentaires | 28,517 | 28,620 | 28,787 |

Source des parts du témoin, [décomposition du COR](../../../data/reference/macro/decomposition_depense_retraite.csv),
colonne `valeur` pour `depense_part_pib`, divisée par sa somme annuelle sur les six groupes.
Le gel reconduit la première colonne après 2025. Les valeurs 2025 par groupe
sont elles-mêmes marquées « projetée ». L’expérience ne reconduit ni les poids
des carrières ni les effectifs de 2025. Elle conserve les droits, les probabilités
de liquidation, la méthode de pondération initiale, les cibles de bénéficiaires
du RCI et les règles de survie. Elle recalcule chaque année les poids, les
survies relatives, les paiements et les personnes effectivement parties.

### Écarts et décomposition

L’écart signé vaut 100 fois la différence entre les fractions du PIB du modèle
et du COR. Les trois dernières colonnes expriment l’effet du gel et ses deux
composantes, en points de PIB. [Les 46 exercices](../../mesures/197/2026-12-30-trajectoire-ancrage.csv)
donnent aussi les niveaux, les effectifs au 31 décembre et la part des poids
réaffectée entre les profils.

| Année | Écart témoin | Écart avec gel | Gel moins témoin | Effet du stock | Effet du montant par personne |
|---|---:|---:|---:|---:|---:|
| 2025 | −0,003045 | −0,003045 | 0 | 0 | 0 |
| 2030 | +0,043341 | +0,254018 | +0,210677 | +0,017366 | +0,193311 |
| 2035 | +0,175334 | +0,511859 | +0,336524 | +0,038809 | +0,297716 |
| 2038 | +0,279824 | +0,698070 | +0,418245 | +0,047672 | +0,370573 |
| 2039 | +0,287804 | +0,722361 | +0,434557 | +0,052938 | +0,381619 |
| 2040 | +0,276591 | +0,734504 | +0,457914 | +0,057431 | +0,400483 |
| 2045 | +0,057898 | +0,640070 | +0,582172 | +0,072685 | +0,509487 |
| 2050 | −0,015437 | +0,644335 | +0,659772 | +0,099637 | +0,560135 |
| 2070 | +0,131400 | +1,228526 | +1,097126 | +0,126920 | +0,970206 |

L’écart absolu moyen non pondéré passe de **0,086070 à 0,647816** point
sur 2025–2070 et de 0,205796 à 0,665673 sur 2035–2045.
Le maximum du témoin est en **2039**. Sur 2035–2045, le maximum avec gel est en
2040. Pour examiner précisément 2038, on calcule
`écart(2038) − 0,7 × écart(2035) − 0,3 × écart(2045)`.
Il passe de 0,139720 à 0,147747 point. Le gel laisse donc l’essentiel de
cette déviation locale. Il n’identifie aucune cause particulière de la bosse.

Pour une part de PIB `D`, un stock de bénéficiaires `N` et `P = D / N`, la
variation de D est la somme de `ΔN × moyenne(P)` et `ΔP × moyenne(N)`, où les
moyennes portent sur les deux variantes. Cette identité partage le terme croisé
à parts égales. Les écarts d’une dernière décimale du tableau viennent des arrondis.
En 2038, le gel déplace 6,320 % des poids de profils (demi-somme des écarts absolus),
augmente le stock de 63 160 personnes et le montant par personne de 2,584 %.
Ce dernier représente environ 89 % de la hausse. Il incorpore le changement de
composition et de mois payés. On ne peut en déduire une hausse des droits
à la liquidation d’une personne donnée. Un même profil touche plusieurs caisses,
ce qui interdit aussi d’attribuer l’effet à la seule fonction publique de l’État.

### Indépendance et contrôles

1. Le [script](../../../scripts/audit_ancrage_trajectoire.py) reprend la grille
   de service corrigée, avec ses durées et ses comportements
   (`scripts/diagnostic_comportements.py:42–82`). Il reconstruit les deux
   calages à partir des poids bruts. Le témoin doit reproduire la masse, les
   bénéficiaires et les années servies du calcul national de 2024 à 2070 et
   ses parts de PIB de 2025 à 2070, à une tolérance relative de 10⁻¹².
   Les poids et le service sont strictement identiques entre variantes en
   2024 et 2025. Ces vérifications ont réussi.
2. À chaque exercice de 2025 à 2070, les poids sont finis, positifs ou nuls et
   de somme un. Après réalignement des survies, les parts calculées sur les
   versements s’écartent de leurs cibles de 10⁻⁸ au plus en fraction et les
   bénéficiaires du RCI de 0,001 personne au plus.
3. Le calcul du numérateur repart du service propre à la variante, de la
   dépense de 2024 et du facteur annuel de réversion. Le raccord de champ
   s’applique ensuite. La dépense totale future du COR est lue pour calculer
   les écarts. La préparation commune produit aussi le bilan national pour
   contrôle. Ses masses et rapports de service futurs ne sont pas injectés dans
   le numérateur de la variante. Les [tests](../../../tests/test_audit_ancrage_trajectoire.py)
   vérifient ce point avec des données futures indéfinies et confrontent
   l’archive au [témoin publié le 29 décembre](../../mesures/197/2026-12-29-les-comportements-cor.csv).
4. Le COR intervient encore via les effectifs de plusieurs caisses, notamment
   les séries de la fonction publique et des régimes en fermeture, la
   prolongation de la cible RCI de l’enquête annuelle auprès des caisses
   (`donnees/effectifs.py:58–90,114–165`), la réversion et les hypothèses
   macroéconomiques. La comparaison mesure une sensibilité conditionnelle.
   Le gel systématique des parts serait une hypothèse économique forte,
   démentie notamment par la fermeture de régimes. Nous l’écartons
   comme correction du modèle et comme borne d’erreur.

Le [contrôle commun](../../../scripts/verifier_audit_trajectoire.py) rapproche
les 46 lignes du CSV des données du COR et du bilan national. Il fait recalculer
les écarts et l’effet du gel par [Catala](../../../catala/representativite/audit_trajectoire.catala_fr).
Z3 vérifie que, pour un même PIB strictement positif et une même cible,
la différence des écarts est égale à la différence des dépenses divisée par
ce PIB, à unités identiques. Ces contrôles ne valident pas économiquement
les cibles de pondération.

### Temps mesurés

Les deux variantes recalculent les poids sur les mêmes 47 années, le service
au prorata et le raccord. Les carrières, les droits et les poids bruts sont déjà
disponibles. La production du témoin national de contrôle, les vérifications et
l’écriture du CSV sont hors chronomètre. Après un passage de chauffe de chacune,
les ordres sont témoin puis gel, gel puis témoin, témoin puis gel.

| Temps en secondes | 1 | 2 | 3 | Médiane |
|---|---:|---:|---:|---:|
| Témoin, écoulé | 15,0476 | 12,6198 | 11,5298 | 12,6198 |
| Gel, écoulé | 14,5830 | 13,2473 | 17,6674 | 14,5830 |
| Témoin, processeur | 14,8812 | 12,4976 | 11,4226 | 12,4976 |
| Gel, processeur | 14,4543 | 13,1473 | 14,2047 | 14,2047 |

Le gel prend **15,6 % de plus en temps écoulé médian et 13,7 % de plus en
temps processeur médian** sur ce poste. Les trois passages sont dispersés,
le premier couple donne même le signe inverse. Aucun gain robuste ne se dégage.
Chaque passage reproduit les résultats de chauffe. Deux exécutions, avec et
sans chronométrage, ont donné des CSV identiques.

```sh
python scripts/audit_ancrage_trajectoire.py --csv --chrono 3 > /tmp/ancrage.csv
cmp /tmp/ancrage.csv docs/mesures/197/2026-12-30-trajectoire-ancrage.csv
python -m pytest -q tests/test_audit_ancrage_trajectoire.py
```

## Où les agrégats divergent

### Anciens retraités et nouvelles liquidations

TRAJECTOiRE combine l’échantillon interrégimes de retraités (EIR 2020) et
l’échantillon interrégimes de cotisants (EIC 2017). Le paramétrage situe
la jonction à la génération 1950 (`R/gestionParametres.R:286–299,341`).
La pension EIR est valorisée en décembre 2020 (`R/fonctionsImport.R:1221`).
Pour les pensions périodiques et les flux filtrés, l’agrégation conserve les
générations nées jusqu’en 1950 inclus dans l’EIR et à partir de 1951 dans la
projection EIC (`R/fonctionsAgregation.R:696–721,914–932,1265–1290`).
Cela empêche de compter deux fois une génération observée dans les deux sources.

Chez nous, les 19 profils décrivent aussi les générations déjà retraitées.
La comparaison nationale ajoute les choix de liquidation et corrige les durées.
Ces options dépendent de la grille, des poids et du mode de liquidation
(`cout.py:5375–5415,6338–6362`). La pyramide de résidents de l’Insee fournit les
effectifs. Les montants des vieux retraités restent reconstruits.
**Test à reprendre** — isoler la masse des retraités présents à la date d’ancrage,
la suivre jusqu’au décès et ajouter les entrées ultérieures. Un écart concentré
sur le stock ancien orienterait vers la revalorisation ou la survie. Un écart
concentré sur les nouveaux droits orienterait vers les carrières et les départs.
Avec des tables agrégées seules, ce partage reste estimé.

### Caisses, personnes et versements uniques

La correspondance de `R/fonctionsSupport.R:22–69` alimente les traitements R et
les regroupements SQL. Ses onze familles et nos six groupes
(`donnees/equilibre.py:423–437`) se croisent ainsi.

| Familles TRAJECTOiRE | Traitement pour notre comparaison COR |
|---|---|
| Régime général, MSA salariés | Rapprocher de LURA avec la base des indépendants, en contrôlant qui sert le droit unique. |
| Indépendants | Scinder la base alignée et le RCI. Préserver les anciens droits en points. |
| MSA exploitants, professions libérales | Séparer base et complémentaires avant de regrouper. Vérifier la couverture des sections et des avocats. |
| SRE, CNRACL | Conserver deux groupes distincts, État et CNRACL. |
| Agirc-Arrco, Ircantec | Conserver deux caisses avant le total des complémentaires. Regrouper Agirc et Arrco historiques dans leur famille commune. |
| Régimes spéciaux | Conserver le détail des caisses avant toute comparaison. Les listes divergent, par exemple pour l’ENIM et le FSPOEIE. |
| RAFP | Isoler cette famille. Elle est hors des six groupes dans notre comparaison en répartition. |

Les huit régimes spéciaux nommés dans `R/gestionParametres.R:255–265`
s’ajoutent aux catégories génériques du regroupement. La passerelle doit
conserver une ligne d’écart pour les codes non appariés. Partir des familles
agrégées ferait perdre l’information nécessaire pour scinder base et complémentaire.

Un versement forfaitaire unique (VFU) contribue à la masse de l’année dans
`R/fonctionsAgregation.R:1079–1102,1283–1290`. La table des pensions périodiques
fournit les effectifs. Notre interface `pont.mjs:508–523` transmet les pensions
positives datées, en excluant les droits hors répartition lorsque l’option est
active. Elle ne fournit aucun flux de VFU distinct. Un capital et une rente
produisent des calendriers différents. Leur comparaison exige de séparer les
montants uniques des droits récurrents, surtout pour les petites affiliations.

### Flux, stock et pension moyenne

| Mesure | TRAJECTOiRE | Notre comparaison |
|---|---|---|
| Flux tous régimes | Année de liquidation dans la caisse principale. | Premier départ de la carrière, suivi des ouvertures propres aux caisses. |
| Flux par groupe | Lignes de liquidation positives, avec filtre de génération. Aucune déduplication explicite par groupe à cette étape. | Le diagnostic des comportements classe le départ sous le régime principal du profil. |
| Retraités | Identifiants ayant un paiement périodique dans l’année, dédupliqués par groupe puis tous régimes. Un décès en cours d’année peut être compté. | Personnes au 31 décembre, ou mois servis divisés par douze. Une personne ne compte qu’une fois au total. |
| Pension moyenne | Masse annuelle par bénéficiaire payé, divisée par douze. L’indicateur de liquidation additionne séparément les droits de la personne par année et groupe, avec modulation temporaire, avant moyenne pondérée. | Dépense directe rapportée au stock de clôture ou aux années servies. Le diagnostic d’ouverture retient les seuls droits ouverts à la date du départ. |

Repères pour le tableau — `R/fonctionsAgregation.R:701–733,763–791,919–932,962–971,979–1008,1414–1428,1449–1494`,
`cout.py:1309–1345,3231–3266,3409–3443,4056–4075`,
`scripts/diagnostic_comportements.py:101–133` et `scripts/references_comportements.py:63–89`.
Le rapport externe sur l’enquête annuelle des caisses (EACR) a encore un autre
champ. Il retient les vivants fin décembre en France ou à l’étranger
(`R/rapportEacr.R:558–569`). Le seul remplacement du dénominateur d’une moyenne,
à paiements inchangés et avant tout recalage, déplace la dépense de **0 point
de PIB**. Recaler les poids sur une moyenne mal définie peut en revanche
déplacer la dépense.

### Survie, dates et revalorisation

Dans la branche EIC, le calcul de mortalité différentielle utilise notamment
l’invalidité ou l’inaptitude et les quartiles de rémunérations relatives cumulées
avant 50 ans, avec une majoration de 25 % des traitements de certaines caisses
publiques. Cette borne limite la rétroaction d’une réforme d’âge sur la date
de décès. La branche EIR utilise des quartiles de pension par génération
(`R/fonctionsImputations.R:6906–6979,6996–7015,7039–7095`).
Le moteur construit une date de décès avec une convention de milieu d’année
d’âge, cumule les revalorisations par caisse et cohorte de liquidation, puis
additionne les intervalles positifs de paiement entre liquidation, revalorisations
et décès. La pension auxiliaire à 68 ans peut être calculée pour une personne
déjà décédée sans créer de mois payés après sa mort
(`R/fonctionsCalculsPensions.R:5708–5748,5755–5826`).

Chez nous, les survies propres aux profils sont rapportées à leur moyenne
pondérée par génération, afin de préserver les effectifs de la pyramide.
Le service utilise l’effectif moyen entre deux débuts d’année, avec un traitement
particulier en bord de série. Les dates d’ouverture, l’étalement des naissances
et les montants revalorisés sont pris en compte par caisse
(`cout.py:2908–2949,3231–3314,3402–3445`, `donnees/population.py:301–350`).
Ces deux méthodes peuvent donner des mois payés différents à stock final
identique. Le signe dépend des dates et du montant des droits des sortants.

### Réversion, minimum vieillesse et financement

TRAJECTOiRE simule les droits directs et les minima contributifs (Mico, Miga,
PMR). Les pensions de réversion et le minimum vieillesse sont hors calcul.
L’ASPA intervient comme seuil d’écrêtement de la PMR
(`docs/en-bref.qmd:123,192,226–227`, `docs/sections/6-calcul-des-pensions.qmd:830,905`).
Dans la comparaison PSTAB, le code applique aux droits directs le facteur
`1 − MV / Presta` (`R/fonctionsAgregation.R:448–452`). Cette convention estime
un champ hors minimum vieillesse. La synthèse PSTAB reste celle de **2024**
même lorsque les hypothèses sont celles du COR 2026
(`R/gestionParametres.R:117–128`).

Notre modèle applique aux droits directs mis à l’échelle de 2024 le facteur
`(1 − part de réversion 2024) / (1 − part de réversion de l’année)`.
Le raccord au champ COR estime le changement du minimum vieillesse en 2025
par le changement du transfert du FSV, puis maintient sa part estimée
(`cout.py:1198–1239,5505–5514,5562–5567`, `donnees/depenses.py:334–350`).
La baisse de la part de réversion modère donc la croissance des dépenses par
rapport à une part inchangée. Une reprise des seuls droits directs de TRAJECTOiRE
imposerait de conserver un compte séparé de ces autres dépenses.

`R/fonctionsAgregation.R:1151–1189,1378–1405` agrège les cotisations pondérées
en annulant la part employeur du SRE et de la RAFP dans cette somme. Les
effectifs de cotisants y additionnent les poids des lignes. Le solde calculé est
la différence entre cotisations et prestations. Le rapport distingue aussi
un ensemble hors régimes équilibrés. Chez nous, les cotisations ont leurs
propres poids de cotisants et suivent les années de carrière décalées entre
cohortes voisines. Le solde du scénario central reprend le compte du COR,
auquel les autres scénarios appliquent des rapports de masses
(`cout.py:4162–4213,5544–5545,5646–5674`). Les transferts, exonérations et
contributions d’équilibre exigent un rapprochement séparé avant de comparer
les soldes.

### Dénominateur du ratio au PIB

Les hypothèses par défaut sont celles du COR 2026, avec un salaire moyen
par tête à 0,7 % et un chômage à 7 %. Le code R lit le PIB annuel en valeur,
écarte les colonnes de chômage à 5 % pour ce millésime, vérifie l’unicité
des clés et convertit les milliards en euros avant le rapport
`100 × masse / PIB` (`R/gestionParametres.R:96–101,228–235,252,716–735`,
`R/fonctionsAgregation.R:1499–1532`, `R/rapportCor.R:324–344`).
Notre prolongement nominal combine les cibles de croissance réelle du COR
par période, son profil annuel d’emploi et l’inflation
(`cout.py:5515–5525`, `donnees/macro.py:240–269`).
L’égalité des taux de croissance sur une période ne garantit donc pas celle
des PIB courants annuels. Le miroir consulté ne fournissait qu’un pointeur
Git LFS pour `hypo_Salaires_Prix_PIB_2026_correctionColYsmpt.rds`.
Le contrôle chiffré du différentiel de dénominateur reste ouvert.

Enfin, la dépense affichée du scénario central est par construction celle
du COR (`cout.py:5568–5575`). La série utilisée dans cette annexe est
`parts_pib_champ_cor`. Confondre ces deux sorties annulerait artificiellement
l’écart mesuré.

## Ordre de reprise proposé pour les agrégats

1. **Rendre les écarts vérifiables.** Conserver le calcul national actuel comme
   témoin. En parallèle, produire les droits directs, les VFU, les autres
   dépenses et le PIB séparément. Publier à la fois les personnes payées,
   le stock final et les mois servis par caisse et tous régimes. Exiger que
   les trois décompositions restituent la même masse de pensions périodiques.
2. **Tester un calage en amont.** Sur les mêmes 19 profils, contraindre les
   transitions d’emploi, la population par génération et les affiliations,
   puis réserver les parts futures de dépenses à la validation. Documenter
   les marges impossibles, les écarts après calage et les poids déplacés.
   Comparer le niveau, la pente et la déviation locale à périmètre et PIB
   communs. Le gel mesuré ici quantifie l’enjeu de cette étape.
3. **Séparer stock ancien et droits nouveaux.** Suivre les entrées, la survie
   et les mois dus par cohorte. Vérifier les non-résidents et rapprocher
   les sorties avec les tables de l’EACR. Isoler la revalorisation du stock
   avant de modifier les comportements de liquidation.
4. **Rapprocher le financement à part.** Tester les conventions employeur,
   les régimes équilibrés et les transferts sur un même exercice documenté.
   Cette étape concerne surtout les recettes et le solde. Elle n’explique
   pas à elle seule une hausse du ratio des dépenses au PIB.
