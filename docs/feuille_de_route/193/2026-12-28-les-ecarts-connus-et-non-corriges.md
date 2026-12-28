# Les écarts connus et non corrigés du droit en vigueur (action 193, 28 décembre 2026)

La recherche de nouveaux cas rares est en pause depuis le 28 décembre 2026. Cette liste garde ce que les corrections de décembre ont
trouvé sans le corriger. Les montants sont en euros bruts par an ; « non mesuré » veut dire que personne n'a calculé l'écart. La dernière
colonne nomme la note de ce dossier, ou la fiche, où le défaut est décrit ; les textes déjà lus sont à la fin.

**Libéraux et avocats**

| Qui | Ce que le modèle fait de faux | Ordre de grandeur | Où reprendre |
|---|---|---|---|
| Auxiliaires médicaux nés avant 1956, ou partis de juin 1987 à octobre 2015 | la durée complète efface la réduction de leur complémentaire, qui tient à l'âge | 5 544 € servis pour 4 819 dus, à 62 ans en 2017 | fiche `carpimko_ages_2015` |
| Inaptes, anciens combattants et déportés : auxiliaires médicaux, Cipav, vétérinaires, experts-comptables, pharmaciens, notaires, et les autres sections avant leurs statuts récents | leur complémentaire est réduite | de 15 à 25 % de la complémentaire | « La minoration des médecins » |
| Libéraux partis avant 2004, inaptes ou anciens combattants | leur retraite de base est réduite | jusqu'à 25 % | la même |
| Libéraux invalides, hors médecins | leur complémentaire ne compte pas leurs points gratuits | non mesuré | « Les points des libéraux invalides » |
| Avocats et libéraux handicapés à 50 % ; aidants ; parents de trois enfants nés de juillet 1951 à 1955 | ni départ avant l'âge légal, ni taux plein à 65 ans ; de même les clercs handicapés | avocat handicapé, à 62 ans : 9 831 € au lieu de 11 142 | « Sans réduction : avocats et libéraux depuis 2004 » |
| Avocats depuis 2004 | les périodes validées (guerre, service national, invalidité) manquent ; à la complémentaire, les points gratuits d'avant 1979 | non mesuré | « Les avocats partis avant 2004 » |
| Libéraux | la retraite de base commence au mois, et non au trimestre civil | deux mois de pension au plus, une fois | action 192, étape 3 |
| Veuves et veufs de libéraux | aucune réversion : à la base avant 2004, aux médecins avant 1981, aux dentistes avant octobre 2007, aux agents d'assurance avant juillet 2011 ; à la complémentaire des autres sections, à toute date | médecin mort avant 1981 : 5 280 € pour 9 600 de complémentaire ; le reste non mesuré | action 130 |

**Fonctionnaires et régimes spéciaux**

