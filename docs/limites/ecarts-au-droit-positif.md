# Écarts avec le droit positif dans le scénario 1

## Ce qui reste hors du modèle, et pourquoi

Ces lignes ne sont pas des oublis : chacune demande une information que le
modèle n'a pas, ou décrit un dispositif qu'il représenterait faussement.

- **La pension de réversion, en partie.** Elle ne concerne pas l'assuré mais
  son conjoint survivant. Le scénario 1 la liquide pour le conjoint que la
  saisie déclare, au décès de l'assuré après son départ, ou avant lui sur la
  pension qu'il eût obtenue, sans décote (R. 353-6) : au régime général et
  dans les régimes alignés, dans la fonction publique et au RAFP, à la
  CRPCEN, aux IEG et à la SNCF, à l'Agirc-Arrco, à l'Ircantec et à la
  complémentaire des indépendants
  (`droit/reversion.py`, le domaine de la réversion), où l'invalidité du
  conjoint, qu'il déclare, lève l'âge requis de l'Agirc-Arrco (le domaine de
  l'invalidité et de l'inaptitude), comme deux enfants de moins de dix-huit ans
  au décès, et deux enfants de moins de vingt et un ans celui de l'Ircantec ;
  celle de l'Agirc-Arrco vaut <!--chiffre:valeur(data/reference/regles/reversion_agirc_arrco.yaml:versions.id=arrco_1996.contenu.parametres.taux*100)-->60<!--/--> %
  des droits du défunt, sans son coefficient d'anticipation et au plus sa
  retraite, et porte sa majoration pour enfants : en entier pour un décès depuis
  2019 (accord du 17 novembre 2017, articles 109 à 111) ; pour un décès d'avant,
  en entier à l'Arrco et au taux de la réversion à l'Agirc (guide réglementaire
  de mars 2016), sauf à l'Arrco quand la réversion prend effet avant 1999, que le
  modèle sert sans majoration, faute d'un texte qui dise ce que chaque caisse
  reversait ; pour un décès de mars 1994 à décembre 2018, l'Agirc la sert dès
  cinquante-cinq ans : au même taux si le survivant obtient celle du régime
  général ou des salariés agricoles, sinon à un taux plus bas, que fixe son âge
  quand elle commence et qu'il garde tant qu'il ne l'obtient pas (convention du
  14 mars 1947, annexe I, article 12) ; quand l'assuré est mort avant sa
  retraite, les règles de l'Arrco valent aussi pour ses points de l'Agirc, si la
  réversion est liquidée depuis décembre 2023 (avenant n° 19 à l'accord du 17
  novembre 2017). Le régime général
  sert depuis le 7 octobre 2026 son minimum (D. 353-1), la majoration du
  survivant de trois enfants (R. 353-2) et celle des petites retraites
  (L. 353-6), et calcule la réversion, comme la caisse, sur la pension du
  défunt sans son minimum contributif et, depuis le 9 octobre, d'avant le
  maximum des pensions, sous le maximum de la réversion, la surcote en sus ;
  le même jour, il compte les ressources du ménage du survivant qui déclare
  vivre en couple, marié, pacsé ou en concubinage, sous un plafond 1,6 fois
  plus haut (D. 353-1-1), et abat de <!--chiffre:valeur(data/reference/regles/reversion.yaml:versions.id=minimum_2026.contenu.parametres.abattement_activite*100)-->30<!--/--> % ses revenus d'activité à
  cinquante-cinq ans (R. 353-1), comme la complémentaire des indépendants,
  sous son plafond. Depuis le même jour, la réversion de chaque régime se
  partage avec les précédents conjoints que la saisie déclare, deux au plus,
  au prorata des mariages en mois (L. 353-3, R. 353-4), avec les seuls non
  remariés là où le texte le dit — à l'Agirc-Arrco, le conjoint épousé avant
  le 13 janvier 1998 y compte aussi, depuis le 1er janvier 2027, le mariage
  dissous avant juillet 1980 —, et s'éteint au mois qui suit l'union
  nouvelle du survivant dans les régimes qui la retirent (L. 46 du code des
  pensions, Agirc-Arrco, Ircantec, IEG, RAFP) ; la SNCF ne sert rien au
  survivant en concubinage au décès, et l'union qu'il forme ensuite, sans
  l'éteindre, y fige la réversion, que le modèle sert comme sans union
  nouvelle (décret n° 2008-639, articles 19 et 31). Toujours le 9 octobre, le droit
  d'avant 2004 : l'âge de soixante-cinq ans, soixante pour l'inapte, d'avant
  1973 ; la réversion qui complète la retraite personnelle du survivant avant
  juillet 1974, puis s'y cumule dans la limite de D. 355-1, ces retraites
  sorties de ses ressources, à sa date d'effet ou au jour où sa propre
  retraite, qu'il date, la suit ; les majorations forfaitaires de décembre 1982
  et de janvier 1995, à leur date, qui relèvent le maximum de la réversion avec
  son taux, et celles de la pension du défunt parti avant 1975, que sa réversion
  suit, et qui relèvent sa pension entière, comparée le jour de chacune au
  maximum de ce jour ; et, depuis 1988, la majoration forfaitaire pour
  enfant à charge du survivant sans retraite (L. 353-5), jusqu'au mois qui suit
  l'âge limite du dernier enfant, ou sa propre retraite, servie par le régime
  de la dernière affiliation (D. 173-21-7) ; depuis le 24 octobre, l'enfant né
  après la date d'effet et celui que la majorité de 2016 rend de nouveau à
  charge ont leur part le mois qui suit (R. 353-10), la réversion d'avant 1988
  la reçoit le 1er janvier 1988, et l'étudiant, l'apprenti et l'enfant infirme
  restent à charge jusqu'à vingt ans quand la chronologie le dit — le
  formulaire le demande depuis le 28 octobre, pour les enfants dont il dit la
  naissance, jusqu'à la fin de leurs études ou de leur apprentissage. Depuis le
  24 octobre, la réversion
  attribuée depuis juillet 2004 se révise sous le plafond de ressources le mois
  qui suit la retraite du survivant, le ménage qu'il forme ou qui se défait, la
  fin de son activité, ses revenus d'activité ou ceux de son nouveau conjoint
  qui varient — un salaire qui change, une activité reprise — et ses
  cinquante-cinq ans, jusqu'à sa dernière révision —
  trois mois après sa retraite, ou son âge légal quand il n'a ni retraites ni
  activité —, et la retraite qu'il prend depuis recalcule celle d'avant aux
  règles de ressources (R. 353-1-1) ; le formulaire ne demande pas encore la fin
  du ménage ni celle de l'activité, ni ces variations. Chaque révision compte
  les ressources des trois mois qui la précèdent, telles que perçues — les
  retraites du survivant pour ce qu'elles servent, au régime général depuis le
  30 juin 2010 —, et le modèle la révise encore quand ces trois mois ne portent
  plus que ce qui suit le changement, ce que les textes ne disent pas. Depuis le
  25 octobre, sa date d'effet compte de même les ressources des trois mois civils
  qui la précèdent, celles des douze quand elles excèdent le quart du plafond
  (R. 353-1), la période commençant au décès quand il y tombe ; avant juillet
  2004, les mêmes mois précèdent la demande, présumée le mois qui précède la date
  d'effet, puis, la condition non remplie, le décès (R. 353-1, rédactions de 1985
  et de 1990), et le décès seul avant juillet 1974 ; la nouvelle demande du
  survivant refusé, quand ses ressources baissent, n'est pas portée. Restent
  dehors la révision quand ses ayants droit changent, le
  complément de la fonction publique,
  le droit que recouvre le survivant quand sa nouvelle union cesse, les
  pensions d'orphelin — à
  l'Agirc-Arrco, la moitié des droits du parent pour l'orphelin de père et de
  mère de moins de vingt et un ans, ou de vingt-cinq à charge (articles 114 et
  115 de l'accord de 2017) ; au RAFP, aux IEG, à la CRPCEN et à la SNCF, un
  dixième par orphelin —, les minima de la pension de réforme de l'agent de la
  SNCF et de sa pension sur un grade à service discontinu (décret n° 2008-639,
  article 15, I et II), et la réversion qui les suivrait (article 18),
  l'allocation de solidarité aux personnes âgées que la réversion de la
  personne seule de cinquante-cinq à soixante-quatre ans y atteint (article
  23), la réversion des complémentaires des artisans et des commerçants
  pour un décès d'avant leur fusion, et celle des autres régimes, la CNAVPL et
  ses sections libérales parmi eux, dont la ligne le dit, qui vaut zéro ; les
  approximations de chaque fiche sont déclarées. Le formulaire demande le
  conjoint dans un bloc facultatif, et la page montre sa réversion pour un
  décès supposé juste après le départ, ou cette année pour qui est déjà parti :
  personne ne déclare la date du sien. La dépense de tous les ménages, elle, se
  lit (page Coût).
- **Les revalorisations servies APRÈS la liquidation.** Le moteur s'arrête au
  jour du départ : il calcule la pension du premier mois et ne suit aucune des
  revalorisations qu'un retraité a reçues depuis. La page l'exprime en euros
  constants de l'année de référence, ce qui rend le montant comparable aux prix
  d'aujourd'hui — mais par le CHEMIN DES PRIX, non par celui des arrêtés. Or le
  droit indexe les pensions servies sur les prix : les deux chemins coïncident,
  à ceci près que plusieurs années ont été sous-indexées par décision expresse
  — gels et revalorisations partielles —, et le modèle ne les reprend pas. La
  conséquence se voit sur la saisie par la pension, où c'est cette convention
  qui autorise un retraité à taper le montant qu'il touche aujourd'hui. Ce
  montant est un peu plus bas que sa première pension revalorisée sur les prix,
  puisque les pensions ont décroché des prix ces années-là ; la page vise donc
  une cible un peu trop basse, et le revenu d'activité qu'elle en déduit est
  un peu plus bas que celui qui a réellement été gagné. Servir la vraie trajectoire
  demanderait la série des coefficients réellement appliqués aux pensions,
  lue dans les arrêtés ; le dépôt porte celle des salaires portés au compte,
  qui n'est pas la même chose.
- **Les petites pensions versées en capital : servies, en partie.** Le régime
  général — depuis 2016, à qui avait une retraite prenant effet avant (loi du
  20 janvier 2014) —, l'Arrco et l'Agirc puis l'Agirc-Arrco, et l'Ircantec
  remplacent la pension sous leur seuil par un capital, dont la pension garde la
  rente qu'il remplace (fiches `versement_forfaitaire_unique`, `versement_unique_agirc_arrco`
  et `versement_unique_ircantec`, toutes trois approchées). Restent dehors les
  accords de l'Arrco et de l'Agirc d'avant 2004, les tables de coefficients de
  2019 et de 2022, la réversion versée en capital, et les versements
  forfaitaires des régimes alignés, des régimes spéciaux et de la CAFAT, qui paie en
  une fois la pension de moins de 7 000 F CFP par mois ; le capital reste au journal
  une composante annuelle.
