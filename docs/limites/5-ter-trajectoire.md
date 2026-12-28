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

**Ce qui est de nous, et qui se discute.** Le PIB projeté suit le rythme nominal
du COR — <!--chiffre:valeur(data/reference/macro/hypotheses_projection.yaml:scenarios.cor_reference.pib_nominal*100)-->2,45<!--/--> % par an dans le scénario de référence — **composé avec sa
trajectoire d'emploi**, qui recule de <!--chiffre:mesure(emploi_projete)-->−6<!--/--> % d'ici 2070. C'est la convention que
`hypotheses_projection.yaml` énonce pour tout le dépôt (« le PIB nominal suit la
même convention que la masse salariale »), et c'est la même série que lit
l'indexation des comptes : la page n'a plus de PIB à elle.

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

**Le contrôle externe, et ce qu'il dit.** Le COR projette la même grandeur avec
un modèle de population complet et une méthode qui n'a rien de commun avec
celle-ci : il trouve <!--chiffre:cellule(data/reference/macro/comptes_retraite.csv:part_pib*100?annee=2024&poste=depenses)-->13,9<!--/--> % du PIB en 2024 et **<!--chiffre:cellule(data/reference/macro/comptes_retraite.csv:part_pib*100?annee=2070&poste=depenses)-->15,3<!--/--> % en 2070** (rapport annuel
de juin 2026, champ « ensemble des régimes légalement obligatoires, y compris
FSV, hors RAFP »). Le modèle, laissé à lui-même — sa masse de pensions mise à
l'échelle de la dernière année publiée —, trouve <!--chiffre:mesure(part_pib?scenario=1&annee=2024)-->13,6<!--/--> % et **<!--chiffre:mesure(trajectoire_propre?annee=2070)-->15,40<!--/--> %**. Trois dixièmes de point
d'écart au départ — l'affaire du périmètre, la répartition obligatoire des
Comptes de la protection sociale n'étant pas exactement celle du COR — et
**un à deux dixièmes au-dessus à l'arrivée** : depuis l'étape 19 de l'action 147,
où le scénario 1 sert les revalorisations de son droit et non plus les prix,
la trajectoire propre croît plus vite que celle du COR, et plus vite encore
depuis que chaque cohorte de la grille part l'année que le droit de sa
génération lui donne (action 138, étape 3, 18 octobre 2026) : en 2024,
l'année de l'ancrage, la grille comptait des retraités partis un an trop
tôt, et la masse qu'elle ancrait en était grossie. L'action 197 l'a ramenée
d'un dixième, le 26 décembre 2026, en réglant la grille sur chaque année et
non plus sur une seule (ci-dessous). Elle finissait trois dixièmes au-dessus
de lui du 18 octobre au 26 décembre 2026, un à deux dixièmes de l'étape 19 au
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
dépensé (`Avenir.reconstitution`) ; elle s'en écarte de <!--chiffre:mesure(reconstitution?annee=2000)-->−0,5<!--/--> % en 2000, de
<!--chiffre:mesure(reconstitution?annee=2009)-->−6,7<!--/--> % en 2009 et de <!--chiffre:mesure(reconstitution?annee=2020)-->−0,0<!--/--> % en 2020, et de <!--chiffre:mesure(reconstitution?annee=1990)-->−10,2<!--/--> % en 1990. Jusqu'au
26 décembre 2026, la masse du modèle croissait plus vite que la dépense réelle,
et l'ancrage reportait cette dérive sur l'avenir. Elle la suit désormais à
quelques pour cent près depuis 1995, sans pente : l'écart se creuse de 2004 à
2009 et s'est refermé en 2020. Avant 1995, elle reste sous la dépense, d'autant
plus qu'on remonte. L'ancrage suppose, sans le vérifier, que l'écart des cas types au réel est le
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
pire depuis 2000 : <!--chiffre:mesure(reconstitution?annee=2009&facteur=retraites)-->−6,0<!--/--> % de têtes,
<!--chiffre:mesure(reconstitution?annee=2009&facteur=pension)-->−0,6<!--/--> % de pension de droit direct par tête,
<!--chiffre:mesure(reconstitution?annee=2009&facteur=reversion)-->−0,1<!--/--> % de réversion ; en 2004,
<!--chiffre:mesure(reconstitution?annee=2004&facteur=retraites)-->-0,9<!--/--> %, <!--chiffre:mesure(reconstitution?annee=2004&facteur=pension)-->+1,1<!--/--> % et
<!--chiffre:mesure(reconstitution?annee=2004&facteur=reversion)-->−1,9<!--/--> %. Les têtes suivent l'enquête en 2004,
s'en écartent jusqu'en 2009 et y reviennent ensuite : le dessin des départs
anticipés pour carrière longue, de 2004 à 2008, que la grille ne connaît pas,
ses cas types partant à l'âge du taux plein ; c'est lui qui fait de 2009 le
pire. La réversion, dont la part est celle de 2010 avant 2010, ne pèse qu'en
début de fenêtre. La pension par tête suit l'enquête à deux pour cent près
chaque année : c'est ce que l'action 197 a changé, en donnant à chaque groupe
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

