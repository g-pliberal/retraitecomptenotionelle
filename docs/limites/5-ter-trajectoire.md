# 5 ter. La trajectoire projetée : ce qu'elle suppose, et ce qu'elle vaut

La seconde moitié de la page **Coût** projette les six systèmes de 2025 à 2070.
Rien n'y est certifié, rien ne peut l'être, et le lecteur doit savoir sur quoi
chaque chiffre repose. La dépense du système actuel, elle, n'est pas du modèle :
c'est celle que le COR projette dans son dernier rapport, à la part de PIB près
(`test_la_trajectoire_du_systeme_actuel_est_celle_du_cor`) ; les autres systèmes
en sont tirés par le rapport de masses du modèle.

**Ce qui n'est pas de nous.** La démographie est celle du scénario central des
projections de population 2026 de l'INSEE : effectifs par âge de 1962 à 2070,
observés jusqu'en 2023. C'est cette source qui fixe l'horizon de la page — 2070
et pas 2080 — et non une préférence du dépôt. L'INSEE publie seize autres
scénarios ; le modèle lit les six qui ne diffèrent du central que par une
composante — l'espérance de vie (`Parametres.hypothese_esperance_vie`), la
fécondité et les migrations (`Population(demographie=...)`), basses et
hautes —, et la page Coût les montre tous les six, en deux dépliants. Sous une
variante, la dépense du COR suit ce que sa pyramide change à la masse du
système actuel, et son PIB ce qu'elle change aux 20-64 ans, l'emploi du COR
suivant le central ; et le compte de la proposition et sa pension servie
s'indexent sur la masse salariale de la variante, celle du central multipliée
par ce que la variante change aux 20-64 ans (`Pensionne.capitaux`,
`RevalorisationServie.pour_la_proposition`). Les autres systèmes notionnels
gardent l'indexation du central, sur la page aussi : la grille ne garde pas
leurs cotisations. Deux composantes croisées ne se lisent pas : l'INSEE ne les
publie pas. Les hypothèses macroéconomiques sont celles du COR, déjà décrites
dans `data/reference/macro/hypotheses_projection.yaml`.

**Comment le modèle répartit la croissance du PIB entre les années.**
Le tableau 2.1 du rapport du COR de juin 2026 donne la croissance annuelle
moyenne du PIB en volume sur trois périodes, 2025-2030, 2030-2045 et
2045-2070. Le scénario de référence reproduit la croissance cumulée de
chaque période. À l'intérieur de chacune, le modèle suppose que le PIB réel
par emploi croît à taux constant. Les variations annuelles de l'emploi
déterminent donc le profil de la croissance. L'emploi varie au total de
<!--chiffre:mesure(emploi_projete)-->−6<!--/--> % entre 2025 et 2070. L'inflation du modèle permet de passer du volume
au PIB nominal.

Le taux nominal de <!--chiffre:valeur(data/reference/macro/hypotheses_projection.yaml:scenarios.cor_reference.pib_nominal*100)-->2,45<!--/--> % par an à emploi constant sert de point de départ.
Le [calage sur le PIB en volume](../feuille_de_route/197/2026-12-29-le-pib-reel-et-les-parts-de-pib.md)
le corrige période par période. Les variantes de productivité du COR
reçoivent les mêmes facteurs correctifs. La masse salariale conserve sa
propre trajectoire. Le coût et l'indexation sur le PIB nominal utilisent
la même série. La page Coût n'a plus de PIB à elle.

Elle en avait un jusqu'au 20 septembre 2026, et c'était le paramètre le plus
discutable de la section : le rythme du COR corrigé par la **population des
20-64 ans**, qui recule de 10 % là où son emploi recule de 6 %. Ce proxy avait
été posé contre une hypothèse d'emploi constant, qui aurait prêté à la France de
2070 douze pour cent d'actifs qu'aucune projection ne lui donne ; l'hypothèse a
disparu le même mois (action 46), le proxy lui a survécu quelques jours, et le
dépôt a porté pendant ce temps TROIS PIB projetés — celui-ci, celui de
l'indexation, et celui qu'implique le compte du COR. Une part de PIB dont le
dénominateur n'est pas celui du reste du dépôt ne se compare à rien. La
substitution rend 1,05 point : la trajectoire 2070 passe de 19,4 à **18,35 %**,
et c'est du dénominateur seul — aucune pension ne bouge.

**Ce que la substitution laisse ouvert.** Le PIB reste UNIQUE PAR ANNÉE, commun
aux six systèmes. C'est ce qui rend les six courbes comparables, et c'est aussi
une hypothèse : la trajectoire d'emploi ne s'applique qu'aux systèmes 2 à 6
(action 46, « un emploi qui bouge sous la réforme, pas sous le droit constant »),
alors que le PIB qu'elle produit sert de dénominateur aux six. Un système qui
déplacerait réellement l'emploi déplacerait son propre dénominateur, et la page
ne sait pas le montrer.

**Ce qui n'est pas modélisé.** Le taux de couverture est supposé constant : le
modèle compte des générations, non des cotisants, et suppose que la même
proportion de chacune perçoit une pension et que la carrière type ne change pas.
Un recul de l'âge effectif de départ, une carrière plus longue ou plus hachée
déplaceraient la trajectoire. Aucune règle de pilotage n'est appliquée non plus :
un système notionnel réel porte un coefficient d'équilibre qui ajusterait toutes
ses pensions par un même facteur — commun, donc sans effet sur les écarts entre
carrières, mais avec effet sur les courbes de cette page. Ce coefficient est
désormais CALCULÉ, section « Le solde, et non le coût » de la même page, à
partir des ressources que le COR publie ; il n'est toujours pas appliqué, et le
§ 5 dit ce que cette distinction coûte.

**La transition de la proposition, caisse par caisse.** La retraite de base passe
au compte à la bascule ; une complémentaire n'y entre qu'une fois ses réserves
épuisées. D'ici là, elle garde ses cotisations, sans la CEG ni la CET, et sert
ses pensions à ses règles, les anciennes et les nouvelles, sans l'argent de
l'État. À son entrée, ses cotisants passent à <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %, et ses pensions vont par
cinquièmes à celles du compte, puis suivent la masse salariale. La règle est une fiche
(`proposition/data/reference/regles/proposition/transition_des_pensions_en_cours.yaml`) ;
son calcul est dans `moteur/js/transition.js` et `moteur/js/revalorisation.js`.
Ce qu'elle laisse de côté :