- **La troisième condition de la liquidation unique des régimes alignés.** La
  LURA elle-même est servie depuis le 22 septembre 2026 — voir plus bas —, et
  ses deux premières conditions sont opposées : la génération, la date d'effet
  au mois près. La troisième ne l'est pas : la loi écarte la LURA de qui avait
  DÉJÀ obtenu, avant le 1er juillet 2017, une retraite de même nature dans
  l'un des trois régimes. Les régimes alignés d'une carrière du dépôt ouvrent
  au même âge et liquident à la même date, si bien qu'elle ne peut pas porter
  ce cas. De même, le revenu annuel moyen de la LURA
  additionne les salaires et revenus d'une MÊME année civile avant de les
  écrêter au plafond : une carrière du dépôt n'exerce qu'un métier à la fois,
  et la somme n'a jamais lieu.
- **Bonifications de service.** Bonifications de dépaysement, de campagne
  militaire, pour services aériens ou sous-marins, des douaniers de la branche
  surveillance, de la moitié du temps des égoutiers,
  et le temps de guerre à la mer que le régime des marins compte double (loi
  n° 50-1028 du 22 août 1950, article 2 : de 1914 à 1918, et du 3 septembre
  1939 au 1er juin 1946 selon la mer et le navire).
  La bonification POUR ENFANTS, elle, est servie : elle demande le nombre
  d'enfants et, à qui la connaît, la naissance de chacun. Celles des policiers,
  des surveillants pénitentiaires, des contrôleurs aériens, des sapeurs-pompiers
  professionnels et le cinquième des militaires le sont aussi, et la majoration de durée des
  hospitaliers actifs, parce qu'un statut porte chacun de ces emplois. Jusqu'en
  août 2023, elles ne vont qu'à l'agent qui prend sa retraite dans son emploi ; le
  modèle, à qui la saisie ne le dit pas, traite l'agent démissionnaire comme l'agent
  retraité, et le sapeur-pompier reclassé après un accident de service, qui les garde,
  comme celui qui a changé de métier. La
  bonification des militaires ne compte que les années servies sous les deux
  statuts militaires, sans le service national. Les autres supposent de connaître le
  CORPS d'appartenance et le détail des services, que la saisie ne demande
  pas.
- **Les primes soumises à retenue.** L'indemnité de sujétions spéciales des
  policiers et l'indemnité de feu des sapeurs-pompiers professionnels majorent le
  traitement que leur pension liquide ; la prime spéciale de sujétion des
  aides-soignants ouvre un supplément de pension ; toutes trois paient la retenue,
  avec leurs retenues supplémentaires, parce qu'un statut porte chacun de ces
  emplois. Le taux de l'indemnité des policiers est celui des gardiens de la paix
  et des brigadiers. La jouissance de la majoration et du supplément, que la loi
  diffère jusqu'à l'âge de la catégorie active, court dès la date d'effet ;
  l'ancien sapeur-pompier n'a pas sa majoration. Ne sont pas portées la prime de
  sujétions spéciales des surveillants pénitentiaires, l'indemnité des gendarmes,
  ni la nouvelle bonification indiciaire, faute de statut ou de saisie.
- **Le service national.** La pension de l'État, de la CNRACL ou des ouvriers de
  l'État le compte, fait avant ou pendant les fonctions (L. 5, 2°, du code des
  pensions) ; celle du premier régime spécial d'après lui aussi, quand son
  règlement le prend (fiche `service_national_regimes_speciaux`) ; le régime
  général, celui de l'agent parti sans droit à pension. Restent des écarts. Les
  règlements de la SNCF et de la RATP d'avant 2008, celui de la Banque de France
  d'avant 2007 et celui du port de Strasbourg ne sont pas lus. L'année sans
  effet sur la pension du régime spécial revient au premier régime d'après le
  service ; le modèle ne le voit qu'au maximum de durée, pas au minimum garanti.
  La même année peut ouvrir le droit à deux pensions de la fonction publique,
  l'une d'elles seule la liquidant : L. 5 et L. 6 ne l'excluent pas. Une année d'appel
  et une année d'emploi sous le même statut ne se saisissent pas ensemble sur un
  relevé, et la prolongation du fonctionnaire au-delà de la limite d'âge ne
  compte pas le service national. L'artisan et le commerçant appelés avant 1973
  n'ont aucun point pour cette année, leurs textes n'étant pas lus là-dessus.
  L'année d'invalidité de l'agent rétabli au régime général n'y passe pas.
- **Les services actifs des industries électriques et gazières.** L'employeur
  classe les emplois, et le statut saisi ne le dit pas. Le formulaire demande à
  l'agent ses années de services actifs et insalubres : elles avancent son âge
  de départ, jusqu'à cinq ans, règlent la durée requise et l'âge où sa décote
  s'annule (fiche `age_ouverture_ieg_actifs`), et bonifient sa pension d'un
  sixième et d'un tiers s'il est recruté avant 2009. À qui ne répond pas, le
  modèle prête dix-sept ans de services actifs, trop pour l'agent de bureau : la
  page de résultats le dit. Il prend ces années pour les premières de l'emploi,
  ce qui ouvre trop tôt le droit de l'agent passé tard aux services actifs. Il sert
  à la mère le départ anticipé des parents (fiche `depart_anticipe_parents_ieg`),
  mais pas au père, faute de savoir s'il a arrêté ou réduit son travail pour chaque
  enfant : la page le lui dit. Il ne sert pas celui de l'agent inapte ou accidenté du
  travail, ni celui du conjoint d'un retraité ; et qui avait droit
  à un départ pour carrière longue avant 2025 n'en garde pas les règles d'alors.
  L'agent sorti avant juillet 2008 est supposé avoir rendu à la caisse le reliquat
  de cotisations qu'elle lui aurait versé, sans quoi il n'a pas de pension.
- **L'emploi des agents de la SNCF et de la RATP.** Il décide de l'âge du droit, de
  cinquante à soixante-quatre ans, et le formulaire le demande avec le statut :
  conduite des trains ou autre emploi à la SNCF ; stations et conduite (tableau B),
  ateliers et entretien (tableau A) ou emploi sédentaire à la RATP (fiche
  `age_ouverture_sncf_ratp`). Un relevé de carrière ne le dit pas : le modèle lit
  alors hors de la conduite les années de SNCF, au tableau B celles de RATP, et dit à
  l'assuré quel statut écrire à la place. À l'agent de la RATP qui a changé d'emploi, il
  n'étale la réforme de 2023 que de trois mois par an, comme sa caisse depuis juin 2024,
  ce qu'aucun texte publié ne dit. Il sert à la mère le départ anticipé des
  parents (fiches `depart_anticipe_parents_sncf` et `depart_anticipe_parents_ratp`),
  et non au père, à qui la page le dit. Il ne sert ni celui de l'agent handicapé, ni
  celui d'une maladie de l'amiante. Il ajoute à ses services les années que les
  règlements y ajoutent s'il est entré avant 2009 : un trimestre par année de conduite
  à la SNCF au-delà de la troisième, un cinquième du tableau B, la moitié des ateliers
  après cinquante ans, puis cinquante-quatre, cinq ans au plus (fiches
  `bonification_conduite_sncf` et `bonification_emplois_actifs_ratp`). Il suppose
  l'agent du tableau A aux ateliers, seuls à compter ces années, et la page le lui
  dit ; avant juillet 2008, il prête les mêmes règles aux règlements d'alors, qu'aucun
  texte lu ne donne. L'agent entré avant juillet 2008 n'est à son régime qu'à dix-huit
  ans : ses années d'avant vont au régime général, et à une complémentaire que le
  modèle suppose celle d'un salarié non cadre (fiche
  `affiliation_a_dix_huit_ans_sncf_ratp`) ; à l'Opéra et à la Comédie-Française, dont
  les règlements posent la même limite, il les compte encore.
- **L'agent que son régime spécial ne pensionne pas.** La SNCF, la RATP et les
  industries électriques et gazières ne servent de pension qu'après quinze ans
  de services, un an depuis juillet 2008. En deçà, le régime paie la part de ses
  années dans une pension calculée comme au régime général, et une
  complémentaire : le modèle les sert (fiche `coordination_des_regimes_speciaux`).
  Il suppose non cadre l'agent de la SNCF ou de la RATP, dont la complémentaire
  suit les règles du privé. Mis en réforme, cet agent a la pension de son régime
  sans condition de durée : le modèle ne le sait que s'il déclare une période
  d'invalidité, et la page de résultats le lui dit. Il ne la lui sert qu'à l'âge de
  son emploi, et avec la décote, quand le droit la sert à tout âge et sans elle.
- **Les services d'un agent des collectivités avant 1945.** Le décret du 5 octobre
  1949 compte les services rendus à une mairie, à un département ou à un hôpital
  sans borne de date (article 11), et la CNRACL a repris en 1947 les engagements
  des caisses locales. Le modèle ne les lit que depuis 1945 : parti à soixante ans
  en 1960, l'agent n'y a que quinze ans de services. Il compte en revanche entiers
  les services sédentaires des pensions d'avant décembre 1964, que ce décret ne
  comptait que pour les cinq sixièmes (article 14).
- **La garantie du régime général à l'agent que son régime spécial
  pensionne.** Quand cette même part, calculée comme au régime général, dépasse
  la pension de la SNCF, de la RATP ou des industries électriques et gazières,
  le régime la porte à ce montant une fois la pension du régime général
  demandée. Le modèle ne fait pas encore cette comparaison : il peut servir trop
  peu à l'agent parti tôt et mieux payé ensuite.