**Le contrôle par la décomposition du COR : les retraités se suivent, et la
pension moyenne à trois points près.** La masse des pensions de droit direct est un nombre de
retraités multiplié par une pension moyenne. Le COR publie les deux facteurs —
le rythme des effectifs de retraités sous-période par sous-période (tableau
2.1 du rapport de juin 2026) et la pension moyenne de l'ensemble des retraités
rapportée au revenu d'activité moyen (figure 2.3), que le dépôt porte depuis
le 5 octobre 2026 dans `decomposition_depense_retraite.csv` et
`croissance_depense_retraite.csv` —, et le modèle compte les siens
(`Avenir.decomposition`). De 2025 à 2070, le COR compte
<!--chiffre:mesure(decomposition?facteur=retraites&de=2025&a=2070&source=cor)-->27,6<!--/--> % de
retraités de plus, le modèle
<!--chiffre:mesure(decomposition?facteur=retraites&de=2025&a=2070)-->29,7<!--/--> % : ce n'est pas par
les têtes que la trajectoire s'écarte. La pension moyenne relative, elle, recule
de <!--chiffre:mesure(decomposition?facteur=pension_relative&de=2025&a=2070&source=cor)-->−17,2<!--/--> %
chez le COR et de
<!--chiffre:mesure(decomposition?facteur=pension_relative&de=2025&a=2070)-->−14,8<!--/--> % seulement
dans le modèle ; et sur le passé, de 2005 à 2025, elle a crû de
<!--chiffre:mesure(decomposition?facteur=pension_relative&de=2005&a=2025&source=cor)-->8,9<!--/--> %
quand le modèle la fait croître de
<!--chiffre:mesure(decomposition?facteur=pension_relative&de=2005&a=2025)-->4,4<!--/--> %. Les
deux écarts n'ont pas la même cause. Celui du passé n'est pas dans la pension,
qui suit l'enquête de la DREES (ci-dessus), mais dans ce à quoi on la rapporte :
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
l'Agirc-Arrco, elle, ne recule que de
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=agirc_arrco&de=2025&a=2070)-->−26,9<!--/--> %.
Ce qui reste de ce dernier écart tient aux têtes : le COR fait croître les
retraités de l'Agirc-Arrco plus vite que ceux de la Cnav, ce que la grille,
dont chaque carrière du privé a les deux, ne peut pas faire. La dépense des
complémentaires, elle, suit celle du COR depuis l'étape 10 de l'action 147 :
la page Coût y compte la cotisation et les points de l'Agirc-Arrco au taux
moyen des entreprises, comme les cas types du COR, quand les fiches portent le
taux minimal de l'accord, que le taux moyen dépasse d'un tiers sur la tranche 1
et des trois quarts sur la tranche B avant 1994
(`regimes/taux_moyens_agirc_arrco.csv`, de TRAJECTOiRE). Le simulateur
individuel garde le taux minimal, le seul que la caisse oppose à toute
entreprise ; le choix reste au propriétaire (registre des modèles, 138.13).

**Les carrières que la grille ne connaît pas (action 147, étape 11).** La
grille sert à chaque retraité qu'elle compte la pension d'une carrière
française complète, commencée au même âge à chaque génération. Deux
corrections, sous les mêmes conventions de projection, en rapprochent la page
du COR. *Les arrivées tardives.* La pyramide de l'INSEE compte des résidents,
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
régime, le régime général et l'Ircantec, au même âge de départ. Ce que ces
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
partage entre les caisses d'un même groupe. Pas la Cnav, l'Ircantec, le RCI ni la CNAVPL, dont le COR
multiplie les retraités plus vite que les personnes, à mesure que les
polypensionnés se multiplient. La même étape compare la dépense de chaque
groupe réversion comprise des deux côtés : le modèle n'en comptait que les
droits directs, quand la réversion recule dans la dépense du COR, ce qui lui
prêtait deux points de plus en 2050. Il manque aux complémentaires les
polypensionnés, qu'une grille de carrières à un seul régime ne représente
pas — le fonctionnaire ou l'indépendant passé par le privé, le contractuel de
la fonction publique, dont le COR fait croître les retraités de l'Ircantec bien
plus vite que les personnes. La grille par pas de cinq générations, enfin,
place mal les changements d'âge de la réforme de 2023, et l'année de l'ancrage
en fait partie : une grille annuelle, qui a ses propres
creux, ne déplaçait l'écart que d'un point et demi en 2050, pour quatre fois
plus de calcul ; la grille reste à cinq ans.