| Qui | Ce que le modèle fait de faux | Ordre de grandeur | Où reprendre |
|---|---|---|---|
| Infirmières, policiers, surveillants et militaires qui ont eu un congé de maternité ou de maladie, et quittent l'emploi classé ou l'armée près du seuil | ce congé ne compte pas dans les dix-sept ans de services du départ anticipé, ni dans les quinze, dix-sept ou vingt-sept ans du militaire | infirmière née en 1975, une année de maternité : 64 ans et 28 720 € au lieu de 59 ans et 38 294 ; militaire né en 1980, une année de maladie : 12 647 € au lieu de 16 261 | `carriere.js`, `dureeDeService`, après la page de la CNRACL sur les services actifs |
| Fonctionnaires et agents des régimes spéciaux partis le jour d'une revalorisation | la hausse de ce jour s'ajoute à la pension | la hausse du jour, 5,3 % en janvier 2024 ; au minimum garanti, 16 743 € au lieu de 15 900 | « La revalorisation du jour du départ » |
| Départs un 1er janvier, régimes au dernier salaire | le modèle lit le salaire de l'année qui commence | 0,6 % : 38 945 € au lieu de 38 716 aux IEG | `liquider.js`, `salaireDeReference` |
| Personnel de la caisse des mines | la majoration pour enfants, le départ des parents de trois enfants et le salaire du départ différé ne suivent pas le code des pensions | quatre enfants : 36 253 € au lieu de 37 901 | « Les services des théâtres et des mines » |
| Parents de trois enfants, SNCF et RATP | la majoration commence au départ, et non aux seize ans du troisième | non mesuré | « Le jour où la majoration pour enfants commence » |
| Navigants | leur retraite suit la hausse générale, et non la leur | non mesuré | « La revalorisation du jour du départ » |
| Ministres des cultes, pensions de 1979 à 1997 | de même | 3 380 € au lieu de 3 575 en 1997 | la même |
| Militaires qui avaient cotisé au privé avant l'armée, et y retournent après leur pension | l'emploi d'après n'augmente pas leur pension du régime général | 424 € au lieu d'environ 4 500 sur un cas | fiche `droits_apres_la_premiere_pension` |
| Militaires radiés pour infirmité, puis employés d'une commune | leur pension ne suit pas la règle de l'armée, qui l'ouvre à tout âge et garantit la moitié du traitement | environ 6 000 € sur un cas | « Le militaire pensionné devenu fonctionnaire » |
| Invalides de la SNCF, de la RATP, de la Banque de France, de l'Opéra et de la Comédie-Française | leur pension attend l'âge et subit la décote | agent de la SNCF né en 1968 : 11 455 € au lieu de 13 417 | « Le handicap et l'invalidité des théâtres » |
| Agents de la SNCF embauchés avant 2020, invalides depuis, avec une petite pension du régime général | ils reçoivent un minimum auquel ils n'ont pas droit | 5 340 € de trop | `invalidite.js`, `regimeDeLaPensionDInvalidite` |
| Agents handicapés de la SNCF, de la RATP, des IEG et de la Banque de France | pas de départ anticipé | non mesuré | « Le handicap et l'invalidité des théâtres » |
| Fonctionnaires handicapés, ou parents d'un enfant invalide, au minimum garanti | le minimum attend l'âge ou la durée ordinaires | non mesuré | « Le minimum garanti des théâtres » |
| Ouvriers de l'État devenus fonctionnaires ; anciens égoutiers depuis septembre 2023 | à vérifier à la CNRACL : le sort des travaux insalubres, et l'âge où la décote de l'égoutier s'annule ; sa bonification manque | non mesuré | « Le policier parti tôt a l'âge anticipé » |
| Navigants partis de 1995 à 2011 | la valeur annuelle du fonds et l'indice de la caisse manquent | non mesuré | « Les années sans vol des navigants » |
| Fonctionnaires civils retraités, puis titularisés de nouveau ; radiés pour invalidité, puis repris | la première pension n'est pas refaite à la fin du second emploi (L. 77) ; la saisie refuse le second cas | non mesuré, rare | fiche `interpenetration_fonction_publique` |
| Agents partis sans la durée minimale, revenus à l'État après leur retraite | leurs anciennes années sont payées deux fois | 7 565 € sur un cas, rare | fiche `droits_apres_la_premiere_pension` |

**Autres régimes et régime général**

| Qui | Ce que le modèle fait de faux | Ordre de grandeur | Où reprendre |
|---|---|---|---|
| Retraités de 2027 et après qui travaillent entre l'âge légal et 67 ans | leur pension est servie entière, quand le décret n° 2026-1017 en retire la moitié de ce qu'ils gagnent au-delà de 7 000 € par an | 8 500 € pour un salaire de 24 000, par la seule règle | fiche `cumul_emploi_retraite_et_retraite_progressive` |
| Exploitants agricoles partis de 2015 à octobre 2021 | le complément n'est pas relevé à 85 % du SMIC net | environ 1 890 € de moins | fiche `complement_differentiel_rco` |
| Buralistes, agents d'assurance, artistes-auteurs | la complémentaire déjà servie suit les prix, et non la valeur du point | non mesuré | « La pension servie des médecins et des sages-femmes » |
| Carrières longues | plus de quatre trimestres réputés cotisés par an | né en janvier 1960 : départ ouvert avec 164 trimestres pour 167 | `regimes.js`, `cotisesReputes` |
| Salariés de 1945 et 1946, départs de 1955 à 1982 | ces deux salaires sont revalorisés une fois de trop | de 5 à 22 % sur ces deux années | fiche `sam_annees_d_avant_1947` |
| Retraités qui touchent leurs pensions à des dates différentes | le minimum contributif n'est pas recalculé à la seconde ; après 2026, la projection ne l'ajoute pas | non mesuré | « Le plafond du minimum contributif » |
| Salariés devenus artisans ou commerçants, nés avant 1953 | une seule pension depuis 2018, quand la règle en garde deux | 13 et 161 € sur deux cas | fiche `liquidation_unique_regimes_alignes` |
| Veuves et veufs d'artisans morts avant 2013 | la réversion de la complémentaire n'est pas servie | 60 % des points du défunt | « La décote de la complémentaire des artisans » |
| Artisans partis de juillet 1984 à mai 2009, commerçants de 2004 à mai 2009, avant le taux plein et sans leur durée | la table des trimestres manquants de la complémentaire est supposée être celle de 2009 | non mesuré, nul si les taux n'ont pas changé ; 22 % de baisse au plus pour l'artisan | fiches `abattement_rci` et `abattement_nrco` |
| Artisans et commerçants inaptes, points de base d'avant 1973 | ces points sont réduits depuis juillet 1984 ; la circulaire Cancava n° 2004/15 (1.1) exempte l'inapte, le décret n° 73-937 (article 3) ne le dit pas | jusqu'à 50 % de ces points à 60 ans | « La décote de la complémentaire des artisans » |
| Mayotte, Saint-Pierre-et-Miquelon | deux baisses de pension que rien n'explique | 2 270 € à 60 ans et 2 061 à 62 ; 3 % par an de 1992 à 1998 | à comprendre d'abord |