- **Le temps partiel.** Il compte à temps plein dans la durée d'assurance, et
  seulement à sa quotité dans les services qui liquident une pension de la
  fonction publique — sauf le temps partiel thérapeutique, le temps partiel de
  droit pour un enfant né depuis 2004 et la surcotisation, bornée à quatre
  trimestres. Le champ « Temps partiel » du formulaire en déclare les années
  et la quotité, comme la retraite progressive (ci-dessous) celle de ses
  mois : le revenu d'un parcours en est réduit, celui d'un relevé, déjà
  perçu, gardé, et les services de la fonction publique la comptent, dans les
  deux moteurs (fiche `temps_partiel_fonction_publique`). Restent dehors : la
  surcotisation, un temps partiel surcotisé se déclarant à sa quotité ; les
  temps partiels que la loi compte à temps plein, qui ne se déclarent pas et
  gardent le revenu d'un temps plein ; la rémunération des services à quatre
  cinquièmes et à neuf dixièmes du temps plein, six septièmes et
  trente-deux trente-cinquièmes du traitement, que le modèle ramène à la
  quotité ; et l'année entamée, la quotité se déclarant par années entières.
  Le personnel de la caisse des mines a la même règle, à laquelle son statut
  renvoie. Les régimes spéciaux réformés en 2007 et 2008 ont la leur, qui
  compte aussi le temps partiel à sa quotité, sauf chez les clercs de notaires ;
  la Comédie-Française l'écrit depuis mars 1993, l'Opéra depuis septembre 1995.
  Avant ces dates, et dans les autres régimes spéciaux, il compte en entier,
  faute d'un texte lu qui le réduise : la pension peut être trop haute. Aux deux
  théâtres, celle de moins de quinze ans de services, que leurs décrets
  liquidaient à un taux plus bas puis portaient au minimum du régime général,
  est encore comptée comme les autres.
- **Rachats, surcotisation.**
  Le modèle liquide chaque régime une fois, à sa date (« Les départs
  échelonnés », ci-dessous), sur la carrière saisie, la retraite progressive
  mise à part : il ne rachète pas d'années d'études et ne surcotise pas. Les
  barèmes sont lus et rangés au registre de veille (`rachats_et_versements`) —
  dont celui du rachat d'études de la fonction publique, refait au premier
  janvier 2026, que la calculette de l'ENSAP n'applique pas encore.
- **Les droits de l'Ircantec que le modèle ne sert pas.** Il tire les points
  de l'Ircantec des cotisations, du chômage indemnisé depuis le 1er août 1977,
  et les majore pour les enfants. Les pages de la caisse, lues le 13 octobre
  2026 (action 89), en nomment d'autres : les points gratuits des arrêts de
  travail, de la maternité, de la paternité et, depuis le 1er juillet 2026, du
  congé supplémentaire de naissance, dès trente jours consécutifs
  d'indemnités journalières ; ceux de l'invalidité des deux tiers, depuis le
  1er juin 1981 ; ceux du service national et la bonification parentale, un an
  par enfant au plus, toutes deux à la moyenne annuelle des points acquis —
  <!--chiffre:illustration()-->100<!--/--> points pour un an de service à qui
  en a acquis <!--chiffre:illustration()-->500<!--/--> en cinq ans, dit la
  caisse — ; ceux du chômage dont l'allocation n'est pas cotisée, sur le SMIC,
  un an au plus après trois mois ; la validation des services d'avant 1973,
  contre les cotisations de l'époque. Le modèle ne sert pas non plus la seconde
  pension de l'activité reprise en cumul intégral depuis le 1er septembre
  2024, sans majoration pour enfants — deux liquidations au plus depuis le
  1er août 2026 —, ni les taux propres des professeurs et maîtres de
  conférences praticiens hospitaliers, sur toute leur rémunération et sans
  tranche.
- **Le cumul emploi-retraite : calculé, sur une activité déclarée.** Depuis le
  30 septembre 2026, l'activité exercée après le départ — sa date, sa fin, son
  statut, son revenu, l'employeur, le dernier ou un autre — se déclare au
  formulaire, dans le dépliant « Retraite progressive et cumul
  emploi-retraite », ou par l'adresse (`emploi_retraite`), et le modèle dit, mois par
  mois, ce que chaque pension en garde, selon le droit du mois, la date de la
  pension et celle de la première pension de base : le cumul libre avant 1983,
  la rupture avec le dernier employeur jusqu'en 2003, le plafond du dernier
  salaire de 2004, le cumul intégral au taux plein depuis 2009, la suspension
  au-delà du plafond, puis, pour la première pension de 2015 et les activités
  d'après mars 2017, la réduction du dépassement ; le délai de six mois chez le
  dernier employeur ; le seuil des artisans, des commerçants et des libéraux ;
  le tiers de la pension du fonctionnaire ; le plafond de l'Agirc-Arrco. Pour
  la première pension de 2027, la pension est réduite de tout le revenu avant
  l'âge légal ; de l'âge légal au taux plein automatique, le seuil qu'un décret
  doit fixer n'a pas paru, et la pension est servie entière. La pension
  militaire et la pension d'invalidité du fonctionnaire en sortent : elles se
  cumulent entièrement, la pension militaire restant plafonnée au tiers devant
  un employeur public, sauf pour le non-officier de moins de vingt-cinq ans de
  services et passé la limite d'âge que le modèle prête au grade, faute de
  grade à la saisie. La page le dit, et
  le montant du système 1 reste celui de la pension entière. Chaque régime ne
  réduit que ses pensions, pour l'activité qui relève de lui : le salarié
  devenu artisan garde sa pension du régime général entière. Ce que l'activité
  ouvre de droits se dit aussi mois par mois : rien depuis la première pension
  de 2015, ni depuis 2023, sauf, en cumul intégral, une nouvelle pension au taux
  plein, que le modèle calcule au régime général et aux salariés agricoles,
  plafonnée à <!--chiffre:valeur(data/reference/regles/seconde_pension.yaml:versions.id=loi_2023.contenu.parametres.plafond_en_pass*100)-->5<!--/--> % du plafond de la sécurité sociale avant les premières
  pensions de 2027, et une seconde retraite de l'Agirc-Arrco sur les points de
  la tranche 1. Pour une première pension d'avant 2015, avant 2023, et toujours
  pour une pension militaire, l'activité ouvre des droits dans les régimes qui
  ne servaient pas de pension : ils se liquident à la fin de l'activité, ou à
  l'âge d'ouverture du régime. Restent dehors : les règles des avocats, des
  exploitants agricoles, de l'outre-mer et des élus, et celles des
  complémentaires autres que l'Agirc-Arrco, dont la pension est servie
  entière ; la nouvelle pension des autres régimes, que la page nomme ;
  l'activité exercée avant qu'un régime du départ ne liquide, à son âge
  d'ouverture, qu'il ne compte pas ; plusieurs activités après le départ, la
  saisie n'en déclarant qu'une (fiches
  `cumul_emploi_retraite_et_retraite_progressive`,
  `cumul_emploi_retraite_fonction_publique`, `droits_apres_la_premiere_pension`
  et `seconde_pension`). Les systèmes 2 à 6 n'ont ni cumul ni seconde pension :
  leur pension est celle du départ, entière, et la proposition n'a pas encore
  dit ce qu'elle fait de l'activité après lui.
- **La retraite progressive : servie, sur une quotité déclarée.** Depuis le
  29 septembre 2026, qui la demande — une date, et la quotité du temps
  partiel gardé jusqu'au départ — la voit examinée à sa date comme le droit
  l'examine : l'âge, la durée d'assurance, la quotité, et le régime où il
  travaille, les fonctionnaires, les libéraux et les avocats ne l'ayant que
  depuis le 1er septembre 2023. Sa pension provisoire se liquide dans les
  régimes que nomme L. 351-15, puis, depuis 2023, dans tous les régimes de
  base, et les complémentaires qui les suivent ; la page dit la fraction
  servie jusqu'au départ. Au départ, la pension complète se recalcule, les
  années à temps partiel comprises — réduites de la quotité, et comptées à leur
  durée réelle dans les services de la fonction publique, dont le traitement
  se lit à temps plein —, sans descendre sous la pension provisoire
  revalorisée, sauf au fonctionnaire ; avant le décret du 8 juin 2006, elle
  était la pension provisoire. Restent dehors : les changements de quotité et
  la suspension ; la baisse de revenus qui fait la fraction d'un non-salarié,
  et le 1er janvier qui suit sa demande, où elle prend effet depuis 2023
  (D. 161-2-24-2) ; les décrets propres des régimes spéciaux — ceux de la
  SNCF, de la RATP et de la Banque de France l'ouvrent pourtant à leurs agents
  depuis 2023, et le modèle la leur refuse ; et les règles propres des
  complémentaires. Elle se déclare au formulaire, dans le même dépliant que
  le cumul, ou par l'adresse (fiche `retraite_progressive`). Les systèmes 2
  à 6 n'en servent pas de fraction : le temps partiel y réduit seulement la
  cotisation, et la proposition n'a pas encore dit si elle l'ouvre.
- **Les départs échelonnés : servis, sur une date présumée ou dite.** Depuis le 29
  septembre 2026, chaque régime liquide à sa date, comme le droit le veut :
  le régime qui n'ouvre pas encore sa pension au départ attend son âge — le
  régime général de l'aide-soignante partie de l'hôpital à cinquante-sept
  ans —, la pension militaire est servie dès la sortie de l'armée, le RAFP
  attend l'âge légal, la complémentaire de la CARPV et celle de la CAVEC se
  demandent dès soixante ans sans la base des libéraux. À la CARPV, avant le
  1er janvier 2022, c'est une présomption : ses statuts d'alors ne sont publiés
  qu'au Bulletin officiel, et les modifications que le Journal officiel en
  donne ne disent pas si la complémentaire attend la base (fiche
  `liquidation_regime_par_regime`). Chaque départ voit servies les pensions des précédents,
  sur lesquelles son minimum contributif s'écrête. La date à laquelle
  l'assuré demande chaque pension est présumée quand il ne la dit pas
  (`depart_de_chaque_regime`) ; depuis le 30 septembre 2026, il la dit, régime
  par régime, au formulaire ou par l'adresse (`demande_<régime>`) : une date
  plus tardive remplace la présumée — pour éviter une décote qui tient à
  l'âge, toucher une surcote accordée à l'âge seul —, une plus précoce ne
  l'avance pas, et la page dit pourquoi. Qui demande une pension avant son
  départ — l'agent d'un régime spécial parti tôt — se représente en déclarant
  son départ à cette date, et l'activité qui suit comme une activité après le
  départ. Une complémentaire des salariés n'est pas anticipée seule, sous son
  abattement ; le minimum contributif n'est pas révisé quand une pension
  française commence après lui (R. 173-8), seulement quand c'est une pension
  étrangère. Les montants du
  système 1 sont ceux du départ déclaré, la pension déjà servie y étant menée
  par sa revalorisation, celle qui ne commence qu'après ramenée par les prix
  (fiche `liquidation_regime_par_regime`). Les systèmes 2 à 6 liquident leur
  compte au départ déclaré, quelle que soit la date dite de chaque pension.