**Les carrières incomplètes des natifs (action 147, étape 14).** La grille
fait partir chacune de ses carrières au taux plein, avec la durée requise de
sa génération. Les retraités d'une génération résidant en France en ont
validé, en moyenne, ce que le COR publie, femmes et hommes (figure 3.22 du
rapport de juin 2026, l'EIR de 2020 pour les générations nées jusqu'en 1953,
TRAJECTOiRE au-delà ; `macro/duree_assurance_generations.csv`) : la
complétude de chaque génération est désormais cette durée, rapportée à sa
durée requise, et pèse ses masses, non ses têtes (`CarrieresIncompletes`).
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
(action 147, étape 17).** Ce qui manque aux complémentaires n'est pas une
pension par tête : celle que la grille sert à un retraité de l'Agirc-Arrco,
rapportée au revenu d'activité moyen, recule de
<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=agirc_arrco&de=2025&a=2050)-->−17,0<!--/--> % d'ici 2050, moins que chez le COR
(<!--chiffre:mesure(decomposition?facteur=pension_relative&groupe=agirc_arrco&de=2025&a=2050&source=cor)-->−27,1<!--/--> %). Ce sont ses retraités : le classeur par régime du COR de
juin 2024 les fait croître de <!--chiffre:mesure(decomposition?facteur=retraites&groupe=agirc_arrco&de=2025&a=2050&source=cor)-->44,6<!--/--> % d'ici 2050, bien plus vite que ceux de
la Cnav (<!--chiffre:mesure(decomposition?facteur=retraites&groupe=cnav&de=2025&a=2050&source=cor)-->27,3<!--/--> %), quand la grille n'en compte que <!--chiffre:mesure(decomposition?facteur=retraites&groupe=agirc_arrco&de=2025&a=2050)-->25,6<!--/--> % de plus.
Chez le COR, la part des retraités qui touchent une pension de l'Agirc-Arrco
monte ; dans la grille, chaque carrière du privé a les deux régimes et aucune
autre n'a l'Agirc-Arrco, si bien que cette part reste celle d'aujourd'hui.
La dépense, elle, suit celle du COR depuis que les poids se règlent chaque
année (action 197) : la grille y arrive avec moins de retraités, mieux servis.
Pour qu'elle y arrive avec les siens, ceux qui manquent à la grille devraient
toucher presque la pension moyenne qu'elle sert à l'Agirc-Arrco au début de
la période, et de moins en moins ensuite : des carrières du privé presque
entières d'abord — vraisemblablement celles des femmes des générations de
l'après-guerre, dont les années validées sans cotisation, l'assurance
vieillesse des parents au foyer et les majorations pour enfants, comptent à
la Cnav et non à l'Agirc-Arrco —, des passages de plus en plus courts
ensuite, ceux des polypensionnés. Les poids ne donnent pas ces têtes :
prolonger la
Cnav ou l'Ircantec par le COR, ou donner aux contractuels, aux artisans, aux
libéraux et aux fonctionnaires des années de salariat du privé, laisse
l'écart de têtes où il est ou le creuse. Il y faudrait des carrières dont la part passée au privé change d'une
génération à l'autre, que la grille ne porte pas.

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
projetée, <!--chiffre:mesure(derive_cor?annee=2050)-->+1<!--/--> % en 2050, <!--chiffre:mesure(derive_cor?annee=2070)-->+3<!--/--> % à l'horizon
(`rapport_derive`, `Cout.solde_derive`, `Cout.dette_derive`). La proposition coûte alors <!--chiffre:mesure(part_pib?scenario=6&annee=2070&borne=haute)-->8,3<!--/--> % du PIB en 2070
(<!--chiffre:mesure(part_pib?scenario=6&annee=2070)-->8,0<!--/--> dans la première lecture), son solde moyen 2026-2070 est de <!--chiffre:mesure(solde_moyen?scenario=6&borne=haute)-->+0,12<!--/--> %
(<!--chiffre:mesure(solde_moyen?scenario=6)-->+0,25<!--/-->), son coefficient d'équilibre de <!--chiffre:mesure(coefficient?scenario=6&borne=haute)-->1,18<!--/--> (<!--chiffre:mesure(coefficient?scenario=6)-->1,22<!--/-->), et sa dette en
2070 de <!--chiffre:mesure(dette?scenario=6&borne=haute)-->-2<!--/--> % du PIB (<!--chiffre:mesure(dette?scenario=6)-->-10<!--/-->). Le système actuel ne bouge dans aucune
des deux lectures, ni la garantie vieillesse, lue sur la distribution des
pensions. La page Coût donne les deux lectures côte à côte. La seconde a été la
borne haute de la proposition jusqu'à l'étape 11 de l'action 147 ; la dérive
passant sous un de 2031 à l'horizon, elle l'a allégée de l'étape 14 à l'étape
18 ; elle l'est redevenue à l'étape 19, la dérive ne passant plus sous un qu'en
2027, puis en 2026 seulement depuis que chaque cohorte de la grille part
l'année que le droit de sa génération lui donne (action 138, étape 3, 18
octobre 2026), et la fourchette s'est élargie d'autant. L'action 197 l'a
resserrée d'un tiers le 26 décembre 2026 : réglée sur chaque année, la grille
s'écarte moins du COR à l'horizon.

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
à l'Agirc-Arrco surtout (la figure 2.7, plus haut) : c'est la dérive du rapport
de masses, que la fourchette encadre. Au passé, les départs anticipés pour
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
