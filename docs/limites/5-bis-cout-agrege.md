# 5 bis. Le coût agrégé : ce qui est observé, ce qui est estimé

La page **Coût** superpose deux natures de chiffres, et il faut les séparer pour
la lire.

**La dépense observée n'est pas modélisée.** Elle vient des Comptes de la
protection sociale de la DREES, risque vieillesse-survie, poste `E11-2`, et elle
est **certifiée** : recontrôlée contre l'API du producteur à chaque exécution,
1959 à 2024 pour le total, 1990 à 2024 pour la ventilation par système. Deux
réserves de PÉRIMÈTRE, et non de fiabilité :

- le risque vieillesse-survie est plus large que « les retraites » : il porte
  aussi le minimum vieillesse, la dépendance des personnes âgées et la retraite
  supplémentaire par capitalisation, soit <!--chiffre:mesure(depense?annee=2024&quoi=hors_repartition)-->27,9<!--/--> milliards sur <!--chiffre:mesure(depense?annee=2024)-->426,7<!--/--> en 2024. La
  ventilation permet de les retrancher, et la page affiche les deux grandeurs ;
- la ventilation ne commence qu'en 1990. De 1981 à 1989 la DREES en publie une
  autre, dont les périmètres ne se raccordent pas — « Régime général de la
  Sécurité sociale » y recouvre ce qui est aujourd'hui réparti entre la Cnav et
  d'autres organismes. Personne n'a publié le raccord : c'est une impasse
  démontrée, et non un oubli.

Le découpage lui-même est celui de la **comptabilité nationale**, par secteur
institutionnel et non par caisse. Deux conséquences qu'il faut connaître :
« régimes spéciaux » réunit la CNRACL — donc la fonction publique territoriale
et hospitalière —, la SNCF, la RATP et les IEG ; et « régime général » absorbe à
compter de 2020 les artisans et les commerçants, dont le régime a été adossé à
la Cnav. La marche de 2020 est une réorganisation, pas une dépense nouvelle.

**Le coût des quatre autres systèmes est estimé, et ne peut pas être autre
chose.** Il est obtenu en multipliant les pensions de répartition obligatoire
observées par le rapport des masses de pension — la moyenne des écarts entre
systèmes, pondérée par le poids de chaque génération dans la masse de l'année.
*Corrigé le 23 septembre 2026* : le rapport multipliait jusque-là le risque
vieillesse-survie entier, et réduisait donc comme des pensions l'aide à
l'autonomie, la retraite supplémentaire et le minimum vieillesse, qui ne sont la
pension d'aucun système. Les économies du passé en étaient grossies de près
d'un dixième. Avant 1990, que la DREES ne ventile pas, la part de la
répartition dans le total est celle de 1990 : une hypothèse, que l'aide à
l'autonomie, inexistante alors, et le minimum vieillesse, plus lourd,
tirent en sens contraires. Ce rapport porte quatre
approximations, énoncées sur la page — la quatrième ayant cessé d'en être une
le 19 septembre 2026 :

1. **Les effectifs de génération ne sont plus supposés.** Cette page a d'abord
   pesé toutes les générations à égalité, faute de pyramide des âges ; elle
   porte désormais celle de l'INSEE, observée jusqu'en 2023. On sait donc
   maintenant ce que valait l'hypothèse levée : elle déplaçait l'écart cumulé du
   scénario 2 de six dixièmes de point sur soixante-six ans (−77,3 % contre
   −77,9 %). C'était peu, et c'est désormais mesuré plutôt qu'argumenté.