- **Les carrières hors de France : servies, sur des périodes déclarées.** Depuis
  le 1er octobre 2026, les périodes passées dans un État que lie à la France un
  accord — les règlements européens, l'accord avec le Royaume-Uni, une
  convention bilatérale —, dans une organisation internationale, ou à
  l'étranger avant le 1er avril 1983, comptent pour le taux, l'ouverture des
  droits, la surcote et la carrière longue de chaque régime que l'accord
  coordonne, jamais pour la durée qui proratise (`droit/etranger.py`) ; celles
  d'un seul accord à la fois, avec les États tiers qu'une convention fait
  compter, comme la caisse les totalise, selon la dernière liste lue à la date
  d'effet. Les calculs de Léna et de Jahan que le CLEISS publie se rejouent
  (`tests/temoins/exemples_officiels.yaml`), hors le prorata de son exemple
  franco-japonais, rapporté à la durée de trois États quand l'accord n'en
  totalise que deux. Quand l'accord compare, chaque régime qui porte le minimum
  contributif sert la plus élevée de la pension nationale et de la pension
  proratisée, chacune portée à son minimum, le salaire annuel moyen de la
  seconde pris, de 2004 à juin 2022 et depuis hors de la liquidation unique, sur
  des années réduites au prorata des régimes étrangers équivalents ;
  l'écrêtement de ce minimum compte les pensions étrangères déclarées, et se
  révise quand l'une commence après le départ. L'ASPA, comme la garantie
  vieillesse de la proposition qui la remplace, compte ces pensions dans ses
  ressources, et n'est servie qu'à qui réside en France plus de six mois par an,
  plus de neuf depuis septembre 2023 : en métropole, dans un département
  d'outre-mer ou à Saint-Pierre-et-Miquelon, à ses montants ; ailleurs outre-mer,
  le minimum que la collectivité sert à sa place
  (`docs/limites/4-regimes-incomplets.md`). La pension que sert l'autre État n'est pas
  calculée : seul son montant déclaré entre dans les ressources et
  l'écrêtement. Restent dehors le minimum garanti des fonctionnaires, que le
  modèle ne proratise pas quand leurs périodes européennes l'ouvrent ; la
  subsidiarité du minimum, présumée remplie ; la tolérance de cent soixante
  jours de la caisse ; le calcul des conventions d'avant l'entrée des États dans
  l'Union, dont seules les dates sont lues. Le formulaire demande la carrière
  hors de France dans un bloc facultatif.
- **Catégorie active : servie, mais sur un classement déclaré.** L'âge anticipé
  de l'article L. 24 — <!--chiffre:cellule(data/reference/legislation/categorie_active.csv:age_ouverture?classement=active&generation=1960)-->57<!--/--> ans, <!--chiffre:cellule(data/reference/legislation/categorie_active.csv:age_ouverture?classement=super_active&generation=1965)-->52<!--/--> pour la super-active, <!--chiffre:maximum(data/reference/legislation/categorie_active.csv:age_ouverture?classement=active)-->59<!--/--> et <!--chiffre:maximum(data/reference/legislation/categorie_active.csv:age_ouverture?classement=super_active)-->54<!--/--> après la
  réforme de 2023 — est désormais opposé, ainsi que l'âge d'annulation de décote
  propre au classement (<!--chiffre:maximum(data/reference/legislation/categorie_active.csv:age_annulation?classement=active)-->62<!--/--> et <!--chiffre:maximum(data/reference/legislation/categorie_active.csv:age_annulation?classement=super_active)-->57<!--/--> ans), la condition de durée de services
  classés, relevée depuis 2011 selon l'année où l'ancienne durée est atteinte,
  et non selon la génération depuis le 14 octobre
  2026, et, depuis le 22 septembre 2026, la DURÉE REQUISE
  propre aux emplois classés, dont le calendrier est donné plus bas (« La durée
  requise des emplois classés »). Ce qui reste hors
  du modèle est le CLASSEMENT lui-même : il tient à l'emploi occupé, qu'aucune donnée de carrière ne révèle,
  et c'est donc l'assuré qui le déclare en choisissant un statut classé. Qui se
  trompe de statut se trompe d'âge. Depuis le 25 décembre 2026, les services de
  tous les emplois classés s'ajoutent, super-actifs compris : <!--chiffre:maximum(data/reference/legislation/duree_services_actifs.csv:annees_requises?classement=active)-->17<!--/--> ans ouvrent l'âge
  anticipé au policier parti avant ses <!--chiffre:maximum(data/reference/legislation/duree_services_actifs.csv:annees_requises?classement=super_active)-->27<!--/--> ans de services, qui attendait l'âge légal,
  et l'égoutier a l'âge minoré à <!--chiffre:maximum(data/reference/legislation/duree_services_actifs.csv:annees_requises?classement=egoutier)-->12<!--/--> ans d'égouts et <!--chiffre:maximum(data/reference/legislation/duree_services_actifs.csv:annees_requises?classement=egoutier_tous_services)-->32<!--/--> ans de services en tout
  (fiche `services_des_emplois_classes`). L'agent passé d'un emploi actif à un
  emploi sédentaire du même régime est présumé n'avoir pas changé de corps, et
  sa décote, avant septembre 2023 ou s'il est né avant 1963, se compte jusqu'à la
  limite d'âge de l'emploi actif (fiche `pension_a_la_limite_d_age`). Depuis le
  1er janvier 2027, le surveillant de prison n'a l'âge minoré, sa limite d'âge de
  cinquante-cinq ans et sa bonification du cinquième que depuis la loi du 28 mai
  1996, par étapes jusqu'en 2000 : il part avant elle à l'âge de la catégorie active,
  et sert jusqu'à soixante ans. Le policier garde les siens depuis 1957, sans le
  quota d'un départ sur cinq que la loi mettait à l'âge minoré jusqu'en 2004.
- **La limite d'âge des fonctionnaires : appliquée, ses exceptions présumées.**
  Le fonctionnaire civil dont le départ saisi passe la limite d'âge de son
  emploi est radié des cadres à la limite, reculée de droit d'un an par enfant à
  charge, trois au plus, ou d'un an pour le parent de trois enfants, et prolongée
  autant que le départ le demande par les exceptions que le modèle présume
  demandées et accordées : la prolongation pour carrière incomplète, celle de
  l'actif jusqu'à la limite des sédentaires et, depuis le 14 juin 2023, le
  maintien jusqu'à soixante-dix ans, qui borne le tout ; sa pension part de la
  radiation, et ses services s'arrêtent là. La limite de son emploi l'ouvre même
  sans la durée de services actifs que l'âge anticipé demande (fiche
  `pension_a_la_limite_d_age`). Le militaire prend la limite la plus
  haute de sa catégorie, soixante-six ans pour l'officier et cinquante-neuf pour
  le non-officier depuis la loi de 2010. Restent approchés ou dehors : le corps,
  que la saisie ne porte pas — le sédentaire d'avant 1985 prend la limite du
  corps le plus haut, soixante-dix ans puis soixante-huit, et le policier celle
  du corps d'encadrement et d'application, cinquante-sept ans — ; un refus de
  l'employeur, que le modèle ne présume jamais ; la prolongation de l'actif
  avant 2010, dont le décret n° 48-1907 n'est pas lu, si bien que l'actif né
  avant 1950 est radié à sa limite ; les bonifications, que la prolongation pour
  carrière incomplète ne compte pas ; le recul pour enfant mort pour la France
  ou invalide, et le maintien du militaire pour les besoins des forces ; et les
  comptes notionnels, qui gardent les services déclarés au-delà de la
  radiation. Les fiches `limite_age_fonction_publique` et
  `limite_age_militaires`, et celles qu'elles relient, portent le droit
  (action 151, étape 3). Depuis l'étape 4, l'agent contractuel, l'ouvrier de
  l'État et l'agent de la SNCF et de la RATP ont aussi leur limite, chacun sa
  fiche (`limite_age_contractuels`, `limite_age_ouvriers_etat`,
  `limite_age_sncf_ratp`), avec les seules exceptions que leur droit leur
  ouvre, et leurs pensions partent de la radiation ; approchés : la limite de
  l'ouvrier avant 2004, supposée de soixante ans, la marche des cheminots nés
  de 1957 à 1961, supposée de quatre mois par génération, et la durée
  d'assurance du contractuel, comptée par les années
  cotisées. Depuis l'étape 6, l'agent des industries électriques et gazières,
  le personnel de l'Opéra et l'agent de la SEITA ont la leur
  (`limite_age_ieg`, `limite_age_opera`, `limite_age_seita`) ; approchés : la
  catégorie de l'Opéra — le danseur, limité à quarante-deux ans, est traité
  comme les autres — et l'ouvrière de la SEITA, limitée à soixante, traitée à
  soixante-cinq. Depuis l'étape 8, l'agent titulaire de la Banque de France a
  la sienne, par semestre de naissance, prorogée pour enfants selon son statut
  (`limite_age_banque_de_france`) ; approché : son niveau, les plus hauts
  partant plus tard jusqu'aux nés de 1955, traité comme les autres. Depuis
  l'étape 9, l'agent des IEG est admis d'office à la retraite de 1954 au
  27 novembre 2007, à cinquante-cinq ans s'il a vingt-cinq ans de services dont
  quinze de services actifs, ou dix d'insalubres, à soixante ans sinon (décret
  n° 54-50, lu dans sa citation par un arrêt) ; approché : qui ne dit rien de ses
  services actifs est présumé les avoir. Depuis l'étape 10, le
  mineur a la sienne, l'âge d'ouverture de sa pension, cinquante-cinq ans
  (`limite_age_mines`, décret n° 54-51) ; approché : présumé maintenu dans
  l'intérêt du service jusqu'à son départ, il n'est jamais radié par elle, et
  l'employé, le technicien, l'agent de maîtrise et l'ingénieur, qui l'avaient
  plus tard, ne sont pas distingués. Restent dehors : la limite des cheminots
  avant 2010 — soixante ans selon le règlement des retraites, et une faculté
  de retraite d'office dès cinquante-cinq, que cite un arrêt —, de l'Opéra
  avant le 1er juillet 2008 — où seul l'artiste du ballet, que la saisie ne
  distingue pas, pouvait être mis à la retraite —, et de la Banque de France
  avant juillet 2012 ; la CRPCEN, les marins, la Comédie-Française et le port
  de Strasbourg n'ont pas de limite d'âge statutaire trouvée.