- **Les réserves ne couvrent rien du déficit compté.** Jusqu'en 2029, près d'un
  point de PIB par an de ce déficit est celui de l'Agirc-Arrco, que ses réserves
  paient. La dette affichée ignore les réserves de tous les systèmes : elle le
  compte comme un emprunt, et celle de la proposition en est plus haute d'autant.
- **L'année d'entrée est écrite dans la fiche**, pour la bascule de référence. Un
  test la relit dans la projection des réserves
  (`test_la_transition_fait_entrer_chaque_caisse_a_l_annee_projetee`), mais elle
  ne bouge ni avec les variantes de population ni avec un réglage.
- **Deux caisses manquent à la grille, une autre y pèse trop.** Aucune carrière
  type n'est celle d'un avocat ou d'un navigant : ce que leurs caisses encaissent
  et versent à part, moins d'un vingtième de point de PIB, n'est compté d'aucun
  côté. Et les contractuels publics donnent à l'Ircantec plus de deux fois le
  poids que le COR lui compte : la dépense de la proposition en est plus haute,
  de deux milliards d'euros par an au plus, jusqu'à son entrée en 2055. La
  ventilation par caisse des avantages (§ 5 bis) corrige ce poids ; les rapports
  de masses dont le coût est tiré gardent celui de la grille.
- **Qui a plusieurs complémentaires attend la dernière.** Il ne passe à
  <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % que quand toutes ses caisses sont au compte, et garde d'ici là les
  cotisations de chacune.
- **Les réversions déjà versées restent sur les prix** : la proposition les garde
  telles quelles.

**Le fonds des mauvaises années, dans la proposition.** Il reçoit un centième de
chaque pension que l'indice du compte revalorise, et ne paie que l'année où cet indice
recule (`proposition/data/reference/regles/proposition/fonds_des_mauvaises_annees.yaml`).
Sur les hypothèses de la page l'indice ne recule jamais après la bascule : elle
montre un fonds qui grossit, et le recul qu'il comblerait, non une crise. Son
argent est à côté du régime, dont la dépense, le solde et la dette sont ceux
d'avant la retenue ; gardé par le régime, il en réduirait l'emprunt d'autant. Le
rendement qu'on lui prête est celui de la masse salariale, par décision, et non
celui d'un placement. Dans le calcul d'une carrière, sa force est mesurée comme
si toutes les pensions y versaient depuis la bascule : un recul survenu peu après
l'entrée de l'Agirc-Arrco, dont les pensions y puisent sans y avoir versé, serait
un peu moins couvert qu'il ne le dit ; le coût agrégé, lui, compte ce que chaque
caisse y met. La retenue ne s'arrête jamais, même quand le fonds suffirait : c'est
une décision du parti, et le calcul laisse grossir un fonds qui ne sert pas.

**Ce que le pas de la grille laisse passer.** Une génération sur cinq est
simulée, et chacune représente les cinq classes d'âge qui l'entourent, décalées
d'un an à deux ans, chacune liquidant sa propre année : celle que le droit de
sa génération donne au cas type, depuis le 18 octobre 2026 (`cout._departs`),
et non plus celle de la génération simulée, décalée d'autant, qui faisait
partir un an trop tôt, sous la suspension de 2026, les cohortes de 1966 et
1967. Chacune touche la pension de la génération simulée, et verse au
calendrier de celle-ci, décalé d'autant. Une cohorte qui part
juste avant la bascule est donc représentée par une génération qui part juste
après, et hérite de son traitement : les courbes prospectives s'écartent de la
courbe actuelle d'un à deux dixièmes de pour cent avant même la bascule. Le
résidu est mesuré et un test le borne à un demi-point. La proposition, elle,
n'en hérite plus depuis le 28 septembre 2026 : une cohorte partie avant la
bascule y reçoit la pension du scénario dont elle part, sans mois au taux
unique ni pilier, et sa dépense égale celle du scénario 4 au centime chaque
année qui précède la bascule. Le pas commande le temps
de calcul de la page ; il ne doit pas commander la forme du résultat, et c'est
pourquoi les cinq cohortes ne basculent pas le même jour — sans quoi la
trajectoire avancerait par marches de cinq ans.

**Quelle série permet de tester le modèle sans utiliser les dépenses futures ?**
Les poids du comparatif publié ci-dessous dépendent des parts de dépenses
que le COR projette par groupe. La [projection sur les actifs](../feuille_de_route/197/2026-12-30-calage-activite.md)
sépare le calcul de la validation. Elle utilise encore les hypothèses
d’activité, de durée et de PIB du COR. Initialement figée en 2024, sa part
de réversion [évolue avec les veuvages et les sorties](../feuille_de_route/197/2026-12-30-reversion-autonome.md).
Les [ouvertures différées et les ex-conjoints](../feuille_de_route/197/2026-12-30-reversion-differee.md)
améliorent la prévision des entrées en réversion mais augmentent l’écart
de dépense totale au COR. Les données agrégées ne permettent pas
d’apparier les mariages successifs, ni de connaître les ressources
individuelles, la date de chaque demande ou les durées de mariage.
Les [entrées et sorties par âge et par régime](../feuille_de_route/197/2026-12-30-reversion-regimes.md)
sont estimées à partir des stocks disponibles. Les effectifs par régime
comptent plusieurs fois les personnes qui ont des droits dans plusieurs
caisses. Le calcul national les suit séparément.
À partir de quatre-vingt-dix ans, la [mortalité des bénéficiaires](../feuille_de_route/197/2026-12-30-mortalite-reversion.md)
est estimée par sexe à partir des veufs et veuves au sens de l’état civil.
Les titulaires d’une réversion peuvent aussi être divorcés ou résider à
l’étranger. Les sorties déduites des stocks et des attributions incluent
d’éventuelles révisions statistiques et pertes de droits. Il faudrait
connaître les décès des titulaires par âge et par sexe pour isoler leur
risque de décès.