2. **Les treize cas types ne pèsent plus d'un poids égal.** Ils ont longtemps
   pesé ainsi, faute de source, et cette page affirmait qu'« aucune source ne
   fixerait » la pondération. C'était faux : l'enquête annuelle auprès des
   caisses de retraite dénombre les retraités caisse par caisse et année par
   année depuis 2004. Chaque cas type porte désormais l'effectif de sa caisse ;
   l'agent de conduite pèse <!--chiffre:mesure(poids?cas=agent_sncf_conduite)-->1,1<!--/--> % et non <!--chiffre:mesure(poids?cas=agent_sncf_conduite&ponderation=egale)-->5,3<!--/--> %, et les quatre carrières du
   privé <!--chiffre:mesure(poids?cas=smic_carriere_complete|salaire_moyen|cadre|carriere_interrompue)-->43<!--/--> % à elles quatre.

   Cet effectif se divise par les têtes que la pyramide donne aux cas types
   de la caisse : le poids vaut pour chaque génération, et un cas type qui part
   tôt, qui passe plus d'années en retraite, compterait sinon plus de retraités
   que sa caisse n'en a. Ce que l'ancienne convention valait est donc mesuré
   plutôt qu'argumenté, et **le sens du biais annoncé était le bon**. On disait le rapport
   affiché « plutôt un plancher », les départs très précoces que le notionnel
   pénalise le plus étant surreprésentés. C'est vrai des scénarios qui portent
   la part patronale — le scénario 4 passe de <!--chiffre:mesure(ecart_passe?scenario=4&ponderation=egale)-->−61,5<!--/--> % à <!--chiffre:mesure(ecart_passe?scenario=4)-->−55,4<!--/--> % — et, de peu,
   du scénario 2, qui passe de <!--chiffre:mesure(ecart_passe?scenario=2&ponderation=egale)-->−83,8<!--/--> % à <!--chiffre:mesure(ecart_passe?scenario=2)-->−81,8<!--/--> % : la pondération donne aux
   carrières du privé, que le compte salarial seul pénalise davantage encore,
   les deux tiers du poids.

   Trois réserves subsistent, et elles sont de nature différente de la
   précédente. **Un effectif de caisse n'est pas un effectif de personnes** :
   un polypensionné compte dans chacune des siennes, et la somme des caisses
   dépasse d'un tiers la ligne « tous régimes ». Cela gonfle le poids initial
   des caisses dont les affiliés ont souvent aussi une carrière au régime
   général. Le partage décrit plus bas corrige les effectifs de l'Ircantec
   dans la décomposition par caisse. **Une caisse réclamée par plusieurs cas types
   se partage également entre eux** : la Cnav est celle des quatre carrières du
   privé, et aucune source ne dit combien de ses retraités ont été cadres ;
   c'est la seule part de convention égalitaire qui subsiste, et elle ne joue
   plus qu'à l'intérieur du salariat privé. **En dehors des années mesurées
   ou projetées, la répartition du bord est reconduite.** La France de 1960
   comptait plus d'exploitants
   agricoles que ces poids ne le disent, et la série tombe au niveau `estimee`
   pour le dire. Depuis le 26 décembre 2026, les comptes de la DREES y
   pourvoient en partie : de 1990 à 2024, chaque groupe de régimes pèse ce qu'il
   a coûté cette année-là (action 197, § 5 ter).

   **La complémentaire des indépendants.** L'artisan de la page Coût
   représente aussi les commerçants et les retraités qui n'ont été
   indépendants que quelques années. La grille lui prête un premier métier
   dans le commerce si cette activité finit avant 2004, année de création
   du régime complémentaire obligatoire des commerçants, et dans le salariat
   sinon. Sa durée dépend de la génération. Elle est choisie pour que la
   pension moyenne de la caisse suive la valeur du point ordinaire depuis la
   fusion. La moyenne de la première année vient de la DREES. La caisse
   applique plusieurs valeurs aux anciens points des artisans. Le nombre de
   points équivalents et les durées qui en découlent sont donc des
   conventions. Après la dernière génération de la grille qui contribue
   à la moyenne observée, le délai d'installation reste le même. Le cas type
   porte le poids des cotisants du régime des indépendants même aux âges
   où il est salarié. Ce choix touche aussi les cotisations,
   la retraite de base et la complémentaire du privé dans les scénarios
   comparés. La simulation individuelle garde les métiers déclarés.

   La grille complète règle aussi le nombre de bénéficiaires de droit
   direct du RCI sur l'enquête annuelle de la DREES de 2013 à 2024. Après
   2024, elle lui applique la croissance du COR de juin 2024, seul rapport
   qui donne cette série par caisse. [L'écart de niveau avec le COR](../feuille_de_route/197/2026-12-29-les-beneficiaires-du-rci.md)
   de 2024 se retrouve donc en 2070. Ce choix vaut aussi sous les variantes
   démographiques. Une personne peut toucher plusieurs complémentaires.
   Relever le poids de l'artisan change celui des autres carrières,
   notamment des contractuels. Les effectifs ainsi obtenus ne permettent
   pas de vérifier indépendamment la projection.

   **L'Ircantec et l'Agirc-Arrco.** Le cas type du fonctionnaire représente
   ses années hors du régime des titulaires par un contrat public. Ce délai
   peut aussi correspondre à un emploi privé, à du temps partiel ou à une
   disponibilité. Compter une pension Ircantec pour chacun de ces parcours
   surestimait le nombre de bénéficiaires. La grille complète répartit les
   personnes entre les deux complémentaires des salariés en autorisant le
   cumul. L'Ircantec suit la DREES depuis 2004 puis la croissance du COR
   après 2024. La grille estime les [points moyens de l'Ircantec](../feuille_de_route/197/2026-12-29-la-pension-moyenne-de-l-ircantec.md)
   entre les enquêtes de 2004 et de 2024. Elle les maintient ensuite au
   niveau de 2024, au barème publié puis à pouvoir d'achat constant. Le
   niveau des deux enquêtes ne permet donc pas de contrôler le calcul.
   La [pension moyenne de l'Agirc-Arrco](../feuille_de_route/197/2026-12-29-la-pension-moyenne-de-l-agirc-arrco.md)
   suit le point de 2018 à 2026 à partir de la pension de 2024. Ensuite,
   elle suit en euros constants la dépense par retraité du COR de juin 2024.
   On suppose donc stable la part des droits directs dans les charges de
   cette caisse. La [ventilation de la dépense commune](../feuille_de_route/197/2026-12-29-la-ventilation-agirc-arrco-ircantec.md)
   reprend les parts de chaque caisse dans les comptes de la protection
   sociale de 2018 à 2024. Après 2024, on prolonge chaque montant au
   rythme des charges de la caisse au COR de juin 2024, puis on calcule
   les nouvelles parts. La dépense totale de la grille est conservée.
   Seuls les droits directs servent à calculer les pensions moyennes.
   Quand l'effectif Agirc-Arrco est publié, seules les carrières entières
   estimées parmi les contractuels sont réservées à l'Ircantec. On ignore le [nombre de personnes qui
   cumulent les deux](../feuille_de_route/197/2026-12-29-les-beneficiaires-de-l-ircantec.md).
   Les poids des cotisants et les droits des personnes
   qui utilisent le simulateur restent inchangés.

   **Les polypensionnés de la fonction publique, au jaune pensions annexé au
   PLF 2027 (13 octobre 2026).** Le jaune publie, d'après le même échantillon
   interrégimes de 2020 que la grille élargie, la part des polypensionnés de
   chaque régime de la fonction publique parmi ses retraités de soixante ans
   ou plus (graphiques 15 et 16) : 46 % des civils de l'État, 60 % des
   militaires, 76 % des retraités de la CNRACL — 85 % à la territoriale —,
   80 % des ouvriers de l'État, pour 37 % à la Cnav. 74 % des retraités de la
   CNRACL touchent aussi une pension du régime général, 52 % des militaires,
   44 % des civils de l'État. Comptés par régime d'affiliation, ces chiffres
   dépassent, comme ils le doivent, ceux que la grille élargie lit par régime
   principal : 68 % à la CNRACL, 42 % chez les civils de l'État. Ils chiffrent
   la première réserve pour la fonction publique : près de deux millions des
   14,7 millions de retraités que l'enquête de 2024 compte à la Cnav sont
   aussi des pensionnés de la fonction publique, 13 %, auxquels la grille de
   treize cas types prête une carrière entière du privé. Et ils disent deux
   carrières qu'aucune des deux grilles ne porte. L'agent de la CNRACL y est
   monopensionné, quand les trois quarts de ses retraités ne le sont pas. Le
   militaire n'y a pas de second métier, quand plus de la moitié des
   militaires retraités touchent une pension du régime général, et 8 % une
   pension civile de l'État ou de la CNRACL : la grille élargie ne décline
   pas leurs polypensionnés, faute de savoir dater leur second départ.
3. **Avant 1975, la reconstitution est mince.** La répartition ne commence
   qu'en 1941 : les générations antérieures à 1880 n'ont, dans ce modèle,
   aucune pension, et plusieurs régimes n'existaient pas encore. Les premières
   années reposent sur deux ou trois générations et la moitié des cas types.
   Elles pèsent peu dans le cumul — la dépense de 1959 vaut <!--chiffre:mesure(rapport_depenses?de=1959&a=2024)-->0,5<!--/--> % de celle de
   2024 en euros courants — mais leur rapport ne vaut pas ce que valent ceux
   d'après 1980.

4. **Le rapport ne multiplie plus la réversion, et c'est le volet C.** Il
   décrit les droits DIRECTS et eux seuls : il est le quotient de deux masses
   calculées sur treize cas types, qui n'ont ni conjoint ni survivant, et la
   réversion figure depuis toujours parmi les droits que même l'étalon ne sert
   pas. La base à laquelle on l'appliquait, elle, porte les deux. Un scénario
   notionnel réduisait donc la réversion dans la même proportion que les
   pensions propres, **sans que rien ne l'ait décidé** — et il l'a fait
   jusqu'au 19 septembre 2026.

   La base est désormais ventilée. `part_droits_derives.csv` dit quelle
   fraction de la masse versée est une pension de réversion : <!--chiffre:cellule(data/reference/macro/part_droits_derives.csv:part*100?annee=2010)-->12,4<!--/--> % en 2010,
   <!--chiffre:cellule(data/reference/macro/part_droits_derives.csv:part*100?annee=2024)-->10,4<!--/--> % en 2024, <!--chiffre:cellule(data/reference/macro/part_droits_derives.csv:part*100?annee=2040)-->9,5<!--/--> % en 2040, <!--chiffre:cellule(data/reference/macro/part_droits_derives.csv:part*100?annee=2070)-->5,7<!--/--> % en 2070 — la réversion recule dans la
   projection du COR, les carrières des femmes se rapprochant de celles des
   hommes. Le rapport ne multiplie plus que le reste.

   **Ce que le scénario fait de la réversion est maintenant une décision, et
   elle est écrite : le scénario 1 la sert, le scénario 6 garde celles que
   sert sa bascule, les quatre autres n'en servent aucune.** La décision du
   Parti libéral du 19 septembre 2026 applique à cette ligne la règle des
   trente-huit autres : les scénarios notionnels retirent les avantages non
   contributifs, et l'inventaire du dépôt range la réversion parmi eux depuis
   toujours : « non contributive au sens strict, la cotisation de l'assuré
   ayant déjà été rendue par sa propre pension », et « de très loin la
   PREMIÈRE dépense non contributive du système ». La servir dans un compte
   notionnel était l'exception non écrite, pas la règle ; les scénarios 2 à 5
   mesurent ce qu'une retraite composée uniquement de part contributive
   représente, et une réversion n'en est pas. C'est le chemin de la Suède, où
   un compte notionnel ne verse qu'à son titulaire.
   `convention_reversion="servie"` reste calculable, mais ce n'est pas celui
   de l'Italie : l'Italie sert la réversion en la tarifant dans son
   coefficient de transformation —
   1,460 des 19,049 années de rente du diviseur à <!--chiffre:illustration()-->65<!--/--> ans (note technique du
   décret du 20 novembre 2024, tableau C.2) —, quand `servie` l'ajoute sans
   rien retirer à la pension directe.

   **Les scénarios 2 à 5 la retirent à tout le monde, et du même jour.** Les
   scénarios RÉTROACTIFS 2 et 4 recalculent toutes les pensions depuis 1941 :
   ils n'en servent jamais un euro. Les scénarios PROSPECTIFS (3, 5) sont, par
   construction, le système actuel jusqu'à leur bascule — ils y recopient ses
   pensions, et un test tient l'égalité de leurs courbes à l'euro près —, si
   bien qu'ils y servent sa réversion comme le reste ; à compter de la bascule
   ils ne la servent plus, aux veuves d'avant comme à celles d'après.
   `reforme_en_vigueur` porte ce seul basculement.

   **Le scénario 6 garde les réversions servies à sa bascule, jusqu'à leur
   extinction.** Le programme l'a décidé le 7 novembre 2026 (décisions 16 et
   28 de `proposition/docs/feuille_de_route_programme.md`) : ces réversions restent
   servies, revalorisées sur les prix comme aujourd'hui, et les décès d'après
   la bascule n'en ouvrent plus de publique. La règle se lit « décès avant la
   bascule : réversion du droit actuel » : rétroactif, le scénario sert donc
   toute la réversion avant la bascule, puis la part du stock qui vit encore
   (`part_reversion_gardee`). Le modèle ne simule pas de ménages : le stock
   est la réversion de l'année qui précède la bascule, en euros constants, et
   ses bénéficiaires meurent comme la population générale, avec l'âge et le
   sexe des veufs que l'INSEE compte au dernier état matrimonial publié, et la
   part des femmes que le COR publie (`reversion_gardee.py`) ; il s'éteint de
   moitié en neuf ans. La rente sur deux têtes que le programme sert aux décès
   à venir, le couple qui la choisit la paie : le modèle ne la chiffre pas
   encore, et la garantie vieillesse ne voit pas la réversion gardée.

   Ce n'est pas le traitement que le modèle réserve aux autres avantages non
   contributifs dans les scénarios prospectifs : un minimum contributif servi à
   qui a liquidé en 2010 lui reste acquis pour toujours, parce que sa pension
   entière est recopiée. La réversion fait exception, et par décision : le
   programme a voulu qu'aucun scénario prospectif n'en verse à compter du jour
   où il s'applique.

   Ce que la décision rend : **+1,19 point de solde moyen 2026-2070 à chacun
   des cinq**, exactement le même chiffre. Ce n'est pas une coïncidence — la
   réversion retirée est une part de la BASE, qui ne dépend d'aucun rapport de
   masses, et les cinq la retirent sur la même fenêtre, celle qui commence à la
   bascule. Le scénario 1 ne bouge pas d'un iota, son
   rapport valant un, et un test l'exige. Le scénario 5 retrouve au passage
   l'équilibre dès la bascule et repasse au-dessus du système actuel, sa
   moyenne restant néanmoins négative.

   **Et la part est contrôlée chez un autre producteur.** Elle est construite à
   partir du classeur du COR, où douze des vingt-deux régimes publient leur
   droit dérivé à part — pour les dix autres, dont la fonction publique d'État
   et la CNRACL, c'est la différence entre la masse de prestations et le droit
   direct. La DREES, elle, ventile ses propres comptes en droit direct
   (`E11-21.1`) et droit dérivé (`E11-22.1`) depuis 2020. Deux enquêtes, deux
   périmètres, deux nomenclatures, cinq années communes : les parts s'écartent
   de **0,06 point au plus**, et de 0,01 point deux fois. C'est le seul
   contrôle externe dont cette série dispose, et il est bon.

   Ce qui reste : la part est très légèrement SURESTIMÉE pour les dix régimes
   sans bloc dédié, la différence prestations moins direct portant aussi un
   petit résidu de prestations qui n'est ni l'un ni l'autre — 0,3 % des
   prestations là où on peut le mesurer. Et hors de 2010-2070, la valeur de
   bord est reconduite au niveau `estimee` : la dépense observée remonte à
   1959, cette ventilation non.

5. **La grille ne monte pas au-delà de 2,2 fois le salaire moyen.** Le plus
   haut des treize cas types est le cadre du privé, à 2,2 ; le
   simulateur, lui, accepte jusqu'à dix fois le salaire moyen. Toute règle qui
   ne mord qu'aux hauts revenus est donc INVISIBLE dans l'agrégat, et cela
   vaut dans les deux sens : ni la pension qu'elle ouvre, ni la cotisation
   qu'elle appelle. Le déplafonnement de l'assiette, décidé le 20 septembre
   2026 (action 61), en est la démonstration : il change la pension du
   simulateur de +12 à +14 % au-delà de neuf fois le salaire moyen, et il ne
   déplace ni le coût, ni le solde, ni un coefficient d'équilibre — mesuré à
   l'identique, au centime, sur les quatre systèmes et tout l'horizon. Ce
   n'est pas une propriété du déplafonnement : c'est que personne, dans la
   grille, ne gagne assez pour être concerné. La recette supplémentaire qu'un
   vrai déplafonnement apporterait n'est donc pas chiffrée ici, et la dépense
   supplémentaire non plus.

**Les cotisations versées par un tiers, comptées des deux côtés, mais pas au même
grain** (1er janvier 2027, action 199). Leur recette est celle des comptes de la
Sécurité sociale, entière : la branche famille pour les parents au foyer, le fonds de
solidarité vieillesse pour les chômeurs et les malades, l'Unédic pour les points des
chômeurs, <!--chiffre:mesure(somme_postes?serie=transferts_retraite.csv&annee=2024&postes=fsv_cotisations|cnaf_avpf|unedic_agirc_arrco|unedic_ircantec)-->24,3<!--/--> milliards en 2024. Les droits qu'elles ouvrent, la grille ne les
porte que dans ses carrières interrompues : la mère de deux enfants, l'inapte,
l'ex-invalide. Ailleurs, une année validée sans travail y compte comme une année
d'emploi, et pour davantage : la durée de chaque génération est celle que publie le COR,
périodes assimilées comprises. Les deux écarts jouent en sens contraires. Les départager
demanderait les interruptions par motif et par génération, que rien ne publie.

**Ce que la grille de treize cas types déplace, mesuré le 5 octobre 2026**
(`scripts/grille_large.py`, action 136, étape 6). La page refaite sur une
grille de 791 carrières au lieu de 13, ancrée sur l'échantillon interrégimes de
2020 et sur les centiles du salaire du privé de 2024 : les personnes de chaque
régime principal au lieu des retraités de chaque caisse, les polypensionnés,
une moitié de femmes avec leurs enfants, les carrières courtes et les périodes
assimilées que l'enquête dénombre, des salaires jusqu'à neuf fois le salaire
moyen. L'écart des années observées s'y creuse de 4,5 points au scénario 2 et
de 8,0 aux scénarios 4 et 6 ; la dépense du système actuel en 2070 monte de
0,36 point de PIB, et s'éloigne d'autant de celle du COR ; le solde moyen de la
proposition passe de −0,52 à −0,25 point de PIB, quand sa garantie vieillesse
coûte 17 % de plus en 2070. Les femmes et les carrières courtes en font
l'essentiel. La même grille refait mieux le passé : le pire écart, depuis 2000,
de la projection à rebours à la dépense observée (action 147) y tombe de 20 à
13 %. Ce n'est pas une population : les axes y sont tenus pour indépendants, et
deux de ses parts sont des conventions — dix années de salariat avant le régime
d'un polypensionné, deux enfants par femme.

**La page compte encore le minimum vieillesse des premiers non-salariés**,
trouvé par la même mesure. L'artisan né de 1885 à 1905, le libéral jusqu'en
1915, l'exploitant agricole jusqu'en 1920 : leurs régimes, nés après la
guerre, ne leur servaient que des pensions courtes ou forfaitaires, que le
scénario 1 complète à l'ASPA ; les scénarios notionnels ne la servent pas, et
la dépense que la page multiplie l'exclut depuis le 23 septembre 2026. L'écart
des années observées en est grossi : −78,70 % au lieu de −77,87 au scénario 2,
−52,13 % au lieu de −50,38 aux scénarios 4 et 6. La projection ne bouge pas
d'un millième de point.

**Le 11 octobre 2026, le minimum vieillesse retiré de la grille.** La page ne
le sert plus au scénario 1 de sa grille (`Simulateur.pour_la_projection`,
action 136), quand le simulateur le sert toujours. L'écart des années
observées passe de −79,16 % à −78,95 % au scénario 2, et de −52,14 % à
−51,69 % aux scénarios 4 et 6 : quatre fois moins que la mesure ne
l'annonçait, le modèle ayant bougé entre-temps. La projection ne bouge
toujours pas ; le passé qu'elle refait à rebours s'éloigne un peu de la
dépense observée, de 16,4 à 16,6 % au pire depuis 2000, le minimum vieillesse
ayant grossi la masse des plus vieilles cohortes.

**La part des nouveaux retraités au minimum contributif, mesurée le 11 octobre
2026** (`scripts/part_minimum_contributif.py`, action 137). L'enquête annuelle
auprès des caisses de retraite compte, parmi les nouveaux retraités du régime
général, ceux dont la pension est portée au minimum contributif : 27,1 % en
2012, 17,5 % en 2021, 17,9 % en 2023 (`regimes/minimum_contributif_liquidants.csv`).
La grille de la page n'en dit rien : un seul de ses cas types l'atteint, celui
du Smic, et sa seule femme, non. La grille élargie, passée au scénario 1
génération par génération, suit l'enquête jusqu'en 2019, de 1,8 point en
dessous à 3,1 au-dessus, puis s'en écarte : 21,5 % des liquidants de 2020,
24,6 % de ceux de 2023, quatre à sept points de trop. L'écart est celui des
hommes. En 2022 et 2023, elle porte au minimum 24,8 et
25,2 % des femmes, autant que l'enquête (24,9 et 24,5 %), et 22,3 et 23,8 % des
hommes, plus du double (10,9 et 10,7 %). Ses axes étant indépendants, ses
hommes ont les salaires de ses femmes, et leurs carrières complètes au bas de
l'échelle touchent la majoration : 22,4 % des hommes de la génération 1975,
quand TRAJECTOiRE en compte 5,2 %, pour un minimum moyen de 189 € de 2023 contre
82. Une population tirée des distributions publiées (action 136, étape 6)
aurait donc à lier le salaire au sexe. La grille a aussi deux des causes que
TRAJECTOiRE donne à sa propre surestimation, de sept à huit points, que le
registre des modèles consigne (`trajectoire`) : chacun y part au taux plein, et
personne n'y renonce au minimum.

**Sur les régimes alignés réunis, et en euros, le 11 octobre 2026**
(`scripts/part_minimum_contributif.py`, action 137). L'enquête porte désormais
la part des régimes alignés réunis, le champ de TRAJECTOiRE, depuis 2019,
première année où la somme du régime général et de la MSA salariés compte des
personnes, la liquidation unique de juillet 2017 ayant mis deux ans à
s'installer : 20,4 % des liquidants de 2019, 17,95 % en 2021, 18,8 % en 2023
(`regimes/minimum_contributif_liquidants.csv`). La grille élargie s'en écarte
un peu moins que du seul régime général : de 1,9 point en 2019 à 5,8 en 2023,
et 9,0 contre l'estimation de 2024. L'enquête dit aussi le complément moyen que
le minimum sert à ses bénéficiaires (`regimes/minimum_contributif_montant.csv`),
et la grille s'y confronte en euros de 2023 : au-dessus jusqu'en 2021, 144 €
contre 135 aux régimes alignés, elle passe dessous en 2022 et en 2023, 123 €
contre 134, avec 104 € pour ses femmes et 149 pour ses hommes, quand l'enquête
en sert 138 et 124. Part et complément se composent : la masse par liquidant,
de 30 à 34 € de 2023 par mois dans la grille de 2019 à 2023, est de 24 à 28 €
dans l'enquête, un cinquième à près d'un tiers de trop. TRAJECTOiRE, lui,
compense sa part par son gain : 108 € de 2023 avant le relèvement, et une masse
de 27,7 €, 10 à 14 % au-dessus de l'observé, pour une part surestimée de près
de sept points sur ce champ (registre des modèles, `trajectoire`).

**La population, arrêtée le 12 octobre 2026** (`scripts/grille_large.py
--grille population`, action 136, étape 6). Tirée des distributions publiées
et certifiées — les durées, le temps partiel, la persistance au voisinage du
Smic, les salaires de chaque sexe —, passée en quatorze versions les 11 et
12 octobre, mesurée contre les résidents de l'EIR 2020, elle décline les cas
types de la page sans en changer le niveau ; la page ne la lit pas. Contre
l'enquête, elle garde des écarts : la pension moyenne des femmes, 1 349 € par
mois pour 1 177, celle des hommes, 1 803 € pour 1 957 ; 16,7 % des hommes au
minimum, pour 9,8 ; les militaires, la CNRACL et les exploitants agricoles
trop bas dans les quintiles de la pension en équivalent carrière complète,
les professions libérales trop haut — les niveaux des cas types statutaires
et non salariés, que l'action 152 reprend. Deux choses lui manquent. Les
départs avec décote : 8,8 % des résidentes sont parties avec une décote,
17,5 % de celles du premier quintile, quand la population part au taux plein.
Une part au minimum qui suive les générations : la neuvième version passait
au-dessus de l'enquête annuelle auprès des caisses pour les liquidants
d'avant 2017, en dessous depuis 2019, et la quatorzième porte au minimum
contributif 15,3 % des liquidants de 2023, pour 18,8. Contre la page du jour,
elle creuse l'écart des années observées de 1,38 point au scénario 2 et de
3,11 aux scénarios 4 et 6, ajoute 0,046 point de PIB à la garantie vieillesse
en 2070, et refait le passé à 17,2 % au pire depuis 2000, pour 16,6 sur la
page. Sa bascule sur la page est l'action 157.

**Le stock de la fonction publique, au jaune pensions annexé au PLF 2027,
mesuré le 14 octobre 2026** (`scripts/flux_fonction_publique.py`, action 159,
étape 4). La grille de la page, pesée comme elle — chaque cohorte à
l'effectif de son âge et à sa complétude, la seule part du régime
statutaire —, sert en 2025 aux retraités de ses trois cas types statutaires
1 à 3 % de moins que l'avantage principal du stock de droit direct de leur
caisse (tableau A-5) : 2 364 € pour 2 386 aux civils de l'État, 1 443 pour
1 481 à la CNRACL, 1 798 pour 1 832 aux militaires. En 2016, elle servait
10, 13 et 16 % de moins que le stock accessoires compris (tableau A-4) : son
stock monte plus vite que celui du jaune. Il suit les prix, quand le droit a
revalorisé les pensions de 4 % de moins qu'eux de 2016 à 2025, et avec un an
de retard en 2023, où l'écart des civils passe de 4 à 0 % puis revient à
4 % ; la page indexe le scénario 1 sur les prix, comme le droit le dit en
moyenne, non comme il l'a fait chaque année. Année par année, les cas types
partent comme leur groupe sans en suivre l'âge : le sédentaire part en 2016
huit mois après les sédentaires, en 2025 cinq mois avant eux (tableau 101) ;
l'actif de la CNRACL, d'un à deux ans après les actifs (tableau 102) ; le
militaire perd six points de taux de liquidation de 2016 à 2025, le flux
réel quatre (tableau B-14).

**La distribution des pensions de 2020, mesurée le 7 octobre 2026**
(`scripts/grille_large.py --distribution`, action 138, étape 14). Chaque
grille s'y lit en 2020 en têtes, comme la page les compte, chaque pension de
droit direct du scénario 1 sans ASPA, en euros de 2020, contre la distribution
que l'EIR publie par sexe, en tranches de cent euros, et les quantiles de ses
résidents en France. La grille de la page n'a pas de bas : 8,4 % de ses
retraités touchent moins de 900 € par mois, quand l'enquête en compte 30,0 % ;
leur pension moyenne, 1 792 €, passe de 17 % la sienne, 1 536 ; toutes ses
femmes ont la même carrière, l'interrompue, à 0,9 fois le salaire moyen. Ce
que la page en tire tient pourtant : ses masses sont ancrées sur la dépense
observée, et ce qui dépend du bas — la garantie, le minimum vieillesse — se
chiffre sur la distribution de l'EIR, non sur sa grille. La grille élargie a
un bas, au mauvais sexe : ses femmes touchent 13 % de trop, 1 329 € pour
1 177, ses hommes 20 % de moins, 1 558 pour 1 957, et l'écart des sexes y est
de 15 % quand l'EIR en mesure 40. Refaite le même jour sur le modèle du jour,
la mesure du 5 octobre la trouve moins loin de la page sur le passé : l'écart
des années observées s'y creuse de 2,51 points au scénario 2 et de 4,94 aux
scénarios 4 et 6, et non de 4,55 et 8,03 ; le solde moyen de la proposition y
vaut −0,40 point de PIB, pour −0,75 sur la page (−0,25 et −0,52 le 5 octobre).
Le modèle ayant changé entre-temps, ces écarts ne disent pas le seul
correctif.

**La population, de sa quinzième à sa trente-quatrième version, du 16 au 28
octobre 2026** (`scripts/grille_large.py --grille population`, action 138,
étape 14). Les deux choses qui lui manquaient le 12 octobre, elle les a. Ses
carrières incomplètes partent aussi avec une décote, chaque génération dans la
part que l'EIR mesure à ses résidents — nés en 1950 et en 1953, ou, avant
1950, de sa tranche d'âge dans le stock de 2020 — ou que l'EACR donne aux
liquidants de la Cnav de 2024, dès la génération 1960 ; cette part se rapporte
aux seules carrières qui peuvent décoter, sans ce que les agents des IEG et de
la conduite décotent déjà à l'ouverture de leur statut, et se partage, comme
chez les nés en 1953, entre l'âge légal et les années qui le suivent. Sa part
au minimum contributif suit dès lors, depuis 2013, la pente de l'EACR, et ses
hommes approchent son niveau : l'emploi fragmenté pèse sur une part des
carrières du bas, et non sur toutes un peu ; les retraités de l'Ircantec sont
rendus au salariat privé ; l'artisan prend la dispersion des revenus des
non-salariés de son sexe ; la mesure compte les retraités de l'étranger. En
2023, 11,4 % des hommes qui liquident aux régimes alignés sont au minimum,
pour 12,2, à la dernière mesure, du 17 octobre. Elle a de plus des départs
choisis, avec une surcote, au salariat et chez les non-salariés, puis chez les
fonctionnaires civils, à la part et à la surcote moyenne que le jaune pensions
trouve à leur catégorie ; des invalides et des inaptes, au taux plein dès
l'âge où l'inaptitude l'ouvre, une part d'entre eux partant plus tard, comme
ceux de l'EIR nés en 1953 ; des carrières pleines du salariat privé qui entrent, cinquième
par cinquième, à l'âge où leur génération cotise son premier trimestre, que le
service national précède chez certains hommes, et dont les périodes assimilées
ont la nature et la part que l'échantillon interrégimes de cotisants publie,
selon le rang aux deux sexes. En chemin, le modèle s'est corrigé quatre fois :
D. 351-1-2 se lit dans sa rédaction en vigueur à la date d'effet de la pension
; le pilote reprend de l'âge d'annulation une carrière sans activité dont la
montée s'arrête sans le taux plein ; le départ d'un cas type descend, comme
celui du site, d'un an plus tôt tant qu'il s'ouvre, ce qui avance trois
départs anciens de la grille de la page ; la pension du militaire s'ouvre le
mois qui suit ses services.

**Où elle en est, le 28 octobre 2026.** Chacune des mesures du jour pèse sa
version contre l'état qui la précède ; aucune ne les réunit toutes. Les
retraitées de 2020 de la population décotent comme celles de l'EIR, 8,6 % pour
8,8 ; ses retraités, 6,0 % pour 4,5, dont 1,2 point tient aux agents des IEG
et de la conduite nés depuis 1960, partis avant 60 ans, qui décotent tous. Sa
génération 1955, jugée sur les départs des nés en 1953, surcote 15,9 % (14,4)
et part entre l'âge légal et l'âge d'annulation pour 26,7 % (26,6) ; 9,6 % de
ses femmes partent à l'âge d'annulation (10,8), 5,1 % de ses hommes (5,5), et
27,75 % de ses hommes en carrière longue (28,3). Ses fonctionnaires civils
surcotent comme le jaune pensions le dit : 42,4 % des liquidants de l'État de
2020 à 2025 (42,7), 24,4 % de ceux de la CNRACL (24,3). Restent loin : l'âge
légal, qui prend 37,6 % des départs de la génération 1955 (31,2) et 49,3 % de
ceux de ses femmes (37,5) ; le flux de 2024, dont 54,6 % partent à 62 ans,
quand l'EACR en compte 26,0 %, et aucun à 68 ans ou plus (7,3), à 62,56 ans en
moyenne pour 63,60 ; la distribution de 2020, qui a peu bougé depuis le 12
octobre : 1 334 € de pension moyenne aux femmes (1 177), dont la part sous
900 € par mois reste de 14,3 points sous celle de l'EIR, et 1 823 aux hommes
(1 957), dont le neuvième décile reste à 3 015 € (3 242).

**Ce qu'elle laisse, le 28 octobre 2026.** Le taux plein entre l'âge légal et
l'âge d'annulation : chez les femmes, celles dont la carrière n'a sa durée
qu'après l'âge légal, en validant encore, que le calage de leur durée et
l'étalement des carrières courtes jusqu'à 60 ans excluent ; chez les hommes,
deux fois trop de départs au taux plein entre les deux âges, 17,2 points de
ceux de 1955 pour 8,9 avant la surcote des statutaires — l'artisan d'une
carrière pleine entré à 24 ans, les fonctionnaires civils qui n'ont leur durée
qu'après l'âge légal. Les agents des IEG et de la conduite partis avant 60
ans, dont la part et la décote sont à juger sur ce que l'EIR dit des régimes
spéciaux. La surcote du salariat, prise à l'EIR statutaires compris, qui
compte une seconde fois la leur : les femmes de 1955 surcotent 17,4 % (14,3) ;
et celle des fonctionnaires selon la génération, la part de 2025 valant pour
toutes : la génération 1950 surcote 15,7 % (11,8), le stock de l'État de 2024
30,3 % (EACR 22,6). Les artisans, qui ont désormais leur juge, le minimum
contributif que le RSI servait : nés en 1946, 34,6 % d'entre eux y sont, pour
33 % des artisans unipensionnés de l'EIR de 2012, mais 36,4 % des hommes pour
23, 20,5 % des femmes pour 58 ; la part passagère de leur revenu, qu'une
source approche par la mobilité, reste en variante : elle les ferait tomber à
15,5 %. Les salariés agricoles, dont la MSA publie la carrière saisonnière —
un quart de ses liquidants hommes depuis 2017 ont moins de 48 trimestres aux
régimes alignés, quand 6,7 % de ceux de la population ont moins de dix ans —,
et dont rien ne publie le salaire agricole. Les femmes âgées : la population
pèse chaque âge comme les retraités de 2020, et l'alignement des survies ne
rend pas aux femmes leur majorité au-delà de 80 ans, ce dont toute mesure par
âge hérite ; ses plus vieilles retraitées de 2020 ne gardent que 6,3 à 8,1 %
de décotées, quand leurs générations en font partir 8,8. Puis le détail, que
les notes de l'étape tiennent : les natures des carrières incomplètes, la
maternité, la durée des carrières pleines et le calage de celle des femmes, la
part des générations 1946 à 1953 au minimum, la fragmentation selon la
génération, la décote selon le rang, la carrière longue selon le rang, les
attentes de la décote et de la surcote, la mortalité des invalides et des
inaptes, et leurs attentes selon la génération.

**Ce qui revient au propriétaire, le 28 octobre 2026.** La page ne lit pas la
population : aucune version de la population ne déplace un chiffre de la page,
que seules les corrections du modèle atteignent. Sa bascule sur la page, qui
pèserait aussi chaque cohorte de la part de sa génération, est l'action 157 ;
les niveaux des cas types statutaires et non salariés, et la dispersion des
libéraux, l'action 152. La confrontation pension par pension demande l'EIR au
CASD, sur une habilitation que lui seul peut demander ; ses microdonnées
diraient aussi combien de malades sont au chômage, la part de chaque nature
selon le rang, et le recours des couples à l'ASPA, que gouvernent l'homogamie
et le lien entre la vie seule et la pension propre. Les départs de la
population doivent-ils suivre l'incitation du système simulé — partir plus
tard quand le diviseur ou la surcote récompensent l'attente, plus tôt sous la
décote, par un modèle de choix comme ceux de TRAJECTOiRE et de PRISME —, ou
rester au même âge d'un scénario à l'autre ? Le recours à l'ASPA de la page :
elle applique 50 % à des ayants droit qu'elle compte sur la seule pension de
droit direct, chacun à part, 2,3 à 2,7 millions de personnes, trois à cinq
fois les servis, et le recours qui redonne les servis sous cette convention
est de 20 à 29 % ; la population confirme 50 % chez les femmes seules, 49 % en
2016, non chez les hommes, dont le bas lui manque. Faut-il, pour l'ASPA de
l'effet retour, compter comme le droit, la réversion et le ménage compris, ou
prendre ce recours-là ? La garantie, elle, ne garde plus ce taux : elle est
servie d'office, et compte tous ses ayants droit. Enfin, deux
questions de méthode. Le balayage du militaire devait-il partir de son âge de
radiation tant que l'âge où sa pension s'ouvre n'était pas trouvé au mois ?
Cet âge l'est désormais : la question perd sa condition, et reste à clore. Un
mois que la recherche manque vaut-il une sonde au mois ? Elle servirait à la
carrière longue, et à l'ouverture de l'emploi classé, que la descente ne
trouve qu'à l'année.

**Ce qui, en revanche, n'est pas une approximation** : l'égalité des scénarios
3 et 5 avec le système actuel sur toute la période observée. Elle est EXACTE, et
au sens strict — le scénario prospectif recopie la pension du scénario actuel
pour qui a liquidé avant la bascule. La page ne l'écrit pas en dur : elle teste
l'identité des courbes année par année, et les séparerait si la bascule était
avancée avant la dernière année publiée.