- **Pension militaire : la durée est servie, le grade ne l'est pas.** Les deux
  statuts militaires opposent la durée de services qui ouvre la pension —
  <!--chiffre:maximum(data/reference/legislation/duree_services_militaires.csv:annees_requises?categorie=non_officier)-->17<!--/--> ans pour un non-officier, <!--chiffre:maximum(data/reference/legislation/duree_services_militaires.csv:annees_requises?categorie=officier)-->27<!--/--> pour un officier, <!--chiffre:minimum(data/reference/legislation/duree_services_militaires.csv:annees_requises?categorie=non_officier)-->15<!--/--> et <!--chiffre:minimum(data/reference/legislation/duree_services_militaires.csv:annees_requises?categorie=officier)-->25<!--/--> avant la loi du
  9 novembre 2010 —, l'âge de jouissance différée de l'article L. 25 et les
  deux décotes du II de l'article L. 14 : celle des civils, qui s'annule à la
  limite d'âge du grade, au militaire dont la limite atteint <!--chiffre:illustration()-->57<!--/--> ans et qui
  part à <!--chiffre:illustration()-->52<!--/--> ans ou plus ; aux autres, celle des militaires, plafonnée à dix
  trimestres. Restent dehors : le GRADE — le modèle présume le sous-officier de
  gendarmerie et l'officier des armes, <!--chiffre:illustration()-->58<!--/--> et <!--chiffre:illustration()-->59<!--/--> ans, sans connaître le
  sien —, la radiation par limite d'âge, qui ouvre la pension quelle que soit
  la durée accomplie, et la limite de durée de services, qui l'ouvre de la même
  façon. Conséquence : un officier supérieur radié par limite d'âge peut être
  déclaré non ouvert quand le droit l'ouvre, et un sergent parti à <!--chiffre:illustration()-->52<!--/--> ans
  ou plus, dont la limite est sous le seuil, a la décote des civils au lieu de
  celle des militaires. L'ancien militaire devenu fonctionnaire de l'État reçoit
  une pension unique, ouverte et décotée comme celle d'un civil, comme s'il
  avait renoncé à la sienne ; s'il la garde, le droit lui en sert deux (L. 77 du
  code des pensions). S'il n'y est resté que moins d'un an, il la garde, et ces
  mois vont au régime général, faute d'une seconde pension.
- **Les minima des exploitants agricoles, en partie.** La pension majorée de
  référence est servie depuis le 7 octobre 2026 aux pensions de non-salarié
  agricole qui prennent effet depuis 2009, au taux plein, au prorata de la
  durée agricole, écrêtée au plafond de toutes les pensions ; le complément
  différentiel de la complémentaire agricole, aux pensions qui prennent effet
  depuis 2015, à qui compte <!--chiffre:valeur(data/reference/regles/complement_differentiel_rco.yaml:versions.id=complement_de_2026.contenu.parametres.seuil_chef)-->70<!--/--> trimestres de chef d'exploitation. Les plans
  de revalorisation révisent depuis le 17 octobre 2026 les pensions de chef
  prises avant 1997, sur la durée de chef que leurs points au compte
  reconstituent, ceux d'avant 1990 comptant pour leur rendement. Restent
  dehors : des points que ces plans servent aux années de conjoint et d'aide
  familial (fiche `majoration_retraite_proportionnelle`), ceux du rachat et
  de l'option tardive — le modèle donne seize points à chaque année de
  conjoint d'avant 1999, que la loi ne dote d'aucun, plus que n'en servent
  les pensions dues de 1998 et de 1999 — ; le conjoint
  collaborateur et l'aide familial, statut que la saisie propose depuis le
  14 octobre 2026 et dont le modèle sert le montant réduit de la pension majorée
  de 2009 à 2021, sans points gratuits ni complément : leurs droits et leurs
  cotisations suivent leur forfait depuis 2004, mais ce que la loi assied sur
  les revenus du chef, que le modèle ne connaît pas — leur cotisation d'avant
  2004, leur AVI jusqu'en 2025 —, il le prend du revenu saisi, puis du forfait
  (fiche `assiette_minimale_agricole`) ; la réversion, que le plafond ne compte
  pas. Le SMIC net
  agricole qui fixe le complément n'est publié par la MSA que pour 2021, 2023
  et depuis 2024 : les autres années sont estimées. Le relèvement de septembre
  2023 est servi : le taux plein ouvre les points gratuits et le complément aux
  pensions déjà liquidées sans la durée requise, celles prises depuis 2003 pour
  les uns, depuis 2015 pour l'autre (fiche `relevement_des_exploitants_2023`) ;
  la loi les doit depuis 1997, et le complément des pensions déjà liquidées ne
  se recalcule pas ensuite.
- **Coefficients de solidarité et majorants de l'Agirc-Arrco.** Le malus de
  <!--chiffre:illustration()-->10<!--/--> % pendant trois ans (article 98 de l'accord du 17 novembre 2017) ne
  frappe aucune pension prenant effet depuis le 1er décembre 2023, et cesse sur
  les allocations dues depuis le 1er avril 2024 de celles qu'il frappait (accord
  du 5 octobre 2023, article 2). Le bonus de <!--chiffre:illustration()-->10<!--/-->, <!--chiffre:illustration()-->20<!--/--> ou <!--chiffre:illustration()-->30<!--/--> % pendant un an
  (article 99), lui, n'est pas éteint : il ne vaut plus pour les assurés nés
  depuis le 1er septembre 1961 dont la pension de base prend effet depuis le
  1er décembre 2023, mais continue pour ceux qui remplissaient les conditions
  du taux plein avant cette date (avenant n° 17). La page « Conditions
  d'ouverture de mes droits » de la fédération écrit <!--chiffre:illustration()-->10<!--/-->, <!--chiffre:illustration()-->15<!--/--> et <!--chiffre:illustration()-->20<!--/--> % : l'accord
  dit 1,10, 1,20 et 1,30. Surtout, leur effet est TEMPORAIRE, quand le modèle
  ne calcule qu'une pension annuelle unique. L'appliquer à titre permanent
  créerait une erreur nouvelle, plus grande que celle qu'il corrigerait.
- **Les bornes d'âge de l'Arrco avant 1974 : lues, deux points présumés.**
  Jusqu'à la fin de 1973, l'Arrco n'affilie que le non-cadre « âgé d'au moins
  vingt et un ans et d'au plus soixante-cinq ans » (accord du 8 décembre 1961,
  annexe I, article 4, repris par l'avenant n° 3 du 25 mai 1967) ; les
  avenants n° 1, 2, 4 et 5 n'y touchent pas. Deux points restent présumés, et
  demandés à la fédération : la borne haute tombe au soixante-cinquième
  anniversaire, l'âge se comptant en continu, et non la veille du
  soixante-sixième ; l'avenant n° 6, introuvable dans les Journaux officiels
  lus, est présumé ne pas toucher l'article 4. Ces bornes règlent la
  cotisation : les années travaillées avant vingt et un ans valent pourtant
  des points, au titre des services passés (fiche `services_passes_unirs`,
  [système actuel](3-systeme-actuel.md)).