**Le contrôle externe, et ce qu'il dit.** Le COR projette la même grandeur avec
un modèle de population complet et une méthode qui n'a rien de commun avec
celle-ci : il trouve <!--chiffre:cellule(data/reference/macro/comptes_retraite.csv:part_pib*100?annee=2024&poste=depenses)-->13,9<!--/--> % du PIB en 2024 et **<!--chiffre:cellule(data/reference/macro/comptes_retraite.csv:part_pib*100?annee=2070&poste=depenses)-->15,3<!--/--> % en 2070** (rapport annuel
de juin 2026, champ « ensemble des régimes légalement obligatoires, y compris
FSV, hors RAFP »). Le modèle, laissé à lui-même — sa masse de pensions mise à
l'échelle de la dernière année publiée —, trouve <!--chiffre:mesure(part_pib?scenario=1&annee=2024)-->13,6<!--/--> % et **<!--chiffre:mesure(trajectoire_propre?annee=2070)-->14,88<!--/--> %**.
La grille retient les organismes de répartition de la DREES. Le COR
consolide les dépenses des régimes obligatoires, FSV compris. Leur
différence inclut aussi des écarts de mesure. Le [rapprochement de 2024](../feuille_de_route/197/2026-12-29-le-perimetre-des-depenses.md)
distingue les pensions obligatoires, le minimum vieillesse et le solde
que les sources ne permettent pas de ventiler.

**Pour comparer les niveaux**, on suit chaque [génération de retraités](../feuille_de_route/197/2026-12-29-les-generations-et-la-depense.md)
entre deux premiers janvier. L'âge figurant dans la pyramide au début
de l'année précède d'un an celui que la génération atteint dans l'année.
L'effectif de clôture sert à compter les bénéficiaires et la moyenne des
deux effectifs à chiffrer les mois dus, y compris dans l'année de référence.
Pour estimer la fin de 2070, on prolonge d'un an la tendance des deux derniers
rapports de passage entre âges dans les pyramides de l'Insee.
Dans la [comparaison des premiers départs](../feuille_de_route/197/2026-12-29-les-premiers-departs.md),
les cas individuels naissent en janvier. Pour compter les retraités et les
mensualités, on répartit les naissances uniformément sur l’année. Chaque
mois de naissance décale d’autant toutes les dates d’ouverture d’une
personne, sans recalculer ses droits. Les dates de la seconde année sont
comptées une seule fois. Cette approximation améliore la comparaison des
flux annuels sur la période observée. Le COR projette les âges moyens,
mais ils ne suffisent pas à déterminer les départs futurs à chaque âge.
Pour le régime général, les fonctionnaires civils de l’État et la CNRACL,
la grille [répartit les départs autour du taux plein](../feuille_de_route/197/2026-12-29-les-comportements.md).
Elle recalcule les droits des personnes qui partent en carrière longue,
avec décote ou avec surcote. Au-delà de la génération 1957, elle prolonge
les dernières fréquences observées de décote et de surcote. Les entrées
précoces évoluent avec l’âge du premier trimestre cotisé. Ces hypothèses
laissent les générations 1971 à 1976 partir environ deux mois et demi
plus tôt que dans la projection du COR.
Le [calcul des dépenses comparables](../feuille_de_route/197/2026-12-29-les-mois-de-pension.md)
fait évoluer le compte du COR de 2024 hors minimum vieillesse comme cette
masse. On estime la variation du minimum par celle des prises en charge
du FSV en 2025, puis sa part de la dépense reste constante. En 2025, première année projetée par la grille
et dernière année observée par le COR, la dépense passe ainsi de
<!--chiffre:mesure(trajectoire_propre?annee=2025)-->13,75<!--/--> à <!--chiffre:mesure(trajectoire_propre?annee=2025&champ=cor)-->14,10<!--/--> % du PIB, contre <!--chiffre:mesure(part_pib?scenario=1&annee=2025)-->14,12<!--/--> % au COR.
En 2040, l'estimation atteint <!--chiffre:mesure(trajectoire_propre?annee=2040&champ=cor)-->14,39<!--/--> % du PIB,
contre <!--chiffre:mesure(part_pib?scenario=1&annee=2040)-->14,04<!--/--> % au COR.
En 2070, elle atteint <!--chiffre:mesure(trajectoire_propre?annee=2070&champ=cor)-->15,61<!--/--> % du PIB.
Pour ce contrôle, [chaque génération liquide ses droits](../feuille_de_route/197/2026-12-29-les-pensions-a-la-liquidation.md)
aux dates propres à ses caisses. Le départ d'un agent public peut précéder
de plusieurs années sa première pension du régime général.
La [correction des durées](../feuille_de_route/197/2026-12-29-les-durees-et-les-interruptions.md) tient
compte des périodes assimilées et des majorations déjà validées. La
durée moyenne de la grille se mesure au même âge pour chaque génération, avant le calage sur les
dépenses. Le facteur reste proportionnel à la durée, même pour les pensions
au minimum. Les données disponibles ne déterminent pas la répartition des
interruptions futures par motif. La correction rapproche les durées de celles
du COR, mais elle accroît l'écart absolu moyen de la dépense à la sienne.
Le bilan des six systèmes conserve ses masses en années entières.
La correction des durées reste propre à cette comparaison.

Le [contrôle des salaires et des points](../feuille_de_route/197/2026-12-29-les-salaires-et-les-points.md)
prolonge la pratique observée dans les barèmes de la Cnav. Au-delà des
colonnes publiées, chaque hausse des prix s’applique au coefficient de
l’année précédente, puis on le tronque au millième. Le taux de hausse reste
une hypothèse de projection. Pour les droits Agirc-Arrco datés, on calcule
les versements de chaque mois avec le point en vigueur ce mois-là.
Le calcul des salaires intervient aussi dans les pensions individuelles et le
bilan des réformes. La trajectoire officielle du système actuel reste celle du COR.

Dans la [comparaison par génération](../feuille_de_route/197/2026-12-29-les-poids-et-les-generations.md),
un déplacement des poids change aussi la survie moyenne de la génération.
Depuis la création du RCI, le calcul au mois vérifie les parts de dépense
des groupes et les bénéficiaires du RCI après cet ajustement. Dans une
caisse où l’artisan n’a aucun droit, il garde les proportions entre les
carrières : le nombre des anciens indépendants n’apprend rien sur le partage
entre policiers et administratifs. L’artisan part plus tard que les salariés
dont il prend la place, et ce réglage retire à la grille un peu plus d’un
retraité sur cent en fin de projection.
Plusieurs répartitions des profils satisfont ces contraintes. Le calcul
part des poids du premier réglage et corrige les écarts restants.