**À trancher par le propriétaire**, sans urgence : la surcote des parents entre-t-elle dans le plafond du minimum contributif (la Cnav ne le
dit nulle part) ; la règle des quarante ans vaut-elle pour tout le personnel de l'Opéra ; la pension avec surcote d'un clerc sans enfant
peut-elle dépasser son salaire.

**Textes déjà lus**, à reprendre tels quels (index LEGI et JORF) :

- auxiliaires médicaux : arrêté du 10 novembre 2006 (JORFARTI000001524620) ; réponse à la question n° 17545, Journal officiel du 29 octobre
  2013, page 11243 : avant 65 ans, 4 % par année d'anticipation et 0,25 % par trimestre manquant ; l'inapte et l'ancien combattant à
  60 ans sans abattement ;
- Cipav : statuts, article 3.13, depuis 2007 (JORFARTI000043302736, 000044554134, 000048880676) ; réponse n° 31232 du 18 mai 2004 ;
- pharmaciens : JORFARTI000020694605, 000024270214, 000048880592, 000054436087 ;
- vétérinaires : JORFARTI000023448554, 000031549970, 000044220745, 000054436031 ;
- experts-comptables : JORFARTI000018197778, 000037363871, 000038689131 ;
- notaires : JORFARTI000028387445, 000034975971, 000048679350, 000054435995 ;
- base des libéraux avant 2004 : L. 643-2, L. 643-3, D. 643-1, R. 643-6, R. 643-7 et R. 643-9 dans leur rédaction de 1985 ; décret
  n° 49-456, articles 2 et 5 ;
- handicapés : L. 643-3, III, et D. 643-12 ; L. 723-10-1, III, et D. 723-8 ; L. 653-2, III, et D. 653-5 ; 65 ans : R. 643-7, R. 723-38 et
  R. 653-2 ;
- avocats : périodes validées, R. 723-40 puis R. 653-4 ; points gratuits de 1979, règlement, articles 15 à 17 (LEGIARTI000006772066) ;
- points des invalides : décrets n° 50-1318, article 2 *bis* ; n° 53-506, article 4 ; n° 67-1169, article 3 *bis* ; n° 79-262, article 4 ;
  n° 79-265, article 4 ; n° 84-143, article 2-2 ; n° 2003-1273, articles 2-2 et 2-3, dans leur rédaction du 1er juillet 2026 ;
- réversion des artisans d'avant 2013 : circulaire Cancava n° 1691 du 22 janvier 1979 (partie B : 60 %, sans abattement si l'assuré n'avait
  pas liquidé) ; arrêtés JORFARTI000017871580, 000020676129 et 000021059798 ; circulaire RSI n° 2009/035 ;
- jour d'une revalorisation : L. 161-23-1 ; instruction DSS 2023/189 du 28 novembre 2023 ; page de la CNRACL « Revalorisation des pensions,
  accessoires et minimas sociaux » ; R. 31-1 du code des pensions, du 1er janvier 2004 au 31 décembre 2008.

**Textes à lire**, quand la recherche reprendra :

- circulaires de la Cnav, dont le site répond de nouveau depuis le 28 décembre (`https://legislation.lassuranceretraite.fr/Pdf/`) :
  service national, n° 2017/1 (fiche 3.16), 2018/21 et 2022/25 ; n° 2015/34, 2018/4, 2020/18 et 2020/25 ; chômage non indemnisé,
  n° 39-80 du 10 avril 1980 et celle de 2011 ; n° 2006/51, point 9 ; n° 2026/18, point 4, sur la majoration de l'invalide qui part à
  l'âge légal ;
- réversion des artisans d'avant 2013, plafond de ressources : à la base de la Cnav,
  `listes_baremes/rci_plafond_ressource_retraite_reversion_artisan_avant_2013.pdf` ;
- table des trimestres manquants d'avant juin 2009 : arrêté du 30 novembre 1984 (JORFTEXT000000862877), au fac-similé du Journal officiel
  du 2 décembre 1984, pour les artisans ; Bulletin officiel n° 2005-1, annonce 44, pour les commerçants ;
- guide juridique de la CNRACL, fermé du 25 au 27 décembre : services actifs, services militaires, travaux insalubres de l'ouvrier de
  l'État, décote de l'ancien égoutier depuis septembre 2023 ;
- règles de 2027 de l'Agirc-Arrco, annoncées pour le début de l'année.