- **Pénibilité ; le handicap, l'invalidité et l'inaptitude en partie.** La
  pénibilité est une autre porte du départ anticipé, qui demande des
  informations professionnelles que le modèle ne collecte pas : un assuré qui
  en relèverait est ici déclaré « non ouvert » alors que le droit l'ouvrirait,
  et subit une décote dont le droit le dispenserait. Le handicap se déclare
  depuis le 5 octobre 2026, par le mois depuis lequel l'incapacité permanente
  atteint <!--chiffre:valeur(data/reference/regles/retraite_anticipee_handicap.yaml:versions.id=generations_2026.contenu.parametres.taux_incapacite)-->50<!--/--> % : le départ anticipé des assurés handicapés s'ouvre dès
  cinquante-cinq ans à qui a cotisé depuis la durée que D. 351-1-5 exige, au
  taux plein, la pension majorée — celle du fonctionnaire même s'il part à l'âge
  légal —, l'Agirc-Arrco, l'Ircantec et la complémentaire des indépendants sans
  coefficient ; sans cette durée, l'incapacité fait partir au taux plein à
  soixante-deux ans, et le fonctionnaire handicapé n'a jamais de décote, non plus
  que l'agent handicapé ou invalide des industries électriques et gazières (fiche
  `exemptions_de_decote_ieg`), de l'Opéra et de la Comédie-Française (fiche
  `exemptions_de_decote_regimes_speciaux`) ; ces deux théâtres ouvrent aussi le
  départ anticipé, et sa majoration, à leurs agents handicapés (fiche
  `retraite_anticipee_handicap_regimes_speciaux`). Restent dehors les départs
  d'avant 2015, quand le taux exigé était de <!--chiffre:valeur(data/reference/regles/retraite_anticipee_handicap.yaml:versions.id=travailleurs_handicapes_2011.contenu.parametres.taux_incapacite)-->80<!--/--> %, que la saisie n'établit pas ;
  la reconnaissance de la qualité de travailleur handicapé, qui compte pour les
  périodes d'avant 2016 ; la commission qui valide des périodes sans
  justificatif ; une incapacité interrompue ; les régimes que ces fiches ne
  nomment pas — non-salariés agricoles, professions libérales, avocats, cultes,
  autres régimes spéciaux, dont la CRPCEN, qui dispense aussi de décote
  l'invalide et le handicapé, et la Banque de France, qui en dispense
  l'invalide — ; la mise à la retraite pour invalidité de ces deux théâtres, de
  la SNCF, de la RATP et de la Banque de France, ouverte à tout âge, quand le
  modèle fait attendre l'âge des autres ; au régime général, la majoration de
  qui part à l'âge légal sans l'avoir demandée, que la Cnav compare à une
  retraite anticipée fictive ; et la réversion, que la Cnav calcule sur la
  pension non majorée. L'inaptitude, la pension d'invalidité et la radiation pour
  invalidité d'un fonctionnaire se déclarent : l'inapte et l'ex-invalide ont le
  taux plein au régime général et dans les régimes alignés, à l'âge que la loi
  leur ouvre, et l'ASPA au même âge ; la pension de vieillesse remplace d'office
  la pension d'invalidité, et ne descend ni sous l'allocation aux vieux
  travailleurs salariés, ni sous la pension d'invalidité liquidée avant le
  31 mai 1983, au taux de sa catégorie, déclarée ou présumée ; les majorations
  forfaitaires de 1972 à 1982 relèvent sa pension des cotisations, que la pension
  servie compare à ce plancher, qu'elles ne relèvent pas, sauf celles de 1982 des
  pensions d'avant 1973, qui vont à la pension d'invalidité de tout ex-invalide ;
  le fonctionnaire radié liquide à sa radiation, sans décote, à ses planchers et
  avec sa rente viagère. Restent dehors ce plancher comparé de nouveau à chaque
  changement de l'allocation ; celui des indépendants ; l'inaptitude des régimes
  que la fiche `inaptitude_au_travail` ne nomme pas ; les réputés inaptes qui ne
  se déclarent pas (allocation aux adultes handicapés, carte d'invalidité) ; le militaire
  réformé ; la majoration pour tierce personne. Les autres taux pleins de
  L. 351-8 se déclarent aussi : l'ancien déporté ou interné, la mère de famille
  ouvrière, le travailleur manuel d'avant 1983, l'ancien combattant ou
  prisonnier de guerre selon ses mois de captivité et de services ont le taux
  plein sans la durée requise, au régime général et chez les salariés
  agricoles, aux artisans et aux commerçants pour le premier et le dernier, et
  leurs complémentaires sans coefficient (fiches `taux_plein_*`) ; ces deux-là,
  depuis 2004, à la base des libéraux et aux deux régimes des avocats. Le chômeur
  inscrit comme demandeur d'emploi au 1er février 1982 et chômeur à la date
  d'effet, qui part du 1er juillet 1982 au 1er mars 1983, à soixante ans au
  moins et avec quarante trimestres, a le taux de soixante-cinq ans au régime
  général et chez les salariés agricoles, et l'Ircantec sans coefficient, sans
  rien déclarer d'autre que ses périodes de chômage, qu'un relevé date à
  l'année ; l'Agirc et l'Arrco gardent leur coefficient, faute d'un texte lu
  qui l'en exonère, et la préretraite du Fonds national de l'emploi n'en est
  pas (fiche `taux_plein_chomeurs_de_1982`). De même, dès le 1er juillet 1982,
  l'agent non titulaire de soixante-trois ans et de cent cinquante trimestres,
  que le modèle reconnaît à l'emploi de sa dernière année : le salarié d'une
  entreprise publique à l'Agirc et à l'Arrco n'en est donc pas, ni l'élu local
  (fiche `taux_plein_agents_non_titulaires_de_1982`). Le parent de
  trois enfants né de juillet 1951 à décembre 1955 qui a cessé ou réduit son
  activité après une naissance que la saisie dit a l'âge du taux plein à
  soixante-cinq ans, d'où se compte aussi sa décote, au régime général, chez
  les salariés agricoles, les artisans et les commerçants (fiche
  `taux_plein_a_soixante_cinq_ans`), et l'Agirc et l'Arrco, puis l'Agirc-Arrco,
  sans coefficient dès ce taux plein, sauf les points de la tranche C d'avant
  2016 (fiche `coefficients_anticipation_agirc_arrco`) ; parti avant
  soixante-cinq ans, l'Agirc-Arrco compte son coefficient de l'âge de sa
  génération, ce que ses textes ne tranchent pas. Fonctionnaire sédentaire de
  l'État, de la CNRACL ou ouvrier de l'État, l'âge d'annulation de sa décote ne
  passe pas soixante-cinq ans s'il a interrompu son activité un an au moins,
  l'année d'une naissance ou les suivantes, et que la saisie dit ces années
  « élever un enfant », chacune comptée entière quand elle peut n'en être que la
  plus grande part ; une année dite « congé de maternité », congé qui ne dure
  pas une année, une interruption dite autrement, ou une réduction par un temps
  partiel, dont la saisie ne demande pas le motif, ne l'ouvre pas : le congé de
  maternité suivi d'un congé parental ou d'une disponibilité se dit « élever un
  enfant ». L'année « élever un enfant », ou celle qu'un relevé porte à
  l'assurance vieillesse des parents au foyer, est présumée prise dans un congé
  ou une disponibilité, ce qu'elle ne prouve pas. Une naissance dite à l'année
  l'ouvre si les conditions tiennent quel que soit son mois, une naissance
  présumée jamais. Restent dehors pour lui l'adoption, les périodes accomplies
  dans l'Union européenne, l'Arrco des cultes, ses autres complémentaires —
  l'Ircantec et celle des indépendants, que leurs textes lui servent sans
  coefficient, l'abattent encore jusqu'à l'âge de sa génération —, et les
  régimes de base où vaut le même âge : la CAVIMAC, les points d'avant 1973 des
  artisans et des commerçants, les non-salariés agricoles, les libéraux et les
  avocats ; dehors aussi l'aidant familial et le parent d'un enfant handicapé.
  Restent dehors
  l'ASPA dès l'âge de la catégorie, les évadés et les rapatriés pour maladie,
  la carte de patriote résistant, que la saisie ne distingue pas, et la date où
  chaque régime aligné a reçu chaque règle. La proposition n'en fait pas
  exception, le propriétaire l'a décidé : le compte de l'inapte, de
  l'ex-invalide et du fonctionnaire radié se liquide à l'âge de tous, leur
  dernière année prolongée jusque-là — l'invalidité, où seul un tiers cotise,
  sur un forfait, ou l'emploi de l'inapte qui travaillait encore (README).
- **Trimestres « réputés cotisés » de la carrière longue : deux cas sur sept.**
  Les six enveloppes de l'article D. 351-1-2 sont servies depuis le
  22 septembre 2026 — service national, incapacité temporaire, chômage
  indemnisé, maternité, invalidité, assurance vieillesse des parents au foyer —,
  chacune sous sa limite, et depuis le 19 octobre 2026 selon la rédaction en
  vigueur à la date d'effet : rien avant 2004, le chômage depuis novembre 2012,
  l'invalidité depuis avril 2014, l'AVPF depuis septembre 2023 (fiche
  `carriere_longue_reputes_cotises_autres`). Restent dehors le 6° du I,
  majoration de durée d'assurance du compte professionnel de prévention, que le
  modèle ne calcule pas, et la part du 7° qui vise les fonctionnaires affiliés à
  un régime spécial tout en remplissant les conditions de L. 381-1, qu'il ne
  distingue pas. Reste aussi une lecture qui manque : la rédaction propre aux
  artisans et aux commerçants que le VI de D. 634-1 pose depuis 2012. La
  condition de DÉBUT d'activité de l'article D. 351-1-3, elle, porte sur une
  « durée d'assurance » de cinq trimestres, et le modèle y compte depuis le
  20 octobre 2026 les périodes assimilées avec les trimestres cotisés, comme la
  Cnav depuis sa première circulaire (n° 2003-46, point 113 ; n° 2026-29,
  point 1.1.4) : il n'y comptait que les trimestres cotisés, et fermait la porte
  à qui avait fait son service national avant la fin de l'année de ses vingt
  ans. Depuis le 22 octobre 2026, il lit aussi la règle d'avant le 1er novembre
  2012 : qui était né au dernier trimestre devait réunir ses quatre trimestres
  dans l'année même de son anniversaire, et non avant la fin de cette année
  (fiche `carriere_longue`).
- **Le service civique et les volontariats.** Le modèle ne connaît ni
  l'engagement de service civique, ni le volontariat associatif, ni le
  volontariat international : la saisie n'en a pas de motif. Le volontariat
  international en entreprise ou en administration, comme le volontariat civil
  qui l'a précédé depuis 2000, est une période assimilée d'au moins six mois,
  un trimestre par quatre-vingt-dix jours, que valide le premier régime de base
  qui le suit (L. 122-15 du code du service national). Le service civique
  accompli en France affilie au régime général, l'indemnité y cotisant tout
  entière pour le volontaire : jusqu'en 2013, autant de trimestres que le
  contrat durait, l'État complétant ce qu'elle ne validait pas (D. 372-4) ;
  depuis, les trimestres qu'elle valide par la règle commune, son montant
  entrant au salaire annuel moyen (L. 120-26, circulaire Cnav n° 2017-30). Ni
  l'un ni l'autre n'est cotisé à la charge de l'assuré, ni n'ouvre de point
  Agirc-Arrco. Qui en a fait un le saisit comme une année sans activité, et le
  modèle lui retire de la durée d'assurance ; ou comme un emploi salarié, et il
  lui sert des points complémentaires et des trimestres cotisés que le droit ne
  lui donne pas (fiches `service_civique` et
  `volontariat_civil_et_international`).
- **Les majorations de durée des sapeurs-pompiers volontaires et des élus
  locaux.** Deux majorations de durée d'assurance ne sont pas servies. Celle du
  sapeur-pompier volontaire — un trimestre pour dix années d'engagement, deux
  pour vingt, trois pour vingt-cinq — vaut pour les pensions prenant effet
  depuis le 1er juillet 2026 (L. 173-1-5 et R. 173-4-6 du code de la sécurité
  sociale, décret n° 2026-18 du 20 janvier 2026, article 9) ; elle compte pour
  le taux et la durée d'assurance, ni cotisée ni réputée cotisée (circulaire
  Cnav n° 2026-22). Celle de l'élu exécutif local — un trimestre par mandat
  complet, trois au plus — vaut pour les pensions prenant effet à compter du
  1er janvier 2027 (L. 161-21-2 et R. 161-17-1, décret n° 2026-948 du
  12 octobre 2026, article 8) ; la circulaire qui dira si elle compte pour la
  carrière longue n'est pas parue. La saisie ne demande ni l'engagement ni les
  mandats : le modèle sous-estime la durée d'assurance, donc le taux et le
  prorata, de qui en a (fiches `majoration_duree_sapeurs_pompiers_volontaires`
  et `majoration_duree_elus_locaux`).
- **Le minimum garanti ne compte pas les périodes de parent au foyer ou
  d'aidant du fonctionnaire.** Depuis le 1er septembre 2023, le dernier alinéa
  de L. 17 du code des pensions les tient pour services effectifs, dans la
  limite de vingt-quatre trimestres (R. 31-1) ; le modèle, qui ne les distingue
  pas dans une carrière de fonctionnaire, sous-estime le minimum de qui en a
  (fiche `minimum_garanti`).