Le bilan des six systèmes lit les effectifs de la même façon
(`CohortesServies`). Chaque génération y pèse les siens : la moyenne de
l’année pour les pensions et les cotisations, la fin de l’année pour les
bénéficiaires de chaque caisse.

La trajectoire propre finissait trois dixièmes au-dessus du COR
du 18 octobre au 26 décembre 2026, un à deux dixièmes de l'étape 19 au
18 octobre, un
demi-point sous lui de l'étape 14 à l'étape 18, un dixième sous lui à l'étape
13, quatre dixièmes à l'étape 11, un point au-dessus jusqu'à l'étape 10, deux
et demi jusqu'à l'étape 8. C'est pourquoi, depuis le 5 octobre 2026, la page
ne prend plus au modèle la dépense du système actuel projetée : elle prend celle
du COR, année par année, et n'emprunte au modèle que le rapport de masses qui
en tire les autres systèmes (action 147). Le chiffre que le lecteur retrouve
dans le rapport du COR est donc celui qu'il lit sur la page ; l'écart, lui,
demeure dans le rapport, et les deux contrôles qui suivent le mesurent.

**Le contrôle interne : refaire le passé.** Au-delà de la dernière année
publiée, le coût du système actuel est la masse de pensions des cas types, mise
à l'échelle par l'ancrage qui la rend égale à la dépense de cette année-là. La
même formule, appliquée aux années publiées, devrait retrouver ce qui a été
dépensé (`Avenir.reconstitution`) ; elle s'en écarte de <!--chiffre:mesure(reconstitution?annee=2000)-->+4,4<!--/--> % en 2000, de
<!--chiffre:mesure(reconstitution?annee=2009)-->−4,3<!--/--> % en 2009 et de <!--chiffre:mesure(reconstitution?annee=2020)-->+0,1<!--/--> % en 2020, et de <!--chiffre:mesure(reconstitution?annee=1990)-->+3,5<!--/--> % en 1990. Jusqu'au
26 décembre 2026, la masse du modèle croissait plus vite que la dépense réelle,
et l'ancrage reportait cette dérive sur l'avenir. Elle dépasse désormais la
dépense de 1990 à 2004, de <!--chiffre:mesure(reconstitution?annee=1996)-->+8,3<!--/--> % au plus, en 1996, passe dessous jusqu'en
2019, et la rejoint en 2020. Jusqu'au 2 janvier 2027, les salariés partis avant
avril 1983 touchaient une demi-pension dans la grille : la masse restait sous la
dépense de 1990, et cet excès de la fin du siècle, dont la cause n'est pas
trouvée, ne se voyait pas. L'ancrage suppose, sans le vérifier, que l'écart des cas types au réel est le
même pour toutes les générations. Il ne suppose plus que la réversion garde sa
part de l'année d'ancrage : la base la porte chaque année à celle de la série
du COR que le dépôt porte, de
<!--chiffre:cellule(data/reference/macro/part_droits_derives.csv:part*100?annee=2024)-->10,4<!--/--> % de la masse versée en 2024 à <!--chiffre:cellule(data/reference/macro/part_droits_derives.csv:part*100?annee=2070)-->5,7<!--/--> % en 2070, et à celle de 2010
avant, faute de série (`AvenirAnnuel.facteur_reversion`). Il ne garde plus non
plus la structure de la grille : les poids des cas types se règlent chaque année
sur ce que chaque groupe de régimes coûte cette année-là, et tous les systèmes
en héritent (`_poids_par_groupe`, action 197 ; ce que ce réglage suppose est
écrit plus bas). Le RAFP, que le COR laisse
hors de son champ, n'est pas dans la pension du scénario 1, qui écarte les
régimes hors répartition. Un test tient le pire écart
depuis 2000 sous un cliquet, qui ne doit que descendre jusqu'à quelques pour
cent (`test_la_projection_refait_le_passe`) ; l'action 147 de la feuille de
route, qui en était le chantier, s'est close sur un écart déclaré (ci-dessous).

**L'écart du passé, en trois facteurs.** L'enquête annuelle auprès des caisses
de la DREES compte, depuis 2004, les personnes qui touchent un droit direct,
tous régimes réunis, et la masse de la réversion ; l'écart de la reconstitution
en est le produit de trois (`Avenir.reconstitution_decomposee`). En 2009, le
point le plus bas : <!--chiffre:mesure(reconstitution?annee=2009&facteur=retraites)-->−5,0<!--/--> % de têtes,
<!--chiffre:mesure(reconstitution?annee=2009&facteur=pension)-->+0,9<!--/--> % de pension de droit direct par tête,
<!--chiffre:mesure(reconstitution?annee=2009&facteur=reversion)-->−0,1<!--/--> % de réversion ; en 2004,
<!--chiffre:mesure(reconstitution?annee=2004&facteur=retraites)-->-0,7<!--/--> %, <!--chiffre:mesure(reconstitution?annee=2004&facteur=pension)-->+4,3<!--/--> % et
<!--chiffre:mesure(reconstitution?annee=2004&facteur=reversion)-->−1,9<!--/--> %. Les têtes suivent l'enquête en 2004,
s'en écartent jusqu'en 2009 et y reviennent ensuite : le dessin des départs
anticipés pour carrière longue, de 2004 à 2008, que la grille ne connaît pas,
ses cas types partant à l'âge du taux plein ; c'est lui qui creuse
2009. La réversion, dont la part est celle de 2010 avant 2010, ne pèse qu'en
début de fenêtre. La pension par tête dépasse l'enquête en 2004 et en 2005, et
la suit ensuite à deux pour cent près : c'est ce que l'action 197 a changé, en donnant à chaque groupe
de régimes le poids de l'année et à chaque fonctionnaire le traitement de
l'année de son départ, quand elle croissait plus vite dans le modèle que dans
les comptes. Elle porte aussi les revalorisations que le droit a servies
jusqu'au dernier barème, et non les prix
(`RevalorisationServie.coefficient_historique`) — les coefficients de la Cnav,
gels de 2014 à 2018 compris, la péréquation puis les décrets de la fonction
publique, la valeur de service des régimes en points. La tranche de 2020 y est
celle du milieu, et les majorations forfaitaires de 1972 à 1982 n'y sont pas.
Un test garde l'identité et chacun des trois
facteurs sous un cliquet
(`test_la_reconstitution_se_decompose_en_tetes_pension_et_reversion`).