- **Le minimum garanti de la Banque de France n'est pas le sien.** Le modèle y
  sert le barème de l'État, quand le règlement a les siens : un tableau plus
  haut jusqu'en 2016 (article 71, II), et une référence à elle, un indice de sa
  grille, puis le SMIC net depuis le 1er septembre 2023 (fiche
  `minimum_garanti_banque_de_france`). À l'Opéra et à la Comédie-Française, il
  suit leurs décrets sans avoir trouvé un seul calcul de leurs caisses : le
  tableau de transition de l'État de 2008 à 2013, et le montant entier pour
  plafond des annuités d'avant, sont sa lecture (fiches
  `minimum_garanti_opera_de_paris` et `minimum_garanti_comedie_francaise`). À la
  RATP, il retrouve le montant que la Cour des comptes relève en 2017 ; avant
  juillet 2008, il suit l'ancien règlement, vu par un moteur de recherche (fiche
  `minimum_garanti_ratp`). Au militaire, il ne compte pas les bénéfices de
  campagne ni les services aériens, que la saisie ne demande pas.
- **La date d'effet suit l'anniversaire, et le jour se présume.** La pension
  prend effet le premier jour du mois qui suit celui où l'âge est atteint, ou
  le jour même pour qui est né un 1er (R. 351-37 ; L. 90 du code des
  pensions), et le modèle la date ainsi depuis le 28 septembre 2026 (fiche
  `date_effet_mois_suivant`) : la borne de la carrière longue des nés en
  décembre 1965, fixée à <!--chiffre:illustration()-->60<!--/--> ans et 8 mois pour que la pension prenne effet
  le 1er septembre 2026, y tombe désormais. Qui ne dit pas son jour — une
  adresse d'avant le calendrier, les cas types, la page Coût — est présumé né
  le <!--chiffre:valeur(data/reference/vocabulaire/valeurs.yaml:listes.presomptions.valeurs.jour_de_naissance.valeur)-->15<!--/-->, ce qui est juste vingt-neuf fois sur trente environ, et la
  population ne tire pas ce jour au sort (§ 5.6 de l'architecture). Un cas
  type né en janvier part donc au 1er février, et l'année de son départ compte
  un mois, que le pas annuel du moteur traite parfois comme une année : le
  traitement de référence de la fonction publique se lit sur la ligne de
  cette année-là, et une ligne d'un mois reçoit le minimum annuel de points de
  la RCO. Ces effets valaient déjà pour tout départ hors de janvier ;
  l'action 134 de la feuille de route les reprend. Un relevé qui
  s'arrête à l'année d'avant, lui, n'en souffre plus : le site lui ajoute les
  mois qui le séparent du départ (§ 5, « Les carrières réelles »).
- **La durée requise d'un droit ouvert avant soixante ans : servie, sauf au
  civil non classé.** Le XXIV, B de l'article 10 de la loi du 14 avril 2023 pour
  l'État, et le II, B de l'article 13 du décret n° 2023-435 pour la CNRACL et le
  FSPOEIE, donnent aux catégories actives leur propre calendrier de durée —
  <!--chiffre:cellule(data/reference/legislation/categorie_active.csv:duree_requise_trimestres?classement=active&generation=1967)-->169<!--/--> trimestres des nés de septembre 1966 à 1967, <!--chiffre:cellule(data/reference/legislation/categorie_active.csv:duree_requise_trimestres?classement=active&generation=1971)-->172<!--/--> dès 1971, les
  mêmes marches cinq ans plus tard pour la super-active —, et
  `categorie_active.csv` le porte. Pour l'emploi classé né avant ces marches, et
  pour le militaire qui pouvait liquider avant le 1er septembre 2023, la durée
  n'est pas celle de sa génération mais celle de la génération qui a soixante
  ans l'année où son droit s'ouvre (L. 13, III, du code des pensions, version de
  2014) : `duree_requise_avant_soixante_ans.csv` la porte, et le super-actif né
  en 1965 se voit opposer <!--chiffre:cellule(data/reference/legislation/duree_requise_avant_soixante_ans.csv:trimestres?regle=l13_iii&annee_ouverture=2017)-->166<!--/--> trimestres, comme le publie la Cour des comptes.
  Le militaire qui peut liquider depuis relève du C du même XXIV : <!--chiffre:cellule(data/reference/legislation/duree_requise_avant_soixante_ans.csv:trimestres?regle=xxiv_c&annee_ouverture=2023.667)-->169<!--/-->
  trimestres, puis un de plus au 1er janvier 2025 et au 1er janvier 2027. Le
  parent de trois enfants qui avait quinze ans de services avant 2012 part à
  tout âge depuis le 8 octobre 2026 (fiche
  `depart_anticipe_parents_trois_enfants`), à la durée de l'année de ses
  conditions s'il garde l'ancien calcul, à celle de la génération qui a
  soixante ans l'année de ses soixante ans sinon ; le parent d'un enfant
  invalide, depuis le 4 décembre 2026, sans la limite de 2012, à la
  durée de la génération qui a soixante ans l'année de ses conditions ; mais
  le modèle présume de la mère seule l'interruption d'activité qu'il exige
  pour chaque enfant, et n'en sert rien au père ni au militaire. Reste dehors le fonctionnaire CIVIL
  non classé et handicapé qui liquide avant soixante ans : le modèle sert son
  départ depuis le 5 octobre 2026, mais sur la durée de sa génération.
- **Ce qui compte en services dans les régimes spéciaux.** La pension des
  dix-huit régimes spéciaux du catalogue se proratise, comme celle de la
  fonction publique, sur des services et non sur une durée d'assurance ; mais
  ce que chacun retient comme service tient à son propre règlement. Ceux de la
  SNCF, de la RATP et des industries électriques et gazières n'ont été lus que
  pour la durée qui ouvre la pension : les congés de maladie, de maternité et
  d'accident du travail y comptent, et le modèle n'y met pas encore le congé
  parental. La règle tirée des articles L. 5 et L. 9 du code des pensions —
  le chômage n'ouvre aucun service, les congés de maladie et de maternité en
  ouvrent, le congé parental dans la limite de trois ans par enfant — ne
  s'applique donc qu'à la famille `fonction_publique`. Partout ailleurs, une
  interruption qui valide des trimestres continue d'entrer au prorata, ce qui
  surestime la pension d'un agent de régime spécial à carrière hachée. Son
  chômage devrait aller au régime général, s'il en a relevé avant, comme celui
  des agents publics et de la SEITA (fiche `chomage_apres_un_regime_special`),
  sauf dans les régimes qui le valident, dont les IEG depuis décembre 2020.
  Dans la fonction publique elle-même, la maladie et la maternité d'après le
  départ, quand l'agent n'a pas repris d'emploi, comptent encore en services.
- **L'année où une période sans emploi commence ou finit.** Elle va entière à ce qui en a
  le plus de mois. L'agent public ou d'un régime spécial que le chômage ou un congé arrête
  en cours d'année y gagne ou y perd jusqu'à six mois de services dans sa pension. L'année
  d'un changement d'emploi, elle, se partage au mois, sauf sur un relevé saisi, qui n'a
  qu'un régime par année.
- **Montée en charge propre aux régimes spéciaux.** La décote créée par la
  réforme de 2008 y monte en charge comme celle de la fonction publique, mais
  selon un calendrier qui lui est propre, régime par régime. Le modèle applique
  d'emblée le coefficient plein à partir de la date d'entrée en vigueur portée
  par chaque fiche.
- **Naissance des enfants.** Le formulaire la demande à qui veut la dire, à
  l'année ou au mois, dans l'ordre des enfants ; celle qu'il ne dit pas est
  présumée aux trente ans de la mère, l'âge moyen des mères à l'accouchement
  (la présomption `naissance_des_enfants`, que la chronologie pose et que le
  moteur lit, enfant par enfant). La présomption place l'enfant avant ou après
  ce qui change ses droits : la bascule des quatre aux deux trimestres de la
  fonction publique tombe ainsi sur les générations nées à partir de 1974,
  quand chaque naissance déclarée la place à sa date. Le modèle ne peut pas
  non plus savoir si les
  parents ont attribué au père les quatre trimestres d'éducation ouverts en
  2010, deux au plus depuis le 16 avril 2023, la mère gardant les deux autres
  (loi n° 2023-270, article 13), ni si un père fonctionnaire a interrompu son
  activité les deux mois qu'exige la bonification depuis 2003 : dans les deux
  cas le modèle retient
  l'attribution par défaut, celle de la mère. Une naissance déclarée fait aussi
  l'enfant à charge de la complémentaire : à qui part avec un enfant de moins de
  dix-huit ans, l'Arrco depuis 1999, l'Agirc depuis 2012 et l'Agirc-Arrco
  servent cinq pour cent par enfant au lieu de la majoration pour enfants nés ou
  élevés quand c'est plus — en plus de celle des points de l'Arrco d'avant 1999,
  à qui part avant 2012 —, jusqu'à ses dix-huit ans (fiche
  `majoration_enfants_a_charge_agirc_arrco`) ; l'enfant de dix-huit à vingt-cinq
  ans qui étudie, est apprenti ou cherche un emploi, et l'enfant invalide, n'y
  sont pas à charge.
- **Les trimestres des enfants dans les régimes spéciaux.** La SNCF, la RATP,
  les IEG, la CRPCEN, la Banque de France et la Comédie-Française ont leur
  fiche, lue article par article (`enfants_sncf`, `enfants_ratp`,
  `enfants_ieg`, `enfants_crpcen`, `enfants_banque_de_france`,
  `enfants_comedie_francaise`). À la
  SNCF, deux trimestres de durée par enfant né après le recrutement, aucun aux
  services, et rien avant le 1er juillet 2008 ; à la RATP et aux IEG, une
  année de services par enfant né avant le 1er juillet 2008 — deux pour le
  second d'une fratrie de deux aux IEG —, puis deux trimestres de durée pour
  le premier enfant de la fratrie et quatre pour chacun des suivants ; à la
  CRPCEN, quatre trimestres au taux par enfant né avant le 1er juillet 2006,
  puis deux et quatre trimestres de durée pour l'enfant né pendant
  l'affiliation ; à la Banque de France et à la Comédie-Française, une année de
  services par enfant né avant le 1er avril 2007 et le 1er juillet 2008, puis
  deux trimestres de durée. Les autres régimes spéciaux suivent encore le calendrier de
  la fonction publique — un an par enfant né avant 2004, deux trimestres
  ensuite —, que le COR dément pour les mines et les marins, à qui il n'en
  connaît aucun (séance du 19 octobre 2023, document n° 2). Les congés pris
  pour élever un enfant, que ces régimes comptent comme services, ne sont pas
  portés : la carrière ne les dit pas.