**La comparaison avec le COR.** Dans la grille qui suit les générations et
les mois de service (`Avenir.decomposition_service`), le nombre de retraités
au 31 décembre augmente de
<!--chiffre:mesure(decomposition?facteur=retraites&de=2025&a=2070&champ=cor)-->28,9<!--/--> %
de 2025 à 2070. La pension moyenne de droit direct rapportée au salaire moyen
varie de <!--chiffre:mesure(decomposition?facteur=pension_relative&de=2025&a=2070&champ=cor)-->−13,7<!--/--> %.
Le COR donne respectivement
<!--chiffre:mesure(decomposition?facteur=retraites&de=2025&a=2070&source=cor)-->27,6<!--/--> %
et <!--chiffre:mesure(decomposition?facteur=pension_relative&de=2025&a=2070&source=cor)-->−17,2<!--/--> %.
Son dénominateur est le revenu d’activité moyen. La différence de champ,
la réversion et le poids des revenus dans le PIB comptent aussi dans
l’écart total. La [décomposition du pic de 2038](../feuille_de_route/197/2026-12-29-le-pic-de-2038.md)
explique comment les isoler dans un terme commun. Elle teste le décompte
des mois versés à la place du stock au 31 décembre.

**Le bilan en années entières.** La masse des pensions de droit direct est un nombre de
retraités multiplié par une pension moyenne. Le COR publie les deux facteurs —
le rythme des effectifs de retraités sous-période par sous-période (tableau
2.1 du rapport de juin 2026) et la pension moyenne de l'ensemble des retraités
rapportée au revenu d'activité moyen (figure 2.3), que le dépôt porte depuis
le 5 octobre 2026 dans `decomposition_depense_retraite.csv` et
`croissance_depense_retraite.csv` —, et le modèle compte les siens
(`Avenir.decomposition`). De 2025 à 2070, le COR compte
<!--chiffre:mesure(decomposition?facteur=retraites&de=2025&a=2070&source=cor)-->27,6<!--/--> % de
retraités de plus, le modèle
<!--chiffre:mesure(decomposition?facteur=retraites&de=2025&a=2070)-->27,3<!--/--> %.
La pension moyenne relative varie
de <!--chiffre:mesure(decomposition?facteur=pension_relative&de=2025&a=2070&source=cor)-->−17,2<!--/--> %
chez le COR et de
<!--chiffre:mesure(decomposition?facteur=pension_relative&de=2025&a=2070)-->−14,5<!--/--> % seulement
dans le modèle ; et sur le passé, de 2005 à 2025, elle a crû de
<!--chiffre:mesure(decomposition?facteur=pension_relative&de=2005&a=2025&source=cor)-->8,9<!--/--> %
quand le modèle la fait croître de
<!--chiffre:mesure(decomposition?facteur=pension_relative&de=2005&a=2025)-->1,4<!--/--> %. Les
deux écarts n'ont pas la même cause. Celui du passé tient pour un bon tiers à la
pension de 2005, que le modèle sert plus haute que l'enquête de la DREES
(ci-dessus), et pour le reste à ce à quoi on la rapporte :
le revenu d'activité moyen du COR, non-salariés compris, a crû moins vite depuis
2005 que le salaire moyen du modèle. Celui de 2070 est dans la pension : celle
que la grille sert à chaque retraité recule un peu moins que celle du COR. Deux
tests le tiennent,
`test_la_projection_compte_les_retraites_du_cor` et, sous un cliquet,
`test_la_pension_moyenne_relative_s_ecarte_de_celle_du_cor`.

La figure 2.7 du COR dit où, régime par régime. La pension moyenne relative de
la Cnav y varie de
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=cnav&de=2025&a=2070&source=cor)-->0,3<!--/--> %
de 2025 à 2070 ; celle de l'Agirc-Arrco de
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=agirc_arrco&de=2025&a=2070&source=cor)-->−41,9<!--/--> %,
celle de la fonction publique d'État de
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=fpe&de=2025&a=2070&source=cor)-->−37,1<!--/--> %.
Deux conventions que le COR écrit y concourent, et le modèle les suit depuis
l'étape 4 de l'action 147 (`conventions_points` et `traitement_indiciaire`
de `macro/hypotheses_projection.yaml`) : à l'Agirc-Arrco, une valeur de
service qui suit le salaire moyen minoré d'un coefficient de soutenabilité de
2027 à 2037, puis un rendement stabilisé, valeur de service et valeur d'achat
suivant le salaire moyen sous un coefficient moindre (rapport de juin 2026,
partie 1, chapitre 2, « Le pilotage de l'Agirc-Arrco ») — à la liquidation
comme pour les pensions servies que la page Coût revalorise ; dans la fonction
publique, un traitement indiciaire qui décroche du salaire moyen jusqu'en 2037,
et une part des primes qui croît d'autant (annexe méthodologique, note 40),
quand la pension se calcule sur le seul traitement indiciaire. Il ne les suit
que pour la page Coût (`Parametres.conventions_cor`) : le simulateur individuel
et la page Cas types comptent les points de l'Agirc-Arrco à leur valeur
d'aujourd'hui, revalorisée comme les prix, la convention de « Mon estimation
retraite », et gardent la part des primes de chaque carrière ; une bulle, à côté
des chiffres de chaque page, dit laquelle s'applique. La seconde ne vaut que pour
les cas types, dont le modèle garde la rémunération totale :
le décrochage du salaire total des fonctionnaires en 2026 et 2027, que la même
note écrit, n'y est pas. Elle porte aussi le décrochage déjà fait, mesuré chaque
année depuis 2000 et caisse par caisse (action 197) : l'indice moyen des
pensions que la caisse met en paiement dans l'année, fois la valeur du point,
rapportés au salaire moyen. Depuis 2000, le point a perdu plus du tiers de sa
valeur sur le salaire moyen ; le traitement sur lequel la pension se calcule en
a perdu un cinquième chez les civils de l'État et à la CNRACL, un quart chez
les militaires, parce que l'indice des partants a monté. L'étape 9 de l'action
147 fait suivre aux caisses
de la fonction publique, au-delà de la dernière enquête de la DREES, les
retraités que le COR leur projette, rapportés à ceux de tous les régimes
(`EffectifsRetraites.CAISSES_PROJETEES`) : reconduire la répartition de 2024
faisait croître les retraités de l'État comme ceux de tous les régimes, quand
le COR les tient stables. La Cnav du modèle suit celle du COR, et la fonction
publique de l'État aussi, qui y recule de
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=fpe&de=2025&a=2070)-->−36,8<!--/--> % ;
la moyenne relative de l'Agirc-Arrco varie de
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=agirc_arrco&de=2025&a=2070)-->−40,8<!--/--> %.
Cette moyenne, calculée séparément depuis l'action 197 (§ 5 bis), suit le
point jusqu'au dernier barème, puis l'évolution des charges par retraité
projetée par le COR de 2024. On la compare à la figure de 2026. La règle
de revalorisation des droits individuels reste celle décrite plus haut.
La dépense des complémentaires suit celle du COR depuis l'étape 10 de l'action 147 :
la page Coût y compte la cotisation et les points de l'Agirc-Arrco au taux
moyen des entreprises, comme les cas types du COR, quand les fiches portent le
taux minimal de l'accord, que le taux moyen dépasse d'un tiers sur la tranche 1
et des trois quarts sur la tranche B avant 1994
(`regimes/taux_moyens_agirc_arrco.csv`, de TRAJECTOiRE). Le simulateur
individuel y cotise aussi le salarié du privé jusqu'en 2018, le taux de son
entreprise n'étant pas demandé, et au taux unique ensuite (§ 3).

**Les carrières que la grille ne connaît pas (action 147, étape 11).** La
grille représente directement quelques interruptions pour enfants,
chômage et invalidité. Elle ne couvre pas toutes les trajectoires. Deux
autres mécanismes modifient la durée des carrières simulées. *Les arrivées tardives.* La pyramide de l'INSEE compte des résidents,
et une génération y gagne, après ses études, des personnes arrivées en France
adultes, à la carrière française courte : le COR attribue à « l'arrivée de
nombreux retraités issus du solde migratoire et dont la pension serait plus
faible » une part du recul de sa pension moyenne (rapport de juin 2026,
partie 2, chapitre 1). Le classeur de l'INSEE que lit déjà la pyramide en
donne la mesure, génération par génération — sa population au 1er janvier
suivant, moins celle de l'année, plus ses décès de l'année, observée jusqu'en
2022, selon l'hypothèse de solde migratoire ensuite —, et
`macro/arrivees_tardives.csv` en tire ce qui manque à la pension d'une
génération, chaque arrivée travaillant en France la part de carrière que son
âge lui laisse : <!--chiffre:cellule(data/reference/macro/arrivees_tardives.csv:valeur*100?generation=1950&mesure=manque)-->3,2<!--/--> % pour la génération 1950,
<!--chiffre:cellule(data/reference/macro/arrivees_tardives.csv:valeur*100?generation=2000&mesure=manque)-->5,6<!--/--> % pour celle de 2000. La masse de chaque génération en est
multipliée, dans tous les systèmes, et non ses têtes (`Pensionne.completude`).
C'est une borne basse : la pension y est proportionnelle aux années — l'EIR de
2020 donne aux retraités nés à l'étranger une pension plus courte que leur
durée —, et le solde est net des départs. *L'entrée tardive des
fonctionnaires.* « Les fonctionnaires entrent dans la vie active en moyenne un
à trois ans avant d'entrer dans le régime de la FPE » (annexe méthodologique,
d'après l'EIC 2013), et la durée retenue pour la proratisation baisse
d'environ six ans d'ici la génération 2000 (même rapport, note 69). Le jaune
pensions annexé au PLF 2027 en mesure davantage, temps partiel et
disponibilité compris : les services des civils de l'État partis en 2025
laissent six ans de leur carrière hors du régime, ceux de 2004 deux (tableau
95). Le fonctionnaire sédentaire commence donc sa carrière contractuel, deux
ans pour la génération 1944, six pour la génération 1961, douze pour la
génération 2000 ; l'agent actif de la CNRACL, six ans pour toutes, le jaune ne
mesurant ses services qu'en 2025 et le COR n'écrivant de baisse que pour
l'État (`entree_fonction_publique` et `entree_cnracl` de
`macro/hypotheses_projection.yaml`). Les deux agents sédentaires de la caisse,
dont l'un est au minimum garanti, entrent de huit à vingt ans après, d'autant
plus tard qu'ils sont nés tard : leur délai suit le taux de liquidation que la
caisse publie chaque année depuis 2000 (action 197). La pension de chacun se partage entre son
régime, le régime général et l'Ircantec, au même âge de départ. Dans la
décomposition par caisse, les bénéficiaires des complémentaires des
salariés se répartissent ensuite entre Ircantec et Agirc-Arrco (§ 5 bis).
Ce que ces
deux corrections ne portaient pas : les carrières incomplètes des natifs, entrés
plus tard dans la vie active sous une durée requise qui s'allonge. Portées à
la masse, elles faisaient passer la trajectoire propre nettement sous celle du
COR au milieu de la période, où la grille servait au privé une dépense sous la
sienne. Elles attendaient ce qui faisait ce défaut-là (feuille de route,
action 147, étape 11). Ce n'était pas le salaire moyen du modèle (étape 12) :
celui des cas types du COR est un revenu par tête, non-salariés compris, qui
croît moins vite depuis 2000 ; en rendre la croissance aux salaires anciens
creuserait l'écart au lieu de le combler, le stock des retraités d'aujourd'hui
en profitant plus que les départs à venir.