- **Majorations pour enfants des non-salariés agricoles.** La majoration d'un
  dixième des parents de trois enfants est servie depuis le 1er juillet 1974
  (décret n° 55-753, article 37, puis D. 732-38 du code rural, puis L. 351-12
  depuis 2026) ; aucune période ne la déclarait avant le 5 octobre 2026. Les
  trimestres d'enfants le sont depuis le 27 décembre 2026, à la même date : ils
  comptent pour le taux plein, et chacun donne le quart des points de la
  dernière année (D. 732-74) ; pour les pensions prises depuis 2026, ils vont au
  revenu moyen des années depuis 2016, ou au forfait et aux points de qui a
  cessé avant. Ils n'augmentent pas la retraite forfaitaire d'avant 2026,
  qui suit les années d'activité (R. 732-61, R. 732-63) : aucune source ne le
  dit en toutes lettres. Reste dehors la révision, depuis 2026, de la pension
  majorée de référence des pensions prises avant, que D. 732-110 proratise
  désormais avec ces trimestres.
- **Le plafond de la majoration pour enfants des fonctionnaires.** Depuis le
  8 octobre 2026, la pension majorée du code des pensions est bornée au
  traitement qui l'a liquidée (L. 18, V, et les décrets de la CNRACL et du
  FSPOEIE ; fiche `majoration_enfants_plafond_fonction_publique`) : sans
  surcote, le plafond mord à sept enfants au pourcentage que les bonifications
  portent à son maximum, à huit au pourcentage ordinaire. Depuis la décision
  du Conseil d'État du 29 décembre 2020, la surcote reste hors du plafond, et
  le modèle la sert au-delà aux trois régimes, comme la CNRACL ; le service
  des retraites de l'État écrit « sauf en cas d'application d'une surcote »,
  ce qui ne diffère que pour la pension que le plafond borne déjà sans elle.
  Restent trois écarts : le modèle ne retire que la majoration, quand le
  texte réduit pension et majoration « à due proportion » — la pension servie
  est la même, la part de la majoration plus faible — ; il date l'exception de
  la décision, quand le Conseil d'État date la différence de traitement de la
  loi du 9 novembre 2010 ; et la rédaction d'avant 1964, qu'aucun index ne
  porte, n'est pas lue : la pension de ce temps-là n'est pas bornée.
- **Le même plafond dans les régimes spéciaux.** Depuis le 27 décembre 2026, la
  pension majorée pour enfants ne passe pas non plus le salaire qui l'a
  liquidée à la SNCF, à la RATP, dans les industries électriques et gazières, à
  la SEITA, à l'Opéra, à la Comédie-Française, à la Banque de France, chez les
  députés (fiche `majoration_enfants_plafond_regimes_speciaux`) et chez les
  clercs de notaire (fiche `majoration_enfants_plafond_crpcen`). La surcote
  compte dans la pension qu'on compare au salaire, à la lettre de ces règlements
  et comme la caisse des électriciens et gaziers la compte ; la décision du
  Conseil d'État qui l'en sort ne porte que sur le code des pensions. Cette
  caisse et celle de la SNCF réduisent la pension et la majoration en
  proportion ; le modèle ne réduit que la majoration, et le total est le même,
  tant que la surcote ne porte pas seule la pension au-delà du salaire.
  Aux IEG, la surcote seule s'arrête aussi au salaire, à tout agent, comme la
  caisse l'écrit (fiche `surcote_regimes_speciaux`) ; ailleurs, aucun texte lu ne
  l'arrête, et le modèle sert entière la pension que vingt-sept trimestres de
  surcote portent au-delà. L'article 97 du décret n° 90-1215, lui, nomme les
  majorations des clercs qu'il borne, sans la surcote ; leur caisse la compte
  dans le montant qu'elle arrête au salaire, et le modèle la suit depuis le
  28 décembre 2026. Restent sans plafond les agents de la
  SNCF et de la RATP partis avant juillet 2008, dont le règlement d'alors n'est
  pas lu, et la pension sans enfant des
  clercs, que le même article paraît borner. Le modèle ne sait pas la catégorie
  de l'agent de la SEITA, dont la pension se calcule sur une part du traitement,
  plus forte pour les ouvriers que pour les cadres : il compte chacun comme un
  ouvrier.
- **Le jour où la majoration pour enfants commence.** Depuis le 27 décembre
  2026, la pension du fonctionnaire, du militaire, de l'ouvrier de l'État, de
  l'agent de la Banque de France, de la SEITA, de l'Opéra, de la
  Comédie-Française, de la chambre de commerce de Paris, de la caisse des mines
  ou des chemins de fer secondaires, du clerc de notaire, du député et du membre
  du CESE n'est majorée qu'aux seize ans du troisième enfant, puis de chaque
  enfant de plus, même quand elle est déjà servie — au premier jour du mois
  suivant pour le clerc de notaire ; celle des électriciens et gaziers partis
  depuis juillet 2008, au mois qui suit ses neuf ans (fiche
  `majoration_enfants_debut`). Le modèle servait tout dès le départ : le
  militaire parti jeune recevait la majoration des années trop tôt. La
  majoration qui commence retire autant au minimum contributif que le plafond
  des pensions réduit, sauf à qui a pris ses pensions à des dates différentes ;
  elle fait réviser de même ce que le régime agricole garantit à l'exploitant.
  Restent servies dès le départ celles de la SNCF et de la RATP, que leurs
  règlements font attendre aussi, et celles des marins et des sénateurs, dont
  aucun texte lu ne dit le jour. La réversion compte la majoration entière, même
  quand le parent meurt avant que l'enfant ait l'âge.
- **Le plafond du minimum contributif.** Depuis le 27 décembre 2026, le total des
  pensions que ce plafond borne (L. 173-2) les compte avec leur minimum garanti et
  leur majoration pour enfants, sans leur surcote (fiche `minimum_contributif`).
  Le modèle y laisse la surcote des parents et celle qu'un régime spécial donne
  avant l'âge légal, que R. 173-7 n'écarte pas à la lettre, et les cinq pour cent
  par année qu'un clerc de notaire gagne après soixante-cinq ans, qu'il écarterait en
  partie : ce que la Cnav en fait n'est pas lu. À qui a trois enfants, il retire du
  minimum ce qui amène le total au plafond, majoration comprise ; la caisse dont la
  Cour de cassation a validé le calcul en retirait un peu moins, neuf dixièmes du
  dépassement.
- **Le minimum de pension des IEG.** Depuis juillet 2008, la CNIEG porte à un
  minimum — huit cents, neuf cents ou mille euros de 2008, selon quinze, trente
  ou trente-cinq ans de services, revalorisés depuis — la pension de l'agent et
  celle de son survivant, tant que leurs ressources de l'année d'avant ne
  passent pas un plafond ; sous le même plafond, le survivant reçoit en plus
  quatre pour cent de la pension de l'agent (annexe 3 au statut national,
  articles 19, II, et 23). Le modèle le fait depuis le 31 décembre 2026, et le
  revoit chaque 1er janvier (fiche `minimum_pension_ieg`). Il compte les
  salaires, les pensions et ce que la saisie déclare du conjoint ; ni les
  revenus du patrimoine, ni les allocations de chômage ou d'invalidité de
  l'année d'avant, que la caisse compte.
- **Le salaire minimal des pensions des IEG.** L'autre garantie du même article
  (I et IV) est au modèle depuis le même jour : à taux plein, ou à l'âge qui
  efface la décote, la pension se calcule sur un salaire au moins égal à celui
  d'un niveau des grilles de la branche, à l'ancienneté de l'agent ; la réversion
  l'a sans condition depuis 2017 (fiche `assiette_minimale_ieg`). Le modèle
  suppose à tous la plus basse majoration de résidence, vingt-quatre pour cent,
  quand Paris en a vingt-cinq. Il ne connaît pas le salaire de base de la branche
  avant février 2005 : une pension prise plus tôt n'a la garantie qu'au
  1er juillet 2008, quand les directions d'EDF et de GDF en servaient déjà une.
  Il ne borne pas le total des pensions, le décret qui en fixerait le montant
  n'ayant jamais paru. Et il ne demande ni le conjoint invalide, ni l'inaptitude,
  ni la longue maladie, ni l'accident du travail, qui donnent cette garantie sans
  le taux plein.
- **Un ménage, un patrimoine, des ressources.** Le minimum vieillesse est servi
  sous le barème d'une personne seule, ou sous celui du couple quand la saisie
  déclare un conjoint — le plafond du couple sur les ressources des deux, la
  moitié de ce qui manque à chacun quand le conjoint a lui aussi soixante-cinq
  ans, tout ce qui manque sinon, au plus le montant d'une personne seule
  (fiche `minimum_vieillesse`). Les ressources de l'assuré ne sont que ses
  pensions, sans revenu d'activité ni patrimoine ; celles du conjoint sont
  celles qu'il déclare, comptées entières, sans l'abattement de ses revenus
  d'activité, et aucune s'il n'en déclare pas (présomption
  `ressources_du_conjoint`) ; le conjoint inapte, ex-invalide ou allocataire de
  l'allocation supplémentaire d'invalidité n'y est pas distingué. Et il est
  servi à tous, alors que la DREES estime le non-recours à la moitié des ayants
  droit. C'est pourquoi il apparaît toujours comme une ligne séparée de la
  cascade, et pourquoi un paramètre le retire d'un seul geste. La majoration
  pour conjoint à charge des pensions du régime général prenant effet avant
  2011 est servie au conjoint que la saisie déclare avec ses ressources, lues
  comme ses pensions, qui s'en retranchent, dès qu'il a soixante-cinq ans
  avant 2011, nominale ensuite (fiche `majoration_conjoint_a_charge`) ; sans
  ressources dites, elle ne l'est pas, ni au conjoint inapte dès soixante ans,
  ni dans les régimes alignés.
- **Les prestations de la Cnav qui ne sont pas la pension de l'assuré.**
  L'allocation veuvage, servie sous conditions de ressources au conjoint
  survivant trop jeune pour la réversion (L. 356-1) ; la pension d'orphelin,
  créée par la loi du 14 avril 2023 pour les décès depuis le 1er septembre
  2023 (L. 358-3) ; la rente des retraites ouvrières et paysannes, qui
  s'ajoute à la pension de qui a cotisé à ce régime d'avant 1930. La
  circulaire de revalorisation de la Cnav les publie chaque année avec les
  minima ; le modèle n'en sert aucune.