**Les régimes qui se ferment (action 147, étape 13).** C'était la
composition. Au-delà de la dernière enquête de la DREES, chaque caisse
gardait sa part des retraités de 2024, hormis celles de la fonction publique :
les exploitants agricoles, dont le COR divise les retraités par deux d'ici
2050, la SNCF, fermée aux recrutements depuis 2020, et les IEG, depuis
septembre 2023, gardaient la leur jusqu'en 2070, et les poids, normalisés, en
privaient le salariat privé. Ces trois caisses suivent désormais, comme
celles de la fonction publique, les retraités que le COR leur projette, et ce
qu'elles perdent, les autres caisses de la grille se le partagent au prorata
de leur effectif de 2024 (`EffectifsRetraites.CAISSES_PROJETEES`,
`CAISSES_DE_LA_GRILLE`). Depuis l'action 197, qui règle chaque année la dépense
de chaque groupe sur celle du COR, ces effectifs ne commandent plus que le
partage entre les caisses d'un même groupe. La Cnav et la CNAVPL
gardent des poids relatifs. Le RCI et l'Ircantec suivent désormais leurs
propres effectifs, qui peuvent croître plus vite que le nombre de personnes
lorsque davantage de retraités cumulent plusieurs pensions.
La même étape compare la dépense de chaque
groupe réversion comprise des deux côtés : le modèle n'en comptait que les
droits directs, quand la réversion recule dans la dépense du COR, ce qui lui
prêtait deux points de plus en 2050. Le partage entre Ircantec et Agirc-Arrco
estime une partie des cumuls. Il reste à observer les durées des passages
entre public et privé pour connaître les droits acquis dans chacun.
La grille par pas de cinq générations, enfin,
place mal les changements d'âge de la réforme de 2023, et l'année de l'ancrage
en fait partie : une grille annuelle, qui a ses propres
creux, ne déplaçait l'écart que d'un point et demi en 2050, pour quatre fois
plus de calcul ; la grille reste à cinq ans.

**Les carrières incomplètes des natifs (action 147, étape 14).** Pour les
retraités de droit direct résidant en France, le COR publie la durée validée
moyenne par génération et par sexe, majorations comprises (figure 3.22 du
rapport de juin 2026, `macro/duree_assurance_generations.csv`). Elle est issue
de l'EIR 2020 jusqu'à la génération 1953 et projetée par TRAJECTOiRE au-delà.
Le bilan des six systèmes rapporte la moyenne des deux sexes à la durée
requise. Le contrôle de la dépense au champ du COR emploie la durée
effectivement validée par les profils de la génération. Dans les deux cas,
la correction de durée s'applique aux masses de pensions.
Elle contient les arrivées tardives de l'étape 11 ; le reste est la part des
natifs, dont le profil est net — les femmes nées vers 1940, aux carrières
courtes, touchent moins que la grille, les générations de 1950 à 1965 un peu
plus, leurs durées dépassant la durée requise, et celles nées après 1975 de
moins en moins, entrées plus tard dans la vie active sous une durée requise
qui s'allonge. La figure 3.2 du même rapport, qui compte aussi les retraités
résidant à l'étranger, donne le même profil, et les mêmes résultats à trois
dixièmes près. C'est une borne, la pension y étant proportionnelle à la
durée : la décote coûte davantage, la complémentaire juste autant. Elle ôte au
modèle ce qu'il avait de trop à l'horizon ; au milieu de la période, où les
générations aux carrières longues de l'après-guerre cèdent la place, elle
l'abaisse d'un point. Le passé, où vivaient les générations aux carrières les
plus courtes, en recule, et la reconstitution avec lui.

**Le privé au milieu de la période : un écart de têtes à l'Agirc-Arrco
(action 147, étape 17).** La pension moyenne de l'Agirc-Arrco
rapportée au revenu d'activité moyen varie de
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=agirc_arrco&de=2025&a=2050)-->−28,6<!--/--> % d'ici 2050. Le COR de 2026 donne
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=agirc_arrco&de=2025&a=2050&source=cor)-->−27,1<!--/--> %. Pour les effectifs, le classeur par régime du COR de
juin 2024 prévoit une hausse de <!--chiffre:mesure(decomposition?facteur=retraites&groupe=agirc_arrco&de=2025&a=2050&source=cor)-->44,6<!--/--> % d'ici 2050, supérieure à celle de
la Cnav (<!--chiffre:mesure(decomposition?facteur=retraites&groupe=cnav&de=2025&a=2050&source=cor)-->27,3<!--/--> %), quand la grille n'en compte que <!--chiffre:mesure(decomposition?facteur=retraites&groupe=agirc_arrco&de=2025&a=2050)-->38,6<!--/--> % de plus.
La grille compte désormais une partie des retraités dans les deux
complémentaires des salariés. À partir de 2018, elle retient l'effectif
Agirc-Arrco de la DREES puis sa croissance au COR, dans les limites du
groupe. Avant cette première observation commune à l'Agirc et à l'Arrco,
elle suppose que tous les bénéficiaires du groupe sauf les contractuels de
carrière ont aussi des droits au privé. À partir de 2018, seule la fraction
estimée de carrières entières parmi les contractuels est réservée à l'Ircantec
(§ 5 bis). Même ainsi, il manque des bénéficiaires à l'Agirc-Arrco en fin de
projection. Les deux complémentaires gardent ensemble la dépense
de la grille. Depuis 2018, chaque caisse en porte sa part, même quand
on la considère seule (§ 5 bis). Cette répartition conserve les écarts
de niveau de la grille avec les comptes. Les pensions moyennes restent
mesurées sur les seuls droits directs. Les durées passées au privé et comme agent non titulaire,
ainsi que la stabilité des points moyens de l'Ircantec depuis 2024,
restent à confronter aux carrières observées.

**La fourchette, tant que l'écart dure (action 147, étape 3).** La page ne
prend plus au modèle la dépense du système actuel, mais elle lui prend
toujours le RAPPORT de masses qui en tire les autres systèmes, et ce rapport
porte l'écart. Deux lectures l'encadrent. Si l'écart est PARTAGÉ par toutes
les règles — une grille qui compte mal qui part, quand et avec quelle carrière
se trompe de la même façon sous chacune —, le rapport est juste : ce sont les
chiffres de la page. S'il est PROPRE au système actuel — une règle du droit en
vigueur que la grille sert autrement que le COR —, la masse des systèmes
notionnels est juste et seule celle du système actuel est fausse : le rapport
doit être multiplié par la dérive de l'année, la croissance de la masse du
modèle rapportée à celle de la dépense du COR depuis la première année
projetée. Le rapport de masses varie ainsi de <!--chiffre:mesure(derive_cor?annee=2050)-->−1,4<!--/--> % en 2050 et de <!--chiffre:mesure(derive_cor?annee=2070)-->−0,09<!--/--> % à l'horizon
(`rapport_derive`, `Cout.solde_derive`, `Cout.dette_derive`).

**La seconde lecture améliore le solde moyen.** Elle réduit la dépense
de la proposition quatre années sur cinq, et chaque année de 2042 à 2069.
En 2070, les pensions contributives représentent
<!--chiffre:mesure(part_pib?scenario=6&annee=2070&borne=haute)-->8,962<!--/--> % du PIB (<!--chiffre:mesure(part_pib?scenario=6&annee=2070)-->8,970<!--/--> % dans la première lecture).
Sur 2026-2070, le solde moyen atteint <!--chiffre:mesure(solde_moyen?scenario=6&borne=haute)-->−0,14<!--/--> % du PIB
(<!--chiffre:mesure(solde_moyen?scenario=6)-->−0,22<!--/--> % dans la première lecture). En 2070, le coefficient d'équilibre
est de <!--chiffre:mesure(coefficient?scenario=6&borne=haute)-->1,141<!--/--> (<!--chiffre:mesure(coefficient?scenario=6)-->1,140<!--/-->) et la dette nette de
<!--chiffre:mesure(dette?scenario=6&borne=haute)-->16<!--/--> % du PIB (<!--chiffre:mesure(dette?scenario=6)-->21<!--/--> %). Le signe négatif correspond à une réserve,
plus importante dans la seconde lecture. Les deux colonnes de la page Coût
gardent la même dépense du système actuel et la même garantie vieillesse,
calculée à partir de la distribution des pensions.

Ce que le dépôt sait de la part qui revient à chaque lecture est mince, et il
faut le dire. Le COR attribue la baisse de sa pension moyenne relative à des
règles du droit en vigueur — l'indexation des droits sur les prix, la baisse
du rendement de l'Agirc-Arrco, la part des primes des fonctionnaires, une durée
requise qui s'allonge pour des carrières incomplètes —, qui tirent vers la
seconde lecture, et à des effets de population — l'âge des retraités, des
immigrés aux carrières françaises courtes —, qui tirent vers la première
(rapport de juin 2026, partie 2, chapitre 1). La page suit désormais ses
conventions de l'Agirc-Arrco et des primes, l'entrée tardive des
fonctionnaires, et porte à la masse les carrières courtes des arrivées
tardives : ce qui reste de l'écart est petit, et de signe changeant.

**L'écart déclaré, à reprendre plus tard.** L'action 147 s'est close le
14 octobre 2026, par décision du propriétaire, sur l'écart tel qu'il est, et
non sur sa cible de quelques pour cent. L'action 197 en a repris une part, le
26 décembre 2026 : la pension des fonctionnaires, au passé comme à l'horizon,
et le poids de chaque groupe de régimes. Trois restes demeurent déclarés. À
l'horizon, la pension par tête que la grille sert recule moins que chez le COR,
ce qui contribue à la dérive du rapport de masses que la fourchette
encadre. L'écart de la moyenne de l'Agirc-Arrco, sur le seul champ des
droits directs, se mesure séparément (figure 2.7, plus haut). Au passé, les départs anticipés pour
carrière longue de 2004 à 2008, que la grille ne connaît pas, font de 2009 le
pire écart de la reconstitution depuis 2000 ; l'action 152 de la feuille de
route les reprend. Et avant 1995, le modèle sert moins que ce qui a été
dépensé, sans qu'aucune enquête dise si ce sont les têtes ou les pensions qui
manquent : celle de la DREES commence en 2004.

**Ce que suppose le réglage de chaque année (action 197).** Jusqu'au
26 décembre 2026, les poids de la grille se réglaient sur la seule année 2025 et
servaient à toutes les autres : en 2070, la dépense de l'État dans le modèle
dépassait d'un cinquième celle que le COR lui projette. Chaque année a
maintenant les siens, et l'écart de chaque groupe au COR n'est plus que la
dérive commune à tous. Sept conventions y restent.

- *La cible est une dépense, réversion comprise*, faute de droits directs par
  groupe. Régler la dépense ne règle ni la pension moyenne ni le nombre de
  retraités. La pension que la grille sert à un retraité de la CNRACL reste
  d'un dixième environ sous celle que la DREES relève, chaque année de 2011 à
  2024 (d'un cinquième à un quart jusqu'au 27 décembre 2026) : la grille lui
  compte donc encore plus de retraités qu'elle n'en a. Manquent la surcote, que touche
  un départ sur quatre, et les plus longues carrières.
- *Avant 2025, le niveau vient du COR et l'évolution des comptes de la DREES.*
  Les deux ne rangent pas les mêmes caisses ensemble : la CNRACL et les régimes
  spéciaux font un seul poste des comptes, et gardent entre eux le partage que
  le COR leur donne en 2025. Avant 1990, que la DREES ne ventile pas, le réglage
  de 1990 est reconduit.
- *Le traitement des fonctionnaires se lit sur les départs de l'année*, par
  l'indice moyen des pensions mises en paiement. Cet indice porte donc aussi qui
  part : il baisse en 2011, où les parents de trois enfants sont partis en
  nombre avant la fermeture de leur dispositif.
- *Depuis 2013, l'indice publié pour l'État laisse de côté les pensions au
  minimum garanti*, que le dépôt lui rend pour que toutes les années aient le
  même champ. Leur part se publie chaque année ; leur indice, en 2025
  seulement, et son rapport à celui des autres est tenu constant.
- *Avant 2000, la première année mesurée est reconduite.* Le jaune pensions
  annexé au PLF 2027 donne l'indice de 1992, sans en dire le champ ; le prendre
  ferait croître de 2010 à 2024 la pension moyenne des civils de l'État, que la
  DREES voit reculer.
- *Après 2025, les trois caisses suivent la convention du COR*, la même pour
  toutes, à partir de leur traitement de 2025 : ce que le traitement perd, les
  primes le gagnent, et la rémunération totale ne bouge pas.
- *Avant 2025, les primes suivent le salaire moyen*, faute d'une série qui les
  mesure, et la rémunération est la somme des deux : un civil de l'État gagnait
  ainsi en 2005 un dixième de plus qu'aujourd'hui, rapporté au salaire moyen.
