# Les régimes de retraite français, tous — et ce que le dépôt en calcule

**L'inventaire, [`data/reference/regimes/inventaire.yaml`](../data/reference/regimes/inventaire.yaml),
se fabrique depuis les fichiers de régimes** — un par régime, calculé ou non,
dont le bloc `inventaire` porte la ligne — par
`python scripts/construire_inventaire.py`. Ce document en est la lecture
commentée — ses tableaux et sa phrase de compte sont produits par
`python scripts/construire_regimes_md.py`, et un test refuse qu'ils
vieillissent ; la page **Données** du site l'affiche telle qu'elle est, et
`tests/test_donnees.py` le tient aligné sur le catalogue : une fiche de régime
sans ligne d'inventaire, ou une ligne qui prétend calculer ce qu'aucune fiche
ne calcule, fait échouer les tests.

Pourquoi ce fichier existe : `docs/limites.md` disait que la liste des régimes
manquants « n'est pas dérivée d'un fichier, et c'est une limite en soi — un
régime peut manquer à la liste des manquants ». L'objectif du dépôt est un
simulateur juste pour tout le monde, quel que soit l'âge : il faut d'abord
savoir de quels régimes on parle, puis, pour chacun, quelles règles il a
appliquées à travers son histoire. Ce document fait la première moitié ; la
seconde est l'étape suivante, esquissée en fin de page.

<!-- compte:debut -->
L'inventaire compte **140 lignes** : 30 régimes modélisés,
60 calculés mais incomplets, 2 prestations servies à côté de la pension, 3 affiliations portées par un statut,
37 hors champ — 8 à modéliser.
<!-- compte:fin -->

| Couverture | Ce que cela veut dire |
|---|---|
| ✅ modélisé | une fiche du catalogue, sur toute l'histoire connue du régime |
| ◐ partiel | une fiche calculée, mais un étage, un barème, une période ou une règle manque — la colonne dit lequel |
| ✚ à modéliser | aucune fiche ; la colonne dit ce qui bloque |
| ↪ portée par un statut | pas un régime mais une affiliation (l'élu local, le micro-social), routée par un statut du catalogue ; la colonne dit ce que le statut ne lit pas |
| ⊘ hors champ | ne sera pas modélisé ; la colonne dit pourquoi |

**D'où vient la liste.** Elle est ancrée sur les textes qui énumèrent les
régimes, lus dans l'index LEGI du dépôt : l'article `R. 711-1` du code de la
sécurité sociale (les régimes spéciaux, dans sa rédaction du 1<sup>er</sup>
septembre 2023), `D. 643-1` (les sections des professions libérales),
`L. 921-1` et `L. 921-4` (les complémentaires obligatoires), et le programme
195 des lois de finances, « Régimes de retraite des mines, de la SEITA et
divers », qui nomme les régimes fermés que l'État finance. Chaque ligne du
fichier cite son texte fondateur et, quand l'index le porte, son identifiant
DILA ; les textes d'avant 1947 et les règlements hors Journal officiel n'en
ont pas, voir « Ce que JORF et LEGI ne contiennent pas » dans
[`limites.md`](limites.md).

**Deux décisions, prises et non déduites.** Les régimes d'outre-mer — Mayotte,
Saint-Pierre-et-Miquelon, Polynésie française, Nouvelle-Calédonie,
Wallis-et-Futuna — et ceux des assemblées — députés, sénateurs, personnels des
assemblées, membres du CESE — sont marqués « à modéliser », non « hors champ »,
même là où leurs textes échappent au Journal officiel. Restent hors champ les
régimes antérieurs à 1930 sans assuré vivant, les adhésions facultatives, les
prestations sans cotisation, les régimes éteints dont les droits ont été
repris par un autre, et les caisses de retraite supplémentaire, d'une
entreprise ou d'un métier — sauf celle que la loi elle-même impose, `kerialis`,
qui est du droit applicable, et à modéliser.


<!-- tableaux:debut -->
## Salariés du privé — régimes de base

| Régime | Famille | Période | Couverture | Statuts | Ce qui manque, ou pourquoi |
|---|---|---|---|---|---|
| Caisse nationale des retraites pour la vieillesse (CNRV) | base, privé | 1850-1949 | ⊘ hors champ | — | Une caisse de capitalisation à adhésion facultative, antérieure à 1930 pour l'essentiel de son activité : ses rentes s'achetaient par versements et ne relèvent pas des comptes notionnels, et les régimes obligatoires qui y constituaient des rentes — les régimes d'agents publics que la loi du 30 mars 1944 et les textes de 1942 et 1944 nomment — relèvent des successeurs que l'inventaire décrit (Ircantec, après l'IPACTE et l'IGRANTE, et fonction publique). |
| Retraites ouvrières et paysannes | base, privé | 1911-1930 | ⊘ hors champ | — | Régime en capitalisation, antérieur à 1930, l'année où le modèle commence : aucun assuré vivant n'y a cotisé, et le texte n'est pas dans le dump de la DILA, qui commence en 1947. |
| Assurances sociales (assurance vieillesse) (`assurances_sociales`) | base, privé | 1930-1945 | ✅ modélisé | `salarie_prive_non_cadre`, `agent_cci_paris`, `salarie_prive_cadre`, `salarie_agricole`, `salarie_prive_cadre_entreprise_recente`, `salarie_prive_non_cadre_entreprise_recente`, `salarie_prive_non_cadre_generalise_en_1973`, `salarie_regime_professionnel_integre` |  |
| Régime local d'assurance invalidité-vieillesse d'Alsace-Moselle | base, privé | depuis 1919, fermé en 1946 | ⊘ hors champ | — | Législation allemande de 1889 et 1911 maintenue après 1918, mise en extinction au 1er juillet 1946 (ordonnance n° 45-2250). Le code de la sécurité sociale en garde les règles (L. 357-1 à L. 357-21, D. 357-1 à D. 357-22) : « seuls les assurés qui ont, avant le 1er juillet 1946, cotisé à cet ex-régime local ont la faculté d'opter pour la liquidation de leurs droits à retraite » à ces règles (réponse à la question écrite n° 45703, JO du 31 mars 1997). Les plus jeunes ont plus de quatre-vingt-dix ans : le modèle leur calcule la pension du régime général, sans l'option. |
| Allocation aux vieux travailleurs salariés (`avts`) | base, privé | 1941-1945 | ✅ modélisé | — |  |
| Régime général de la Sécurité sociale (Cnav) (`regime_general`) | base, privé | depuis 1945 | ◐ partiel | `salarie_prive_non_cadre`, `agent_cci_roubaix`, `agent_cci_paris`, `agent_compagnie_generale_eaux`, `salarie_prive_cadre`, `assure_volontaire_expatrie`, `contractuel_public`, `contractuel_public_non_cadre`, `artisan`, `commercant`, `conjoint_collaborateur_artisan`, `conjoint_collaborateur_commercant`, `artiste_auteur`, `ecrivain`, `personnel_navigant`, `agent_sncf`, `agent_sncf_conduite`, `agent_ratp`, `agent_ratp_tableau_a`, `agent_ratp_sedentaire`, `agent_ieg`, `mineur`, `clerc_de_notaire`, `agent_banque_de_france`, `agent_seita`, `agent_port_strasbourg`, `agent_statutaire_canssm`, `agent_chemins_fer_secondaires`, `agent_chemins_fer_secondaires_actif`, `salarie_prive_cadre_entreprise_recente`, `salarie_prive_non_cadre_entreprise_recente`, `salarie_prive_non_cadre_generalise_en_1973`, `maitre_enseignement_prive`, `maitre_enseignement_prive_instituteur`, `elu_local`, `elu_local_affilie_en_1992`, `elu_local_ayant_cesse_son_activite`, `auteur_dramatique`, `auteur_lyrique`, `gerant_debit_tabac`, `micro_entrepreneur`, `membre_cese`, `salarie_regime_professionnel_integre`, `liberal_non_reglemente` | Les rachats de trimestres et les versements pour la retraite (fiche `rachats_et_versements`) ; l'assurance volontaire du parent au foyer, de l'assuré qui continue à cotiser, de l'aidant d'un proche invalide et du non-salarié hors de France, quand celle du salarié expatrié se calcule (fiches `assurance_volontaire_…`) ; le départ pour incapacité permanente d'origine professionnelle, le compte professionnel de prévention et la préretraite de l'amiante (fiche `inaptitude_invalidite_penibilite_amiante`) ; les trimestres du service civique (fiche `service_civique`). |
| Régime des salariés agricoles (MSA) (`msa_salaries`) | agricole | depuis 1930 | ◐ partiel | `salarie_agricole` | Les rachats de trimestres et les versements pour la retraite (fiche `rachats_et_versements`) ; le départ pour incapacité permanente d'origine professionnelle, le compte professionnel de prévention et la préretraite de l'amiante (fiche `inaptitude_invalidite_penibilite_amiante`). |
| Régime de retraite des salariés de Mayotte (Caisse de sécurité sociale de Mayotte) (`cssm_mayotte`) | base, privé | depuis 1987 | ◐ partiel | `salarie_mayotte`, `independant_mayotte` | Le Smig mahorais, qui valide les trimestres (200 puis 150 heures par trimestre), n'est une série du dépôt que depuis 2002 : de 1987 à 2001, la validation se fait au SMIC national. Le plafond de la caisse de sécurité sociale de Mayotte, qui borne le salaire annuel moyen, l'est depuis 1987 : 825 € par mois en 2003 (décret n° 2003-589, article 21), de 1988 à 2002 des paliers lus sur un tracé de la caisse, quand des arrêtés préfectoraux, non lus, le fixaient (décret n° 87-175, articles 9 et 21). Les cotisations du salarié sont aux taux de la caisse depuis le 4 décembre 2026 (10 % et 4 % jusqu'en 2011, puis l'article 4 du décret n° 2011-2085), sous son plafond. Les salaires portés au compte reçoivent de 2004 à 2012 les coefficients des arrêtés de Mayotte (ordonnance n° 2002-411, article 13 ; `legislation/mayotte_revalorisation.csv`). Salaire de référence sur cinq ans de 1987 à 2005 (décret n° 87-175, article 9 ; décret n° 2003-589, article 7, II), puis sur six à quinze de 2006 à 2017 et seize à vingt-quatre pour les générations 1956 à 1964 liquidant de 2018 à 2027, comme le décret n° 2003-589 les compte. De 1987 à 2002, la formule du décret n° 87-175 depuis le 4 décembre 2026 (1,5 % par année, 120 trimestres au plus, sans minoration), la pension liquidée à nouveau au 1er janvier 2003 ; ses conditions d'ouverture depuis le 4 décembre 2026 : soixante ans, les 120 trimestres de cinquante-cinq ans n'étant pas à portée avant 2003, et, de 1992 à 2002, aucune pension sous 20 trimestres (articles 2, 26 et 27) ; son minimum (22,5 % du Smig annuel avec soixante trimestres) n'est pas porté. Depuis 2003, le minimum de la caisse depuis le 4 décembre 2026 (ordonnance, article 14 ; décret n° 2003-589, article 15 ; `mayotte_minimum.csv`), la pension liquidée à nouveau en 2003 comprise, sans le plafond des retraites que la Cnav lui oppose depuis 2024 ni la durée des autres régimes du polypensionné. Au 1er janvier 2028, l'ordonnance n° 2026-647 fond le régime dans le code de la sécurité sociale (L. 759-22), ce que la fiche ne porte pas (fiche mayotte_pension_de_base). Les non-salariés de Mayotte, affiliés à la même caisse depuis le 1er juillet 2012 avec une pension calculée selon les mêmes règles (ordonnance n° 2002-411, article 23-4), y vont par le statut `independant_mayotte`, 2012 comptée entière ; leurs trimestres se valident au revenu cotisé, comme ceux du salarié (décret n° 2003-589, article 8). Le barème de la caisse « Revenu validant un trimestre - Travailleurs indépendants » le redonne en 2025 (135 € de cotisations, 10,05 % de 1 347 €), pas en 2026 (250 €, 17,87 % de 1 399,50 € : le taux de la métropole, quand le décret n° 2011-2085 donne 10,75 % à Mayotte). Leur cotisation est, depuis 2019, au taux que leur donne l'article 4-2 du décret n° 2011-2085, de 5,85 % en 2019 à 10,75 % en 2026, sous le plafond de la caisse seulement (fiche cotisation_vieillesse_independants_mayotte) ; de 2012 à 2018, à la somme présumée des parts salariale et patronale de l'article 4 du même décret, 13,90 % à 14,56 %, aucun texte lu ne disant le leur ; la neutralisation des années d'assimilées (décret n° 2003-589, article 32) n'est pas portée, ni leur cumul emploi-retraite au plafond de la caisse (article 34) : action 177, étape 8. |
| Régime de retraite de la Caisse de prévoyance sociale de Saint-Pierre-et-Miquelon (`cps_saint_pierre_et_miquelon`) | base, privé | depuis 1987 | ◐ partiel | `salarie_saint_pierre_et_miquelon` | Taux de cotisation : ceux de l'archipel, datés dans legislation/taux_cotisation_saint_pierre_et_miquelon.csv — 9,5 % en 1987 (arrêté du 20 mars 1984), 10,5 % au 1er septembre 1989, 11 % au 1er février 1996, 11,5 % en 1998 (arrêtés du 11 juillet 1989 et du 29 janvier 1996), 11,86 % en 2016 montant à 15,09 % en 2025, aucune part déplafonnée avant 2027 (décret n° 89-110, art. 38-3, puis décret n° 2017-1000, art. 6-2), sans la majoration de 0,20 % que l'article 6-3 réserve depuis 2025 à cinq secteurs ; la table les prend au 1er janvier de chaque année, et le taux propre du non-salarié (11,5 % depuis l'arrêté du 24 septembre 1998) n'est pas porté ; le plafond de l'archipel, de 1987 à 2015, fixé par arrêté, n'est pas dans l'index : le plafond national en tient lieu. Le régime d'avant août 1987 (ordonnance n° 77-1102) n'est pas porté, ni le forfait de 97 000 F revalorisé des années 1960 à 1987 (décret n° 89-110, art. 8). Le revenu annuel moyen n'est pas celui du droit : toute la carrière avant le 1er juillet 2016, puis quarante à vingt-huit années pour les nés avant 1962 (loi n° 87-563, art. 5, 3°, d), quand la fiche en retient dix, puis vingt-cinq ; la surcote de 1,25 % par trimestre accompli depuis le 1er juillet 2016 (décret n° 2017-1000) n'est pas portée. |
| Régime de retraite des travailleurs salariés de Polynésie française (CPS) (`cps_polynesie`) | base, privé | depuis 1968 | ◐ partiel | `salarie_polynesie` | Avant 1987, une pension en points que le fichier rend en annuités, sans la majoration d'après 60 ans ; les bonifications familiales, la pénibilité et la totalisation avec le régime rural ne sont pas portées. |
| Régime de retraite des travailleurs salariés de Polynésie française, tranche B (CPS) (`cps_polynesie_tranche_b`) | base, privé | depuis 1996 | ◐ partiel | `salarie_polynesie` | Le prix et la valeur du point, 590,40 et 11,81 F CFP depuis janvier 2010, ne sont pas au calcul : le moteur convertit les cotisations au rendement de 2026, à taux constant, et les revalorise comme les salaires. La validation gratuite des années 1968 à 1995 ne donne aucun point. |
| Régime de retraite des travailleurs salariés de Nouvelle-Calédonie (CAFAT) (`cafat_nouvelle_caledonie`) | base, privé | depuis 1958 | ◐ partiel | `salarie_nouvelle_caledonie` | Les points s'achètent au prix de chaque année, et se servent au point que la caisse fixe chaque 1er avril (fiche `cafat_valeurs_du_point`) : le prix est lu depuis 2015, le point depuis 2014 ; avant, l'un et l'autre sont estimés, sur deux arrêtés et trois rapports. Le taux d'avant avril 2009, 13 % depuis janvier 1999 (délibération n° 264/CP du 17 mars 1998) et moindre avant, n'est pas dans la fiche, dont la pension ne dépend pas de lui : le compte notionnel le lit dans `legislation/taux_verses.csv`. L'anticipation est portée depuis 2009 (délibération n° 458, articles 2 à 4 : vingt puis dix trimestres, 1,5 % d'abattement par trimestre compté sur l'âge, sans abattement avec la durée de la date d'effet), et avant 2009 dès 55 ans (délibération n° 300 du 17 juin 1961, article 3, et ses rédactions : 1,25 % puis 1,5 % par trimestre, sans abattement avec 25 puis 30 ans), sur la durée de toute la carrière ; la majoration du report au-delà de 60 ans l'est de 1961 à mai 1985 (n° 51, article 5), à la place des points d'après 60 ans ; plafond de 548 600 FCFP remplacé par le plafond national. Le statut `salarie_nouvelle_caledonie` route aussi l'Agirc-Arrco du non-cadre, obligatoire depuis le 1er janvier 1995 ; les années d'avant, depuis 1958, en sont des services passés, validés sans cotisation à une pension prise depuis 1995 et absents du compte notionnel, sur les barèmes de métropole faute de ceux de la généralisation (fiche `services_passes_outre_mer`). Le chômage, que la CAFAT indemnise, ne vaut aucun point complémentaire ; il cotise à la CAFAT et y vaut des points (loi du pays n° 2001-016, Lp. 100-7), que le modèle ne porte pas. |
| Retraite des salariés de Wallis-et-Futuna (`wallis_et_futuna`) | base, privé | depuis 1978 | ◐ partiel | `salarie_wallis_et_futuna` | Le régime existe bel et bien, contrairement à ce que l'inventaire disait : 60 ans, quinze ans de cotisation, 2,6 % puis 1,3 % par an sur les quinze meilleures années ; dès 55 ans avec 7 % d'abattement par année, sans abattement à 57 ans avec 35 années (délibération n° 25/AT/2015, non portée). Le taux de cotisation est celui de la retraite seule, 11,1 % en 2009 montant à 21 % en 2020, un tiers au salarié, et 9 % avant 2009 ; la caisse publie le total de ses cotisations, prestations familiales comprises, 17,10 % puis 27 % (Cour des comptes, 2022 ; IEOM). Lu, non porté : le barème de la caisse locale d'avant 2009, à 55 ans sur les quatre dernières années (IEOM, rapport 2004). Non lus : le plafond, ce que la caisse locale reconnaissait des services d'avant 1978, la date d'effet de la réforme de 2015, la réforme en préparation (65 ans). |

## Salariés du privé — complémentaires

| Régime | Famille | Période | Couverture | Statuts | Ce qui manque, ou pourquoi |
|---|---|---|---|---|---|
| Retraite complémentaire des cadres (Agirc) (`agirc`) | complémentaire, privé | 1947-2018 | ✅ modélisé | `salarie_prive_cadre`, `salarie_prive_cadre_entreprise_recente`, `maitre_enseignement_prive` |  |
| Retraite complémentaire des salariés non cadres (UNIRS) (`unirs`) | complémentaire, privé | 1958-1962 | ◐ partiel | `salarie_prive_non_cadre`, `salarie_prive_non_cadre_entreprise_recente`, `salarie_prive_non_cadre_generalise_en_1973`, `maitre_enseignement_prive_instituteur`, `agent_chemins_fer_secondaires`, `agent_chemins_fer_secondaires_actif`, `salarie_nouvelle_caledonie` | Le règlement de l'UNIRS n'est pas lu : la fiche en tient ce que l'étude de la CEE de 1967 en cite (articles 3, 10 et 17) ou en décrit d'après les bulletins de l'UNIRS de 1963 à 1966, et l'extrait de sa rédaction d'avril 1982 sur les services passés. LES INSTITUTIONS FÉDÉRÉES n'avaient pas de barème à elles : l'UNIRS, « à la fois un régime, et la fédération des organismes qui en assurent la gestion administrative », cinquante institutions en décembre 1963, « est chargée d'interpréter le règlement » et « procède [...] à la compensation des charges et des cotisations entre les institutions membres » (règlement, art. 3, CEE p. 48) ; elle visait des « paramètres de fonctionnement identiques, réglementation commune » (guide Agirc-Arrco, 1.3). Ce qui variait, c'est le taux de l'entreprise, de 2,5 % à 4 % : la fiche cotise au minimum et compte les points à 4 %, le taux que l'accord du 18 novembre 1965 donne à toutes les retraites depuis le 1er janvier 1966. Au-delà de 4 %, le régime supplémentaire des salariés (RSRS), facultatif, que 37 institutions géraient pour 125 000 cotisants, n'est pas porté. Les institutions restées EN DEHORS de l'UNIRS — « un certain nombre d'institutions interprofessionnelles, et surtout des institutions professionnelles » (guide, 1.3) : la CNRO du bâtiment, associée par un accord de compensation (art. 35 du règlement), l'ISICA des industries alimentaires, la caisse des coopératives de consommation, l'IRCACIM des métaux (KALI, accords de 1956 à 1961) —, chacune à son règlement, ne sont pas distinguées. La CGRCR et la CAPIMMEC, que l'inventaire nommait, sont des institutions de cadres, de l'Agirc (KALI : accord du 30 juin 1998, art. 3 ; convention des entreprises d'architecture du 27 février 2003, art. XIV.2) ; la CRI, la CIRCC et l'IRPSIMMEC n'ont pas été trouvées. Les années d'avant 1949 n'ont pas de salaire de référence au dépôt : leurs services passés attendent du code (fiche services_passes_unirs). Il sert aussi de barème aux services passés calédoniens de 1958 à 1961, que l'Arrco valide sans cotisation depuis 1995. |
| Retraite complémentaire des salariés (Arrco) (`arrco`) | complémentaire, privé | 1961-2018 | ◐ partiel | `salarie_prive_non_cadre`, `agent_cci_roubaix`, `agent_cci_paris`, `agent_compagnie_generale_eaux`, `salarie_prive_cadre`, `salarie_agricole`, `mineur`, `agent_seita`, `agent_chemins_fer_secondaires`, `agent_chemins_fer_secondaires_actif`, `salarie_prive_cadre_entreprise_recente`, `salarie_prive_non_cadre_entreprise_recente`, `salarie_prive_non_cadre_generalise_en_1973`, `maitre_enseignement_prive`, `maitre_enseignement_prive_instituteur`, `salarie_saint_pierre_et_miquelon`, `salarie_nouvelle_caledonie`, `salarie_regime_professionnel_integre` | L'affiliation n'est obligatoire pour tous que depuis la loi du 29 décembre 1972. La pension prise depuis 1973 n'en change pas, la loi validant les services antérieurs (art. 5) ; le statut « salarié non cadre » est celui de l'entreprise couverte, et le non-cadre d'un secteur non couvert choisit le statut salarie_prive_non_cadre_generalise_en_1973, dont le compte notionnel ne porte rien avant 1973 (fiche services_passes_generalisation_1973). Le cadre n'est affilié qu'en 1974, 1975 ou 1976 selon son taux de tranche B (protocole du 6 juin 1973) : ses années de 1961 à 1973 sont des services passés, validés à une pension prise depuis 1974, convention du taux de 8 % de l'Agirc (fiche services_passes_cadres_1974). Le non-cadre n'est affilié qu'à 21 ans jusqu'en 1973 (accord de 1961, annexe I, art. 4 ; avenant n° 7, effet au 1er janvier 1974) : ses années d'avant, non cotisées, sont des services passés validés aux trois quarts (circulaire n° 98-15 ; fiche services_passes_unirs). Le taux de ces lignes est le minimum de l'accord ; le salarié du privé cotise à celui de son entreprise, pris à la moyenne (fiche taux_des_entreprises_agirc_arrco). |
| Arrco, tranche 2 des non-cadres (`arrco_tranche_2`) | complémentaire, privé | 1961-2018 | ✅ modélisé | `salarie_prive_non_cadre`, `salarie_prive_non_cadre_generalise_en_1973`, `salarie_prive_non_cadre_entreprise_recente`, `agent_cci_roubaix`, `agent_cci_paris`, `agent_compagnie_generale_eaux`, `salarie_agricole`, `mineur`, `agent_seita`, `agent_chemins_fer_secondaires`, `agent_chemins_fer_secondaires_actif`, `maitre_enseignement_prive_instituteur`, `salarie_saint_pierre_et_miquelon`, `salarie_nouvelle_caledonie`, `salarie_regime_professionnel_integre` |  |
| Retraite complémentaire obligatoire des cultes (Arrco, puis Agirc-Arrco) (`arrco_cultes`) | complémentaire, privé | depuis 2006 | ◐ partiel | `ministre_du_culte` | Le taux de base seul : les huit taux spécifiques de la CAVIMAC, de 11,13 à 21,31 %, ne sont pas portés, rien de publié ne disant quelles collectivités les appliquent ni ce qu'ils achètent (fiche `cultes_retraite_complementaire_taux_specifiques`) ; avant 2019, le taux est celui de la tranche 1 de l'Arrco, les circulaires lues ne commençant qu'en janvier 2020. |
| Caisse de retraite complémentaire des ouvriers mineurs (CARCOM) (`carcom`) | complémentaire, privé | depuis 1961 | ◐ partiel | `mineur` | Le protocole de 1960 n'est pas publié au Journal officiel, qui n'imprime en 1968 que l'avis d'approbation de son avenant du 30 juin 1967 : le taux de cotisation, la part de l'ouvrier, la validation des services d'avant 1961 et l'âge de la liquidation avant 2011 sont ceux de l'Arrco, par hypothèse. La condition des quinze ans au fond n'est pas connue du modèle, qui la tient pour remplie par tout ouvrier de trente ans de services. L'allocation que l'employeur, puis l'ANGDM, verse du départ du mineur à ses soixante ans (« allocations anticipées de retraite complémentaire », décret n° 2004-1466, art. 2, 3°) n'est pas servie : son barème est dans des protocoles non publiés. |
| Agirc, barème des entreprises créées après 1981 (`agirc_entreprises_nouvelles`) | complémentaire, privé | 1981-2018 | ✅ modélisé | `salarie_prive_cadre_entreprise_recente` |  |
| Arrco, tranche 2 des entreprises créées après 1997 (`arrco_tranche_2_entreprises_nouvelles`) | complémentaire, privé | 1997-2018 | ✅ modélisé | `salarie_prive_non_cadre_entreprise_recente` |  |
| Retraite complémentaire Agirc-Arrco (`agirc_arrco`) | complémentaire, privé | depuis 2019 | ✅ modélisé | `salarie_prive_non_cadre`, `agent_cci_roubaix`, `agent_cci_paris`, `agent_compagnie_generale_eaux`, `salarie_prive_cadre`, `salarie_agricole`, `agent_sncf`, `agent_sncf_conduite`, `agent_ratp`, `agent_ratp_tableau_a`, `agent_ratp_sedentaire`, `agent_ieg`, `mineur`, `clerc_de_notaire`, `agent_banque_de_france`, `agent_seita`, `agent_chemins_fer_secondaires`, `agent_chemins_fer_secondaires_actif`, `salarie_prive_cadre_entreprise_recente`, `salarie_prive_non_cadre_entreprise_recente`, `salarie_prive_non_cadre_generalise_en_1973`, `maitre_enseignement_prive`, `maitre_enseignement_prive_instituteur`, `salarie_saint_pierre_et_miquelon`, `salarie_nouvelle_caledonie`, `salarie_regime_professionnel_integre` |  |
| Retraite complémentaire des agents contractuels et temporaires de l'État (Ipacte) (`ipacte`) | complémentaire, privé | 1949-1971 | ◐ partiel | `contractuel_public` | Les taux, leur part appelée, les majorations des points, les âges et la table d'anticipation sont lus au fac-similé ; le modèle ne sert ni l'ajournement d'avant 1960, ni le versement unique sous 500 points, ni la validation des services antérieurs, ni l'entrée en jouissance au trimestre civil jusqu'au 20 janvier 1967 ; il sert l'allocation sans les dix années de services que l'arrêté de 1951 exige (article 5), faute desquelles l'agent ne reçoit que le remboursement de ses cotisations (article 17) ; il affilie tout contractuel au-dessus du plafond dès 1949, sans les conditions de l'article 2 ni la date d'extension des services industriels et commerciaux. |
| Retraite complémentaire des agents non titulaires de l'État (Igrante) (`igrante`) | complémentaire, privé | 1960-1971 | ◐ partiel | `contractuel_public`, `contractuel_public_non_cadre` | Les taux et leur appel sont lus aux fac-similés de 1960 et de 1968 ; le salaire de référence, fixé hors du Journal officiel, est celui de l'IPACTE ; l'âge et la table d'anticipation sont lus à l'article 10 de l'arrêté du 17 février 1960, le trimestre civil de l'entrée en jouissance, la majoration pour enfants et le versement unique sous 500 points à ses articles 11, 21 et 22 ; les dix années de services de son article 9, et le remboursement des cotisations sans elles (article 23), le sont aussi. La fiche porte la tranche sous le plafond ; celle d'un à trois plafonds du non-titulaire hors IPACTE est la fiche igrante_tranche_2. |
| Retraite complémentaire des agents non titulaires de l'État (Igrante), tranche 2, hors Ipacte (`igrante_tranche_2`) | complémentaire, privé | 1960-1971 | ◐ partiel | `contractuel_public_non_cadre` | Les limites de la fiche igrante, dont elle prend les taux, les points et la liquidation : salaire de référence emprunté à l'IPACTE ; âge et table d'anticipation lus à l'arrêté du 17 février 1960. |
| Retraite complémentaire des agents non titulaires de l'État et des collectivités publiques (Ircantec) (`ircantec`) | complémentaire, privé | depuis 1971 | ✅ modélisé | `contractuel_public`, `contractuel_public_non_cadre`, `elu_local`, `elu_local_affilie_en_1992`, `elu_local_ayant_cesse_son_activite`, `membre_cese`, `agent_statutaire_canssm`, `agent_port_strasbourg`, `maitre_enseignement_prive`, `maitre_enseignement_prive_instituteur` |  |
| Affiliation des élus locaux à l'Ircantec | complémentaire, privé | depuis 1973 | ↪ portée par un statut | `elu_local`, `elu_local_affilie_en_1992`, `elu_local_ayant_cesse_son_activite` | Trois statuts suivent la fiche `elus_locaux_affiliation` : `elu_local`, les maires, adjoints et assimilés, à l'Ircantec depuis 1973 ; `elu_local_affilie_en_1992`, les autres élus indemnisés, depuis 1992 ; `elu_local_ayant_cesse_son_activite`, au régime général depuis 1992, et sous le seuil depuis 2013. Depuis 2013, le régime général au-dessus de la moitié du plafond, au sens strict (L. 382-31, D. 382-34). L'année sans régime de base, avant 1973 ou 1992, d'Ircantec seule ou sous le seuil, ne valide aucun trimestre. Ne sont pas portés : 1992, comptée entière quand l'affiliation part du 30 mars ; l'assujettissement sur demande, depuis le 1er septembre 2023, pour une pension qui prend effet depuis. Hors du champ : les retraites par rente (FONPEL, CAREL), facultatives (CGCT, L. 2123-27), et le versement pour la retraite des périodes de mandat (CSS, L. 351-14-1), qui relève des rachats. |
| Retraite complémentaire du personnel navigant de l'aviation civile (CRPN), première tranche de salaire (`crpnpac`) | spécial | depuis 1952 | ◐ partiel | `personnel_navigant` | Le taux d'appel de 1995 à 2011 n'est pas appliqué ; ceux de 2017 à 2021, que le conseil a fixés, ne sont pas publiés, et les périodes portent les minimums que R. 426-8 impose avant les 109,5 % de 2022 ; de 1995 à 2011, les annuités de l'ouverture, qui suivent la réserve de la caisse, ne sont pas opposées. Aucun rachat n'est présumé. Le salaire moyen et ses tranches, l'ouverture, la décote, les années sans vol, le talon, la majoration temporaire et la bonification pour trois enfants se lisent dans leurs fiches, `crpn_*` et decote_crpn. |
| Retraite complémentaire du personnel navigant de l'aviation civile (CRPN), seconde tranche de salaire (`crpnpac_tranche_2`) | spécial | depuis 1952 | ◐ partiel | `personnel_navigant` | Mêmes limites que la tranche 1 : taux d'appel de 2017 à 2021 non publiés, portés à leur minimum, annuités de l'ouverture non opposées de 1995 à 2011, aucun rachat. Le salaire de la tranche se lit dans la fiche crpn_pension_des_navigants. |
| Régime des artistes-auteurs professionnels (IRCEC) (`ircec_raap`) | libéral | depuis 1962 | ◐ partiel | `artiste_auteur`, `ecrivain`, `auteur_dramatique`, `auteur_lyrique` | Jusqu'à l'exercice 2016 la cotisation est la classe d'office, six points par an au montant du décret (1969 à 1971 reportés de 1968) ; qui choisissait une classe plus haute, ou refusait le régime en 1962, n'est pas connu. La valeur de service est estimée avant 2010, d'après les rendements publiés : elle ne sert que les pensions qui commencent avant. La minoration de l'IRCEC est lue depuis 2014 ; avant, le coefficient de 2013 est présumé depuis l'origine du régime, et les générations nées avant 1955 jusqu'en 2024 restent approchées (voir `docs/limites.md`). |
| RAAP au taux aménagé des auteurs affiliés au RACD ou au RACL (IRCEC) (`ircec_raap_taux_amenage`) | libéral | depuis 2016 | ◐ partiel | `auteur_dramatique`, `auteur_lyrique` | Un barème du RAAP, non un régime : la moitié du taux pour qui cotise au RACD ou au RACL, dont les points sont ceux du RAAP. Il en partage le seuil d'affiliation de 900 SMIC horaires, qui tient à la personne, le minimum de trente points, que leurs deux comptes font ensemble, et les limites. |
| Régime des auteurs et compositeurs dramatiques (IRCEC) (`ircec_racd`) | libéral | depuis 1964 | ◐ partiel | `auteur_dramatique` | Le prix d'achat et la valeur de service du point sont publiés depuis 2017, et en 2014 ; avant, le prix est estimé au rendement de 10 %, que la caisse dit tenir depuis 2006, et que le modèle suppose plus tôt. Le maximum de 10 000 points par an est lu depuis 2017, et supposé avant ; celui de la carrière, 120 000 points, et 90 000 avant 2014, borne la pension, mais le modèle prélève encore 8 % à qui l'a atteint, quand la caisse n'appelle plus qu'une solidarité de 1 à 4 %. Sous 900 points, elle rembourse les cotisations à qui le demande : le modèle sert la pension. La minoration de l'IRCEC est lue depuis 2014 ; avant, le coefficient de 2013 est présumé depuis l'origine du régime, et les générations nées avant 1955 jusqu'en 2024 restent approchées (voir `docs/limites.md`). |
| Régime des auteurs et compositeurs lyriques (IRCEC) (`ircec_racl`) | libéral | depuis 1962 | ◐ partiel | `auteur_lyrique` | Le prix d'achat et la valeur de service du point sont publiés depuis 2017, et en 2014 ; de 2012 à 2016, ils sont déduits du rendement que trace la Cour des comptes ; avant, ils sont estimés, entre le prix de 1964, que fixe un arrêté, et le rendement de 2012. Le minimum de 85 points par an, en vigueur en 2013, est supposé depuis l'origine, comme les maximums de 2 750 points par an et de 55 000 par carrière. La minoration de l'IRCEC est lue depuis 2014 ; avant, le coefficient de 2013 est présumé depuis l'origine du régime, et les générations nées avant 1955 jusqu'en 2024 restent approchées (voir `docs/limites.md`). |
| Régime d'allocations d'entraide de la Sacem (RAES) | libéral | — | ⊘ hors champ | — | Une société d'auteurs la verse à ses membres, sur les droits qu'elle répartit : ni la loi ni un accord ne l'imposent à tout le métier, et ses dirigeants la disent une entraide, non une retraite. La valeur du point n'a pas été trouvée. |
| Régimes professionnels de salariés intégrés à l'Agirc-Arrco (`regimes_professionnels_integres`) | complémentaire, privé | depuis 1947, fermé en 1993 | ◐ partiel | `salarie_regime_professionnel_integre` | La fiche porte le barème bancaire pour toutes les populations : le complément de 35 % du dernier salaire en 42 ans, la Sécurité sociale déduite, et 16 % de cotisation ; les barèmes propres de la CPPOSS, de la CGRCE, des CCI, de l'IRREP, de la CAMARCA et du personnel au sol d'Air France (règlement de 1956, régime différentiel de 1993), les points de la CREPPSA, le complément différentiel de 1994 et son rabot, et l'Agirc du cadre bancaire ne le sont pas. |
| Régime additionnel de retraite des enseignants du privé sous contrat (`enseignants_prive_additionnel`) | spécial | depuis 2005 | ✅ modélisé | `maitre_enseignement_prive`, `maitre_enseignement_prive_instituteur` |  |
| Affiliation des représentants français au Parlement européen au régime général et à l'Ircantec | complémentaire, privé | depuis 1979 | ✚ à modéliser | — | Aucun statut ne route le représentant au Parlement européen : le statut `elu_local` porte l'Ircantec des élus locaux, pas cette affiliation au régime général et à l'Ircantec sur l'indemnité parlementaire européenne de 1979 à 2009. Il faudrait un statut qui route les deux régimes sur ce revenu, et dire, pour les mandats postérieurs au 14 juillet 2009, que la pension européenne est hors du modèle. La fiche `parlement_europeen_affiliation` lit l'article 6. |
| Régime de retraite supplémentaire du personnel des cabinets d'avocats (Kerialis, ex-CREPA) | additionnel, capitalisé | depuis 1960 | ✚ à modéliser | — | Rien n'est porté. La loi impose la caisse à tout le personnel des cabinets (article 46-1) : elle est du droit applicable. Il faudrait le prix et la valeur de ses points et ses taux de cotisation, année par année, et ce que sont devenus les droits de la répartition, d'avant 1996, à chercher dans les avenants étendus de la convention collective des cabinets d'avocats (base KALI) et les rapports de la caisse ; puis un statut pour ce personnel, que le menu range aujourd'hui avec les salariés du privé. Les comptes notionnels, qui refont la répartition, n'auront rien à reprendre des points que des placements garantissent. |
| Régime de retraite supplémentaire des employés des commissaires de justice (CARCO) | additionnel, capitalisé | depuis 1961 | ⊘ hors champ | — | Une retraite placée, au-dessus du régime général et de l'Agirc-Arrco, que la convention collective impose et non la loi : les cotisations de chacun garantissent ses propres points, et les comptes notionnels, qui refont la répartition, n'ont rien à y reprendre. |
| Régime de retraite supplémentaire des salariés agricoles (CPCEA, Agrica) | additionnel, capitalisé | — | ⊘ hors champ | — | Une retraite placée, au-dessus de la MSA et de l'Agirc-Arrco, que des accords étendus imposent et non la loi, chez l'assureur que l'entreprise choisit : les comptes notionnels, qui refont la répartition, n'ont rien à y reprendre. Le taux des cadres des exploitations n'a pas été trouvé. |
| Régime de retraite supplémentaire des organismes professionnels agricoles (CCPMA, Agrica) | additionnel, capitalisé | depuis 1997 | ⊘ hors champ | — | Une retraite placée, au-dessus de la MSA et de l'Agirc-Arrco, qu'un accord étendu impose et non la loi : l'épargne de chacun garantit sa propre rente, et les comptes notionnels, qui refont la répartition, n'ont rien à y reprendre. |
| Anciennes caisses de retraite d'entreprise (institutions de retraite supplémentaire) | complémentaire, privé | — | ⊘ hors champ | — | Des retraites d'entreprise, au-dessus du régime général et de l'Agirc-Arrco : le modèle ne décrit que les régimes que la loi rend obligatoires. Chaque caisse avait son règlement, et personne ne les réunit. |
| Allocations de retraite supplémentaire des employés des sociétés de courses (ORPESC) | complémentaire, privé | — | ⊘ hors champ | — | Une retraite propre aux entreprises de courses, au-dessus du régime général et de l'Agirc-Arrco, sans aucune cotisation : les gains non réclamés la paient. Le modèle ne décrit que les régimes que la loi rend obligatoires. |

## Fonction publique et assimilés

| Régime | Famille | Période | Couverture | Statuts | Ce qui manque, ou pourquoi |
|---|---|---|---|---|---|
| Pensions civiles et militaires, loi de 1853 (`pensions_civiles_1853`) | fonction publique | 1853-1948 | ✅ modélisé | `fonctionnaire_etat`, `fonctionnaire_etat_actif`, `fonctionnaire_etat_super_actif`, `policier`, `militaire`, `militaire_officier` |  |
| Pensions civiles et militaires de retraite (Service des retraites de l'État) (`fonction_publique_etat`) | fonction publique | depuis 1948 | ◐ partiel | `fonctionnaire_etat`, `fonctionnaire_etat_actif`, `fonctionnaire_etat_super_actif`, `policier`, `icna`, `militaire`, `militaire_officier` | Les bonifications de SERVICE — dépaysement, campagne, services aériens — ne sont pas servies, faute de connaître le corps et le détail des services ; celle du cinquième l'est aux militaires (L. 12, i), aux policiers et aux surveillants pénitentiaires depuis octobre 2026 ; la radiation par limite d'âge de grade, qui ouvre la pension militaire quelle que soit la durée accomplie, ne l'est pas non plus, le grade n'étant pas saisi. Les fonctionnaires de La Poste et d'Orange ont la même pension mais une contribution employeur propre depuis 2006, non distinguée. Ni le rachat d'études ni la surcotisation d'un temps partiel ne sont servis ; l'écrêtement du minimum garanti par le total des pensions (L. 17) n'est pas appliqué, son décret n'étant pas paru. |
| Régime des fonctionnaires territoriaux et hospitaliers (CNRACL) (`cnracl`) | fonction publique | depuis 1945 | ✅ modélisé | `fonctionnaire_territorial_hospitalier`, `fonctionnaire_territorial_hospitalier_actif`, `fonctionnaire_hospitalier_actif`, `aide_soignant`, `fonctionnaire_territorial_hospitalier_super_actif`, `sapeur_pompier_professionnel` |  |
| Caisses communales de retraite et Caisse intercommunale de retraites | fonction publique | 1930-1945 | ⊘ hors champ | — | Fondues dans la CNRACL en 1945, qui a repris leurs droits ; le statut territorial route vers la CNRACL dès 1945 et personne de vivant n'a liquidé sous une caisse communale. |
| Régime de retraite des ouvriers de l'État (FSPOEIE) (`fspoeie`) | fonction publique | depuis 1928 | ✅ modélisé | `ouvrier_etat`, `ouvrier_etat_actif` |  |
| Retraite additionnelle de la fonction publique (`rafp`) | additionnel, capitalisé | depuis 2005 | ◐ partiel | `fonctionnaire_etat`, `fonctionnaire_etat_actif`, `fonctionnaire_etat_super_actif`, `policier`, `icna`, `fonctionnaire_territorial_hospitalier`, `fonctionnaire_territorial_hospitalier_actif`, `fonctionnaire_hospitalier_actif`, `aide_soignant`, `fonctionnaire_territorial_hospitalier_super_actif`, `sapeur_pompier_professionnel`, `militaire`, `militaire_officier` | Des points que le simulateur ne demande pas : ceux des jours du compte épargne-temps (fiche `rafp_compte_epargne_temps`), ceux de l'indemnité de garantie du pouvoir d'achat au-delà du plafond des primes (fiche `rafp_gipa_hors_plafond`) et, outre-mer, ceux des cotisations volontaires ouvertes en avril 2024 et de la garantie que l'État verse au départ (fiches `rafp_cotisation_volontaire_outre_mer` et `rafp_garantie_outre_mer`). |
| Pensions des anciens députés (`assemblees_parlementaires`) | spécial | depuis 1904 | ◐ partiel | `parlementaire` | La part versée par l'Assemblée, « la subvention inscrite dans la Dotation égale au double des retenues » (article 2, 4°), est portée depuis 2018 : le taux est trois fois la retenue ; avant 2018, son montant n'est pas lu. La retenue d'avant 2015 est estimée. Les âges des générations nées avant 1969 sont fixés par un arrêté des Questeurs non publié : la fiche prend ceux de L. 161-17-2, que le règlement décrit. Le « système de retraite complémentaire facultatif » que les députés avaient jusqu'au 1er janvier 2018, et que l'alignement sur la fonction publique a supprimé (Assemblée nationale, « Alignement sur le droit commun du régime de retraite des députés », page archivée le 31 décembre 2019), n'est pas porté. |
| Pensions des anciens sénateurs (`senateurs`) | spécial | depuis 1905 | ◐ partiel | `senateur` | Le règlement de la caisse n'est pas publié : le Journal officiel ne porte que l'ordre du jour du Bureau du Sénat, qui a refusé de communiquer celui de son régime par points (Sauvegarde retraites, étude n° 55). La pension est donc estimée d'après deux montants que Public Sénat a donnés le 12 juillet 2023 : 2 200 euros nets par mois pour un mandat de six ans, 1 800 après la réforme, base et complémentaire ensemble. Les sénateurs élus pour la première fois en septembre 2023 ont le barème réduit dès leur élection : la fiche ne le leur applique qu'à partir de 2027, comme aux autres. Les âges sont ceux des députés, suspension de 2026 comprise, sans texte du Sénat pour celle-ci. La part du Sénat d'avant 2012, lue pour 2008 seulement, et la réversion de 60 % ne sont pas portées. |
| Régime de retraite du personnel de l'Assemblée nationale | spécial | — | ✚ à modéliser | — | Le règlement n'est publié que par ses modifications : les âges, les périodes de l'annuité et la cotisation depuis 2015 sont lus, mais ni la valeur de l'annuité, ni la base de calcul, ni les bonifications ne le sont. Aucun statut du simulateur n'y mène, et celui de fonctionnaire de l'État le remplace mal. Il faudrait le règlement consolidé de la caisse, qui n'a pas été trouvé. |
| Régime de retraite du personnel du Sénat | spécial | depuis 1905 | ✚ à modéliser | — | Aucun règlement n'est publié : le Journal officiel ne porte que l'ordre du jour du Bureau du Sénat, et le rapport annuel sur les comptes que les montants encaissés et versés. Ni les âges propres au personnel, ni la valeur de l'annuité, ni la retenue ne sont lus, et aucun statut du simulateur n'y mène. Il faudrait le règlement de la caisse, à demander au Sénat. |
| Régime de retraite des anciens membres du Conseil économique, social et environnemental (`cese_membres`) | spécial | depuis 1957, fermé en 2023 | ◐ partiel | `membre_cese` | La retenue de 3,42 fois celle de la fonction publique est lue ; le Conseil ne verse pas de cotisation à taux mais une subvention d'équilibre (article 3), que la fiche ne porte pas ; l'assiette de référence de 2,06 fois la rémunération et le plafond des trois quarts sont écrits comme un taux plein de 154,5 % de l'indemnité. |
| Régime de retraite des fonctionnaires de la France d'outre-mer (CRFOM) | fonction publique | depuis 1924, fermé en 1976 | ⊘ hors champ | — | Régime des cadres coloniaux fermé par la loi de finances pour 1976 : ses derniers actifs ont été affiliés d'office aux pensions civiles et militaires au 1er janvier 1976, et ses pensions sont servies par l'État. Le statut `fonctionnaire_etat` porte la carrière, sans la limite d'âge du cadre ni les bonifications de services hors d'Europe que la loi leur garde ; le dépôt n'a pas le règlement du décret n° 50-461 du 21 avril 1950 (fiche `crfom_regime_du_decret_1950`). |
| Régimes de retraite des fonctionnaires d'Algérie, du Maroc et de Tunisie (pensions garanties) | fonction publique | depuis 1903, fermé en 1962 | ⊘ hors champ | — | Régimes des anciens cadres d'Algérie, du Maroc et de Tunisie, fermés aux Français avec l'indépendance et dont l'État garantit les pensions depuis. La caisse des retraites de l'Algérie, créée par la loi de finances du 30 décembre 1903 et organisée par le décret du 16 juillet 1907, a ses décrets de 1907 à 1937 dans l'index ; ses règles d'après 1947, décisions de l'assemblée algérienne homologuées par décret, et les dahirs marocains et tunisiens n'y sont que par leurs homologations et les règles de coordination (services du 1er avril 1938 au 1er juillet 1962). Aucun cotisant depuis 1962. |
| Régime de retraite des fonctionnaires et agents des collectivités publiques de Mayotte (CRFM) | fonction publique | depuis 1977, fermé en 2010 | ⊘ hors champ | — | Caisse locale créée en mars 1977 par délibération hors Journal officiel, fermée par l'intégration de ses affiliés dans les fonctions publiques d'État, territoriale et hospitalière au plus tard fin 2010, en liquidation depuis : ses pensions sont versées par la CNRACL ou par l'État, la caisse ne préliquidant plus que la part antérieure. Les statuts de fonctionnaire portent la carrière, aux règles du régime d'accueil sur toute sa durée, quand la loi garde à l'agent intégré une part de pension calculée au règlement de la caisse au 1er janvier 2006, sur ses derniers émoluments, et l'âge de 55 ans, sauf option ; ce règlement, adopté localement, n'est pas dans l'index (fiche `crfm_mayotte_pension_unique`). |
| Régimes de retraite des élus des assemblées de Polynésie française et de Nouvelle-Calédonie | spécial | — | ⊘ hors champ | — | Régimes fixés par les assemblées elles-mêmes, hors Journal officiel de la République. En Polynésie, les représentants ont depuis 1991 un compte individuel de capitalisation, confié à un organisme gestionnaire et exclu des comptes notionnels comme toute capitalisation ; le régime de répartition de 1980 ne garde que les élus qui avaient huit ans de mandat avant 1991, et le budget du territoire paie ses pensions ; les membres du gouvernement ne cotisent au régime de base de la CPS que depuis le 1er juin 2024 ; en Nouvelle-Calédonie, la loi organique confie au congrès et aux assemblées de province le régime de retraite de leurs membres ; la délibération n° 431 du 22 juillet 1977, connue par l'arrêt qui la cite, affilie les élus indemnisés à la CAFAT, sauf ceux qui gardent un régime obligatoire (fiche `elus_nouvelle_caledonie_cafat`). |
| Régime de retraite des fonctionnaires de Nouvelle-Calédonie (CLR) (`fonctionnaires_pacifique`) | fonction publique | depuis 1954 | ◐ partiel | `fonctionnaire_pacifique` | Le décret n° 54-48 est lu dans sa rédaction de 1954 : 2 % par annuité, les services civils aux cinq sixièmes, 37,5 annuités au plus ; ses rédactions suivantes, jusqu'en 2003, et les délibérations de la réforme de 2003 ne sont pas lues : supposées. Le moteur ne porte pas encore la durée de services qui ouvre la pension d'ancienneté (30 ans, puis 30,5 en 2023 et six mois de plus par an jusqu'à 35), les réductions d'âge et les bonifications pour services calédoniens, le barème de minoration par l'âge (R. 232-6), approché par une décote au trimestre, l'indemnité de résidence de 73 %, l'écrêtement au-delà de six minimums ni la majoration au-delà de 40 ans : champs proposés en commentaire, ligne par ligne. Le minimum de pension est au calcul depuis juillet 2003 ; avant, l'indice minimum n'est pas lu. |
| Régime temporaire de retraite des maîtres de l'enseignement privé sous contrat (RETREP) | fonction publique | depuis 1980 | ◷ servie à côté de la pension | — | Personne n'y cotise : le régime n'a donc ni barème ni statut à lui. L'avantage est servi depuis le 4 décembre 2026 aux deux statuts du maître (`moteur/js/droit/retrep.js`), d'après les dix versions de la fiche `retrep_avantages_temporaires`, du 1er janvier 1980 à aujourd'hui. Restent sa réversion de 1981 à 2006, la majoration de qui cotise au-delà de l'âge légal et de la durée requise (R. 914-125), et la rente du maître invalide après l'avantage. |
| Régimes locaux de retraite des collectivités et établissements publics d'Alsace-Moselle | fonction publique | — | ⊘ hors champ | — | Des dizaines de régimes, un par collectivité, chacun sur son règlement local, que ni le Journal officiel ni l'index ne publient ; les collectivités qui ont rejoint la CNRACL y ont affilié tous leurs titulaires, hors ceux qui ont renoncé dans les six mois. Le statut territorial route vers la CNRACL, ce qui est juste pour les collectivités affiliées. |
| Régime de retraite du personnel de la préfecture du Haut-Rhin | fonction publique | depuis 1924 | ⊘ hors champ | — | Une caisse à son dernier pensionné : il n'y a plus de carrière à simuler, et son règlement de 1924 n'est pas dans l'index. |
| Pensions des ministres des cultes rétribués par l'État en Alsace-Moselle (`cultes_alsace_moselle`) | fonction publique | depuis 1909 | ◐ partiel | `ministre_culte_concordataire` | Le statut `ministre_culte_concordataire` route le ministre du culte concordataire au régime, et le modèle sert sa pension d'État au barème de 1873 (fiche `cultes_alsace_moselle_pension`) : dix années de services, puis 20/60 du traitement, 1/60 par année jusqu'à trente, 1/120 au-delà, 45/60 au plus, à l'âge qui présume l'incapacité, 60 ans depuis 2001. Manquent au modèle l'incapacité reconnue avant cet âge, le temps de service de l'ordonnance du 16 mars 1910 (fiche `cultes_alsace_moselle_services`), la grille des cultes de 2007, dont le traitement saisi tient lieu, et la pension des orphelins des ministres protestants et israélites, dont la veuve seule est servie (fiche `cultes_alsace_moselle_reversion`) ; aux fiches, les décrets de 1923, 1926, 1928, 1931 et 1934 et l'arrêté du 6 mars 1978, connus par leur seule analyse, et la pratique du bureau des cultes (l'arrondi, la revalorisation, la rédaction du code des pensions qu'il applique aux veuves). Manque aussi la coordination avec le régime général pour qui quitte le ministère sans droit. |
| Allocation temporaire complémentaire des ingénieurs du contrôle de la navigation aérienne (ATC-ICNA) | fonction publique | depuis 1997 | ◷ servie à côté de la pension | — | L'allocation est servie depuis le 4 décembre 2026 au statut `icna` (`moteur/js/droit/temporaire.js`), d'après la fiche `atc_icna_allocation`, version par version à la date de radiation et ligne par ligne au mois de perception, sur l'indemnité spéciale de qualification d'un premier contrôleur (`indemnite_speciale_qualification_icna`, mois par mois de 1998 à 2026). Reste le complément individuel temporaire de 2016 (fiche `atc_icna_complement_individuel`, sa formule lue au fac-similé), que le moteur ne sert pas. |
| Régime de retraites des cantonniers de l'État et pensions sur fonds spéciaux | fonction publique | 1896-2025 | ⊘ hors champ | — | Éteint au plus tard en 2025. Des rentes viagères constituées avant la sécurité sociale pour des agents des Ponts et Chaussées et de services départementaux : la Caisse des dépôts en gérait les derniers fonds en 2006 et ne les nomme plus dans sa liste d'octobre 2025. Aucun assuré vivant n'y a de carrière à simuler, et l'index n'a des textes de 1896 et 1950 que les titres. |
| Régimes de retraite par rente des élus locaux constitués avant 1992 | spécial | — | ⊘ hors champ | — | Des régimes supplémentaires par rente, propres à chaque collectivité, fermés en 1992 et dont les droits sont figés au 30 mars 1992 : ils s'ajoutent à l'Ircantec, que les statuts des élus locaux routent depuis 1973 ou 1992, et à la retraite par rente que la loi de 1992 a ouverte (FONPEL, CAREL), facultative. Aucun règlement n'est publié. |
| Régime de retraite des anciens membres de l'Assemblée de l'Union française | spécial | — | ⊘ hors champ | — | Assemblée disparue avec la IVe République, en 1958 : aucun membre n'a pu y acquérir de droit depuis, et les survivants, majeurs en 1958, ont au moins quatre-vingt-neuf ans. Le régime suivait celui des députés, que leur ligne décrit. |
| Régime de retraite des anciens fonctionnaires de l'Assemblée de l'Union française | spécial | — | ⊘ hors champ | — | Un régime fermé en 1959, avec l'assemblée qui l'employait : aucun droit n'y est né depuis, et il reste treize pensions à payer. L'index ne porte que la notice de ses deux décrets. |
| Pensions des anciens délégués de l'Assemblée algérienne | spécial | — | ⊘ hors champ | — | Une assemblée dissoute en 1956 : aucun droit n'y est né depuis, et il ne reste que des ayants droit, deux en 2025. Le règlement de ces pensions n'a pas été trouvé. |

## Régimes spéciaux de salariés

| Régime | Famille | Période | Couverture | Statuts | Ce qui manque, ou pourquoi |
|---|---|---|---|---|---|
| Régime spécial de retraite du personnel de la SNCF (CPRPF) (`sncf`) | spécial | depuis 1909, fermé en 2020 | ✅ modélisé | `agent_sncf`, `agent_sncf_conduite` |  |
| Régime spécial de retraite du personnel de la RATP (CRP RATP) (`ratp`) | spécial | depuis 1900, fermé en 2023 | ✅ modélisé | `agent_ratp`, `agent_ratp_tableau_a`, `agent_ratp_sedentaire` |  |
| Régime des industries électriques et gazières (CNIEG) (`ieg`) | spécial | depuis 1946, fermé en 2023 | ◐ partiel | `agent_ieg` | Les départs anticipés du père qui a interrompu ou réduit son activité pour chaque enfant, ce que la saisie ne demande pas (fiche `depart_anticipe_parents_ieg`) ; et, avant juillet 2008, la garantie d'une pension au moins égale à celle du régime général (fiche `minimum_pension_ieg`) et le salaire minimal que les directions d'EDF et de GDF fixaient alors aux pensions (fiche `assiette_minimale_ieg`). |
| Régime des marins (ENIM) (`marins`) | spécial | depuis 1673 | ◐ partiel | `marin` | La grille de 1951, estimée de la plus proche lue par le salaire moyen : le décret de 1951 n'a pas de texte indexé. Les autres grilles des vingt catégories sont lues au Journal officiel : celle d'origine, en huit lignes, dans la loi du 12 avril 1941 (article 55) ; celle du 1er juillet de 56 années de 1948 à 2004 sur les fac-similés du Journal officiel imprimé (quarante-neuf décrets et arrêtés, transcrits dans textes/apportes/) ; depuis 2005 dans l'édition électronique (arrêtés du 29 décembre 2004, du 2 janvier 2006 et du 26 décembre 2006, transcrits) et l'index (2008 à 2026). Celle de 1953 à 1955 est celle du décret n° 53-456, qui fait au 1er janvier 1953 la majoration de 23 % de la loi n° 53-306, en arrondissant. Chaque année, le modèle prend la grille du 1er juillet. Les taux de la cotisation du marin sont lus depuis 1941. Manquent aussi : la loi du 14 juillet 1908 et ses suites, avant 1941 ; la pension d'avant 1948 selon l'ordonnance n° 45-2050 et les lois n° 46-2240 et 47-1683, lues pour la cotisation et l'assiette seulement ; l'âge de la pension spéciale sans autre pension avant le 30 juillet 1987 ; la catégorie MOYENNE des trente-six derniers mois (R. 11) et le décompte au semestre (R. 12) ; le taux de 1 % de la petite pêche outre-mer, la pension d'invalidité, la cessation anticipée amiante. |
| Régime spécial des mines (CANSSM) (`mines`) | spécial | depuis 1894, fermé en 2010 | ◐ partiel | `mineur` | La complémentaire des ouvriers est routée depuis le 3 décembre 2026 : la CARCOM, « caisse de retraites complémentaires des ouvriers mineurs » (protocole du 25 avril 1960 entre l'UNIRS et les Charbonnages de France, arrêté du 6 novembre 1967, JORFTEXT000000849607), en points de l'Arrco puis de l'Agirc-Arrco (fiche `carcom`), servie à soixante ans quand la pension des mines part à cinquante ou cinquante-cinq ans (décision A du 29 novembre 2026), sans coefficient pour trente ans de services miniers depuis le 1er juillet 2011 (accord de 2017, article 85, 1). Restent hors du modèle : l'allocation que l'employeur, puis l'ANGDM, verse du départ à soixante ans (« allocations anticipées de retraite complémentaire », décret n° 2004-1466, article 2, 3°, LEGIARTI000036405021 ; décision B), dont le barème est dans des protocoles non publiés ; la caisse des employés, techniciens et agents de maîtrise (CAREM, arrêté du 5 octobre 1949, JORFTEXT000000828616), de 1948 à 1970, dont la formule veut un coefficient hiérarchique et le salaire de base des Houillères, et dont la conversion en points en 1971 n'est pas publiée : ils prennent la complémentaire des ouvriers (décision C) ; les services d'avant 1961, que le protocole de 1960 validait peut-être. |
| Régime des clercs et employés de notaires (CRPCEN) (`crpcen`) | spécial | depuis 1937, fermé en 2023 | ◐ partiel | `clerc_de_notaire` | Deux âges avant 2008 — soixante ans, ou cinquante-cinq pour l'assurée justifiant de vingt-cinq années de cotisations — et le moteur n'en porte qu'un : la fiche garde le second. Avant 1984, la part vieillesse de la cotisation de l'assuré, que les décrets de taux (1977, 1979) ne séparent pas de la maladie, reste estimée à 11 % dans la fiche ; le compte notionnel prend celle qui a été versée, à sa proportion de 1984 (`legislation/taux_verses.csv`) ; ceux de 1967 à 1970, lus au fac-similé, ne la séparent pas non plus : 4,75 % à la charge des notaires (décret n° 67-601), puis 6,75 % aux notaires et 8,75 % aux clercs à compter du 1er juin 1968 (décret n° 68-434), puis 7,45 % aux notaires (décret n° 70-766). Avant 1970, les règles des fac-similés lus le 7 décembre 2026 sont écrites (lignes de 1937, 1951 et 1954) : les deux pentes, le salaire « réellement perçu », sans revalorisation, des dix dernières années (1951) puis des dix meilleures consécutives (1954), sans borne à sept plafonds. Restent prêtés : le salaire de 1977 à 1990, les dix meilleures années revalorisées, écrêtées de trois à sept plafonds ; les « coefficients de révision » que le conseil d'administration pouvait fixer avant 1977 (décret n° 51-721, article 22, § 5), dont on ne sait s'ils l'ont été ; les années arrondies à l'année entière inférieure (article 23, § 3) ; les services d'avant le 1er juillet 1939, comptés à 95 % pour les clercs en fonctions en 1937 (article 45), et ceux d'avant 1937, que le modèle ne compte pas ; la révision au 1er juillet 1951 des pensions déjà servies (article 48) ; la liquidation anticipée de 1939, réduite au tarif de la rente (article 26). Le décret n° 77-44 garde à l'assurée partie à cinquante-cinq ans avec vingt-cinq années les soixantièmes jusqu'à 70 %, jusqu'à ce que le décret n° 78-780 l'abroge (article 1er, JO du 26 juillet 1978) : le modèle lui sert les cinquantièmes dès 1977. En Alsace-Moselle, la pension que le modèle calcule réunit celle du régime général et le complément de la caisse. Le total est celui des autres départements de juillet 1951 à 1990, où la caisse servait tout et touchait la pension du régime général (décret n° 51-722, article 7), et depuis le 24 août 2008, où elle verse la différence (décret n° 90-1215, article 130). Entre les deux, le complément avait sa formule, que le modèle ne sert pas : 0,667 % du salaire moyen par année sous le plafond, 2 % au-dessus. Le modèle compte aussi en entier les services d'avant juillet 1951, que le décret n° 51-722 prend à 95 % (article 5). |
| Régime spécial de retraite de la Banque de France (`banque_de_france`) | spécial | depuis 1806, fermé en 2023 | ✅ modélisé | `agent_banque_de_france` |  |
| Régime de retraite du personnel de l'Opéra national de Paris (`opera_de_paris`) | spécial | depuis 1698 | ✅ modélisé | `personnel_opera` |  |
| Régime de retraite du personnel de la Comédie-Française (`comedie_francaise`) | spécial | depuis 1812 | ✅ modélisé | `personnel_comedie_francaise` |  |
| Régime de retraite du personnel du port autonome de Strasbourg (`port_strasbourg`) | spécial | depuis 1873, fermé en 2015 | ◐ partiel | `agent_port_strasbourg` | Le règlement de retraite est un acte de l'établissement, absent de LEGI et du JORF, qui ne portent que le décret constitutif de 1925 (LEGIARTI000021290664), l'affiliation au régime local d'Alsace-Moselle (L. 325-1, LEGIARTI000006742525), la liste des régimes spéciaux de 2014 (JORFARTI000029964983) et des décrets de compensation : un seul jeu de règles pour 1930-2026, au niveau `estimee`. L'étude d'impact de 2020 en cite ce que la fiche ne sert pas : le départ à cinquante-huit ans, avec trente-cinq ans de services effectifs, de l'agent titularisé dans le cadre ouvrier avant le 1er janvier 1995 ; un minimum de pension, 1 013,04 € par mois en 2019 pour une carrière complète (règlement, article 8, VI) ; et la retenue presque nulle des agents embauchés avant 1984 (0,84 % en 2018, 2,73 % en 2025), que le modèle compte au taux des autres depuis 1984. Les taux d'avant 2018 sont déduits, non lus. La durée du taux plein est peut-être passée de 37,5 à 40 ans : c'est ce que donnerait le rapport de 2024 de son commissaire aux comptes, vu seulement dans un extrait de moteur de recherche. |
| Régime de retraite du personnel de la SEITA (`seita`) | spécial | depuis 1935, fermé en 1980 | ◐ partiel | `agent_seita` | Le départ à cinquante-cinq ans des ouvrières qui ont trente ans de services (décret n° 62-766, article 110) n'est pas porté. La pension se calcule sur une fraction du traitement le plus élevé de trois années consécutives, comptée pour moitié au-delà d'un plafond (article 117) : le modèle prend pour tous neuf dixièmes du traitement des six derniers mois, la fraction des ouvriers, quand les catégories au-dessus ont 88, 80 ou 75 %, et il ignore ce plafond. |
| Caisse autonome mutuelle de retraites des agents des chemins de fer secondaires d'intérêt général, des chemins de fer d'intérêt local et des tramways (CAMR), puis la CNAV depuis le 1er octobre 1992 (`chemins_fer_secondaires`) | spécial | depuis 1922, fermé en 1954 | ◐ partiel | `agent_chemins_fer_secondaires`, `agent_chemins_fer_secondaires_actif` | Ce qui reste à lire. La date d'effet des seuils du décret n° 55-1617, imprimée « 1er janvier 1944 », lue 1954. Le minimum des pensions entrées en jouissance au second semestre 1986, qu'aucun texte lu ne fixe : l'arrêté du 16 juin 1986 abroge la somme que celui du 20 février fixait, et celui du 3 octobre ne la récrit pas. Les indemnités de cherté de vie de 1953, présumées celles de 1952 faute de texte trouvé, et celles de 720 et 360 F, servies de juin 1938 au plus tôt à novembre 1941. L'arrêté qui classe les emplois en catégories A et B. L'arrêté du 14 janvier 1954, qui n'est pas aux numéros du 16 au 21 janvier 1954, n'est plus cherché : ses majorations provisoires viennent en déduction du rappel d'arrérages de la nouvelle liquidation (loi n° 53-1327, article 12, I). Tout le reste est lu, au fac-similé du Journal officiel quand l'index n'en a que la notice ou ne le porte pas : les seuils de l'écrêtement de 1949 à 1992 (ceux de 1952 et 1953 au décret n° 52-821), les coefficients de majoration des salaires de 1954 à 1983, le minimum de 1970 à 1992, les coefficients de revalorisation de 1956 à 1992, les indemnités de cherté de vie de décembre 1941 à 1952 (dont les ordonnances du 29 novembre 1944 et du 21 septembre 1945, la loi n° 48-487 et le décret n° 51-427), les taux de cotisation de 1932, 1933, 1942, 1943, 1955 (loi n° 55-359, article 49), 1970, 1974 et 1977, l'article 18 d'origine et sa rédaction du décret n° 60-142, sans date d'effet, en vigueur le 19 février 1960, lendemain de sa publication, la loi n° 51-1081, qui autorise la caisse à majorer les rentes viagères de l'article 17. Le moteur sert aux pensions du régime les arrêtés de révision de la caisse de 1956 au 1er octobre 1992, puis la série du régime général, aucune revalorisation en 1954 ni en 1955 ; avant 1954, au lieu des indemnités de cherté de vie et de la nouvelle liquidation, la série du régime général (fiche revalorisation_chemins_fer_secondaires). Le périmètre, enfin : le décret du 9 décembre 1933 (l'index le date du 9 novembre) étend la loi aux régies et entreprises de transports en commun automobiles sur route qui ont le caractère d'un service public, et aux entreprises qui concourent directement à l'exploitation, sans affiliation antérieure au 1er avril 1932 ; le décret-loi du 17 juin 1938, aux services publics automobiles de voyageurs et de marchandises, l'affiliation attendant un décret (article 2), qui n'a sans doute jamais paru : la loi n° 50-1010 du 19 août 1950 étend de nouveau la loi aux agents des services publics réguliers de voyageurs et de marchandises, par un règlement d'administration publique qu'une question orale au Conseil de la République dit encore à paraître en janvier 1954 (Journal officiel du 21 janvier 1954, p. 810, n° 445), et le décret n° 54-953 l'abroge, « dont les dispositions ne recevront pas application » (article 6). Les statuts du site ne nomment que le rail et le tramway. |
| Régime de retraite des transports en commun de la région lyonnaise (TCRL) | spécial | — | ⊘ hors champ | — | Un régime d'agents entrés avant 1954 : une cinquantaine de pensions en 2022, avec celles du chemin de fer de La Mure, et plus de carrière à simuler. Aucun règlement n'est dans l'index. |
| Régime de retraite du chemin de fer de La Mure | spécial | — | ⊘ hors champ | — | Un régime d'agents entrés avant 1954 : une cinquantaine de pensions en 2022, avec celles des transports lyonnais, et plus de carrière à simuler. Aucun règlement n'est dans l'index. |
| Régime des cultes (CAVIMAC) (`cavimac`) | spécial | depuis 1979 | ✅ modélisé | `ministre_du_culte`, `membre_congregation` |  |
| Régime d'allocation viagère des gérants de débits de tabac (RAVGDT) (`gerants_debits_tabac`) | spécial | depuis 1963 | ◐ partiel | `gerant_debit_tabac` | Le revenu saisi tient lieu de remises sur les tabacs, et cotise en entier au régime des commerçants, alors que l'administration laisse le débitant en ôter ses remises ; la cotisation au présent régime ignore le plafond de remises de l'article 6 jusqu'en 2005. Les points d'avant l'exercice 2005 se comptent aux tranches de chaque arrêté, mais le coefficient de référence, que rien ne publie, est estimé par le prix du tabac, et la valeur du point de 1964 à 2005 par les limites des tranches. Les services d'avant 1963 ne donnent aucun point ; le taux d'avant 1990 est projeté. |
| Caisse des retraites de l'Imprimerie nationale | spécial | 1927-2013 | ⊘ hors champ | — | Régime éteint : les documents budgétaires du programme 195 comptent dix affiliés en 2007 et constatent l'extinction fin 2013 « avec le décès du dernier pensionné » ; aucun assuré vivant n'y a de droit, il n'y a rien à simuler. |
| Régime spécial de retraite du Crédit foncier de France | spécial | 1930-1988 | ⊘ hors champ | — | Transféré au régime général au 1er janvier 1989, pensions et cotisants compris : les droits acquis avant 1989 deviennent une rente forfaitaire du régime général, la moitié du plafond de 1988 pour cent cinquante trimestres (décret n° 89-157, fiche `credit_foncier_transfert_1989`), et le reste est une retraite d'entreprise, servie par assureurs depuis 2009. Le dépôt n'a pas le barème du régime spécial d'avant 1989 (décret du 6 août 1931). |
| Régime de retraite des personnels de l'ORTF | spécial | depuis 1964, fermé en 1975 | ⊘ hors champ | — | Régime en extinction, sans cotisant depuis 1975 : douze allocataires au 1er juillet 2026. Les agents de l'Office relevaient du régime général et de l'IGRANTE, puis de l'Ircantec ; le seul droit propre de l'Office est la position spéciale des agents nés en 1919 ou avant, puis leurs « allocations supplémentaires de retraite » (loi n° 74-696, article 30 ; arrêté du 26 juin 1980 ; fiche `ortf_position_speciale_1974`) : 30 000 euros prévus pour 2027. |
| Régime de retraite des régies ferroviaires d'outre-mer (CRRFOM) | spécial | — | ⊘ hors champ | — | Un régime en extinction, géré par l'État depuis 1993, dont la Cnav assure l'équilibre depuis 2025 (L. 134-3, 3°, j) : il n'y a plus de carrière à simuler. Son règlement, approuvé en 1996, n'est pas publié (fiche `regies_ferroviaires_pensions_en_extinction`). |
| Régimes de retraite complémentaire du personnel des Journaux officiels | spécial | depuis 1905, fermé en 2025 | ✚ à modéliser | — | Rien n'est porté. Il faudrait le service journalier de référence de la presse quotidienne nationale, année par année, que la convention collective fixe et que le Journal officiel ne publie pas ; les statuts d'avant 2025, que l'index ne porte pas ; et un statut pour ce personnel, que le menu range aujourd'hui avec les salariés du privé. Le texte ne dit pas que les services comptés par année de présence font une pension annuelle : la dépense de 2024 le laisse déduire. |
| Régimes de retraite complémentaire des pilotes maritimes, station par station | spécial | depuis 1928 | ✚ à modéliser | — | Aucun règlement de caisse n'a été trouvé publié : le préfet de région les arrête, et les règlements locaux lus, ceux de la Loire et de Lorient, y renvoient sans les reproduire. Il faudrait, station par station, les conditions d'âge et de service, le taux de la pension et la part des recettes que la caisse prend, puis la recette partagée entre les pilotes. Aucun statut ne distingue le pilote des autres marins. |
| Régimes de retraite des chemins de fer d'Algérie, du Maroc, de Tunisie et du Méditerranée-Niger | spécial | — | ⊘ hors champ | — | Des régimes de rapatriés, dont les derniers agents ont été recrutés avant les indépendances de 1956 et de 1962 : il n'y a plus de carrière à simuler. Leurs règlements ne sont pas dans l'index, qui n'en porte que les notices, et la loi de 1985 renvoie aux règles de la SNCF, que la fiche `sncf` décrit. |
| Régime de retraite des transports urbains de Tunisie et du Maroc | spécial | — | ⊘ hors champ | — | Un régime de rapatriés, dont les derniers agents ont été recrutés avant l'indépendance de la Tunisie et du Maroc, en 1956 : une cinquantaine de pensions prévues en 2023, et plus de carrière à simuler. Aucun règlement n'est dans l'index. |
| Régime de retraite des industries électriques et gazières d'Algérie, du Maroc et de Tunisie | spécial | — | ⊘ hors champ | — | Un régime de rapatriés : la garantie de l'État couvre des services faits en Algérie, au Maroc et en Tunisie, et il n'y a plus de carrière à simuler. Aucun règlement de ces entreprises n'est dans l'index, et la loi de 1985 renvoie aux règles des électriciens et gaziers, que la fiche `ieg` décrit. |
| Prestation de fidélisation et de reconnaissance des sapeurs-pompiers volontaires | spécial | depuis 2005 | ⊘ hors champ | — | Une prestation financée par les collectivités, sans cotisation du bénéficiaire : ce n'est pas un régime de retraite au sens du modèle. De 2005 à 2015, le volontaire cotisait, et la loi lui a rendu ce qu'il avait versé. |
| Régime spécial d'assurance vieillesse du personnel de la chambre de commerce et d'industrie de Paris (`cci_paris`) | spécial | 1949-2006 | ◐ partiel | `agent_cci_paris` | L'agent de la chambre (statut `agent_cci_paris`) a sa pension du régime spécial pour une date d'effet d'avant 2006 : 2 % par annuité d'avant 1998, 1,8 % depuis, sur l'indice des 1,5 à 5 meilleures années, au titre A à soixante ans après la durée de service de sa génération, au titre B à soixante-cinq ans, à soixante avec quinze ans et 150 trimestres jusqu'en 2002 ou sans le taux plein du régime général avec un abattement, ou depuis novembre 1999 avec le taux plein sans abattement (lecture retenue) ; dès cinquante-sept ans depuis le 1er juillet 1998, et la mère de trois enfants à tout âge depuis 1998 ; depuis 2006, ses années sont rétablies au régime général et aux complémentaires. Manquent : le plancher de l'indice 373 et le plafond de l'indice 1 098, faute de la série du point parisien ; le plafond de 80 % de la dernière rémunération ; la majoration pour enfants, servie à tort au titre B (« Aucune bonification ni majoration », titre B, art. 3) ; les départs anticipés de l'inapte et de l'invalide, et ceux d'avant le 1er juillet 1998 ; les bonifications pour enfants ; depuis 2006, les années de la chambre sans salaire (invalidité, service national), qui restent au régime spécial au lieu d'être rétablies (décret n° 2006-1748, art. 4) ; la revalorisation par le point des actifs ; la rente de 2006 des pensionnés et la part de la chambre ; le règlement d'avant 1998 et les taux d'avant le 1er février 1991, supposés. |
| Régime spécial de sécurité sociale de la Compagnie générale des eaux (`compagnie_generale_eaux`) | spécial | 1930-1990 | ◐ partiel | `agent_compagnie_generale_eaux` | La rente du régime général de l'agent non liquidé en 1991 est servie : 64 650 F par an au 1er janvier 1991 pour cent cinquante trimestres, en cent-cinquantièmes au-dessous, sans décote, revalorisée comme les pensions du régime général, à côté de la pension de droit commun des années d'après 1990, ses trimestres comptant pour le taux. Manquent : la pension du règlement des retraites jusqu'en 1990 (âge, durée, taux), dont les quatre arrêtés de 1984 à 1988 ne publient que la retenue du salarié, supposée ici égale à la rente ; l'allocation de la compagnie au compte des retraites (article 53), qu'il faudrait aux comptes notionnels ; l'accord d'entreprise substitué à la convention collective du 22 mai 1969 et la caisse de retraites « dite caisse chapeau » qui servent le complément de la compagnie depuis 1991 (IV de l'article 17), non servi ; l'avenant du 24 septembre 1991 qui étend aux cadres la convention de 1947 ; la durée de date à date de la rente et le décompte du temps partiel (49/91, § 12), comptés ici par trimestres civils ; la région lyonnaise, sortie du régime au 1er janvier 1971, qui se saisit en salarié du privé. La fiche `compagnie_generale_eaux_transfert_1991` décrit la rente au jour, version par version, et ses sept exemples. |
| Régime spécial de retraite de l'ancienne chambre de commerce et d'industrie de Roubaix (`cci_roubaix`) | spécial | 1911-1997 | ◐ partiel | `agent_cci_roubaix` | La rente garantie de l'affilié non liquidé en 1998 est servie : 62 150 F pour cent cinquante trimestres, en cent-cinquantièmes au-dessous, sans décote, revalorisée comme les pensions du régime général, à côté de la pension de droit commun. Manquent : le règlement du régime spécial, d'où se tirent la pension d'avant 1998 (supposée égale à la rente) et le complément de l'Arrco et de l'Agirc qui la refait depuis (non servi) ; la durée de date à date de la rente (décret n° 98-183, art. 5, 1°), comptée ici par trimestres civils. La fiche `cci_roubaix_transfert_1998` décrit les rentes, version par version. |
| Régime de retraite du personnel statutaire de la CANSSM (« retraite des statutaires ») (`canssm_personnel`) | spécial | depuis 1947, fermé en 2005 | ◐ partiel | `agent_statutaire_canssm` | Le statut n'est publié que dans la rédaction que l'arrêté du 13 novembre 2009 transpose à la Caisse des dépôts : ses rédactions d'avant le 21 septembre 1993 ne sont pas lues, ni le taux de la retenue de l'agent d'avant le 1er juillet 1991, que la fiche suppose égal à celui de l'État. Le statut renvoie au code des pensions sans date : la fiche lit ce renvoi au jour de la pension, comme la Caisse des dépôts écrit appliquer « la législation » du code et revalorise comme l'État, sans que la caisse publie l'âge et la durée qu'elle oppose. Le modèle ne saisit ni l'option pour la convention collective de la Caisse des dépôts, ni le statut de l'agent contractuel de la caisse ; la complémentaire « du type IRCANTEC » est servie par l'Ircantec, faute de son règlement. La contribution de l'employeur n'a pas de taux avant 2007 : la caisse inscrivait les pensions à son budget de gestion administrative. |
| Régimes de retraite du personnel titulaire des ports autonomes de Bordeaux, du Havre et de Marseille | spécial | — | ✚ à modéliser | — | La garantie de Marseille et du Havre se lit, et ne se calcule pas : la caisse paie la différence entre la pension du règlement et ce que servent, pour les mêmes années, le régime général et la complémentaire, un mécanisme que le moteur n'a pas. Les agents qui y ont droit étaient en poste avant juillet 1959 ou avant 1962 : ils ont plus de quatre-vingts ans. Restent inconnus les règlements d'avant (Marseille, 26 décembre 1945, et docks, 13 août 1938 ; Le Havre, 31 octobre 1957) et ce que le décret n° 52-286 a laissé de celui de Bordeaux. |
| Pension statutaire et complément de pension des anciens agents de la SUDAC | spécial | — | ⊘ hors champ | — | Un avantage d'entreprise, non un régime légal : la pension statutaire d'un concessionnaire de la Ville de Paris, réduite à un complément différentiel au-dessus du régime général et des complémentaires, que la Caisse des dépôts verse aux anciens agents, à la charge de la Ville. Les droits de base sont ceux du régime général. |
| Régime de retraite du personnel sédentaire de la Compagnie générale maritime et financière (CRCGMF) | spécial | — | ⊘ hors champ | — | Une retraite d'entreprise, devenue supplémentaire : la caisse est une institution de retraite supplémentaire depuis 1995, au-dessus des régimes obligatoires du personnel à terre, et le modèle ne décrit que les régimes légalement obligatoires. Son règlement n'est pas publié, et l'index ne dit pas quel régime de base couvrait ce personnel avant 1990. |
| Régime de retraite du chemin de fer franco-éthiopien (CRCFE) | spécial | — | ⊘ hors champ | — | Caisse d'une compagnie concessionnaire en Éthiopie, dont l'État paie les pensions des retraités français depuis la loi du 12 juillet 1977 : huit pensionnés en 2019, âgés de 82 à 101 ans, et seules des réversions se liquident encore, sur le règlement de la compagnie figé au 12 juillet 1977. Il n'y a plus de carrière à simuler. |

## Non-salariés non agricoles

| Régime | Famille | Période | Couverture | Statuts | Ce qui manque, ou pourquoi |
|---|---|---|---|---|---|
| Régime de base des artisans (Cancava) (`cancava`) | non-salariés | 1949-2006 | ✅ modélisé | `artisan`, `conjoint_collaborateur_artisan` |  |
| Droits en points d'avant 1973 du régime de base des artisans (`cancava_avant_1973`) | non-salariés | depuis 1949, fermé en 1972 | ✅ modélisé | `artisan` |  |
| Régime de base des industriels et commerçants (Organic) (`organic`) | non-salariés | 1949-2006 | ✅ modélisé | `commercant`, `conjoint_collaborateur_commercant`, `gerant_debit_tabac`, `micro_entrepreneur` |  |
| Droits en points d'avant 1973 du régime de base des industriels et commerçants (`organic_avant_1973`) | non-salariés | depuis 1949, fermé en 1972 | ✅ modélisé | `commercant`, `gerant_debit_tabac`, `micro_entrepreneur` |  |
| Régime social des indépendants (`rsi`) | non-salariés | 2006-2020 | ✅ modélisé | `artisan`, `commercant`, `conjoint_collaborateur_artisan`, `conjoint_collaborateur_commercant`, `gerant_debit_tabac`, `micro_entrepreneur` |  |
| Régime complémentaire obligatoire des artisans (`rco_artisans`) | non-salariés | 1979-2013 | ✅ modélisé | `artisan`, `conjoint_collaborateur_artisan` |  |
| Nouveau régime complémentaire des industriels et commerçants (`nric`) | non-salariés | 2004-2013 | ✅ modélisé | `commercant`, `conjoint_collaborateur_commercant`, `gerant_debit_tabac`, `micro_entrepreneur` |  |
| Régime complémentaire des conjoints des industriels et commerçants (Organic, 1973-2003) (`organic_conjoints_batiment`) | non-salariés | 1973-2004 | ◐ partiel | `commercant`, `gerant_debit_tabac`, `micro_entrepreneur` | La cotisation est portée, lue de 1973 à 2003 : le forfait de 50 F de 1973 et 1974 (décret n° 75-455), sans l'exonération de l'assuré dont le revenu n'excède pas le tiers du plafond, puis 0,50 % et 1,82 %, sans l'exonération du pensionné seul (depuis 1977). La majoration de la pension de base de l'assuré dont le conjoint a 65 ans à la date d'effet (50 % jusqu'en 1998, 25 à 50 % de 1999 à 2003) est servie (fiche organic_conjoints_prestations) ; ne le sont pas la majoration qui s'ouvre après la date d'effet, le complément qui porte la réversion à 75 %, ni, depuis 2004, les points du NRCO puis du RCI que la loi de 2003 en a tirés au compte de l'assuré. |
| Régime complémentaire des entrepreneurs du bâtiment et des travaux publics (1950-1998) | non-salariés | 1950-2023 | ✚ à modéliser | `commercant` | Rien n'est porté. La cotisation est assise sur les salaires que l'entrepreneur déclarait aux caisses de congés payés pour son personnel : 1 % en 1950, cotisation générale comprise ; 1 % de cotisation complémentaire en 1958, de 135 à 1 800 points par an ; six classes en 1963 ; une cotisation de valorisation en 1967 ; 1,2 % au 1er juillet 1969 (décrets lus au fac-similé du JO). La carrière individuelle du modèle ne connaît pas ces salaires, et le prix du point (article 9 du règlement statutaire), le taux de la cotisation de valorisation et la valeur de service du point ne sont pas au JO : règlements statutaires de la caisse, celui de 1999 au Bulletin officiel. |
| Régime complémentaire des indépendants (`rci`) | non-salariés | depuis 2013 | ✅ modélisé | `artisan`, `commercant`, `conjoint_collaborateur_artisan`, `conjoint_collaborateur_commercant`, `gerant_debit_tabac`, `micro_entrepreneur`, `liberal_non_reglemente` |  |
| Régime micro-social des micro-entrepreneurs | non-salariés | depuis 2009 | ↪ portée par un statut | `micro_entrepreneur` | Le statut `micro_entrepreneur` route les régimes du commerçant sur le revenu reconstitué (chiffre d'affaires après abattement). Depuis 2023, les trimestres se valident sur le revenu que la cotisation achète, taux global, part de base et taux de base, et le compte notionnel porte la part de base et la part complémentaire du forfait (`legislation/micro_social.yaml`, D. 613-4, D. 613-6, circulaire Cnav n° 2024-23) ; le barème sur le revenu abattu s'en écartait de +39 % pour le libéral de 2023, de +13 à +15 % pour la Cipav de 2023 à 2025. Ce revenu cotisé est aussi celui du revenu annuel moyen (R. 351-29, I, B, et D. 634-3 ; R. 634-1 jusqu'en 2025), et ses parts achètent ses points de RCI, de CNAVPL et de Cipav (règlement du RCI, articles 3 et 47 ; D. 643-1). La saisie prend le chiffre d'affaires et l'activité (champ « micro »), l'abat de 71, 50 ou 34 % (L. 613-7, II) et route la Cipav vers les régimes du libéral. Depuis 2018, la table porte les clefs de la Cnav (circulaire n° 2025-20), depuis 2019 la répartition de la Cipav (D. 131-5-3), de 2017 à 2019 les seuils que la caisse publie, le forfait allant d'abord à la CSG, à la CRDS et à la maladie (L. 613-9, D. 133-4), et de 2009 à 2015 la compensation de l'État (L. 133-6-8-2, D. 131-6-4). Non portés : en 2016, ni seuil ni clef, où le revenu abattu valide ; en 2016 et 2017, les clefs, où le barème approche le forfait ; de 2017 à 2019, la part de base de cet ordre dans le revenu annuel moyen et le compte ; la règle de la CNAVPL pour la Cipav avant 2023 ; l'arrondi des points du RCI à l'entier ; la location de meublés de tourisme (D. 613-4, c : 6 % des recettes ; D. 613-6 : 50,20 % à la base et 18,60 % au RCI en 2026), que la saisie n'offre pas. |
| Régime de base des professions libérales (CNAVPL) (`cnavpl`) | libéral | depuis 1949 | ◐ partiel | `profession_liberale`, `liberal_non_reglemente`, `auxiliaire_medical`, `pharmacien`, `expert_comptable`, `agent_general_assurance`, `notaire`, `notaire_alsace_moselle`, `veterinaire`, `officier_ministeriel`, `chirurgien_dentiste_ou_sage_femme`, `medecin_liberal`, `medecin_liberal_secteur_2`, `sage_femme`, `biologiste_liberal`, `artiste_auteur`, `auteur_dramatique`, `auteur_lyrique` | Le libéral non réglementé installé depuis 2019 relève du régime général et du RCI, celui installé avant reste à la CNAVPL et à la Cipav : le statut `liberal_non_reglemente` le route ainsi, à la date d'installation. Le droit d'option de 2019 à 2023, par lequel un affilié d'avant pouvait rejoindre la sécurité sociale des indépendants, n'est pas porté ; ni la cotisation de la CNAVPL sur les revenus d'avant 1949, qui n'existait pas. Les cent points que D. 643-1 attribue au trimestre d'un accouchement sont servis depuis le 4 décembre 2026 (fiche `cnavpl_points_d_accouchement`). |
| Complémentaire des médecins (CARMF) (`carmf_complementaire`) | libéral | depuis 1949 | ✅ modélisé | `medecin_liberal`, `medecin_liberal_secteur_2` |  |
| Complémentaire des chirurgiens-dentistes et des sages-femmes (CARCDSF) (`carcdsf_complementaire`) | libéral | depuis 1949 | ◐ partiel | `chirurgien_dentiste_ou_sage_femme`, `sage_femme` | Les statuts d'avant 2007, publiés au Bulletin officiel, ne sont pas lus : avant le 11 octobre 2007 la fiche garde la règle d'âge du régime de base. Le tableau de minoration de 2011 et de 2012, publié en image, est transcrit dans la fiche `carcdsf_minoration_age_seul`. Les cotisations achètent des points au prix de l'année (valeurs_point.csv), servis à la valeur que la caisse publie ; le nombre de points d'avant 1981 (douze présumés), le prix des années 1983, 1986 à 1988 et 1991 et la valeur de service d'avant 1999 et de 2006, 2013 à 2016, 2018 et 2019 sont présumés ou interpolés. |
| Complémentaire des pharmaciens (CAVP) (`cavp_complementaire`) | libéral | depuis 1949 | ◐ partiel | `pharmacien`, `biologiste_liberal` | La cotisation de référence est lue au décret de chaque année de 2009 à 2025, et à la caisse pour 2008 et 2026 ; avant 2008, le conseil d'administration la fixait sans texte publié, et la fiche reconduit le forfait de 2008 par les prix. La valeur du trimestre est lue de 2008 à 2026, sauf 2009 à 2011 et 2014-2015, interpolées ; avant 2018, et en 2019 et 2021, c'est celle des nés jusqu'en 1952, divisée par 0,96. Rien n'est consolidé avant 1978 ; la règle qui valide un trimestre dans l'année d'affiliation ou de cessation n'est pas lue ; le volet en capitalisation n'est pas chiffré (fiches `cavp_capitalisation` et `cavp_capitalisation_rente`). L'assiette originelle de 1949, le prix de vente des spécialités, est lue mais ne se chiffre pas : ni l'arrêté de taux ni le chiffre d'affaires. |
| Complémentaire des auxiliaires médicaux (CARPIMKO) (`carpimko_complementaire`) | libéral | depuis 1956 | ✅ modélisé | `auxiliaire_medical` |  |
| Complémentaire des vétérinaires (CARPV) (`carpv_complementaire`) | libéral | depuis 1950 | ◐ partiel | `veterinaire` | Dix périodes suivent les onze versions de l'article 2 du décret n° 50-1318 (actes médicaux par âge de 1950 à 1996, classes de revenu en actes de 1997 à 2014, points depuis 2015). Aucun texte lu n'écrit les points d'avant 1997, déduits du décret n° 97-1112 et des statuts captés en 2013 (4 par an, 8 depuis le 1er juillet 1967, 12 depuis 1982) ; ni l'acte d'avant 2000, ramené aux prix, qui ne joue que sur la cotisation et sur les bornes de 1997 à 1999 (`classes_cotisation_epoques.yaml`). La règle d'âge — taux plein à 65 ans, 1,25 % par trimestre avant, que la durée n'annule pas — est lue dans les statuts captés en 2013 et dans ceux de 2021, et supposée la même avant 2006 ; la bonification pour trois enfants n'est servie que depuis le 1er août 1999. Les classes facultatives, les classes réduites et les rachats, sur demande, n'entrent pas. |
| Complémentaire des agents généraux d'assurance (CAVAMAC) (`cavamac_complementaire`) | libéral | depuis 1968 | ◐ partiel | `agent_general_assurance` | L'assiette est reconstituée par un facteur moyen de commissions, qui ne décrit aucun assuré en particulier, et plafonnée à treize plafonds de la sécurité sociale, quand le texte la borne d'un plancher et d'un plafond propres. La valeur de service est publiée en 2009, en 2018 et depuis 2022, et ses hausses depuis 2005 ; le coefficient de référence, en 2009, en 2018 et depuis 2023. Les autres se tirent du rendement technique : 5,04 % depuis 2005, celui que la CNAVPL a tracé pour le COR de 2000 à 2004, et celui de 2000, 5,84 %, avant. Les statuts d'avant le 1er juillet 2011, au seul Bulletin officiel, ne sont pas lus : la minoration et la majoration d'âge y sont celles que la CNAVPL décrit en mars 2009. Le capital unique versé sous 1 500 points (statuts de 2011, article 21 ; règlement de 2026, article 10 ; fiche `capital_unique_cavamac`) est compté au départ, à la valeur de service de la date d'effet, quand le texte le verse au plus tôt à l'âge du taux plein, à la valeur de la date de la demande ; la réversion qu'il exclut n'est pas retirée. La longue carrière n'a ses 15 % que quand la base ouvre le départ avant l'âge légal : ni l'assuré qui part après son âge légal et avant 64 ans, ni le refus de liquider avant 62 ans (avant l'âge légal jusqu'au 31 décembre 2023) ne sont servis. La cotisation de l'année de cessation, « due intégralement jusqu'au 31 décembre » depuis le 1er juillet 2011 (statuts de 2011, article 6), l'est aussi avant au modèle, les statuts d'avant n'étant pas lus. Ni la cotisation facultative de fin de carrière (article 9) ni l'année de radiation du conjoint collaborateur, elle aussi « due intégralement » (article 5), ne sont portées. |
| Complémentaire des experts-comptables et commissaires aux comptes (CAVEC) (`cavec_complementaire`) | libéral | depuis 1953 | ◐ partiel | `expert_comptable` | L'expert-comptable salarié inscrit à l'ordre n'a pas de statut. En plus du régime général et de l'Agirc-Arrco, il cotise ici en classe C, ou en classe D s'il le choisit avec son employeur, quel que soit son salaire, depuis 2008. La classe C donne 284 points par an jusqu'en 2025, 334 depuis 2026 pour 5 554 €, dont 60 % à la charge de l'employeur. Chaque année y vaut 393 €, puis 463 €, de pension par an au point de 2026 (1,3850 €). Ce que les salariés payaient avant 2008 n'a pas été lu. |
| Complémentaire des officiers ministériels (CAVOM) (`cavom_complementaire`) | libéral | depuis 1979 | ◐ partiel | `officier_ministeriel` | Le régime par classes de 1979 à 2015 (décret n° 79-265, art. 2) est servi classe par classe, mais ses bornes de revenu, fixées par les statuts hors index, ne sont connues que pour 2009 et 2014 et ramenées au plafond avant 2009 ; la classe de 1979, la classe B pour tous, ne dépend pas du revenu, et l'option n'est pas servie. La valeur de service est publiée en 2009, 2018, 2021, 2023, 2024, 2025 et 2026 ; celle de 2000 à 2008 est lue sur un graphique de la CNAVPL, et un départ d'avant 2000 reçoit celle de 2000 ramenée aux prix. Les régimes des huissiers (1953) et des officiers ministériels (1955), que le décret remplace, lus au Journal officiel, ne sont pas portés : en classe I, l'officier ministériel qui n'est pas huissier y acquiert 92 points de 1956 à 1978. |
| Complémentaire de la Cipav (`cipav_complementaire`) | libéral | depuis 1979 | ✅ modélisé | `profession_liberale`, `liberal_non_reglemente` |  |
| Complémentaire des notaires (CPRN), section C (`cprn_complementaire`) | libéral | depuis 1949 | ◐ partiel | `notaire`, `notaire_alsace_moselle` | La section B, par classes, est la fiche cprn_section_b, servie au plancher. La section C est assise sur le revenu de l'année même, plutôt que sur la moyenne des produits des exercices N-4 à N-2 dans la limite de trois fois celle du notariat. Les versions de 1983, 2005 et 2014 de l'article 2 du décret n° 49-578 datent la section C à 4,5 % des produits de l'office, mais rien n'est consolidé avant 1983 ; les statuts d'avant 2014 ne sont pas dans l'index. |
| Complémentaire des notaires (CPRN), section B (`cprn_section_b`) | libéral | depuis 1962 | ◐ partiel | `notaire`, `notaire_alsace_moselle` | Depuis 2014, la classe suit les produits de l'office, rangés par des bornes que le conseil d'administration fixe sans les publier : le modèle s'en tient à la classe 1, sûre les six premières années, plancher au-delà. Avant 2014, la classe est un choix, que le modèle ne prête pas : il sert la classe d'office. Les montants d'avant 2002, les valeurs de service d'avant 2004 et les coefficients d'âge de la cotisation du notaire assermenté avant 2014 ne sont pas lus. |
| Régime complémentaire spécial des notaires d'Alsace-Moselle (CPRN) (`cprn_colmar_metz`) | libéral | depuis 1951 | ◐ partiel | `notaire_alsace_moselle` | Le taux n'est publié que depuis 2022 : 3,60 %, que la fiche reconduit jusqu'en 1951 ; les cotisations encaissées le confirment depuis 2016. LES PENSIONS D'APRÈS JUILLET 2026 SONT UNE LECTURE : le règlement ne dit plus l'allocation « en principe égale » à celle de la section C, mais aucun texte lu ne le relève, et le représentant de ces notaires dit encore, ce mois-là, que leur supplément « est égal à l'allocation de la Section C » (Fil d'info n° 21, p. 8). Si l'égalité demeure, ces pensions sont sous-estimées de 2 à 8 % selon l'année du départ. Leurs points d'avant 2020, où la caisse ne donne pas de prix du point à ce régime, sont pris égaux à ceux de la section C ; un relevé de points trancherait. Comme à la section C, le revenu de l'année tient lieu de la moyenne des produits des exercices N-4 à N-2, et le minimum de points, qui ne joue que pour les pensions d'avant, n'est pas servi. L'allocation supposait d'avoir fini sa carrière en Alsace-Moselle : le modèle ne le vérifie pas, et ne compte à qui a changé de ressort que ses années d'Alsace-Moselle. Le décret de décembre 2026 sur les paramètres de l'année ne dit rien de ce régime : le taux de 2026 vient de la caisse, et son prix du point est celui de la section C, comme de 2020 à 2025. |
| Caisse de retraite de l'enseignement, des arts appliqués, du sport et du tourisme (CREA) | libéral | 1949-2004 | ⊘ hors champ | — | Section de la CNAVPL dès l'organisation de 1949 (professeurs de musique et musiciens, artistes hors L. 631-1), nommée CREA en 1977 et fondue dans la Cipav au 1er janvier 2004, qui a repris ses affiliés et leurs points ; le statut `profession_liberale` route vers la Cipav sur toute la période, et le barème propre de la CREA n'est pas au Journal officiel, qui n'a que l'arrêté de 1952 sur ses taux et les arrêtés d'approbation de ses statuts. Les artistes-auteurs que la loi du 31 décembre 1975 a passés au régime général en 1977 cotisaient jusque-là aux deux mêmes sections : leurs droits de base sont servis par l'IRCEC, et le modèle les porte à la fiche `cnavpl`. |
| Prestation complémentaire de vieillesse des médecins conventionnés (ASV) (`asv_conventionnes`) | libéral | depuis 1972 | ◐ partiel | `medecin_liberal`, `medecin_liberal_secteur_2` | La fiche porte les médecins ; les auxiliaires médicaux et les chirurgiens-dentistes ont la leur depuis le 14 octobre 2026 (asv_auxiliaires_medicaux, asv_chirurgiens_dentistes, action 138, étape 18), et les sages-femmes et les directeurs de laboratoire depuis le même jour (asv_sages_femmes, asv_directeurs_laboratoire). En secteur 1, les caisses paient les deux tiers, que le compte notionnel reçoit comme une part patronale ; en secteur 2, statut à part depuis le même jour, le médecin paie tout, et le compte le porte comme sa cotisation. Le forfait de 2017 à 2024, revalorisé sur le revenu moyen des médecins, est projeté sur les prix depuis 2016. Le tarif de la consultation, base du forfait jusqu'en 2011, n'est pas une série du dépôt : la fiche le prend à 75 F en 1985, 100 F en 1993, 1994 et 1995, 110 F en 1999 et 20 € en 2004, et le porte par les prix entre ces années. |
| Prestations complémentaires de vieillesse des auxiliaires médicaux conventionnés (PCV, ex-ASV) (`asv_auxiliaires_medicaux`) | libéral | depuis 1975 | ◐ partiel | `auxiliaire_medical` | La série de l'index AMV d'avant 2008, qui fait la cotisation et la valeur du point avant le décret de 2008 (présumées sur 2007 et 2008). L'arrondi au dixième supérieur des points d'ajustement, et l'assiette de l'avant-dernière année. Le partage du forfait et de l'ajustement avec l'assurance maladie, lu pour 2025, est présumé à toutes les années. |
| Prestations complémentaires de vieillesse des chirurgiens-dentistes conventionnés (PCV, ex-ASV) (`asv_chirurgiens_dentistes`) | libéral | depuis 1978 | ◐ partiel | `chirurgien_dentiste_ou_sage_femme` | La série de la lettre clé C, qui fait la cotisation avant 2007 (présumée sur le forfait de 2007) et la valeur du point avant 1995 (sur 200 F de 1995). Le rachat des années de 1946 à 1977, la borne de 420 points jusqu'en 2021, l'arrondi au centième supérieur. Le partage avec l'assurance maladie, lu pour 2025, est présumé à toutes les années. |
| Prestations complémentaires de vieillesse des sages-femmes conventionnées (PCV, ex-ASV) (`asv_sages_femmes`) | libéral | depuis 1984 | ◐ partiel | `sage_femme` | Le forfait d'avant 2008, une fois et demie le forfait d'accouchement simple (D. 645-2), que le dépôt ne chiffre pas : la fiche présume les 229 € de 2008 projetés en arrière sur les prix. Les forfaits fixes en euros, projetés sur les prix entre deux textes. La valeur de service d'avant le 9 mars 2008, présumée sur 6,10 € de 2008. Le rachat des années de 1946 à 1983, six points l'année. Le partage avec l'assurance maladie, lu pour 2025, est présumé à toutes les années. |
| Prestations complémentaires de vieillesse des directeurs de laboratoire non médecins conventionnés (PCV, ex-ASV) (`asv_directeurs_laboratoire`) | libéral | depuis 1981 | ◐ partiel | `biologiste_liberal` | La série de la lettre-clé KB, qui fait la cotisation et la valeur du point avant 2007 (présumées sur 1,92 € de 2007, interpolée depuis 9,20 F en 1981). La revalorisation du forfait sur le coefficient de L. 161-25 majoré de deux points depuis 2023, et celle de la valeur de service minorée d'un demi-point depuis 2022 : les prix en tiennent lieu. Le coefficient d'anticipation, présumé. L'arrondi au dixième supérieur des points d'ajustement, et l'assiette de l'avant-dernière année. Le partage avec l'assurance maladie, lu pour 2025, est présumé à toutes les années. |
| Régime de base des avocats (CNBF) (`cnbf`) | libéral | depuis 1948 | ◐ partiel | `avocat` | La pension et la cotisation forfaitaires sont lues en 1978, puis depuis 2014 et 2012 ; entre les deux, aucun montant n'étant publié, elles vont de l'un à l'autre à pas constant, une fois les prix retirés ; avant 1978, celles de 1978 ramenées par les prix. L'avocat salarié n'a pas de statut à lui : son employeur paie 60 % de ses cotisations (D. 652-2, LEGIARTI000038774438), quand le statut d'avocat paie seul, comme un libéral. |
| Complémentaire des avocats (CNBF) (`cnbf_complementaire`) | libéral | depuis 1979 | ✅ modélisé | `avocat` |  |
| Assurance volontaire vieillesse des Français de l'étranger | base, privé | depuis 1984 | ↪ portée par un statut | `assure_volontaire_expatrie` | Le statut `assure_volontaire_expatrie`, que la saisie pose sur une période hors de France par sa catégorie (`etranger1_avv` et ses suivants), route le régime général sur le salaire forfaitaire de la catégorie (R. 742-4 : le plafond, ses trois quarts, sa moitié, son quart), par trimestre civil entier, depuis juillet 1966 ; le quart s'applique d'office avant le trimestre des vingt-deux ans depuis 1969 seulement, et le salaire trimestriel s'arrondit à l'euro depuis 2014, comme au barème de la Cnav (fiche assurance_volontaire_categories) ; les trimestres se décomptent comme ceux de l'assurance obligatoire (R. 742-8, R. 351-9). Les fiches posées le 2 décembre 2026 écrivent, versions datées et citées, ce qui reste à porter : le délai et le public des salariés hors de France (assurance_volontaire_salaries_hors_de_france) et des volontaires de solidarité internationale (assurance_volontaire_volontaires_de_solidarite_internationale) ; l'assurance volontaire des non-salariés hors de France (assurance_volontaire_non_salaries_hors_de_france) ; le rachat des périodes salariées et non salariées hors de France (rachat_des_periodes_salariees_hors_de_france, rachat_des_periodes_non_salariees_hors_de_france) ; l'assurance volontaire continuée (assurance_volontaire_continuee) ; celle du parent chargé de famille et son assiette (assurance_volontaire_parent_charge_de_famille, assurance_volontaire_parent_charge_de_famille_assiette) ; celle de la tierce personne et son rachat (assurance_volontaire_tierce_personne, rachat_des_periodes_de_tierce_personne) ; les périodes d'indemnité de soins aux tuberculeux, par l'assurance volontaire, le rachat et la validation gratuite (assurance_volontaire_indemnite_de_soins_aux_tuberculeux, rachat_des_periodes_d_indemnite_de_soins_aux_tuberculeux, validation_des_periodes_d_indemnite_de_soins_aux_tuberculeux). Non portés et sans fiche : la superposition aux périodes que la coordination fait compter, la retraite complémentaire individuelle que la CFE propose par contrat, le remboursement du rachat de 2023 à 2025 (loi n° 2023-270, non lue), et le public des apprentis en mobilité hors de l'Union européenne. |

## Non-salariés agricoles

| Régime | Famille | Période | Couverture | Statuts | Ce qui manque, ou pourquoi |
|---|---|---|---|---|---|
| Régime des non-salariés agricoles (MSA) (`msa_non_salaries`) | agricole | depuis 1952 | ◐ partiel | `exploitant_agricole`, `collaborateur_agricole` | Le barème en points de 1981 à 1989 se lit sur un revenu cadastral que le modèle n'a pas, et déduit du revenu par convention ; celui d'avant 1981 n'est pas appliqué : R. 732-69 renvoie pour ces années à quatre décrets que l'index n'a pas en texte, et elles entrent dans la moyenne de la réforme de 2026 par les points que vaut leur rendement ; conjoints et aides familiaux sont sous-estimés. |
| Retraite complémentaire obligatoire des non-salariés agricoles (`msa_rco`) | agricole | depuis 2003 | ◐ partiel | `exploitant_agricole`, `collaborateur_agricole` | Les points gratuits des chefs d'exploitation pour leurs années d'avant 2003 sont servis ; ceux du V et du VI de L. 732-56 ne le sont pas — 66 par an, dix-sept annuités au plus, pour les années de conjoint, d'aide familial ou de collaborateur d'avant 2011 et pour celles du chef qui n'a pas dix-sept ans et demi comme chef —, le modèle ne connaissant que le statut de chef. |
| Cotisants de solidarité agricoles | agricole | depuis 1980 | ⊘ hors champ | — | La cotisation de solidarité n'ouvre aucun droit à retraite : il n'y a rien à porter au compte. |
| Régime de retraite des non-salariés du milieu rural de Polynésie française (RPSMR) | agricole | depuis 1979, fermé en 1995 | ⊘ hors champ | — | Fermé à toute nouvelle affiliation depuis février 1995, seize ans après sa création : plus aucune carrière ne s'y ouvre. Ses pensions valaient en moyenne 260 euros par mois en 2020, et l'allocation complémentaire de retraite en relevait plus de quatre mille sur près de sept mille. Leur calcul renvoie aux règles du régime des salariés, que la fiche `cps_polynesie` décrit. |

<!-- tableaux:fin -->

<!-- gestionnaires:debut -->
## Les organismes qui les gèrent

Chaque fichier de régime nomme son gestionnaire, un code du référentiel `data/reference/regimes/_gestionnaires.yaml` : l'organisme qui le gère aujourd'hui, ou le dernier qui l'a géré en propre.

**70 gestionnaires** gèrent les 110 lignes de l'inventaire encore en vie, celles qui ont une fiche sur la page « Les régimes de retraite » ; 9 d'entre eux confient leur gestion à un autre organisme (Caisse des dépôts et consignations ; Caisse nationale d'assurance vieillesse (Cnav), l'Assurance retraite). 18 gestionnaires ont disparu avec leurs régimes, ou les ont laissés à un autre. Un code peut nommer un ensemble, les caisses des deux assemblées par exemple. Chaque régime de l'inventaire nomme le sien.

### Ceux des régimes encore en vie

| Gestionnaire | Géré par | Régimes |
|---|---|---|
| Caisse nationale d'assurance vieillesse (Cnav), l'Assurance retraite | — | Régime général de la Sécurité sociale (Cnav) ; Affiliation des représentants français au Parlement européen au régime général et à l'Ircantec ; Régime de retraite des transports en commun de la région lyonnaise (TCRL) ; Régime de retraite du chemin de fer de La Mure ; Droits en points d'avant 1973 du régime de base des artisans ; Droits en points d'avant 1973 du régime de base des industriels et commerçants ; Régime micro-social des micro-entrepreneurs ; Assurance volontaire vieillesse des Français de l'étranger |
| Mutualité sociale agricole (MSA) | — | Régime des salariés agricoles (MSA) ; Régime des non-salariés agricoles (MSA) ; Retraite complémentaire obligatoire des non-salariés agricoles |
| Caisse de sécurité sociale de Mayotte (CSSM) | — | Régime de retraite des salariés de Mayotte (Caisse de sécurité sociale de Mayotte) |
| Caisse de prévoyance sociale de Saint-Pierre-et-Miquelon | — | Régime de retraite de la Caisse de prévoyance sociale de Saint-Pierre-et-Miquelon |
| Caisse de prévoyance sociale de la Polynésie française (CPS) | — | Régime de retraite des travailleurs salariés de Polynésie française (CPS) ; Régime de retraite des travailleurs salariés de Polynésie française, tranche B (CPS) ; Régime de retraite des non-salariés du milieu rural de Polynésie française (RPSMR) |
| CAFAT, la caisse de sécurité sociale de la Nouvelle-Calédonie | — | Régime de retraite des travailleurs salariés de Nouvelle-Calédonie (CAFAT) |
| Caisse des prestations sociales de Wallis-et-Futuna | — | Retraite des salariés de Wallis-et-Futuna |
| L'institution d'assurance invalidité-vieillesse d'Alsace-Lorraine, à Strasbourg (Landesversicherungsanstalt) | — | Régime local d'assurance invalidité-vieillesse d'Alsace-Moselle |
| Fédération Agirc-Arrco | — | Retraite complémentaire obligatoire des cultes (Arrco, puis Agirc-Arrco) ; Caisse de retraite complémentaire des ouvriers mineurs (CARCOM) ; Retraite complémentaire Agirc-Arrco |
| Les institutions des régimes professionnels de salariés, des banques, des assurances, de la sécurité sociale, des caisses d'épargne, des CCI ou des VRP | — | Régimes professionnels de salariés intégrés à l'Agirc-Arrco |
| Institution de retraite complémentaire des agents non titulaires de l'État et des collectivités publiques (Ircantec) | Caisse des dépôts et consignations | Retraite complémentaire des agents non titulaires de l'État et des collectivités publiques (Ircantec) ; Affiliation des élus locaux à l'Ircantec ; Affiliation des représentants français au Parlement européen au régime général et à l'Ircantec |
| Caisse de retraite du personnel navigant professionnel de l'aéronautique civile (CRPN) | — | Retraite complémentaire du personnel navigant de l'aviation civile (CRPN), première tranche de salaire ; Retraite complémentaire du personnel navigant de l'aviation civile (CRPN), seconde tranche de salaire |
| Institution de retraite complémentaire de l'enseignement et de la création (IRCEC) | — | Régime des artistes-auteurs professionnels (IRCEC) ; RAAP au taux aménagé des auteurs affiliés au RACD ou au RACL (IRCEC) ; Régime des auteurs et compositeurs dramatiques (IRCEC) ; Régime des auteurs et compositeurs lyriques (IRCEC) |
| Société des auteurs, compositeurs et éditeurs de musique (Sacem) | — | Régime d'allocations d'entraide de la Sacem (RAES) |
| Kerialis Retraite, l'ancienne caisse de retraite du personnel des avocats (CREPA) | — | Régime de retraite supplémentaire du personnel des cabinets d'avocats (Kerialis, ex-CREPA) |
| Caisse de retraite des employés des commissaires de justice, autrefois des huissiers (CARCO) | — | Régime de retraite supplémentaire des employés des commissaires de justice (CARCO) |
| CPCEA Retraite supplémentaire, groupe Agrica | — | Régime de retraite supplémentaire des salariés agricoles (CPCEA, Agrica) |
| CCPMA Retraite supplémentaire, groupe Agrica | — | Régime de retraite supplémentaire des organismes professionnels agricoles (CCPMA, Agrica) |
| Organisme de retraite et de prévoyance des employés des sociétés de courses (ORPESC) | — | Allocations de retraite supplémentaire des employés des sociétés de courses (ORPESC) |
| Les caisses de retraite des entreprises, et les assureurs qui paient pour elles | — | Anciennes caisses de retraite d'entreprise (institutions de retraite supplémentaire) |
| L'État | — | Pensions civiles et militaires de retraite (Service des retraites de l'État) ; Pensions des ministres des cultes rétribués par l'État en Alsace-Moselle ; Régime de retraite des régies ferroviaires d'outre-mer (CRRFOM) |
| Caisse des dépôts et consignations | — | Régime de retraite du personnel de la préfecture du Haut-Rhin ; Allocation temporaire complémentaire des ingénieurs du contrôle de la navigation aérienne (ATC-ICNA) ; Régimes de retraite par rente des élus locaux constitués avant 1992 ; Régime d'allocation viagère des gérants de débits de tabac (RAVGDT) ; Régime de retraite du personnel statutaire de la CANSSM (« retraite des statutaires ») ; Pension statutaire et complément de pension des anciens agents de la SUDAC |
| Caisse nationale de retraites des agents des collectivités locales (CNRACL) | Caisse des dépôts et consignations | Régime des fonctionnaires territoriaux et hospitaliers (CNRACL) |
| Fonds spécial des pensions des ouvriers des établissements industriels de l'État (FSPOEIE) | Caisse des dépôts et consignations | Régime de retraite des ouvriers de l'État (FSPOEIE) |
| Établissement de retraite additionnelle de la fonction publique (ERAFP) | Caisse des dépôts et consignations | Retraite additionnelle de la fonction publique |
| Les caisses locales de retraite des collectivités et établissements publics d'Alsace-Moselle | — | Régimes locaux de retraite des collectivités et établissements publics d'Alsace-Moselle |
| Caisse de retraites de la France d'outre-mer (CRFOM), d'abord Caisse intercoloniale de retraites | — | Régime de retraite des fonctionnaires de la France d'outre-mer (CRFOM) |
| La Caisse générale des retraites de l'Algérie, la Caisse marocaine des retraites et la Société de prévoyance des fonctionnaires tunisiens | — | Régimes de retraite des fonctionnaires d'Algérie, du Maroc et de Tunisie (pensions garanties) |
| Caisse de retraite des fonctionnaires et agents des collectivités publiques de Mayotte (CRFM) | — | Régime de retraite des fonctionnaires et agents des collectivités publiques de Mayotte (CRFM) |
| Caisse locale de retraites de Nouvelle-Calédonie (CLR) | — | Régime de retraite des fonctionnaires de Nouvelle-Calédonie (CLR) |
| Caisse de pensions des députés et des anciens députés | — | Pensions des anciens députés |
| Caisse des retraites des anciens sénateurs | — | Pensions des anciens sénateurs |
| Caisse des retraites et de sécurité sociale du personnel de l'Assemblée nationale | — | Régime de retraite du personnel de l'Assemblée nationale |
| Caisse des retraites du personnel du Sénat | — | Régime de retraite du personnel du Sénat |
| Caisse de retraite des anciens membres du Conseil économique, social et environnemental | — | Régime de retraite des anciens membres du Conseil économique, social et environnemental |
| L'Assemblée nationale, sur son budget | — | Régime de retraite des anciens membres de l'Assemblée de l'Union française ; Régime de retraite des anciens fonctionnaires de l'Assemblée de l'Union française ; Pensions des anciens délégués de l'Assemblée algérienne |
| Les assemblées de la Polynésie française et de la Nouvelle-Calédonie, et l'assureur auprès duquel chacune a placé son régime | — | Régimes de retraite des élus des assemblées de Polynésie française et de Nouvelle-Calédonie |
| Les organismes auprès desquels les collectivités ont constitué les régimes de leurs élus avant 1992 | — | Régimes de retraite par rente des élus locaux constitués avant 1992 |
| Caisse de prévoyance et de retraite du personnel ferroviaire (CPRPF) | — | Régime spécial de retraite du personnel de la SNCF (CPRPF) ; Régimes de retraite des chemins de fer d'Algérie, du Maroc, de Tunisie et du Méditerranée-Niger |
| Caisse autonome nationale de la sécurité sociale dans les mines (CANSSM) | Caisse des dépôts et consignations | Régime spécial des mines (CANSSM) |
| Caisse de retraites du personnel de la RATP (CRP RATP) | — | Régime spécial de retraite du personnel de la RATP (CRP RATP) ; Régime de retraite des transports urbains de Tunisie et du Maroc |
| Caisse nationale des industries électriques et gazières (CNIEG) | — | Régime des industries électriques et gazières (CNIEG) ; Régime de retraite des industries électriques et gazières d'Algérie, du Maroc et de Tunisie |
| Établissement national des invalides de la marine (ENIM) | — | Régime des marins (ENIM) |
| Caisse de retraite et de prévoyance des clercs et employés de notaires (CRPCEN) | — | Régime des clercs et employés de notaires (CRPCEN) |
| Caisse de réserve des employés de la Banque de France | Caisse des dépôts et consignations | Régime spécial de retraite de la Banque de France |
| Caisse de retraites des personnels de l'Opéra national de Paris (CROPERA) | — | Régime de retraite du personnel de l'Opéra national de Paris |
| Caisse de retraites des personnels de la Comédie-Française (CRPCF) | — | Régime de retraite du personnel de la Comédie-Française |
| Port autonome de Strasbourg | — | Régime de retraite du personnel du port autonome de Strasbourg |
| Caisse autonome mutuelle de retraites des agents des chemins de fer secondaires et des tramways (CAMR) | — | Caisse autonome mutuelle de retraites des agents des chemins de fer secondaires d'intérêt général, des chemins de fer d'intérêt local et des tramways (CAMR), puis la CNAV depuis le 1er octobre 1992 |
| Caisse d'assurance vieillesse, invalidité et maladie des cultes (CAVIMAC) | — | Régime des cultes (CAVIMAC) |
| Association pour la prévoyance collective (APC) | — | Régime additionnel de retraite des enseignants du privé sous contrat ; Régime temporaire de retraite des maîtres de l'enseignement privé sous contrat (RETREP) ; Régime de retraite du personnel de la SEITA ; Régime de retraite des personnels de l'ORTF |
| Caisse de pensions de retraite de la Société anonyme des Journaux officiels | — | Régimes de retraite complémentaire du personnel des Journaux officiels |
| Les caisses de pensions et de secours des stations de pilotage | — | Régimes de retraite complémentaire des pilotes maritimes, station par station |
| L'association nationale chargée de la prestation de fidélisation et de reconnaissance des sapeurs-pompiers volontaires (APFR) | — | Prestation de fidélisation et de reconnaissance des sapeurs-pompiers volontaires |
| Les caisses de retraites des ports autonomes de Bordeaux, du Havre et de Marseille | — | Régimes de retraite du personnel titulaire des ports autonomes de Bordeaux, du Havre et de Marseille |
| Caisse de retraites du personnel sédentaire du groupe de la Compagnie générale maritime et financière (CRCGMF) | Caisse des dépôts et consignations | Régime de retraite du personnel sédentaire de la Compagnie générale maritime et financière (CRCGMF) |
| Caisse de retraite du chemin de fer franco-éthiopien (CRCFE) | Caisse des dépôts et consignations | Régime de retraite du chemin de fer franco-éthiopien (CRCFE) |
| Conseil de la protection sociale des travailleurs indépendants (CPSTI) | Caisse nationale d'assurance vieillesse (Cnav), l'Assurance retraite | Régime complémentaire des indépendants |
| Caisse nationale d'assurance vieillesse des professions libérales (CNAVPL) | — | Régime micro-social des micro-entrepreneurs ; Régime de base des professions libérales (CNAVPL) |
| Caisse autonome de retraite des médecins de France (CARMF) | — | Complémentaire des médecins (CARMF) ; Prestation complémentaire de vieillesse des médecins conventionnés (ASV) |
| Caisse autonome de retraite des chirurgiens-dentistes et des sages-femmes (CARCDSF) | — | Complémentaire des chirurgiens-dentistes et des sages-femmes (CARCDSF) ; Prestations complémentaires de vieillesse des chirurgiens-dentistes conventionnés (PCV, ex-ASV) ; Prestations complémentaires de vieillesse des sages-femmes conventionnées (PCV, ex-ASV) |
| Caisse d'assurance vieillesse des pharmaciens (CAVP) | — | Complémentaire des pharmaciens (CAVP) ; Prestations complémentaires de vieillesse des directeurs de laboratoire non médecins conventionnés (PCV, ex-ASV) |
| Caisse autonome de retraite et de prévoyance des infirmiers, masseurs-kinésithérapeutes, pédicures-podologues, orthophonistes et orthoptistes (CARPIMKO) | — | Complémentaire des auxiliaires médicaux (CARPIMKO) ; Prestations complémentaires de vieillesse des auxiliaires médicaux conventionnés (PCV, ex-ASV) |
| Caisse autonome de retraite et de prévoyance des vétérinaires (CARPV) | — | Complémentaire des vétérinaires (CARPV) |
| Caisse d'allocation vieillesse des agents généraux et des mandataires non salariés de l'assurance et de la capitalisation (CAVAMAC) | — | Complémentaire des agents généraux d'assurance (CAVAMAC) |
| Caisse d'assurance vieillesse des experts-comptables et des commissaires aux comptes (CAVEC) | — | Complémentaire des experts-comptables et commissaires aux comptes (CAVEC) |
| Caisse d'assurance vieillesse des officiers ministériels, officiers publics et des compagnies judiciaires (CAVOM) | — | Complémentaire des officiers ministériels (CAVOM) |
| Caisse interprofessionnelle de prévoyance et d'assurance vieillesse (Cipav) | — | Complémentaire de la Cipav |
| Caisse de prévoyance et de retraite des notaires (CPRN) | — | Complémentaire des notaires (CPRN), section C ; Complémentaire des notaires (CPRN), section B ; Régime complémentaire spécial des notaires d'Alsace-Moselle (CPRN) |
| Caisse nationale des barreaux français (CNBF) | — | Régime de base des avocats (CNBF) ; Complémentaire des avocats (CNBF) |

### Ceux qui ont disparu, ou laissé leurs régimes à un autre

| Gestionnaire | Géré par | Régimes |
|---|---|---|
| Caisse nationale des retraites pour la vieillesse (CNRV) | Caisse des dépôts et consignations | Caisse nationale des retraites pour la vieillesse (CNRV) |
| Les caisses des retraites ouvrières et paysannes : la Caisse nationale des retraites pour la vieillesse et les caisses agréées | — | Retraites ouvrières et paysannes |
| Les caisses d'assurances sociales, départementales ou d'affinité | — | Assurances sociales (assurance vieillesse) |
| Association générale des institutions de retraite des cadres (Agirc) | — | Retraite complémentaire des cadres (Agirc) ; Agirc, barème des entreprises créées après 1981 |
| Association des régimes de retraite complémentaire des salariés (Arrco) | — | Retraite complémentaire des salariés (Arrco) ; Arrco, tranche 2 des non-cadres ; Arrco, tranche 2 des entreprises créées après 1997 |
| Union nationale des institutions de retraite des salariés (UNIRS) | — | Retraite complémentaire des salariés non cadres (UNIRS) |
| Institution de prévoyance des agents contractuels et temporaires de l'État (IPACTE) | — | Retraite complémentaire des agents contractuels et temporaires de l'État (Ipacte) |
| Institution générale de retraite des agents non titulaires de l'État (IGRANTE) | — | Retraite complémentaire des agents non titulaires de l'État (Igrante) ; Retraite complémentaire des agents non titulaires de l'État (Igrante), tranche 2, hors Ipacte |
| Les caisses communales de retraite et la Caisse intercommunale de retraites | — | Caisses communales de retraite et Caisse intercommunale de retraites |
| Caisse des retraites de l'Imprimerie nationale | — | Caisse des retraites de l'Imprimerie nationale |
| Crédit foncier de France | — | Régime spécial de retraite du Crédit foncier de France |
| Chambre de commerce et d'industrie de Paris | — | Régime spécial d'assurance vieillesse du personnel de la chambre de commerce et d'industrie de Paris |
| La caisse de retraites de la Compagnie générale des eaux | — | Régime spécial de sécurité sociale de la Compagnie générale des eaux |
| Caisse de retraites des employés de la chambre de commerce et d'industrie de Roubaix | — | Régime spécial de retraite de l'ancienne chambre de commerce et d'industrie de Roubaix |
| Caisse autonome nationale de compensation de l'assurance vieillesse artisanale (CANCAVA) | — | Régime de base des artisans (Cancava) |
| Organisation autonome nationale de l'industrie et du commerce (ORGANIC) | — | Régime de base des industriels et commerçants (Organic) ; Régime complémentaire des conjoints des industriels et commerçants (Organic, 1973-2003) |
| Caisse nationale du régime social des indépendants (RSI) | — | Régime social des indépendants ; Régime complémentaire obligatoire des artisans ; Nouveau régime complémentaire des industriels et commerçants |
| Caisse de retraite de l'enseignement, des arts appliqués, du sport et du tourisme (CREA) | — | Caisse de retraite de l'enseignement, des arts appliqués, du sport et du tourisme (CREA) |

<!-- gestionnaires:fin -->

## Qui équilibre les régimes fermés depuis 2025

Les tableaux disent qui calcule ; ceci dit qui paie, parce que la réponse a
changé et que le dépôt ne le savait pas. Jusqu'en 2024, l'État versait une
subvention d'équilibre au régime de la SNCF, de la RATP, des mines ou de la
SEITA, et `data/reference/regimes/structure_financement.csv` la porte sous
`subventions_equilibre`, sur le millésime du COR de juin 2024. **Depuis le
1<sup>er</sup> janvier 2025, le régime général est l'équilibreur en dernier
ressort des régimes fermés** — SNCF, RATP, mines, SEITA, industries
électriques et gazières, clercs de notaires, Banque de France, CESE, et les
régimes sans plus aucun cotisant (chemins de fer d'Afrique du Nord, régies
ferroviaires d'outre-mer, ORTF, chemins de fer franco-éthiopiens et, d'après les
comptes 2025 de la Cnav, page 51, transports lyonnais et chemin de fer de La
Mure) — en
application du 3° de l'article `L. 134-3` du code de la sécurité sociale, et
l'État compense la CNAV par crédits budgétaires au titre du 8° de l'article
`L. 241-3`. La compensation est calculée sur le besoin de financement du
régime, net de la compensation démographique que le régime aurait reçue — il
est désormais agrégé au régime général pour ce calcul — et des cotisations que
sa fermeture a portées au régime général et à l'Agirc-Arrco. Les marins restent
subventionnés directement par le programme 197, l'Opéra de Paris et la
Comédie-Française par le programme 195 depuis 2024.

Lu dans les projets annuels de performances annexés au PLF 2026 (mission
« Régimes sociaux et de retraite », programmes 195, 197 et 198), apportés par
l'utilisateur le 20 septembre 2026 ; ce qu'ils chiffrent est saisi dans
`data/reference/regimes/pap_regimes_subventionnes.csv`, avec la page de
chaque valeur. Les deux articles, relus dans l'index LEGI le 27 décembre 2026, le
disent : `L. 134-3`, 3° (`LEGIARTI000051288904`), et `L. 241-3`, 8°, « Les sommes
versées par l'Etat pour l'équilibre des régimes de retraite mentionnés au même
3° » (`LEGIARTI000051289018`).

## La liste relue contre l'échantillon interrégimes de cotisants

En septembre 2026, la liste a été relue contre une énumération officielle que
l'inventaire ne citait pas : l'article 2 de l'arrêté du 22 juillet 2003 relatif
à l'échantillon interrégimes de cotisants, qui nomme, version après version
(2003 : `LEGIARTI000006221466`, 2011 : `LEGIARTI000023816206`, 2023 :
`LEGIARTI000047535084`), les organismes gestionnaires de tous les régimes de
retraite obligatoires. Sur les trente-quatre organismes de 2003 et les
trente-et-un de 2023, un seul manquait à l'inventaire : la **CREA**, section
de la CNAVPL fondue dans la Cipav en 2004. La relecture des textes de
coordination a fait remonter trois caisses de fonctionnaires fermées — la
**CRFOM** des cadres coloniaux (loi du 14 avril 1924, article 71 ; loi de
finances pour 1976, article 73), les caisses des fonctionnaires **d'Algérie,
du Maroc et de Tunisie** dont l'État garantit les pensions, et la **CRFM** des
agents publics de Mayotte (loi n° 2001-616, article 64-1) —, toutes hors champ
faute de cotisant vivant ou de règlement publié. Deux régimes existants ont
gagné une population : la caisse de sécurité sociale de Mayotte couvre aussi
les **non-salariés** depuis 2012 (ordonnance n° 2011-1923, article 20), sans
statut qui les y route ; et le **personnel au sol d'Air France** rejoint la
ligne des régimes professionnels intégrés (règlement approuvé par arrêté du
4 mai 1956, régime différentiel depuis l'arrêté du 1er juin 1993).

**Ce qu'une seconde passe a comblé.** La CREA n'est pas née en 1977 : le
décret n° 50-1089 du 2 septembre 1950 nomme déjà, parmi les sections de
l'organisation de 1949, celles des artistes et des professeurs de musique et
musiciens, dont un arrêté de 1952 fixe les taux ; 1977 est l'année du nom.
La CRFM a été créée en mars 1977 (répertoire Sirene, 16 mars 1977), ses
cotisations sont reprises au niveau national depuis 2007 et elle est en
liquidation avec trois agents (Outre-mer La 1ère, septembre 2025). Les caisses
d'Algérie, du Maroc et de Tunisie ont leurs textes de coordination dans
l'index — homologation de décisions de l'assemblée algérienne (1951), lois de
reclassement de 1956 à 1958, décret n° 68-326 validant les services du
1er avril 1938 au 1er juillet 1962 — mais aucun texte fondateur, et leur date
de création reste vide. Le « régime des médecins » de l'Ircantec est une
assiette : les arrêtés du 18 juillet 1983 et du 7 mars 1986 cotisent les
praticiens hospitaliers sur les deux tiers de leurs émoluments, dans le même
régime. Les non-salariés de Mayotte ont leur décret d'application (décret
n° 2012-1168, article 9). En Polynésie, les délibérations fondatrices sont
maintenant citées — n° 67-110 AT du 24 août 1967, n° 87-11 AT du 29 janvier
1987 pour la tranche A, n° 95-180 AT du 26 octobre 1995 pour la tranche B —,
lues dans un rapport de l'assemblée d'août 2025 ; le régime des non-salariés
(RNS) n'a qu'une adhésion volontaire à la tranche A, donc rien à inventorier
(rapport du Conseil d'orientation et de suivi des retraites, 2020). En
Nouvelle-Calédonie, l'Agirc-Arrco est obligatoire pour les salariés du privé
(fiche du CLEISS), ce que la ligne de la CAFAT dit désormais. Enfin les élus
des assemblées du Pacifique ont leur ligne, hors champ : la loi organique de
1999 confie au congrès et aux assemblées de province le régime de retraite
de leurs membres (articles 78 et 163), les représentants polynésiens ont un
régime par capitalisation auprès d'un assureur privé et les membres du
gouvernement polynésien ne cotisent à la CPS que depuis le 1er juin 2024,
d'après la presse locale.

**Ce qu'une troisième passe a trouvé.** La caisse des retraites de l'Algérie
n'était pas sans texte : l'index JORF, qui remonte ici avant 1947, porte le
décret du 16 juillet 1907 sur son fonctionnement, le décret du 2 février 1926
réformant ses pensions et une dizaine de décrets d'affiliation jusqu'en 1937 ;
la création elle-même est dans la loi de finances du 30 décembre 1903, lue
par le Journal officiel sur Gallica (dont le site refuse les lectures
automatiques : la date est reprise du résumé du moteur de recherche, non du
fac-similé). L'Agirc-Arrco de Nouvelle-Calédonie tient à l'accord
interprofessionnel territorial du 29 août 1994, étendu par arrêté du
25 avril 1995 et généralisé au 1er janvier 1995 avec validation des services
passés, publié par la direction du travail de Nouvelle-Calédonie. Pour les
élus polynésiens, Outre-mer La 1ère (30 avril 2024) confirme que
« représentants et ministres souscrivent à des régimes de retraite privés »
et que la cotisation des ministres à la CPS est d'environ 3 % de leurs
indemnités. Reste hors d'atteinte : les délibérations calédoniennes sur la
retraite des membres du congrès (la seule proposition récente, n° 211 de
2026, organise leur protection juridique, non leur retraite), et la page de la
Cour des comptes sur la CRFM, qui répond indisponible. Le texte polynésien a été
lu depuis, sur LexPol, le 25 décembre 2026 : la délibération n° 90-95 AT du
13 septembre 1990 donne à chaque élu un compte de capitalisation.

## Ce qu'une quatrième passe a trouvé : les débiteurs de pensions et les mandats de la Caisse des dépôts

Le 4 octobre 2026 (action 145 de la feuille de route), la liste a été relue
contre trois énumérations que l'inventaire ne citait pas. La première est la
plus complète : de 1984 à 1993, un décret fixe chaque année ce que doivent au
fonds spécial d'allocation vieillesse « les organismes et collectivités »
chargés d'allouer des retraites (décret n° 84-104, article 2,
`LEGIARTI000006766410`, jusqu'au décret n° 93-426, `LEGIARTI000006928885`) —
la liste nominative de tous les débiteurs de pensions, plus de cent lignes en
1984. La deuxième est la convention du GIP Info Retraite, qui nomme ses
trente-huit membres en 2004 (`JORFARTI000001284713`). La troisième est la carte
des régimes, fonds et mandats que gère la Caisse des dépôts (février 2026), et
les arrêtés de délégation de signature de sa direction des retraites, de 2003 à
2006, qui détaillent ses « pensions sur fonds spéciaux ».

Elles ont fait entrer **dix-sept lignes**. Neuf sont **à modéliser** — des
régimes qui touchent des assurés vivants et dont les textes se lisent :

- le **régime spécial de la CCI de Paris** (vieillesse et maladie), membre du
  GIP en 2004 au même titre que la Banque de France, fermé au 1er janvier 2006
  par l'article 70 de la loi n° 2005-882 ;
- le **régime spécial de la Compagnie générale des eaux**, maintenu par
  l'article 61 du décret n° 46-1378 et par le 9° de `R. 711-1` jusqu'en 1991 —
  la liste ci-dessous le tenait pour cité de mémoire ;
- le **régime spécial de l'ancienne CCI de Roubaix**, fermé au 1er janvier
  1998 ;
- le **personnel statutaire de la CANSSM**, dont la caisse cesse de recruter
  en 2005 et dont la Caisse des dépôts gère la « retraite des statutaires » ;
- le **personnel titulaire des ports autonomes** de Bordeaux, du Havre et de
  Marseille et de leurs chambres de commerce, dont les règlements de 1946,
  1959 et 1962 n'étaient connus que par leur titre (ils ont été lus depuis, et
  ferment ces trois régimes : voir plus bas l'analyse de Perplexity) ;
- le **RETREP**, les avantages temporaires de retraite que l'État sert aux
  maîtres du privé sous contrat qui partent aux âges des enseignants publics,
  depuis le décret n° 80-7 du 2 janvier 1980 ;
- les **pensions des ministres des cultes d'Alsace-Moselle**, de la loi locale
  du 15 novembre 1909, inchangées par la réforme de 2023 ;
- l'**allocation temporaire complémentaire des ingénieurs du contrôle de la
  navigation aérienne**, servie treize ans en plus de la pension civile ;
- l'**affiliation des représentants au Parlement européen** au régime général
  et à l'Ircantec, de 1979 à 2009.

Les trois transferts au régime général — 1991, 1998, 2006 — suivent un même
gabarit, que leurs fiches décrivent article par article : une rente du
régime général, forfaitaire et proportionnelle aux trimestres validés depuis
le 1er juillet 1930 pour les deux premiers, le rétablissement des droits au
régime général pour les affiliés de la CCI de Paris. Huit lignes sont **hors
champ** : la SUDAC, la caisse du personnel sédentaire de la Compagnie générale
maritime et financière, la caisse du chemin de fer franco-éthiopien, les
régimes locaux des collectivités d'Alsace-Moselle (que l'article 66 du décret
n° 2003-1306 laisse subsister à côté de la CNRACL), les cantonniers de l'État
et les pensions sur fonds spéciaux, les régimes par rente des élus locaux
d'avant 1992, le régime des membres de l'Assemblée de l'Union française
(quatorzième passe, plus bas), et la Caisse nationale des retraites pour la
vieillesse de 1850.

**Ce qui n'est pas entré, et pourquoi.** Les compléments de pension de la
Compagnie générale des eaux et de la SEVESC que gère la Caisse des dépôts ne
prolongent aucun régime : ils compensent, au-dessus de la CNRACL, les
bonifications d'insalubrité perdues par des agents d'assainissement détachés.
Le fonds de la mairie de Fort-de-France est une incitation au départ, les
rentes de la Ville de Paris et de l'AP-HP des prestations d'invalidité. Les
régimes facultatifs — Préfon, COREM, CRH, FONPEL, CAREL, COREVA — restent hors
de la liste, qui n'énumère que les régimes obligatoires. Les organisations
internationales servent leurs propres pensions, hors du droit français. Les
membres du Gouvernement n'ont pas de texte d'affiliation dans l'index. Restent
des pistes que l'index ne porte que par leur titre : la caisse générale de
retraites de la presse française (ordonnance n° 45-2411, affiliation
obligatoire), la caisse de retraite complémentaire des ingénieurs de
l'industrie des minéraux solides (1947), le régime complémentaire du personnel
de l'Institut de France (décret n° 49-1372), le régime des praticiens-conseils
du contrôle médical (1963), ceux de l'ONIVIT (1979), du Crédit municipal de
Paris (1926), de l'entrepôt réel des douanes du Havre (1938), de la Condition
des soies de Lyon (fermée en 1958).

## Ce qu'une cinquième passe a trouvé : neuf listes officielles, ligne à ligne

Le 25 décembre 2026 (action 193), le propriétaire demande : « Est-ce qu'on a les
bons régimes de retraite ? On avait déjà des erreurs en fusionnant ou en séparant
des régimes. » Les passes d'avant partaient de l'inventaire et y ajoutaient ce
qui manquait. Celle-ci part des sources : neuf listes officielles, recopiées
ligne à ligne dans `data/reference/regimes/_listes_officielles.yaml` avec le
régime du dépôt qui répond à chacune, et les 942 titres du Journal officiel qui
parlent d'une caisse de retraite, de 1894 à 2026. Les listes :

- l'annexe 1 du PLFSS 2027, dont les lignes sont aussi celles des Comptes de la
  Sécurité sociale ;
- les régimes que la Cnav équilibre (`L. 134-3`) et les régimes spéciaux
  (`R. 711-1`) du code de la sécurité sociale ;
- les membres du GIP Union Retraite ;
- les programmes 195 (budget de 2027) et 198 (budget de 2023) ;
- les « 42 régimes » de l'étude d'impact du système universel, en janvier 2020 ;
- les fonds que gérait la Caisse des dépôts en 2006 ;
- les régimes de Polynésie que la métropole coordonne avec les siens (décret
  n° 94-1146).

**Trois régimes manquaient** : les deux complémentaires du personnel des
Journaux officiels (`journaux_officiels`), les caisses de pensions des stations
de pilotage (`pilotes_maritimes`), le régime du milieu rural de Polynésie, fermé
en 1995 (`polynesie_milieu_rural`).

**Deux fiches en mêlaient plusieurs.** Celle des régies ferroviaires
d'outre-mer portait aussi les chemins de fer d'Afrique du Nord et les transports
urbains de Tunisie et du Maroc, que la loi et le budget nomment à part et que
versent deux autres caisses, celles des cheminots et de la RATP :
`chemins_fer_afrique_nord` et `transports_urbains_afrique_nord` ont leur fiche.
Celle des caisses locales d'Alsace-Moselle portait la caisse de la préfecture du
Haut-Rhin, qui a sa ligne aux Comptes de la Sécurité sociale :
`prefecture_haut_rhin` a la sienne.

**Confirmés** : une seule fiche pour les pensions civiles et militaires de
l'État, comme le PLFSS et les Comptes ; chaque membre du GIP répond à un régime
de l'inventaire ; ni la Polynésie ni la Nouvelle-Calédonie n'ont de retraite
obligatoire pour leurs indépendants (fiches du CLEISS).

**Pas des régimes** : les retraites supplémentaires qu'un employeur achète à un
assureur, celle des anciens agents de l'ANPE à France Travail (décret n° 99-528,
article 1er, `LEGIARTI000049820701`) ou de l'ancien Conseil supérieur de la pêche.

**Éteints, sans fiche**, leur règlement n'étant pas dans l'index : le régime de
la Banque de l'Algérie (décret n° 90-280), celui des Forts des Halles (décret
n° 58-1239), les caisses locales de Madagascar, de l'AEF, de l'AOF, du Cameroun,
du Togo et de la Côte des Somalis (décrets de 1951 à 1955), le chemin de fer de
La Réunion (décret n° 55-1302), et en Algérie les notaires, avoués et huissiers
(décret n° 56-549), les avocats (ordonnance n° 62-731), les ingénieurs et
employés des mines (CARCIEMA, décret n° 62-715, supprimée par le décret
n° 68-121).

**Un doute, levé le lendemain** : la fiche `cantonniers_etat` tenait ces fonds pour
en service. La Caisse des dépôts ne les gère plus (treizième passe, plus bas).

`tests/test_listes_officielles.py` tient désormais ce contrôle : une ligne qui
n'a ni régime ni raison, deux lignes qui partagent une fiche sans raison écrite,
ou un régime qu'aucune liste ne nomme et que rien ne déclare le font rougir.

**L'épreuve.** Le même jour, la liste a été comparée à trois listes officielles
qu'aucune passe n'avait ouvertes : les régimes spéciaux que nomme l'Assurance
retraite sur son site ; les régimes que les impôts reconnaissent depuis l'échange
de lettres du 20 décembre 2000 entre la France et l'Italie
(BOI-ANNX-000341-20130909) ; les régimes que l'État subventionne, au tableau 6 de
l'annexe « Protection sociale » du budget de 2026. Trois noms seulement n'y
répondaient à aucune ligne de l'inventaire :

- le **régime professionnel des salariés des assurances**, que les impôts écrivent
  « UCREPPSA », le sigle de l'union de ses caisses : fermé au 31 décembre 1995, il
  sert encore un complément au-dessus de l'Agirc-Arrco, provisionné à la SACRA. La
  fiche des régimes professionnels intégrés, qui réunit ses semblables, le porte
  désormais ;
- la **chambre de commerce de Toulon**, que l'Assurance retraite range avec celles
  d'Alsace-Moselle : aucun texte de retraite à son nom dans l'index, et plus aucune
  pension payée dès 1984 (« Les noms en doute », plus bas). Elle reste sans fiche ;
- le **régime complémentaire des géomètres et des experts agricoles et fonciers**
  (décret n° 62-543, `JORFTEXT000000493885`), dont la Cipav a repris les affiliés
  le 1er janvier 2000 (décret n° 99-913, article 1er, `JORFARTI000001319277`). La
  fiche de la Cipav répond pour lui.

La première lecture, faite à l'œil, n'en avait vu que deux : le sigle des
assurances lui avait échappé. Les trois listes sont donc recopiées à leur tour
dans `_listes_officielles.yaml`, avec le recensement le plus fin des régimes de
base, celui des décrets qui fixaient chaque année ce que chaque caisse versait au
fonds spécial d'allocation vieillesse (n° 84-104 et n° 93-426, déjà dépouillés le
4 octobre). Celui de 1993 nomme chaque caisse, jusqu'aux communes d'Alsace-Moselle
qui ne servaient plus qu'une pension, et la taxe par pension servie : le montant
dit combien elle en servait. Aucune ne manque à l'inventaire. Les assemblées et
les collectivités d'outre-mer, entre autres, n'y sont pas : elles viennent
d'autres listes ou de leurs propres textes.

La liste a été rouverte le même jour : c'est la section suivante.

## Ce qu'une sixième passe a trouvé : les caisses de retraite supplémentaire

Le 25 décembre 2026 toujours (action 193), le propriétaire demande de tout
creuser : « Il se peut que nous ayons manqué des caisses qui délivrent encore des
retraites. » Il en manquait une famille. Les listes d'avant nomment les régimes de
base et les complémentaires ; aucune ne dit l'étage du dessus, les caisses qui
versent, dans une entreprise ou un métier, une retraite de plus que
l'Agirc-Arrco. Deux sources les nomment, recopiées dans
`_listes_officielles.yaml` :

- le rapport du Gouvernement au Parlement d'octobre 2010 (annexe 2, p. 34 à 36),
  qui donne une à une les 78 « institutions de retraite supplémentaire » que la loi
  n° 2003-775 du 21 août 2003, article 116, obligeait à changer de forme ou à
  disparaître avant 2010 ;
- les 24 décisions de l'Autorité de contrôle prudentiel et de résolution parues au
  Journal officiel depuis 2018, qui agréent un organisme de retraite
  professionnelle supplémentaire.

**Quatre caisses de métier vivent, et l'employeur est obligé de cotiser** : celle
du personnel des avocats (`kerialis`), que la loi impose elle-même (n° 71-1130,
article 46-1, `LEGIARTI000023480334`) ; celle des employés de commissaires de
justice (`carco`) ; celles des salariés des exploitations agricoles
(`cpcea_retraite_supplementaire`, accord étendu le 2 décembre 2020,
`JORFTEXT000042953314`, où l'entreprise peut prendre un autre assureur) et des
organismes agricoles (`ccpma_retraite_supplementaire`, accord étendu le
1er avril 1997, `JORFARTI000002482029`).

**Deux fiches pour des caisses fermées qui paient encore** : celle des courses de
chevaux (`orpesc`), et celle des entreprises (`caisses_entreprise_fermees`), qui
réunit 57 des 78 et la caisse de la Société commerciale des potasses et de
l'azote, dont une agence de l'État verse les pensions (décret n° 2004-1466,
article 2, `LEGIARTI000036405021`). Les 21 autres étaient déjà sur une fiche, ou
sont à celle de la CCPMA : onze caisses de banques, celles des Caisses d'épargne,
des sociétés d'assurances, d'Air France et des chambres de commerce aux régimes
professionnels intégrés ; celles des ports, du Crédit foncier et de la Compagnie
générale maritime.

**Elles comptent.** En 2007, l'autorité de contrôle en recensait 80 actives, qui
versaient environ un milliard d'euros par an à environ 400 000 personnes (ACAM,
rapport annuel 2007, p. 46). Aucun compte d'ensemble n'a été trouvé depuis. Ceux
de 2025 disent que plusieurs paient encore : 52,1 millions d'euros dans l'année
chez Esso, devenu North Atlantic Energies ; 1,2 milliard à verser de 2026 à 2030
aux anciens des Caisses d'épargne et des Banques populaires ; 56 236 retraités des
assurances. Pour chacune des autres, la preuve reste à chercher dans les comptes de
l'entreprise.

**Quatre fiches corrigées** : l'État, et non la caisse, paie les anciens de la
Compagnie générale maritime (`crcgmf`) ; Le Havre et Marseille servent un
supplément, non une pension entière (`ports_autonomes_titulaires` ; plus
exactement un minimum garanti, l'analyse de Perplexity le dit plus bas) ; les caisses
des banques, des Caisses d'épargne et d'Air France sont nommées à la fiche des
régimes intégrés ; la Banque de France verse à ses agents contractuels un
complément à part (`banque_de_france`).

**Des retraites de branche, sans fiche.** L'accord oblige l'employeur, mais un
assureur tient les comptes, et rien n'y est publié à part : les industries
électriques et gazières (accord du 21 février 2008, `KALIARTI000019152511`, et
celui du 17 décembre 2004 pour l'outre-mer, `KALIARTI000022230735`), les ports et la
manutention (convention 3017, accord du 15 janvier 2009), l'édition
(`KALIARTI000030369978`), le tourisme social (`KALIARTI000005862808`), les cadres
des coopératives de consommateurs (`KALIARTI000049107673`), les fédérations de
chasseurs (convention 2697), les équipages des bacs (convention 3228, depuis le
1er juillet 2026), les sociétés d'assurances, en plus de leur régime fermé
(`KALIARTI000050828927`). De même dans une seule maison : les Banques populaires
(`KALIARTI000047557473`), les cadres dirigeants de France Travail
(`KALIARTI000029148899`).

**Pas des régimes** : la dotation des anciens présidents de la République, sans
cotisation (loi n° 55-366, article 19, `LEGIARTI000006272630`) ; les dix-huit
autres fonds agréés depuis 2018 : quatorze assureurs qui vendent à toute
entreprise, trois épargnes facultatives et le fonds d'un seul groupe bancaire.

**Les noms en doute, repris le 26 décembre 2026.** Cette passe laissait dix noms sans
réponse. Le propriétaire a demandé des recherches de plus : aucun n'ajoute de fiche.

*Deux caisses vivent encore, sans publier ce qu'elles versent.*

- Celle du **lamanage**, au Havre. La coopérative des marins qui amarrent les navires l'a
  créée en 1990 pour payer « des retraites et allocations » à ses anciens (Journal officiel,
  associations, 29 août 1990), et réunissait encore ses retraités
  [en juin 2025](https://www.societe.com/societe/ste-cooperative-maritime-de-lamanage-des-ports-du-havre-et-antifer-357500958.html).
  C'est la caisse d'une seule entreprise : la fiche `caisses_entreprise_fermees` la nomme.
- Celle des **prêtres du diocèse de Metz**, la CREPAIM, fondée par une ordonnance royale du
  12 août 1844 que vise encore le décret n° 2001-31 (`JORFTEXT000000754516`). L'évêché en
  présentait les comptes à ses prêtres
  [en 2017](https://metz.catholique.fr/actualites/actualites-diocesaines/303035-reunion-conseil-presbyteral/),
  et son bulletin en donnait des nouvelles
  [à l'été 2026](https://metz.catholique.fr/actualites/edm-3/480270-eglise-de-metz-juillet-aout-2026/).
  C'est le complément d'un seul diocèse, au-dessus de la pension de l'État : la fiche
  `cultes_alsace_moselle` la nomme.

*Trois ne payaient déjà plus rien en 1984.* Tout organisme que la loi ou un règlement
chargeait de verser des retraites devait alors, pour chacune, une contribution au fonds spécial
d'allocation vieillesse (code de la sécurité sociale, L. 814-5, `LEGIARTI000006744791`). Les
décrets de 1984 et de 1990 à 1993 nomment ces organismes un par un (`LEGIARTI000006766410`,
`LEGIARTI000006774910`, `LEGIARTI000006775670`, `LEGIARTI000006776563`, `LEGIARTI000006928885`),
jusqu'au dernier pensionné : la chambre de commerce du Havre paie pour deux retraites en 1984,
pour une seule en 1990, puis disparaît de la liste. Ces trois-là n'y sont jamais.

- La **chambre de commerce de Toulon**, que l'Assurance retraite range encore parmi les régimes
  spéciaux, sans texte ni date. Un tel régime vit jusqu'au décret qui met ses agents au régime
  général (même code, R. 711-24, `LEGIARTI000034623061`). L'index n'en a pas pour elle : son nom
  est sans doute resté pour cette raison. Le
  [rapport de la chambre régionale des comptes](https://www.ccomptes.fr/fr/documents/32152) sur la
  chambre du Var, en 2016, ne parle d'aucun régime.
- L'**Institut de France**. Son personnel est au régime général depuis le 1er janvier 1949
  (quatorzième passe, plus bas) ; restait la complémentaire que le décret n° 49-1372 instituait.
  En 2015, la Cour des comptes ne trouvait à l'Institut que des fonctionnaires et des
  contractuels
  ([rapport](https://www.ccomptes.fr/sites/default/files/EzPublish/20150430-rapport-thematique-Institut-de-France.pdf)).
- L'**entrepôt réel des douanes du Havre**, dont la ville avait cédé le privilège à une
  entreprise, les Docks-Entrepôts, dès 1856
  ([base Mérimée](https://pop.culture.gouv.fr/notice/merimee/IA00130197)). Après le décret de
  1938 (`JORFTEXT000000666954`), aucun texte de l'index n'en parle.

*Cinq n'étaient pas des régimes à part.*

- Les **écuries de courses**, à Chantilly : la [Casrec](https://casrec.fr/) verse un secours,
  non une pension. Il faut huit ans de métier et des revenus assez bas ; un prélèvement sur les
  prix des propriétaires de chevaux le paie.
- Les **gérants de succursales**, à Troyes : une caisse de l'Arrco. Leur accord du 18 juillet
  1963, article 11 (`KALIARTI000005767059`), les fait cotiser depuis 1999 à l'AGRR, devenue
  AG2R.
- La **Lyonnaise de banque** (`JORFARTI000001196398`) : une banque du CIC, dont les caisses de
  retraite n'en font qu'une depuis le 1er janvier 2008
  ([comptes de 2011 d'une banque du groupe](https://www.journal-officiel.gouv.fr/telechargements/BALO/pdf/2012/0606/201206061203173.pdf)) ;
  les Assurances du Crédit mutuel en ont pris l'argent en 2009 (`JORFTEXT000020913963`). La
  fiche des régimes intégrés à l'Agirc-Arrco, qui réunit les banques, répond pour elle.
- **L'Avenir**, à Lyon (`JORFTEXT000000722949`) : sans doute la coopérative du bâtiment de ce
  nom, qui avait ouvert une caisse de retraite en 1923
  ([Maitron](https://maitron.fr/charial-antoine/)) et dont le siège a fermé en 1992.
- La **Mutuelle de Poitiers** (`JORFTEXT000000159694`) : la caisse des employés de la direction
  générale d'un assureur. Une caisse d'entreprise, donc, mais rien ne dit ce qu'elle est devenue.

**Ce qu'aucune liste ne donnera** : les contrats de retraite supplémentaire que
chaque entreprise achète à un assureur pour son personnel. Ce ne sont pas des
caisses, et leur liste n'est pas publiée.

## Ce qu'une septième passe a trouvé : les recherches d'une autre IA

Le 25 décembre 2026 encore (action 193), le propriétaire fait chercher la liste des
régimes par Mistral, une fois simplement, une fois en recherche approfondie, et
demande de la confronter aux fiches. Ces recherches sont des pistes : une fiche n'a
changé que lorsqu'une source officielle le disait. Seule la recherche approfondie en a
fait changer.

**Le bâtiment n'a plus de régime à part** (`entrepreneurs_batiment`). La
complémentaire des entrepreneurs du bâtiment avait fermé en 1998. Le 1er janvier
2023, ses points sont devenus des points du RCI, écrit
[l'Assurance retraite](https://www.lassuranceretraite.fr/portail-info/hors-menu/actualites-nationales/actif/2022/votre-retraite-rce-btp.html),
et ses 3 355 retraités de droit propre avec eux
([Conseil d'orientation des retraites](https://www.cor-retraites.fr/sites/default/files/2024-07/Fiche_RCI_0.pdf)).
Le dépôt la disait encore servie à part. Elle rejoint les régimes absorbés, sans
fiche. Le Journal officiel n'en dit rien : le décret n° 50-60 est toujours en vigueur.

**L'électricité et le gaz d'Algérie, du Maroc et de Tunisie manquaient**
(`electricite_gaz_afrique_nord`). La recherche approfondie les nomme, et
[le rapport du Sénat](https://www.senat.fr/rap/l26-156-325/l26-156-325_mono.html)
les compte comme un régime. L'État paie encore ces retraites, 2,9 millions d'euros
prévus en 2027, que la caisse des électriciens et gaziers verse pour lui. Le dépôt
connaissait la ligne du budget, et n'y voyait qu'un remboursement ; la même garantie
de l'État avait pourtant donné deux fiches, les chemins de fer et les transports
urbains d'Afrique du Nord.

**Une fiche avait vieilli, une autre avait une date fausse.** La caisse de Nouvelle-Calédonie
n'a plus de réserves depuis mai 2026 ([gouv.nc](https://gouv.nc/retraite)), et le
congrès a voté le 22 décembre une réforme pour juillet 2027, qui n'est pas encore
promulguée (`cafat_nouvelle_caledonie`). Celle de Wallis-et-Futuna existe depuis le
1er janvier 1978, et non 1975 (`wallis_et_futuna`).

**Une liste de plus** : le tableau des quarante-deux situations de l'annexe
« Pensions » au budget de 2027 nomme quarante-cinq régimes, vingt-six de base, seize
complémentaires et trois additionnels. Tous avaient leur fiche.

**Deux noms qui ne sont pas des régimes.** Le complément des conducteurs routiers
(décret n° 55-1297, articles 42 à 45 bis, `LEGIARTI000024923199`) est une prestation :
l'État paie à ceux qui ont conduit cinq ans la différence avec la pension à taux
plein, 3 278 fois en 2021. Le simulateur, qui ne demande pas ce métier, ne la sert
pas. La Carpilig des imprimeries était une caisse « membre adhérente » de l'Arrco
(accord du 9 mai 1990, article 3, `KALIARTI000005807491`).

**Aucune liste n'est complète.** Les deux recherches ne nommaient ni les pilotes
maritimes, ni les quatre caisses de métier où l'employeur doit cotiser, ni les
anciennes caisses d'entreprise, comme celles d'Esso ou de Saint-Gobain, ni celles
des assurances et des courses de chevaux.
L'État n'a pas la sienne non plus : la direction du budget dit au Sénat que d'autres
subventions à des régimes spéciaux restent « sans doute » à ranger avec celles-ci, et
le rapport demande un recensement de tous les régimes subventionnés pour le budget
de 2028.

## Ce qu'une huitième passe a trouvé : les recherches de Gemini

Le 25 décembre 2026 toujours (action 193), le propriétaire pose la même question à
Gemini, et en donne deux analyses. Chaque régime obligatoire que nomme la première avait
déjà sa fiche, ou une raison écrite de ne pas en avoir. Mais deux de nos fiches avaient
une date de fermeture fausse, et une troisième une phrase fausse. La seconde nomme un
régime obligatoire que nous n'avions pas : elle est plus bas.

**Le port de Strasbourg ne prend plus de nouveaux depuis 2015** (`port_strasbourg`).
Le port écrit que son régime est « en extinction depuis 2016 »
([projet stratégique 2024-2028, page 10](https://www.strasbourg.port.fr/wp-content/uploads/2018/06/PAS_ProjetStrategique.pdf)),
et le dépôt l'avait d'abord daté ainsi ; un document de l'État dit le 1er janvier 2015 (dixième passe, plus bas).
Le dépôt le disait toujours ouvert, parce que la loi de 2023, qui a fermé cinq régimes,
ne le nomme pas : le port l'avait fermé avant elle, par une décision à lui, que le
Journal officiel ne porte pas. L'agent recruté depuis va au régime général et à
l'Ircantec ; pour l'Ircantec, c'est une déduction, le port étant un établissement public
administratif. Le régime date de 1873, et non de 1926
([Union Retraite](https://www.info-retraite.fr/portail-info/fiches/l-a-retraite-des-salaries-du-port-autonome-de-strasbourg)).
L'année de la fermeture varie selon qui la donne : 2015 aussi pour
[un amendement de 2020](https://www.assemblee-nationale.fr/dyn/15/amendements/AMANR5L15PO717460B2623P0D1N018817),
2005 pour le rapporteur du même projet de loi.

**La SEITA a fermé en juillet 1980, et non en 1981** (`seita`). Son régime garde les
agents « en fonctions à la date de promulgation » de la loi du 2 juillet 1980 (décret
n° 62-766, article 107, `LEGIARTI000006324542`). Le simulateur y laissait à tort ceux du
second semestre de 1980.

**Les pompiers volontaires ont cotisé de 2005 à 2015** (`sapeurs_pompiers_volontaires`),
et la loi leur a rendu ces versements (loi n° 96-370, article 15-3,
`LEGIARTI000044375673`). La fiche disait qu'ils n'avaient jamais rien versé. La
prestation reste hors champ.

**Des noms qui ne sont pas des régimes de plus.** L'allocation des enseignants de
l'agricole privé avant leur retraite (ATCA) est une prestation que l'État paie seul
(`retrep`). En Polynésie, les non-salariés ne cotisent que s'ils le demandent, au régime
des salariés (`cps_polynesie`). La caisse de Saint-Barthélemy est un guichet de la
mutualité sociale agricole, sous le droit commun (L. 752-1, `LEGIARTI000042684012`). La
retraite mutualiste du combattant est facultative.

**Ce que l'analyse dit de faux, ou de dépassé.** Elle met au régime général le personnel
du Sénat recruté depuis 2023 : aucune source officielle ne le dit parmi celles qui ont
été lues, et la fiche ne change pas. Elle donne aux buralistes leur taux de 2024, et aux
pompiers volontaires une cotisation qui n'existe plus.

### La seconde analyse : un régime obligatoire manquait

**Les notaires d'Alsace-Moselle ont un régime de plus que leurs confrères**
(`cprn_colmar_metz`). Depuis 1951, le notaire du ressort des cours d'appel de Colmar et
de Metz cotise, en plus de la base et des deux sections de la complémentaire, à un régime
obligatoire que la CPRN tient dans des comptes à part (décret n° 51-310, articles 1er et
5, `LEGIARTI000006781257` et `LEGIARTI000054168227`). Ailleurs, un notaire présente son
successeur, qui lui paie sa charge ; en Alsace-Moselle, il ne le peut pas, et ce régime
le compense. La cotisation est de 3,60 % des produits de l'office, 3,80 % en 2026. La
pension a été la même que celle de la section C, la complémentaire proportionnelle de
tous les notaires : chacune fait 34,26 % de leur pension moyenne en 2023
([rapport d'activité 2023, page 13](https://cprn.fr/wp-content/uploads/cprn-rapport-dactivite-2023.pdf)).
Ils étaient 334 en activité fin novembre 2025
([inspections générales des finances et de la justice, page 258](https://www.justice.gouv.fr/sites/default/files/2026-03/rapport_bilan_loi_CAECE.pdf)).
Le dépôt l'avait croisé le 6 novembre 2026, à l'article 7 du décret n° 2026-418, et rangé
parmi les régimes qu'il ne calcule pas.

**Sa règle a changé le 18 juillet 2026.** Avant, son règlement promettait une allocation
« en principe égale » à celle de la section C (arrêté du 31 mai 2017,
`JORFARTI000034975971`, article 6). Le nouveau (arrêté du 10 juillet 2026,
`LEGIARTI000054437637`) ne le dit plus. Le modèle sert donc deux pensions selon le jour
du départ : égale à celle de la section C avant cette date, comptée ensuite aux points
que la cotisation du régime achète depuis 2020. C'est une lecture, que la fiche dit.

**Le prix du point des notaires était publié, et nous ne le lisions pas**
(`cprn_complementaire`). La caisse donne, année par année, ce que coûte un point de la
section C et ce qu'il rapporte. Le modèle servait toutes les cotisations au rendement de
l'année du départ, et tenait ce rendement à 4,12 % de 2012 à 2023, quand il avait monté
à 4,88 %. Il achète maintenant les points au prix de chaque année depuis 2004
(`valeurs_point.csv`).

**Les médecins des hôpitaux universitaires cotisent à l'Ircantec depuis septembre 2024**
(`ircantec`), sur ce que l'hôpital leur paie en plus de leur traitement de professeur ou
de maître de conférences (décret n° 2024-767, `JORFARTI000049908403`). La fiche ne les
nommait pas.

**La Caisse des dépôts gère les retraites de la Banque de France** (`banque_de_france`).
Elle les liquide et les paie pour le compte de la Banque, qui garde les placements de sa
caisse de réserve (décret n° 2007-262, article 1er, `LEGIARTI000047909408` ;
[fiche du COR, 2024](https://www.cor-retraites.fr/sites/default/files/2024-07/Fiche_BDF_vf.pdf)).
La fiche disait « gestion : sa caisse ».

**Ce que l'analyse dit de faux, ou de dépassé.** Elle ferme le régime de retraite du port
de Bordeaux en 2018 : c'est la maladie, la maternité et le décès qui sont passés au
régime général le 1er janvier 2018 (loi n° 2015-1702, article 30,
`LEGIARTI000036390401`). Elle donne aux agents de change un régime spécial, qu'ils n'ont
pas eu : ils étaient à la CAVOM, la caisse des officiers ministériels, et leur retraite de
base est passée au régime général le 1er janvier 1989 (loi n° 89-18, article 19,
`LEGIARTI000006756506`). Elle ferme la SEITA en 1985 : les textes disent juillet 1980.
Elle fermait le port de Strasbourg en 2015, et elle avait raison contre nous (dixième
passe, plus bas). L'Arrco couvre Saint-Pierre-et-Miquelon
depuis 1988, et non 1995 (arrêté du 21 juin 1988, `JORFTEXT000000498739`).

## Ce qu'une neuvième passe a trouvé : la liste de Grok

Le propriétaire a donné, le 25 décembre 2026, la liste des régimes obligatoires faite par
une troisième IA, Grok. Chaque nom y a été cherché dans les fiches : tous y étaient, et
aucun régime ne manquait. Elle suit un tableau de l'Union Retraite,
« [Les régimes de retraite en France](https://www.info-retraite.fr/portail-info/files/live/sites/PortailInformationnel/files/pdf/rapport%20d%20activite/union-retraite_regimeenfrance.pdf) »
(mars 2026), qui dit, métier par métier, à quelles caisses chacun cotise. Les listes déjà
confrontées disaient quels régimes existent ; aucune ne disait QUI y cotise. Le tableau
est recopié dans `_listes_officielles.yaml` (`qui_cotise_ou`), et un test y confronte
chacun des statuts du simulateur. Deux étaient mal rangés.

**Les pilotes, les hôtesses et les stewards ne sont pas à l'Agirc-Arrco**
(`crpnpac`). Leur caisse, la CRPN, est leur seule complémentaire : l'Agirc-Arrco
n'affilie que les salariés « qui ne relèvent pas d'un régime complémentaire » propre à
leur métier (L. 921-1 du code de la sécurité sociale, `LEGIARTI000047452643` ; L. 6527-1
du code des transports, `LEGIARTI000042655816`). La caisse l'écrit aux employeurs
([consignes de déclaration, février 2022](https://net-entreprises.fr/media/documentation/crpnpac-fiche-comment-declarer.pdf)),
et la Cour des comptes les dit « les seuls » dans ce cas
([rapport S2025-1632](https://www.ccomptes.fr/sites/default/files/2025-12/20251210-S2025-1632-Caisse-de-retraite-du-personnel-navigant-de-l-aviation-civile.pdf)).
Le simulateur leur ajoutait l'Agirc depuis 1947 et l'Arrco depuis 1963, et retenait sur
leur paie les deux contributions d'équilibre de l'Agirc-Arrco, qu'ils ne doivent pas non
plus. À l'inverse, il ne les faisait cotiser à leur caisse que depuis 1963, quand elle
perçoit depuis 1952 (loi n° 51-482, article 4 ; décret n° 52-43, `JORFTEXT000000687965`).

**Les maîtres du privé recrutés depuis 2017 sont à l'Ircantec** (`ircantec`), la
complémentaire des contractuels de l'État, et non à l'Agirc-Arrco. Ceux d'avant y restent
« jusqu'à la rupture du contrat de travail » (loi n° 2014-40, article 51,
`LEGIARTI000028494668` ;
[réponse du Gouvernement au Sénat, 2017](https://www.senat.fr/questions/base/2017/qSEQ170800946.html)).

**Et ceux d'avant 2017 étaient cadres** (`agirc`). L'État et le maître se partageaient une
cotisation à l'Agirc, de l'agrégé au maître auxiliaire (décret n° 80-6, article 3,
`LEGIARTI000006455619`) ; seul l'instituteur du privé n'y cotisait pas. Le simulateur les
tenait tous pour des non-cadres.

**Leur retraite additionnelle était mal servie** (`enseignants_prive_additionnel`). Elle
demande dix-sept ans de services depuis 2015, et non quinze ; qui ne les a pas reçoit ses
cotisations en une fois, et non une rente ; elle attend l'âge légal, même après une
carrière longue ; et elle ne se calcule que sur la part des pensions qui revient aux
années d'enseignement (R. 914-138 à R. 914-140 du code de l'éducation,
`LEGIARTI000024113132`, `LEGIARTI000024113137`, `LEGIARTI000020055770`).

**Un emploi de quelques mois ailleurs fait perdre son régime** au clerc de notaire
(`crpcen`), à l'agent de l'électricité et du gaz (`ieg`) et au maître du privé qui
reviennent ensuite. Le simulateur ne voyait que les années entières.

**Ce que la liste dit de faux, ou de dépassé.** Elle laisse ouvert le régime du port de
Strasbourg, fermé depuis 2015. Elle dit facultatif tout le troisième étage, que quatre
régimes imposent (`kerialis`, `carco`, `cpcea_retraite_supplementaire`,
`ccpma_retraite_supplementaire`). Elle dit « en extinction » les petits régimes
d'outre-mer, quand la Polynésie et la Nouvelle-Calédonie comptent chacune plus de
60 000 cotisants. Et elle oublie vingt-quatre régimes en cours, dont les cinq des
soignants conventionnés, les pilotes maritimes et les notaires d'Alsace-Moselle.

## Ce qu'une dixième passe a trouvé : l'analyse de ChatGPT

Le propriétaire a donné, le 26 décembre 2026, le répertoire des régimes fait par une
quatrième IA, ChatGPT : quatre-vingt-douze entrées, chacune avec ses sources. Chacune a
été cherchée dans les fiches : aucune ne nomme un régime que nous n'ayons pas. Mais ses
sources, que nous n'avions pas toutes lues, contredisaient nos fiches sur plusieurs points.
Chaque écart a été vérifié dans les textes.

**Le port de Strasbourg a fermé son régime le 1er janvier 2015, et non en 2016**
(`port_strasbourg`). L'étude d'impact du projet de loi n° 2623
([24 janvier 2020, page 881](https://www.assemblee-nationale.fr/dyn/15/textes/l15b2623_etude-impact.pdf))
le dit d'après le statut du personnel : « il n'est plus possible de recruter des agents
sous ce statut depuis le 1er janvier 2015 ». L'agent recruté en 2015 passe donc au régime
général et à l'Ircantec.

**La retenue de ses agents était fausse depuis 1930.** La fiche leur prêtait 10,85 %, sans
source. La même étude (pages 407 et 409) donne 8,69 % en 2018 et 10,58 % en 2025 pour qui
est entré depuis 1984, et 0,84 % puis 2,73 % pour les autres. Les années d'avant 2018 en
sont déduites, et la fiche le dit : la retenue des fonctionnaires de 1984 à 2013, celle de
la SNCF à 0,10 point près de 2014 à 2017, et rien avant 1984.

**La retenue des agents de six régimes spéciaux** était fausse aussi (`sncf`, `ratp`, `ieg`,
`opera_de_paris`, `comedie_francaise`, `mines`) : de longs taux uniques, souvent sans
source. Elle suit maintenant ses décrets, au taux du 1er janvier de chaque année. De 1984 à
1991, les marches sont celles des fonctionnaires : 7 %, 7,7 %, 7,9 %, 8,9 %, puis 7,85 %.
Les mines y sont restées (décret n° 46-2769, article 90, `LEGIARTI000037456829`). La SNCF
monte de 8,05 % en 2014 à 10,95 % en 2026 (décret n° 2007-1056, article 2, VI,
`LEGIARTI000048896711`), l'Opéra et la Comédie-Française de 8 % à 11,10 % (décret n° 91-613,
articles 6 et 7, `LEGIARTI000053302488` et `LEGIARTI000053302491`). La RATP est à 12 % depuis
2006 et à 12,95 % depuis 2019 (décret n° 2005-1638, article 1er, `LEGIARTI000050710633`),
l'électricité et le gaz à 12 % depuis 2005 et à 12,78 % depuis 2020 (décret n° 2006-110,
article 1er, `LEGIARTI000029924593`). Avant 1991, la retenue de la RATP est déduite des
autres : son règlement n'est pas publié.

**L'avocat au Conseil d'État et à la Cour de cassation est à la caisse des avocats**
(`cnbf`), et non à celle des officiers ministériels (`cavom_complementaire`), où le menu du
simulateur l'envoyait. La loi le nomme en premier (L. 651-1 du code de la sécurité sociale,
`LEGIARTI000037062765`), et le décret n° 48-1179 (article 3, `LEGIARTI000006764025`) le
rangeait déjà avec les avocats des barreaux.

**Deux caisses de libéraux ont aussi des salariés.** L'expert-comptable salarié inscrit à
l'ordre cotise à la CAVEC, en plus du régime général et de l'Agirc-Arrco (L. 642-4,
`LEGIARTI000025013715` ; décret n° 53-506, article 2, `LEGIARTI000054168240`). L'avocat
salarié est à la CNBF, et ne paie que 40 % de ses cotisations (D. 652-2,
`LEGIARTI000038774438`). Le simulateur ne calcule pas ces deux cas, et les fiches le disent.

**Le clerc de notaire d'Alsace-Moselle a aussi le régime général** (`crpcen`). La fiche le
rangeait avec les autres. Dans ces trois départements, la CRPCEN vient « en complément du
régime général » (décret n° 90-1215, article 124, `LEGIARTI000019375494`), et verse depuis
2008 la différence avec la pension commune (article 130, `LEGIARTI000019375503`). Le total
que le simulateur affiche est donc juste, sauf pour les partis de 1991 à août 2008, dont le
complément avait sa formule, et la fiche le dit.

**Des élus manquaient aux fiches.** Deux associations de 1959 paient encore les anciens
conseillers de Paris (`elus_locaux_avant_1992`). Les ministres polynésiens cotisent à la
caisse des salariés depuis le 1er juin 2024, en plus de leur épargne (`elus_pacifique` ;
arrêté n° 558 CM du 25 avril 2024). Les élus de Wallis-et-Futuna sont au régime du
territoire depuis une délibération de 2017 (`wallis_et_futuna`).

**L'Agirc-Arrco peut s'appliquer à Mayotte**, quand la fiche de la caisse mahoraise la
disait « pas applicable » : une entreprise y adhère par un accord, comme en Polynésie et à
Wallis-et-Futuna (accord du 17 novembre 2017, article 13, `KALIARTI000036731886`).

**D'autres précisions.** Les fonctionnaires territoriaux et hospitaliers employés moins de
vingt-huit heures par semaine sont à l'Ircantec. En Nouvelle-Calédonie, les indépendants ne
cotisent à la CAFAT que s'ils le demandent, après cinq ans d'affiliation. Les Terres
australes et antarctiques françaises n'ont pas de régime : leur personnel est au régime
général (L. 311-3, 39°, `LEGIARTI000051284232`). La retraite du combattant s'appelle, depuis
le 1er juillet 2023, l'allocation de reconnaissance du combattant.

**Une liste officielle de plus** est confrontée aux fiches : les régimes que l'Union
Retraite dit absents de son groupement
([24 septembre 2026, page 3](https://www.cor-retraites.fr/sites/default/files/2026-09/2.20260924%20Pr%C3%A9sentation%20Union%20Retraite%20COR.pdf)).
Tous avaient leur fiche.

**Ce que l'analyse oublie.** Six de nos soixante-huit régimes en cours : les pilotes de port,
les titulaires des ports de Bordeaux, du Havre et de Marseille, le personnel des Journaux
officiels, et trois caisses de retraite supplémentaire obligatoire (`kerialis`,
`cpcea_retraite_supplementaire`, `ccpma_retraite_supplementaire`). Elle en nomme donc
soixante-deux, quand Grok en nommait quarante-quatre, et nous n'y avons pas trouvé d'erreur.

## Ce qu'une onzième passe a trouvé : la seconde analyse de ChatGPT

Le propriétaire a donné, le 26 décembre 2026, une seconde analyse de ChatGPT :
soixante et onze fiches de régimes et quarante et une fiches annexes. Chacune a été
cherchée dans les nôtres. Deux régimes fermés nous manquaient, et les sources de
l'analyse ont fait relire la retraite des artistes, qui était fausse avant 1977.

**Deux caisses fermées manquaient** : celle des transports en commun de la région
lyonnaise (`transports_lyonnais`) et celle du chemin de fer de La Mure, en Isère
(`chemin_fer_la_mure`). La Cnav paie encore ces pensions, et ses comptes les nomment
([états financiers 2025, page 51](https://www.lassuranceretraite.fr/portail-info/files/live/sites/pub/files/PDF/etat-financier-2025.pdf)).
La loi n° 2003-1312 leur donne la garantie de l'État (article 80, I, 23°,
`LEGIARTI000027669382`). Le budget de 2023 comptait 53 retraités pour les deux
([page 36](https://www.assemblee-nationale.fr/dyn/content/download/494562/file/PAP2023_BG_Regimes_sociaux_retraite.pdf)).
Leurs règlements n'ont pas été trouvés : le simulateur ne les calcule pas.

**La retraite de base des artistes d'avant 1977 manquait.** Le peintre, le compositeur et
l'auteur dramatique exerçaient une profession libérale (loi n° 48-101, article 6) : ils
étaient à la caisse des libéraux, depuis 1949 pour les arts graphiques et plastiques, 1957
pour les compositeurs, 1960 pour les auteurs dramatiques. Le régime général ne les prend
qu'au 1er janvier 1977 (loi n° 75-1348), et l'IRCEC leur sert encore ces droits, que la
Cnav rembourse (décret n° 77-222, article 7, `LEGIARTI000006766692`). Le modèle ne leur
donnait rien pour ces années.

**Leur complémentaire prélevait un taux qu'aucun texte ne porte.** De 1962 à 1980, la fiche
`ircec_raap` prenait 8 % du revenu. Le décret n° 62-420 (Journal officiel du 13 avril 1962,
page 3829) crée quatre classes, et inscrit d'office dans la plus basse, six points par an,
qui ne choisit pas : c'est la règle que le modèle suivait déjà à partir de 1981. Les
montants de 1962 à 1968, de 1972 à 1983 et de 1989 sont maintenant lus au Journal officiel ;
ceux de 1969 à 1971 restent déduits.

**L'écrivain n'a pas la même retraite que le peintre.** Il est au régime général depuis 1957
(décret n° 57-409, `LEGIARTI000006767495`), et n'a de complémentaire que depuis 2004, comme
le traducteur (loi n° 2003-517, article 2 ; décret n° 2004-461, articles 11 et 13). Il a
maintenant son statut, « Écrivain ou traducteur ». Le modèle, qui le rangeait avec les
peintres, lui donnait des points de complémentaire dès 1977.

**D'autres précisions.** L'Association pour la prévoyance collective, et non l'État, paie les
anciens agents de l'ORTF : ils étaient douze au 1er juillet 2026
([projet annuel de performances 2027, page 78](https://www.assemblee-nationale.fr/dyn/contenu/visualisation/1128300/file/PAP%202027%20-%20Pensions.pdf)).
Les chemins de fer secondaires avaient encore 1 242 retraités fin 2025 (comptes de la Cnav,
page 221). La Cavimac a remplacé la caisse des cultes le 1er janvier 2000, et non en 1998
(loi n° 99-641, article 71, `LEGIARTI000006758180`). La Cnav équilibre le régime du chemin de
fer franco-éthiopien depuis 2025. Les artistes-auteurs qui résident à Mayotte sont aux
complémentaires de l'IRCEC depuis le 23 juillet 2026 (`LEGIARTI000054468946`).

**Une liste officielle de plus** est confrontée aux fiches : les régimes fermés que la Cnav
équilibre depuis 2025, à la page 51 de ses comptes.

**Ce que l'analyse oublie.** Cinq de nos soixante-huit régimes en cours : le personnel des
Journaux officiels, les employés des commissaires de justice (`carco`), les deux retraites
supplémentaires obligatoires de l'agriculture (`cpcea_retraite_supplementaire`,
`ccpma_retraite_supplementaire`) et les élus du Pacifique (`elus_pacifique`). Deux autres n'y
sont qu'en annexe : les salariés des cabinets d'avocats (`kerialis`) et les titulaires des
ports de Bordeaux, du Havre et de Marseille. Elle compte aussi comme un régime
« l'ancienne base des artistes » : c'est la retraite de base des libéraux, que l'IRCEC sert.

## Ce qu'une douzième passe a trouvé : l'analyse de Perplexity

Le propriétaire a donné, le 26 décembre 2026, la liste des régimes faite par une cinquième
IA, Perplexity. Chaque nom y a été cherché dans les fiches : tous y étaient. Mais elle renvoie
aux régimes spéciaux de l'Assurance retraite, et ceux que la Cnav dit supprimés
contredisaient une de nos fiches.

**Les ports de Bordeaux, du Havre et de Marseille ont fermé leurs trois régimes**
(`ports_autonomes_titulaires`). La fiche les comptait parmi les régimes en cours, disait leurs
règlements inédits, et leur pension versée en plus du régime général. Le Journal officiel
porte pourtant les deux décrets qui rattachent leurs agents au régime général, Marseille le
1er juillet 1959 (n° 59-809, `JORFTEXT000000299092`) et Le Havre le 1er janvier 1962
(n° 62-152, `JORFTEXT000000299349`), chacun avec son règlement. Les agents d'alors gardent la
garantie de leur ancienne pension : à Marseille, 1/50 du traitement par année de service, à
60 ans ; au Havre, 1/60, à 62 ans. La caisse n'en paie que ce que le régime général et la
complémentaire ne couvrent pas. Marseille le faisait encore pour 220 personnes en 2016
([Cour des comptes, pages 91 et 92](https://www.ccomptes.fr/fr/documents/34195)), Le Havre pour
19 personnes fin 2025
([comptes du port, page 27](https://www.impots.gouv.fr/sites/default/files/media/1_metier/3_partenaire/organismes_publics/2025_cac_gpfmas_conso.pdf)).
Bordeaux est au régime général depuis 1952
([Sénat, rapport n° 134 (2015-2016), article 18](https://www.senat.fr/rap/l15-134-7/l15-134-75.html) ;
décret n° 52-286, `JORFTEXT000000886388`).

**D'autres régimes spéciaux supprimés, sans fiche.** L'index du Journal officiel n'en porte
que les titres, et aucun ne verse plus rien à notre connaissance : les chambres de commerce de
Nantes (décret n° 52-1183, `JORFTEXT000000319584`), avec les portefaix de ses entrepôts (décret
du 16 novembre 1954, `JORFTEXT000000328310`), et de La Rochelle (décret du 2 septembre 1954,
`JORFTEXT000000508597`) ; les caisses d'épargne du Bas-Rhin, du Haut-Rhin et de la Moselle
(décret n° 56-538, `JORFTEXT000000876430`) ; la Banque de l'Algérie, déjà nommée plus haut, dont
la Banque de France a repris les pensionnés (décret n° 74-689, `JORFTEXT000000498205`). La
liste de la Cnav en nomme d'autres : ils sont plus bas, à la quatorzième passe.

**Une liste officielle de plus** est confrontée aux fiches : les dix régimes spéciaux que le
décret n° 2014-1617 écarte du compte pénibilité (article 1er, `LEGIARTI000029967719`).
Perplexity la donne pour la liste légale des régimes spéciaux, qui est à l'article R. 711-1 du
code de la sécurité sociale. Tous avaient leur fiche.

**Ce que l'analyse dit de faux, ou de dépassé.** Elle reprend au Sénat « 26 régimes de base,
dont 19 encore ouverts »
([rapport général n° 139 (2025-2026), annexe 24](https://www.senat.fr/rap/l25-139-324/l25-139-3241.html)) :
deux de ces lignes ne sont pas des régimes de retraite, le minimum vieillesse et l'indemnisation
des pompiers volontaires, et la Seita, la préfecture du Haut-Rhin et les chemins de fer
d'Éthiopie et d'outre-mer sont fermés depuis longtemps ; il reste, selon nos fiches, 24 lignes,
dont 14 prennent encore de nouveaux affiliés. Elle met les salariés agricoles à la
complémentaire de la MSA, quand ils sont à l'Agirc-Arrco. Elle fait gérer la complémentaire des
indépendants par une Sécurité sociale des indépendants dont les caisses ont disparu en 2020, et
la RAFP par la Caisse des dépôts, qui n'est que l'opérateur de l'ERAFP. Elle dit facultatif tout
le troisième étage, que quatre régimes imposent.

**Ce qu'elle oublie.** Vingt-neuf de nos soixante-sept régimes en cours, dont ceux d'outre-mer,
les cinq des soignants conventionnés, et les complémentaires des artistes-auteurs, des avocats
et du personnel navigant.

## Ce qu'une treizième passe a trouvé : les deux analyses de Claude

Le propriétaire a donné, le 26 décembre 2026, deux listes des régimes faites par Claude.
Chaque nom y a été cherché dans les fiches : tous y avaient la leur, ou la raison de ne pas
en avoir. Mais, en relisant les textes de chaque régime, on a trouvé deux règles fausses, un
régime dit éteint qui paie encore, et un autre dit en cours qui ne paie plus.

**En Nouvelle-Calédonie et à Saint-Pierre-et-Miquelon, la complémentaire suit la caisse
locale.** Qui a la pension de cette caisse sans abattement prend l'Agirc-Arrco sans abattement
non plus, si la moitié au moins de son activité s'est faite sur place : depuis 2007 en
Nouvelle-Calédonie, depuis octobre 2012 dans l'archipel
([circulaire Agirc-Arrco 2020-02-DRJ, fiche 3, I.1.3.4](https://www.gisti.org/IMG/pdf/2020-02-drj_regime_agirc-arrco_reglementation_applicable_aux_individus.pdf)).
Le modèle lui retirait jusqu'à 22 % à soixante-deux ans. Règle :
`agirc_arrco_taux_plein_outre_mer`.

**À Mayotte, une part des trimestres d'avant 2003 est attribuée.** Un incendie a détruit en
1993 les archives de la caisse. Depuis 2022, qui a travaillé à Mayotte avant 2003, et cotisé
assez depuis, reçoit de 5 à 60 % des trimestres qui lui manquent de 1987 à 2002 (décret
n° 2003-589, article 8-1, `LEGIARTI000044808996`). Le modèle n'en donnait aucun. Règle :
`mayotte_trimestres_1987_2002`.

**L'ancien régime local d'Alsace-Moselle paie encore** (`regime_local_alsace_moselle`).
L'inventaire le disait fondu dans le régime général en 1946. Le code de la sécurité sociale en
garde les règles (L. 357-1, `LEGIARTI000006742686`) : qui y a cotisé avant le 1er juillet 1946
peut encore choisir la pension qu'elles donnent (réponse à la question écrite n° 45703, Journal
officiel du 31 mars 1997). Il a maintenant sa fiche, comme une part du régime général, qui
paie ces pensions.

**Le régime des cantonniers de l'État est éteint** (`cantonniers_etat`). En 2006, la Caisse des
dépôts gérait encore les pensions des chemins de fer de l'Hérault et des cantonniers de l'Isère.
Sa [liste d'octobre 2025, partie 11](https://www.caissedesdepots.fr/sites/cdc.fr/files/2025-10/Notice-d-information-Gestion-des-retraites.pdf),
qui va jusqu'aux fonds de quelques pensionnés, ne les nomme plus. Les vingt-cinq lignes de cette
liste sont maintenant confrontées aux fiches.

**Ce que les deux analyses disent de faux, ou de dépassé.** La première compte le port de
Strasbourg parmi les régimes ouverts ; la seconde hésite, pour la fin de ses recrutements,
entre 2005 et 2015 : c'est le 1er janvier 2015. La seconde rend l'Agirc-Arrco obligatoire à
Saint-Pierre-et-Miquelon en 1995 : c'est le 1er janvier 1988 (arrêté du 21 juin 1988,
`JORFTEXT000000498739`). Elle fait payer encore la complémentaire des entrepreneurs du bâtiment,
dont les points sont ceux des indépendants depuis 2023, et ne sait pas si le personnel de la
caisse des mines entre encore à son régime, fermé depuis le 1er mai 2005 (ordonnance
n° 2005-389, article 4). Les deux rangent parmi les régimes le fonds de la mairie de
Fort-de-France, qui n'en est pas un ; la seconde y ajoute les compléments de la Compagnie
générale des eaux et de la SEVESC, et l'assurance vieillesse, volontaire, des indépendants
polynésiens. Pour l'Imprimerie nationale, la première ne sait pas si elle paie encore, la
seconde la range à l'État : elle avait sa caisse, éteinte en 2013.

**Ce qu'elles oublient.** La première, neuf de nos soixante-sept régimes en cours : les quatre
retraites supplémentaires obligatoires (`kerialis`, `carco`, `cpcea_retraite_supplementaire`,
`ccpma_retraite_supplementaire`), les notaires d'Alsace-Moselle, les Journaux officiels, les
pilotes maritimes, le personnel de la caisse des mines et les élus du Pacifique. La seconde,
trois : les notaires d'Alsace-Moselle, les Journaux officiels et les pilotes maritimes ; elle
dit n'avoir pas pu vérifier les élus du Pacifique.

## Ce qu'une quatorzième passe a trouvé : les listes de la Cnav

Le 26 décembre 2026, le site où la Cnav publie ses textes était en maintenance. Un moteur de
recherche en a rendu les pages par extraits : la liste des régimes de base obligatoires, celle
des régimes spéciaux, celle des régimes spéciaux supprimés, et deux circulaires. Les trois
listes ont été relues à leur source le 28 décembre, et entrent, ligne à ligne, aux listes
officielles. Chaque nom a été cherché dans les fiches, et chaque décret au Journal officiel.
Aucun régime en cours ne manquait. Deux fiches oubliaient une partie de ceux que leur caisse
paie, une troisième était fausse, et deux régimes fermés, qui paient encore, nous étaient
inconnus.

**La Banque de France paie aussi les anciens de la Banque de l'Algérie.** Un décret de 1974 a
mis fin à leur régime, et la Banque de France sert depuis leurs pensions, revalorisées comme
celles de ses agents (loi n° 73-1128, article 10, `LEGIARTI000006272872`). Qui travaillait à
Alger à vingt ans, en 1962, en a quatre-vingt-quatre en 2026. La fiche `banque_de_france` ne le
disait pas.

**L'Opéra de Paris paie aussi les anciens de l'Opéra-Comique.** Leur caisse est supprimée, et celle
de l'Opéra en assume « les droits et obligations » (décret n° 68-382, article 1er,
`LEGIARTI000006765520`). Ceux qui travaillaient salle Favart le 26 mars 1990 y sont restés (article
59, `LEGIARTI000006765664`) : qui y entrait à vingt ans cette année-là en a cinquante-six. La fiche
`opera_de_paris` ne nommait que l'Opéra.

**L'Assemblée nationale paie encore trois régimes fermés.** La Cnav range parmi les régimes de base
celui des fonctionnaires « de l'Assemblée nationale, de l'Union française et du Conseil de la
République ». Les comptes de l'Assemblée disent ce qu'il en reste
([rapport des Questeurs sur 2025, pages 48, 85 et 86](https://www2.assemblee-nationale.fr/static/comptes/Rapport_du_college_des_Questeures_commission_speciale_2025.pdf)) :

| Régime | Bénéficiaires en 2025 | Payé en 2025 | Fiche |
|---|---|---|---|
| Conseillers de l'Assemblée de l'Union française | 17 | 247 506 € | `assemblee_union_francaise`, corrigée |
| Personnel de cette assemblée | 13 | 190 397 € | `personnel_union_francaise`, neuve |
| Délégués de l'Assemblée algérienne | 2 | 53 792 € | `assemblee_algerienne`, neuve |

La fiche des conseillers disait que la loi du 27 juin 1962 organisait leur caisse. Elle la
supprime (n° 62-698, article 3), et l'Assemblée nationale paie depuis leurs pensions, calculées
comme celles des députés d'alors. Le texte qui lui donne aussi les pensions des délégués algériens
n'a pas été trouvé. Elle verse enfin une allocation viagère à l'ayant droit d'un ancien employé
temporaire, 2 141 € en 2025 (page 86) : une prestation, non un régime, et elle n'a pas de fiche.

**Les caisses des députés et des sénateurs tiennent à une ordonnance** de 1958 (n° 58-1210,
article 5, `LEGIARTI000006275772`) : elles « sont maintenues ». Leurs fiches ne la citaient pas.

**Vingt-deux régimes spéciaux supprimés**, chacun avec sa date et son décret, sont à la
[liste de la Cnav](https://legislation.lassuranceretraite.fr/#/expose?file_leaf_ref=cotisation_salaire_reversement_cotisation_regime_special_supprime_ex.aspx).
Quatre sont ceux des ports, réunis dans une fiche. Huit étaient déjà nommés plus haut, de la
Banque de l'Algérie à l'Institut de France. Dix nous étaient inconnus, dont deux que les extraits
du 26 décembre n'avaient pas montrés, les maîtres auxiliaires et l'Office des pêches :

| Régime | Supprimé le | Texte |
|---|---|---|
| Journal *Le Petit Parisien* | 1er octobre 1948 | [décret n° 48-1102](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=DEC_481102_07071948.aspx) |
| Chambre de commerce d'Armentières et d'Hazebrouck | 1er janvier 1949 | [décret n° 52-703](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=DEC_52703_16061952.aspx) |
| Chambre de commerce de Dunkerque | 1er janvier 1952 | [décret n° 52-285](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=DEC_52285_27021952.aspx) |
| Chambre de commerce de Boulogne-sur-Mer | 1er juillet 1952 | [décret n° 52-701](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=DEC_52701_16061952.aspx) |
| Compagnie fermière de Vichy | 1er juillet 1952 | [décret n° 52-702](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=DEC_52702_16061952.aspx) |
| Office scientifique et technique des pêches maritimes | 1er avril 1953 | [décret n° 53-31](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=DEC_5331_27011953.aspx) |
| Chambre de commerce de Lorient et du Morbihan | 1er juillet 1953 | [décret du 10 juin 1953](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=DEC_10061953.aspx) |
| Chambre de commerce de Nice et des Alpes-Maritimes | 1er janvier 1954 | [décret du 15 décembre 1953](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=DEC_15121953.aspx) |
| Maîtres auxiliaires de l'État | 11 février 1954 | décret n° 54-983 (`JORFTEXT000000673688`) |
| Gardes forestiers auxiliaires | 1er janvier 1963 | décret n° 62-1512 (`JORFTEXT000000849184`) |

Aucun des dix n'a de fiche, parce qu'il n'en reste rien à payer. La Cnav publie le texte de huit
décrets, ceux dont le lien est au tableau, et tous font la même chose : le régime général reprend
les agents et les retraités, comme s'ils y avaient cotisé depuis juillet 1930, et reçoit un
capital.

**Un de plus, que cette liste n'a pas** : les peseurs, jaugeurs et mesureurs jurés de
Marseille, qu'une [circulaire de 1956](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=CR_MIN_85SS_27071956.aspx)
nomme. Ils sont passés en 1968 à la caisse des collectivités locales (décret n° 68-315,
`JORFTEXT000000335190`), comme les Forts des Halles dix ans plus tôt.

**Un nom sans texte, clos.** Quatre circulaires de la Cnav, de 2005 à 2013, dont
[celle de 2007](https://legislation.lassuranceretraite.fr/#/references-reglementaires?file_leaf_ref=CR_CN_2007008_19012007.aspx),
rangent parmi les régimes « en voie d'extinction » ceux « des organismes de sécurité sociale du
Haut-Rhin, du Bas-Rhin et de la Moselle ». Leur liste n'est donnée qu'« à titre indicatif », celles
de la Cnav que l'on vient de lire ne les ont pas, et l'index du Journal officiel n'en porte aucun
texte. Ils ne payaient sans doute plus rien dès 1984 : les décrets qui taxaient chaque caisse par
pension servie, en 1984 et de 1990 à 1993, ne les nomment jamais (« Les noms en doute », plus
haut).

**La déclaration des employeurs** entre aux listes officielles : les codes de régime que chaque
employeur écrit chaque mois, vingt-deux pour la base et huit pour la complémentaire
([cahier technique de 2027, pages 194, 195 et 293](https://www.net-entreprises.fr/media/documentation/dsn-cahier-technique-2027.1.pdf)).
Tous avaient leur fiche, ou leur ligne d'inventaire.

## Ce qu'une quinzième passe a trouvé : l'analyse de DeepSeek

Le propriétaire a donné, le 27 décembre 2026, la liste des régimes faite par une septième IA,
DeepSeek. Chaque nom y a été cherché dans les fiches : tous y étaient. Chaque source qu'elle
cite et que son site laissait lire a été ouverte : aucune ne contredit une fiche.

**Deux pages officielles donnent les mêmes règles que nous.** Celle de la Douane sur
[les buralistes](https://www.douane.gouv.fr/fiche/regime-dallocations-viageres-des-gerants-de-tabacs-ravgdt)
a les âges, les réductions, la valeur du point et la réversion de `gerants_debits_tabac`. Elle
retarde seulement sur la cotisation : 1,570 % de la remise, le taux de 2024, quand le décret
n° 63-1104 porte 1,555 % depuis le 1er janvier 2025 (article 2, `LEGIARTI000048725388`). Celle de
Service-Public sur
[la retraite additionnelle des fonctionnaires](https://www.service-public.gouv.fr/particuliers/vosdroits/F12387)
a les valeurs du point et le seuil de 5 125 points de `rafp`.

**Une liste officielle de plus** est confrontée aux fiches : les huit régimes de l'annexe 4 des
comptes de la Sécurité sociale de 2025
([page 5](https://www.assemblee-nationale.fr/dyn/contenu/visualisation/1112985/file/PLACSS2025_Annexe%204.pdf)).
Tous avaient la leur. Elle-même n'est pas complète : les régimes des artistes-auteurs, des
maîtres du privé et des buralistes, obligatoires aussi, n'y sont pas.

**Ce que l'analyse dit de faux, ou de dépassé.**

- *« 26 régimes de base + 16 complémentaires + 3 additionnels = 42 »* : la somme fait 45. Le
  budget de 2027 compte 45 régimes, et quarante-deux situations professionnelles, qui sont les
  façons de les combiner
  ([annexe « Pensions », page 25](https://www2.assemblee-nationale.fr/static/17/Annexes-DL/PLF_2027/12-Jaune-2027-Pensions-de-retraite-fonction-publique.pdf)).
- *Le régime des mines* serait encore ouvert : il est fermé aux embauchés depuis le 1er septembre
  2010 (décret n° 2010-975). Celui du port de Strasbourg l'est depuis le 1er janvier 2015, ce
  qu'elle ne dit pas.
- *Les élus locaux* ne seraient au régime général que s'ils cessent leur métier, ce que la note 36
  de la même annexe écrit aussi. La loi les y affilie tous (L. 382-31, `LEGIARTI000048697317`) :
  ils cotisent dès que leurs indemnités dépassent la moitié du plafond de la Sécurité sociale
  (D. 382-34, `LEGIARTI000027364746`), et sur la moindre indemnité s'ils ont cessé leur métier.
- *Les artistes-auteurs* y seraient depuis 2020 : c'est depuis 1977, et 1957 pour l'écrivain.
- *L'ASV et la PCV* seraient deux régimes : la seconde est
  [le nouveau nom de la première](https://www.cnavpl.fr/les-regimes/regimes-complementaires-et-prevoyance/),
  et L. 645-1 (`LEGIARTI000037062649`) la donne aux cinq professions de santé conventionnées, non
  aux seuls médecins.
- *Le clergé et les mineurs* n'auraient pas de complémentaire, d'après la même annexe : le tableau
  de l'Union Retraite leur donne l'Agirc-Arrco, comme nos fiches.
- *Les régimes fermés* seraient tous à la charge du régime général : L. 134-3 ne nomme ni
  l'Imprimerie nationale, ni les caisses d'Alsace-Moselle, ni les chambres de commerce.
- *L'étage supplémentaire* serait tout entier facultatif : quatre caisses de métier l'imposent.
- *L'article R. 711-1*, la liste légale des régimes spéciaux, y est cité dans une version remplacée
  le 1er septembre 2023 (`LEGIARTI000048031379`).

**Ce qu'elle oublie.** Quinze de nos soixante-sept régimes en cours : les sept d'outre-mer, les
quatre retraites supplémentaires obligatoires, les notaires d'Alsace-Moselle, les Journaux
officiels, les pilotes maritimes et le personnel de la caisse des mines.

## Ce qu'une seizième passe a trouvé : l'analyse de Muse Ember

Le propriétaire a donné, le 27 décembre 2026, la liste des régimes faite par une huitième IA,
Muse Ember. Chaque nom y a été cherché dans les fiches : tous y étaient, et ses dates de
fermeture sont les nôtres. Elle dit le régime des buralistes « additionnel obligatoire » depuis
la loi de financement pour 2018 : en relisant cette loi, on a trouvé une règle d'avant 2018 qui
manquait au modèle.

**Avant 2018, les années de tabac comptaient dans la durée d'assurance**
(`gerants_debits_tabac`). La Cour de cassation tenait ce régime pour un régime de base, dont la
durée s'ajoute à celle des autres
([17 janvier 2007, n° 05-13.395](https://www.courdecassation.fr/decision/6079416d9ba5988459c4111e)).
La loi l'a exclu pour les pensions prises depuis le 1er janvier 2018 (loi n° 2017-1836, article
42, `LEGIARTI000036358446`), et le modèle l'excluait pour toutes. Il compte maintenant, pour les
pensions d'avant, quatre trimestres par année de tabac, avec ceux du commerce. Cela ne change
que la pension de qui déclarait trop peu pour les valider par son commerce. Aucun texte ne fixe
ce nombre : ce qu'en disent les juges, le ministre et les caisses est dans la fiche
`ravgdt_duree_d_assurance`, et la question est prête pour les caisses.

**Une liste officielle de plus** est confrontée aux fiches : le tableau de la DREES sur la
diversité des régimes
([édition 2026, page 295](https://drees.solidarites-sante.gouv.fr/sites/default/files/2026-10/Les%20retrait%C3%A9s%20et%20les%20retraites%20-%20%C3%89dition%202026.pdf)).
Ses douze métiers avaient tous leurs régimes chez nous.

**Ce que l'analyse dit de faux, ou de dépassé.**

- *Les recrutés d'après les fermetures* iraient tous à l'Agirc-Arrco : c'est vrai de la Banque de
  France, mais ceux du Conseil économique, social et environnemental vont à l'Ircantec (loi
  n° 2023-270, article 1er).
- *Le port de Strasbourg* serait quasi éteint : il est fermé aux nouveaux agents depuis le
  1er janvier 2015, ce qu'elle ne dit pas.
- *Les pensions des cultes d'Alsace-Moselle* viendraient du décret du 19 janvier 1951. Ce décret
  règle la maladie, la maternité, l'invalidité et le décès (n° 51-75, articles 2 à 4,
  `LEGITEXT000028855715`) ; les pensions viennent de la loi locale du 15 novembre 1909. Elle a
  raison sur un point que notre fiche disait mal : les employés des autorités religieuses y ont
  droit aussi.
- *Le régime des mines* couvrirait les « anciens agents employés par le régime minier » : ce sont
  les mineurs. Le personnel de leur caisse a le sien, qu'elle oublie (`canssm_personnel`).
- *Les exploitants agricoles* seraient dans un régime aligné sur le régime général : seuls les
  salariés agricoles le sont.
- *La caisse de Mayotte* est donnée pour une antenne du régime général : elle a son propre régime
  (`cssm_mayotte`).
- *Les chemins de fer fermés* seraient payés par les programmes 195 et 198 du budget : depuis
  2025, la Cnav les équilibre, et l'État la rembourse (L. 134-3, `LEGIARTI000051288904`).
- *Fonpel, Carel-Mudel et la retraite mutualiste du combattant* ne sont pas des produits fermés
  depuis octobre 2020 (DREES, édition 2026, pages 247 et 248).
- *Les fonds de retraite professionnelle supplémentaire* sont des assureurs, non des régimes, et
  les retraites « chapeaux » relèvent de L. 137-11 du code de la sécurité sociale, non du code
  monétaire et financier (même source, page 249).
- *L'étage supplémentaire* serait tout entier facultatif : quatre caisses de métier l'imposent.

**Ce qu'elle oublie.** Vingt de nos soixante-sept régimes en cours : les sept d'outre-mer, les
cinq des soignants conventionnés, les quatre retraites supplémentaires obligatoires, les
notaires d'Alsace-Moselle, les Journaux officiels, les pilotes maritimes et le personnel de la
caisse des mines.

## Ce qu'une dix-septième passe a trouvé : les comptes de ceux qui paient

Le propriétaire a demandé, le 28 décembre 2026, de fouiller encore de la façon qui avait fait
trouver, le matin, deux régimes fermés de l'Assemblée nationale : partir des comptes de qui verse
des pensions, et non des listes de régimes. Aucun régime de plus n'en est sorti, ouvert ou fermé.
Mais une société d'auteurs verse à ses membres une allocation par points dont aucune liste ne
parle, et une caisse dit enfin combien de personnes elle paie pour l'État.

**La table des régimes que la Cnav laisse déclarer.** Quiconque verse une pension la déclare
chaque mois, et inscrit le régime sous lequel il la verse. La Cnav tient la
[table de ces codes](https://portail.net-entreprises.fr/nmcl/telechargeFichierCsv/NEORAU27-REG-P27V01.csv)
([publiée ici](https://www.net-entreprises.fr/nomenclatures-neorau-p27v01/)) : quarante-huit, au
9 juin 2026. Elle entre aux listes officielles, et chacun a sa fiche ou sa ligne d'inventaire. Elle
ne nomme pas les trois régimes fermés que paie l'Assemblée nationale : elle non plus n'est pas
complète.

**L'entraide de la Sacem** (`sacem_entraide`, fiche neuve). La Société des auteurs, compositeurs et
éditeurs de musique retient au plus 10 % de tous les droits qu'elle répartit (statuts de 2026,
article 33). Avec une partie de cet argent, elle sert à ses membres une allocation par points :
chacun est « inscrit d'office » quand ses droits passent un minimum, la prend à 63 ans, ou dès 55
avec une minoration, et la laisse pour 60 % à son conjoint
([avis de convocation de 2022](https://www.actu-juridique.fr/app/uploads/2022/05/604881-1.pdf)).
Cela a coûté de l'ordre de 32 millions d'euros en 2012
([commission de contrôle, page 53 du fichier](https://www.ccomptes.fr/sites/default/files/EzPublish/Rapport_annuel_2013_SPRD.pdf)),
et 306 millions étaient en réserve fin 2018
([même commission, page 122](https://www.ccomptes.fr/sites/default/files/2023-10/20201001-rapport-CCOGDADV.pdf)).

Elle a sa fiche, mais ne compte pas parmi les régimes : ni la loi ni un accord ne l'imposent à tout
le métier, ce que demande `docs/definitions.md`. Ses dirigeants la disaient, à l'Assemblée nationale
en 2010, « non pas un régime de retraite, mais un régime d'entraide »
([compte rendu, page 25](https://www.assemblee-nationale.fr/13/pdf/cr-cedu/10-11/c1011016.pdf)).
Le nombre de personnes qu'elle paie et la valeur de son point n'ont pas été trouvés.

**Deux autres sociétés d'auteurs aident leurs membres âgés, sans fiche.** La Scam verse une
« contribution seniors » dès 65 ans, après vingt ans d'adhésion : 3 423 672 € à 3 668 personnes en
2025 ([rapport, page 36](https://www.lascam.fr/uploads/2026/06/RA-2025_LaScamJuin2026.pdf)). La SACD
verse une « Aide Solidarité Retraités », 1,6 million d'euros en 2025, et précise que ce n'est « en
aucun cas » une retraite complémentaire, activité « interdite » à une telle société
([rapport, page 26](https://www.sacd.fr/sites/default/files/2026-06/rapport_annuel_2025.pdf)).
Il n'y a là ni points ni compte individuel : une aide, non un régime.

**L'électricité et le gaz d'Afrique du Nord** (`electricite_gaz_afrique_nord`). Le nombre de ces
pensionnés manquait : la caisse des électriciens et gaziers, qui les paie pour l'État, en comptait
1 277 en décembre 2021, dont 754 veuves, veufs ou orphelins, pour 5,4 millions d'euros dans l'année
([comptes de 2021, page 50](https://www.cnieg.fr/files/live/sites/portail/files/documents/Institutionnel/I-rapport-cpte-exercice-2021.pdf)).

**Ce qui a été lu sans rien donner de neuf.**

- *L'État* : son compte général et ses rapports de performances de 2025, l'annexe « Pensions » du
  budget de 2027.
- *Les établissements publics* : les comptes consolidés de trente-sept d'entre eux (impots.gouv.fr).
  Trois paient une retraite à eux, les ports de Marseille, du Havre et de Strasbourg, et ils avaient
  leur fiche.
- *Les collectivités* : les comptes des communes de 2025, ceux de leurs syndicats et de leurs régies
  de 2019 à 2025, ceux de la Ville de Paris.
- *Les trente et un organismes* qui ont versé aux retraités l'aide de 100 euros de 2022 (arrêté du
  14 janvier 2022).
- *Le répertoire des entreprises et celui des associations* : 2 383 organismes retenus dans le
  premier, par leur nom ou leur activité.

**Des caisses d'entreprise que la liste de 2010 n'a pas.** Le répertoire des entreprises garde
actives celles de la Banque de l'Afrique occidentale, de la SACM à Riedisheim, de la Snecma, de la
Sogenal, des cadres de Lazard, de Degussa à Limoges, de l'imprimerie Chevillon à Sens, de L'Hirondelle
à Villetaneuse, de la Caripec au Grand-Quevilly, de l'ATGT à Tigery, de Route et carrière à
Vaux-le-Pénil, de l'UTPM à Lyon et de la CMEG à Caen. Cela ne prouve pas qu'elles paient : il garde
actives aussi des caisses que l'Arrco a absorbées depuis longtemps. La fiche
`caisses_entreprise_fermees` répond pour elles.

**Trois noms en doute, sans fiche.**

- La *caisse de retraite des ministres protestants*, à Paris. Le répertoire la dit active, et le
  Journal officiel n'en a aucun texte. À la même adresse, une fondation aide les ministres du culte
  à leur retraite ; elle s'appelait jusqu'en 2009 « Fondation pour les pasteurs retraités des
  églises réformées de France » (`JORFARTI000020530118`). Rien ne dit que la caisse paie encore.
- Les *fonctionnaires français de la commission de gouvernement de la Sarre*, de 1920 à 1935 : une
  ordonnance et une loi relevaient leurs pensions (n° 45-1460 du 3 juillet 1945,
  `JORFTEXT000000339788` ; n° 55-1060 du 6 août 1955, `JORFTEXT000000684748`). Qui y entrait à
  vingt ans la dernière année en aurait cent onze : elles sont sans doute éteintes.
- Des *pensions d'électriciens sans payeur nommé*. La
  [table des prestations à déclarer](https://www.net-entreprises.fr/media/2020/12/tableau-correspondance-codes-clrev-pasrau.xlsx),
  lue elle aussi ligne à ligne, cite une « retraite RGE », une pension « ex ECFM », une autre de la
  « régie d'électricité de la Vienne » et deux complémentaires du « CEA ». La caisse des
  électriciens et gaziers dit verser des prestations « pour le compte de tiers (SNCF, CEA…) »
  ([comptes de 2021, page 53](https://www.cnieg.fr/files/live/sites/portail/files/documents/Institutionnel/I-rapport-cpte-exercice-2021.pdf)) :
  ce sont peut-être celles-là, et des promesses d'entreprise plutôt que des régimes.

**Ce qui n'a pas été fouillé, ou n'a pas pu l'être.** Les comptes des hôpitaux, des chambres de
commerce et des caisses d'outre-mer n'ont pas été lus un à un. Ceux du CNRS, de Voies navigables de
France et de l'université Clermont Auvergne sont des images. Les comptes de l'Enim, de la caisse de
la RATP, de celle de la SNCF, de la Banque de France et de la Sacem n'ont pas pu être ouverts, ni
ceux de la caisse des électriciens et gaziers après 2021.

## Les effectifs relus : un second classeur de ChatGPT

Le propriétaire a donné, le 26 décembre 2026, un second classeur de ChatGPT : les mêmes
régimes, avec pour chacun ses cotisants et ses retraités. Chaque nombre neuf a été cherché dans
le document officiel dont il vient ; seul ce qui s'y lit est entré dans les fiches.

**Quatre régimes n'avaient aucun effectif.** Les membres du CESE : 153 cotisants et 865
pensionnés en 2025
([projet annuel de performances 2027, page 74](https://www.assemblee-nationale.fr/dyn/contenu/visualisation/1128260/file/PAP%202027%20-%20R%C3%A9gimes%20sociaux%20et%20de%20retraite.pdf)).
Le régime additionnel des maîtres du privé : 118 694 cotisants et 65 045 retraités fin 2023
([compte général de l'État de 2025, page 200](https://www.budget.gouv.fr/documentation/file-download/33247)).
Les ministres des cultes d'Alsace-Moselle : 777 retraités fin 2025, et personne ne cotise, l'État
payant seul leur pension
([Service des retraites de l'État](https://retraitesdeletat.gouv.fr/statistiques/autres-regimes.html)).
Saint-Pierre-et-Miquelon : 1 955 retraités et 264 réversions en 2025
([rapport d'activités de sa caisse, page 28](https://www.secuspm.com/images/PDF/CPS/lacps/RA2025.pdf)) ;
ses cotisants n'y sont pas.

**D'autres montraient un nombre plus ancien, ou compté autrement.**

| Régime | La fiche disait | Elle dit |
|---|---|---|
| Buralistes | 25 078 cotisants et 37 696 pensionnés en 2022 | 22 365 et 38 428 en 2025 |
| Salariés de Nouvelle-Calédonie | 63 574 cotisants et 42 748 pensionnés en 2025, réversions comprises | 63 574 et 38 135, et 4 553 veuves et veufs |
| Fonctionnaires de Nouvelle-Calédonie | 10 947 affiliés et 5 307 pensionnés fin 2020 | 10 518 cotisants et 6 051 pensionnés en 2023 |
| Salariés de Polynésie, première tranche | 77 178 et 34 613 en 2020, réversions comprises | 71 142 et 30 458 fin 2023, et 6 286 réversions |
| Artistes-auteurs, premier étage | 47 440 et 25 554 en 2024, réversions comprises | 47 972 et 26 853 en 2025, et 2 456 réversions |
| Personnel de l'Assemblée nationale | 1 445 pensionnés en 2025, ayants droit compris | 839 cotisants, 1 145 retraités et 300 ayants droit |

**Trois caisses de libéraux comptent leur complémentaire**, quand leur fiche montrait les
effectifs de la base : les experts-comptables, dont trois cotisants sur dix sont salariés, les
agents d'assurance et les vétérinaires. Pour neuf autres régimes, le dernier compte publié est
ancien ; la fiche le cite avec son année, sans le mettre en tête.

**Aucun trait ne relie plus deux sources qui ne comptent pas la même chose.** La courbe d'une
fiche s'arrête où finit la source qui la trace, et la fiche nomme les deux.

**Qui paie, pour deux petits fonds de la Caisse des dépôts.** Ses rapports annuels comptent leurs
allocataires, mais ses sites étaient fermés du 25 au 27 décembre. D'autres sources disent d'où vient
leur argent. L'allocation des contrôleurs aériens vit d'une retenue de 24,6 % sur leur indemnité :
17,7 millions d'euros en 2025, pour environ 25,9 millions versés. L'aviation civile n'a rien ajouté cette
année-là, et les réserves, 41,2 millions fin 2024, seraient épuisées en 2032
([Cour des comptes, avril 2026, pages 44 à 46](https://www.ccomptes.fr/sites/default/files/2026-04/NEB-2026-Controle-exploitation-aeriens.pdf)).
Les pensions de l'air comprimé de Paris sont à la charge de la Ville depuis un avenant de 1985, et non
de la société, comme la fiche l'écrivait
([histoire de la société, page 149](http://tristandelabroise.free.fr/IMG/pdf/histoire-de-la-sudac.pdf)).

**Les mêmes fonds, à leurs rapports annuels.** Les sites de la Caisse des dépôts ont rouvert le 28
décembre, et ses rapports de 2014 à 2025 ont été lus. Ils confirment les nombres du classeur, et
quatre fiches en ont maintenant toutes les années :

- *contrôleurs aériens* : 1 585 allocataires fin 2017, au plus haut, et 1 074 fin 2025. Leur fonds a
  payé 25,8 millions d'euros en 2025, et il lui en restait 34,4
  ([rapports annuels](https://politiques-sociales.caissedesdepots.fr/ATC-ICNA/rapports-annuels)) ;
- *air comprimé de Paris* : 126 bénéficiaires fin 2014, 64 fin 2025, et 289 000 euros versés par la
  Ville en 2025
  ([rapports annuels](https://politiques-sociales.caissedesdepots.fr/SUDAC/rapports-annuels-sudac)) ;
- *chemins de fer d'outre-mer* : 362 pensionnés fin 2002, 31 fin 2025, dont deux anciens agents et
  vingt-neuf réversions
  ([rapport 2025, page 5](https://politiques-sociales.caissedesdepots.fr/sites/default/files/Rapport%20annuel%202025_0.pdf)) ;
- *chemin de fer franco-éthiopien* : 14 pensionnés fin 2014, 2 fin 2025, tous deux en réversion
  ([rapport 2025, page 4](https://politiques-sociales.caissedesdepots.fr/sites/default/files/CRCFE_2025.pdf)).

Le personnel de la caisse des mines n'a plus de rapport à lui depuis 2021. Le compte de la retraite
des mines dit en revanche qui le paie : ses cotisations couvrent un huitième des 9,2 millions
d'euros de pensions de 2025, et la caisse des mines porte le reste
([rapport 2025, page 44](https://politiques-sociales.caissedesdepots.fr/sites/default/files/Rapport%20d%27activit%C3%A9%202025.pdf)).

**Ce que le classeur dit de faux, ou de dépassé.** 42 326 retraités en Polynésie : c'est une
somme de retraités et de réversions, tous régimes réunis. 889 retraités des cultes
d'Alsace-Moselle : ce sont tous les bénéficiaires, veuves et orphelins compris. 3 570 retraités
des chemins de fer secondaires : c'était en 2019, il en restait 1 242 fin 2025. 51 686 retraités
à la RATP : l'annexe 1 du projet de loi de financement pour 2027 l'imprime, quand les Comptes de
la Sécurité sociale, d'où viennent les autres nombres de sa ligne, disent 51 606.

## Ce qui a été cherché sans être trouvé

Pour que personne ne refasse le trajet : ces régimes ont été cherchés dans
l'index JORF et LEGI du dépôt et n'y ont pas laissé de texte propre.

- **Compagnie générale des eaux** : cité de mémoire comme régime spécial fermé ;
  aucun texte de retraite à son nom dans l'index. Non inscrit. *Trouvé le
  4 octobre 2026* : la loi n° 91-73, article 17, et le décret n° 91-408 y sont,
  sous un titre que l'index a mal rangé ; voir la section précédente.
- **Régime professionnel des banques (AFB)** et **CPPOSS** des organismes de
  sécurité sociale : leur intégration à l'Arrco et à l'Agirc en 1994 est un
  accord collectif, absent du JORF ; ils figurent dans la ligne groupée des
  régimes professionnels intégrés, sans identifiant.
- **ASV** des professionnels de santé : les articles `L. 645-1` et suivants ne
  répondent pas à l'expression « avantage social vieillesse », qui est le nom
  d'usage ; la ligne cite le décret de 1972 sans identifiant.
- **Caisse des retraites de l'Imprimerie nationale** : le régime est nommé par
  `R*77` du code des pensions et par `R. 711-1`, mais sa date de fermeture ne
  l'est pas.
- **Les pistes de l'action 145, relues le 14 octobre 2026** (étape 3). Aucune
  n'est inscrite : aucune n'a de règlement dans l'index, et la plupart
  rejoignent un régime que l'inventaire porte déjà.
  - *Caisse générale de retraites de la presse française* : l'ordonnance
    n° 45-2411 (affiliation obligatoire du personnel des organismes de presse)
    n'est connue que par son analyse ; `R. 731-16` (`LEGIARTI000006753038`) la
    range parmi les institutions du titre III du livre VII, et la caisse de la
    presse et de la communication devient en 1993 la Caisse nationale des
    cadres de la presse, institution de retraite complémentaire (arrêté du
    24 décembre 1993) : une complémentaire de salariés, à rattacher aux
    régimes professionnels intégrés si le texte de son intégration se trouve.
  - *Ingénieurs de l'industrie des minéraux solides* : une caisse de retraite
    complémentaire de cadres, prévue par l'article 26 d'un décret du 14 juin
    1946, autorisée par l'arrêté du 20 septembre 1947 ; rien d'autre dans
    l'index. Écartée comme régime distinct.
  - *Institut de France* : le décret n° 49-1372 « institu[e] un régime
    complémentaire de retraite » de son personnel, connu par son seul titre ;
    rien d'autre. Écarté, faute de texte. Repris le 26 décembre 2026, plus haut
    (« Les noms en doute ») : lui non plus ne payait plus de pension en 1984.
  - *Praticiens-conseils du contrôle médical* : l'arrêté du 28 mars 1963, pris
    sur un article du statut de 1961 que le Conseil d'État a jugé illégal
    (12 mars 1965) ; depuis le décret n° 69-505 (article 19,
    `LEGIARTI000006776867`), ils relèvent de la convention collective de
    prévoyance des organismes sociaux, la CPPOSS, que la ligne des régimes
    professionnels intégrés porte. Écartés.
  - *ONIVIT* : le décret n° 77-871, que le décret n° 79-814 modifie, affilie
    ses agents à la sécurité sociale et à l'Ircantec (décret n° 70-1277) ; le décret n° 83-1267 (article 12, `LEGIARTI000006603947`) en
    fait autant pour les offices agricoles. Pas de régime propre. Écarté.
  - *Crédit municipal de Paris* : ses fonctionnaires relèvent de la CNRACL
    (décret n° 2003-1306, article 17). Écarté.
  - *Entrepôt réel des douanes du Havre* : un décret du 30 septembre 1938
    porte un « régime normal de retraite » de ses employés, en règlement
    annexé, connu par son analyse ; sa fermeture n'est pas dans l'index.
    Repris le 26 décembre 2026, plus haut (« Les noms en doute ») : il ne payait
    déjà plus de pension en 1984.
  - *Condition des soies de Lyon* : aucun texte dans l'index. Écartée. *Trouvé le
    26 décembre 2026* : le décret du 26 septembre 1958, qui met fin à la caisse de
    retraites de ses employés (`JORFTEXT000000303933`, titre seul). Ils sont au
    régime général depuis le 1er janvier 1959 : voir la quatorzième passe.

## L'étape suivante : les règles à travers l'histoire

Une fois cette liste admise, le travail change de nature. Pour chaque régime
modélisé ou partiel, la carte de couverture de [`limites.md`](limites.md)
(« Le simulateur doit être juste à tout âge ») compte les années par jeu de
règles : un régime dont la fiche n'a qu'une période applique le droit de 2026 à
1950. Il faut confronter cette carte au calendrier des réformes lu dans LEGI,
version par version, et découper les fiches. Puis écrire celles des régimes à
modéliser, par population décroissante : micro-entrepreneurs, militaires,
ASV, enseignants du privé, régimes intégrés à l'Agirc-Arrco, gérants de
débits de tabac, Mayotte et Saint-Pierre-et-Miquelon, élus locaux, assemblées,
Pacifique. Chaque ajout suit la marche existante : une fiche YAML conforme à
`_schema.yaml`, un `source_id`, un routage dans `affiliations.yaml` ou une
raison de ne pas en avoir, une série de points ou un rendement, la
`part_salariale`, le statut dans les témoins, la reconstruction du paquet et
des témoins, et le portage JavaScript si une assiette nouvelle apparaît.


## Journal de la campagne « les règles à travers l'histoire »

Chaque tranche de la campagne laisse ici une ligne par régime : ce qui a été
coupé, d'après quel texte, ce que cela déplace sur les témoins, ce qui reste.
L'outillage qui la porte : `data/reference/legislation/reformes.yaml` (le
calendrier des réformes, avec les régimes que chacune touche),
`data/reference/regimes/pivots.yaml` (les articles dont les versions datent
chaque fiche) et `scripts/calendrier_regimes.py`, qui lit les versions dans
l'index LEGI et dit ce que la fiche ne coupe pas. Un test impose que toute
réforme touchant un régime soit coupée, absorbée par un drapeau par
génération, ou déclarée non appliquée avec sa raison. Les témoins balaient
désormais chaque statut à six générations — 1925, 1935, 1945, 1955, 1965,
1975 —, 324 cas au lieu de 250.

### Tranche B1 — les régimes alignés qui ne suivaient pas leur modèle

| Régime | Ce qui était faux | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `msa_non_salaries` | 65 ans opposés jusqu'en 2002, puis **64 ans, 67 ans et 172 trimestres dès 2003** — le droit de 2023 sur vingt ans ; aucun drapeau par génération | 65 ans jusqu'en 1985 (ancien code rural, art. 1122, `LEGIARTI000006581025`) ; 60 ans depuis la loi du 6 janvier 1986 (`LEGITEXT000006068962`), minoration entre 60 et 65 ans sans la durée tous régimes (L. 732-25, `LEGIARTI000006585545`) ; loi Fillon aux pensions de 2004 (`LEGIARTI000006585546`), durée et coefficient lus à la génération ; loi Woerth aux pensions prenant effet à compter du 1er juillet 2011 (L. 732-18, `LEGIARTI000023030985`), âges lus à la génération, ce qui porte aussi 2014 et 2023 | sept périodes au lieu de cinq ; exploitant né en 1955 : +2,2 % de pension actuelle ; un exploitant liquidant à 60 ou 62 ans entre 1986 et 2010 n'est plus un contrefactuel |
| `rafp` | 62 ans dès 2005 | 60 ans jusqu'au 2 juin 2011 (décret 2004-569, art. 9, `LEGIARTI000006453304`), puis l'âge de L. 161-17-2 lu à la génération (`LEGIARTI000024113145`) | aucun témoin : personne ne liquide entre 60 et 62 ans dans le balayage ; le droit est daté |
| `ircantec` | 62 et 67 ans dès 2009, deux ans avant la loi Woerth ; coefficient de 0,55 % par trimestre, sans source | Arrêté du 30 décembre 1970, art. 16, douze versions (`LEGIARTI000006381606` à `LEGIARTI000048065521`) : 65 ans, anticipation dès 55, coefficient 0,78 à 60 ans — 1,1 % par trimestre — jusqu'au 30 juin 2011 ; ensuite l'âge de L. 351-8 et celui de L. 161-17-2, lus à la génération | 2009-2010 revient à 60/65 ; les âges et la durée se lisent à la génération depuis 2011 ; aucun témoin déplacé (les cas liquident à 64 ans) |
| `rci` | 62, 67 et 172 en dur, y compris pour les générations à 64 ans | Règlement approuvé le 9 février 2012 (`LEGIARTI000025397326`) : âge légal et taux plein du régime de base — drapeaux par génération | aucun témoin déplacé à 64 ans ; un artisan né en 1968 liquidant à 62 ans est maintenant décoté comme le droit le fait |
| `agirc_arrco` | âge d'annulation 67 en dur | L. 351-8 lu à la génération | rien : personne né avant 1955 n'y liquide |
| `carpv_complementaire` | présumé aligné sur l'âge légal | Le règlement approuvé par l'arrêté du 10 juillet 2026 (`LEGIARTI000054437680`) garde le taux plein à 65 ans et l'anticipation dès 60 ans à 1,25 % par trimestre : la section n'a pas suivi la loi, et la fiche avait raison | déclaré `non_appliquee` pour 2010 et 2023 |
| `cancava`, `organic`, `rsi`, `mines`, `seita`, `port_strasbourg`, `sncf`, `ratp`, `ieg`, `opera_de_paris`, `comedie_francaise`, `marins`, `crpnpac`, sections à l'âge seul | — | déclarés `non_appliquee` réforme par réforme, avec la raison : extinction portée par la fiche, régime laissé où il était, règlement hors LEGI, ou lecture à faire en tranche B2 | rien |

Trois témoins bougent sur 250, et 74 nouveaux entrent (générations 1945 et
1965). C'est peu, et c'est attendu : les cas types liquident à 64 ans avec
une carrière complète, là où les âges faux ne mordaient pas ; ils mordaient
sur qui liquidait tôt, que le balayage ne visite que pour le privé.

### Tranche B2 — les régimes spéciaux à longue période fermée

Ce que l'index LEGI porte, et ce qu'il ne porte pas, pour les sept régimes
de la tranche ; ce qui a été lu et découpé ; ce qui reste.

| Régime | Ce qui a été lu | Ce qui change | Ce qui reste |
|---|---|---|---|
| `sncf` | Décret n° 2008-639, article 1 (`LEGIARTI000032935195`) et article 37-1 (`LEGIARTI000023732614`, `LEGIARTI000029165223`) : le relèvement de 2017 est étalé par génération, quatre mois par année de naissance — cinquante ans pour les agents de conduite nés avant 1967, cinquante-deux ans à compter de 1972 ; cinquante-cinq à cinquante-sept ans, générations 1962-1967, pour les autres | la marche d'un coup de 2018 (50 → 52 ans) devient six périodes, 2017 à 2024, qui suivent le calendrier par année de liquidation ; l'âge de référence de la décote suit | avant 2008, LEGI ne porte rien du règlement de retraites de la SNCF (1911, 1954) ; les cinquante ans, 150 trimestres, 75 % et six derniers mois de 1930-2008 restent lus dans le décret de 2008 « avant modification » ; le relèvement de 2023, étalé à compter de 2025, reste à lire |
| `ratp` | Décret n° 2008-637, article 6 (`LEGIARTI000023732842`) et article 51-1 II (`LEGIARTI000023732424`, décret n° 2011-292) : même calendrier que la SNCF, tableau B à cinquante-deux ans pour les agents nés à compter de 1972 | six périodes 2017-2024 au lieu de la marche de 2017 | avant 2008, rien dans LEGI ; le relèvement de 2023 reste à lire |
| `ieg` | Statut national de 1946, annexe 3 (`LEGIARTI000006632496`, version de 1946, puis `LEGIARTI000023733902`, version du 21 mars 2011) ; les décrets de retenue n° 86-874, 87-468, 88-792, 88-1221 et 91-159 art. 6 | **la retenue de l'agent était fausse de 1946 à 1990** : 7,85 % sur toute la période, quand le statut disait 6 % en 1946 et les décrets 7,7 % au 1er août 1986, 7,9 % de juillet 1987, 8,9 % de janvier 1989, 7,85 % seulement depuis février 1991 — cinq périodes de taux ; et six périodes 2017-2024 pour le calendrier 55 → 57 ans des services actifs | le décret n° 84-63 du 27 janvier 1984 a modifié le taux au 1er janvier 1984 mais LEGI n'en porte que la clause d'application (`LEGIARTI000006766294`) : les 7 % viennent de la notice du Journal officiel (`JORFTEXT000000885345`) ; le relèvement de 2023 reste à lire |
| `crpcen` | Décret n° 51-721, article 27 (`LEGIARTI000006773239`, 1977-1990) ; décret n° 90-1215, article 84 dans ses neuf versions (`LEGIARTI000006775247` à `LEGIARTI000047910068`) ; décrets de taux n° 74-172, 77-44, 79-423, 86-896, 87-467 | **la table du régime général était lue à la place du calendrier propre du régime** : le drapeau `age_ouverture_par_generation` donnait soixante-deux ans à la génération 1955 quand l'article 84 lui donne cinquante-sept ans et trois mois. Quinze périodes suivent maintenant le calendrier de l'article 84 par année de liquidation, 2008 à 2024, puis l'âge légal lu à la génération depuis 2025 ; la fiche passe de « modélisé » à « partiel » | deux âges avant 2008 — soixante ans, ou cinquante-cinq pour l'assurée ayant vingt-cinq années de cotisations —, la fiche garde le second ; les décrets de taux donnent la cotisation de tous les risques (9,90 % en 1977, 10,75 % en 1979, 16,20 % en 1986), pas la part vieillesse : les 11 % de la fiche restent une estimation |
| `marins` | Code des pensions de retraite des marins, L. 14 (`LEGIARTI000006791907`, `LEGIARTI000006791908`) : « le montant des pensions […] est fixé par voie réglementaire sur la base du salaire forfaitaire » ; R. 2, R. 11 et R. 13 à une ou deux versions (1968, 1985) | rien : la formule est stable et déjà lue | la grille des salaires forfaitaires, l'âge des pensions proportionnelles à cinquante ans, et le code des transports depuis 2010 |
| `banque_de_france` | Décret n° 2007-262 : son règlement annexé existe dans LEGI en dix-sept versions, de 2007 à 2025 (`LEGIARTI000006778516` à `LEGIARTI000047909725`) | rien cette fois | lire ces dix-sept versions, notamment celle du décret n° 2012-701 applicable aux pensions de 2016 ; avant 2007, le règlement du 29 mars 1968 n'est pas dans LEGI |
| `port_strasbourg` | rien : LEGI ne porte que des décrets de compensation | rien | le règlement de retraite est un acte de l'établissement ; la seule voie est de le demander |

Dix témoins bougent : l'agent des IEG né en 1925 perd 18 % de compte
notionnel rétroactif — il avait cotisé 6 % et non 7,85 % —, celui né en 1955
1,5 % ; les âges opposables des cheminots, agents RATP et IEG nés en 1955 et
des clercs nés en 1945 et 1955 descendent d'un à quatre ans et demi. Les
pensions actuelles ne bougent pas : les cas types liquident après l'âge.

### Tranche B3 — les complémentaires du privé, les taux de trente ans

Ni le JORF ni LEGI ne chiffrent le barème de l'Agirc et de l'Arrco avant 1980 :
les conventions sont hors Journal officiel et hors KALI, et les notices
d'avant 1990 n'ont pas de corps. La source est OpenFisca-France (transcription
du Barème social périodique, niveau `haute`), récupérée par
`scripts/fetch/openfisca_cotisations.py` sous quatre formes — taux effectif,
taux contractuel, taux d'appel, répartition salarié/employeur — et dans les
deux barèmes d'adhésion qu'elle distingue. Les fiches portent celui des
**entreprises existantes** (adhérentes avant 1981 à l'Agirc, avant 1997 à
l'Arrco), une période par valeur de « contractuel × appel » ; le contrôle de
vraisemblance de `verifier_donnees.py` les confronte à cinq centièmes près, et
la répartition à un centième. Le taux d'appel de `regimes/valeurs_point.csv`,
que le moteur retire pour convertir une cotisation en points, coïncide année
par année avec celui d'OpenFisca : ce que la fiche porte en trop est exactement
ce que le moteur retire.

| Régime | Ce qui était faux | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `agirc` | 8 % pendant trente-quatre ans, puis trois moyennes de période (11,58 %, 14 %, 19,48 %) posées sur huit à vingt-cinq ans, prises dans le barème des entreprises créées après 1981 ; 160 trimestres en dur de 1994 à 2018 ; le taux plein à l'âge seul d'avant 1983 jamais porté | Taux d'appel de 100 % à 78 % (1952), 80, 85, 90, 95 %, 100 % (1966), 103 % (1979), 106, 110, 113,4, 117 % (1990), 121 puis 125 % (1994-1995) ; taux contractuel 8 % jusqu'en 1993, 10 → 16 % de 1994 à 1999 (accord du 9 février 1994, puis du 25 avril 1996), 16,24 % au 1er janvier 2006 (avenant A-222, `JORFARTI000001866147`), 16,34 et 16,44 % en 2014-2015 (accord du 13 mars 2013) ; ASF du 4 février 1983 (durée requise lue à la génération), GMP 1989, tranche C obligatoire en 1991 (accord du 24 mars 1988), âge du taux plein à la génération depuis 2011 | vingt-quatre périodes au lieu de cinq ; le cadre né en 1925 perd 0,6 % de pension actuelle — ses points de 1952 à 1965 étaient achetés au taux effectif de 8 % divisé par un appel de 78 à 95 %, soit plus que le contractuel —, ceux nés en 1935, 1945 et 1955 gagnent 0,6, 1,0 et 0,9 % |
| `arrco` | 4 % effectifs de 1961 à 1995 quand le moteur divisait par un taux d'appel monté à 125 % : jusqu'à un cinquième des points de 1971-1995 perdus ; 7,50 % de 1996 à 2018, valeur de fin de période | 2,5 % (1962-1966), 4 % (1967), dix marches d'appel de 102,5 % (1971) à 125 % (1992), 4,5 → 6 % de 1996 à 1999 (accords du 10 février 1993 et du 25 avril 1996), 6,10 et 6,20 % en 2014-2015 (`JORFARTI000027826484`) ; mêmes coupures d'âge que l'Agirc | dix-huit périodes ; tous les affiliés Arrco nés de 1935 à 1965 gagnent 0,4 à 1,0 % ; le non-cadre né en 1910 (témoin `enfants_avant_1972`) perd 8,9 % : ses années 1957-1966 étaient cotisées à 4 % quand le barème dit 2,5 % |
| `arrco_tranche_2` | créée en 1996 sur la foi d'« avant 1997, l'Arrco ne cotisait pas au-dessus du plafond » — vrai des seules entreprises créées après 1997 ; 19,50 % en moyenne de 1996 à 2018 | la tranche existe dès l'accord de 1961, au taux de la tranche 1, puis 10, 12, 14, 16 % de 2000 à 2005 (accord du 25 avril 1996, article 26) ; les non-cadres, salariés agricoles, agents de la SEITA et des chemins de fer secondaires y sont routés dès 1961 (`affiliations.yaml`) | vingt-deux périodes ; le salarié agricole né en 1925 gagne 1,7 % ; le non-cadre né en 1975 payé huit plafonds perd 2,9 % (sa tranche 2 de 1996 à 2004 était cotisée à 19,5 % au lieu de 7,5 à 17,5 %) |
| `agirc_arrco` | coefficient de solidarité sans fin | avenant n° 17 du 22 novembre 2023 (`JORFARTI000049224707`, arrêté d'extension du 15 avril 2024, `JORFTEXT000049424935`) ; l'ANI lui-même étendu par l'arrêté du 24 avril 2018 (`JORFTEXT000036847920`) | rien : le coefficient est remplacé par la conversion actuarielle dans les scénarios notionnels |
| `unirs` | 4 %, « à certifier » | aucune source ne date le barème ; 2,5 % par continuité avec la première valeur datée de l'Arrco, toujours `estimee` | compris dans les −8,9 % du non-cadre né en 1910 |
| `ipacte` | née en 1959 ; 4 % sur la tranche 1 | décret n° 51-1445 du 12 décembre 1951 (`LEGITEXT000006060604`) : huit ans de plus ; assiette au-dessus du plafond jusqu'à quatre fois, 4,75 dès 1961 (article 7, `LEGIARTI000006368159`) ; salaires de référence 1951-1970 (`LEGIARTI000006381673`), identiques à la série du dépôt sauf 1955 (74 F, soit 0,113 €, contre 0,130) ; ni taux ni âge dans l'index — la fiche passe `partiel` | le contractuel né en 1925 perd 0,4 % : payé sous le plafond, l'année 1959 ne lui ouvre plus de points |
| `igrante` | jamais routée : « le critère qui répartissait un agent entre les deux institutions n'est documenté par aucune source » | décret n° 59-1569, article 2 (`LEGIARTI000006368165`) : toute la rémunération jusqu'à trois plafonds, et sous le plafond seulement pour les affiliés de l'IPACTE ; répartition 40/60 (arrêté du 17 février 1960, article 15, `LEGIARTI000006381706`) ; routée au contractuel de 1960 à 1970 sur la tranche 1, sans recouvrement avec l'IPACTE | rien de visible : même point que l'IPACTE |
| moteur | l'abattement de l'Agirc-Arrco consultait la table par durée sur toute l'histoire | avant l'ASF de 1983, l'âge seul : une période sans durée requise ne consulte que la table par âge (`_abattement_points`, porté dans `moteur/js/`) ; et depuis 2011 l'âge du taux plein des points Arrco et Agirc d'avant 2019 se lit à la génération | le non-cadre né en 1975 liquidant à 57 ans perd 3,0 % : ses points d'avant 2019 sont abattus jusqu'à 67 ans, l'âge de sa génération, et non 65 |

Deux cent six témoins bougent, sur 324. Outre ce qui précède, tous les statuts
publics gagnent 0,4 à 1,8 % sur le scénario libéral et la part employeur des
générations 1925 à 1965 : avant 1995, la contribution de l'employeur public est
estimée par l'effort d'un employeur privé de la même année, qui comprend
désormais la tranche 2 et les marches d'appel de l'Arrco. Aucun âge opposable
ne bouge.

Ce qui reste, et où : le taux et l'âge de l'IPACTE et de l'IGRANTE (Caisse des
dépôts, hors index) ; le barème de l'UNIRS ; le barème des entreprises nouvelles,
récupéré mais prêté à personne ; la série salarié d'OpenFisca en retard d'une
marche d'appel sur la série employeur en 1953 et 1989 (arrondie à un quart) ;
le salaire de référence IPACTE de 1955 dans `valeurs_point.csv`, que la
certification OpenFisca réécrirait.

### Restes de B3 — ce que les mêmes articles disaient encore

| Régime | Ce qui était faux | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `ipacte` | taux 4 % « à certifier », répartition 40/60 prêtée de l'Ircantec | l'article 7 du décret 51-1445 (`LEGIARTI000006368159`), déjà cité pour l'assiette, écrit aussi le taux : « 4,25 p. 100 et 8,25 p. 100 », soit 12,5 % contractuels, 34 % à la charge de l'agent ; l'article 7 du décret 70-1277 (`LEGIARTI000006368121`) reprend ces chiffres mot pour mot au 1er janvier 1971, et l'Ircantec les appelle à 60 % (Caisse des dépôts) : appel prolongé sur 1951-1970 au niveau `estimee`, effectif 7,5 % ; salaire de référence 1955 corrigé à 74 F = 0,112812 € (`LEGIARTI000006381673`, `LEGIARTI000006381707`) ; anticipation abattue comme le successeur — l'escalier de l'article 16 de l'arrêté du 30 décembre 1970, que la fiche approchait par une pente moyenne de 1,1 % par trimestre jusqu'à ce que l'oracle Ircantec le fasse relire | le contractuel né en 1925 et en 1935 : voir le diff des témoins ; fiche `moyenne` (version consolidée unique, décrets modificatifs à titre seul), âge toujours estimé |
| `igrante` | taux 4 % « à certifier » | article 2 du décret 59-1569 (`LEGIARTI000006368165`) : « 1,40 p. 100 et 2,10 p. 100 », 3,5 % contractuels, 40 % agent — le rapport 1,40/3,50 confirme l'article 15 de l'arrêté de 1960 ; appel 60 % prolongé, effectif 2,1 % | idem |
| `unirs` | note parlant d'« arrêtés d'extension » | les deux seules occurrences du nom avant 1975 sont un arrêté d'approbation (`JORFTEXT000000849607`) et un décret de subvention (`JORFTEXT000000875512`), sans chiffre ; LEGI n'en porte rien | rien : 2,5 % `estimee` conservé, inventaire précisé |
| `agirc_entreprises_nouvelles`, `arrco_tranche_2_entreprises_nouvelles` | le barème des entreprises créées après 1981 (Agirc : 12 % dès 1983) et après 1997 (Arrco tranche 2 : 14 % d'emblée) n'était prêté à personne | deux fiches générées de la variante `entreprises_nouvelles` d'OpenFisca (27 et 6 périodes, `points_de` Agirc/Arrco), deux statuts « entreprise créée après 1981 / 1997 » | douze témoins nouveaux (336), identiques aux témoins de droit commun au salaire moyen, qui n'atteint ni le plafond ni la tranche 2 ; à deux plafonds, le cadre né en 1955 d'une entreprise créée après 1981 touche 1,7 % de pension actuelle de plus que celui d'une entreprise ancienne (12 % de points Agirc au lieu de 8 % de 1983 à 1993) |
| outillage | une valeur lue dans un texte était réécrite par la transcription OpenFisca au prochain `--appliquer` | `source_valeurs_point` retire les clés des `COMPLEMENTS` (`openfisca_points.py`) ; nouvelle certification `valeurs_point_estimees` pour les prolongements assumés | le journal de certification distingue « saisi dans le texte » (`moyenne`) et « prolongé » (`estimee`) |

### Restes de B2 — le relèvement de 2023 dans les régimes spéciaux, et deux séries de taux

| Régime | Ce qui était faux | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `sncf` | le relèvement de la loi du 14 avril 2023, déclaré « non lu » ; pivots posés sur les articles 3 (pension proportionnelle) et 17 (entrée en jouissance) | décret n° 2023-967, article 37-1 (`LEGIARTI000048240186`, `LEGIARTI000048896987`) : aux pensions prenant effet dès le 1er janvier 2025, conduite 52 → 54 ans, trois mois par génération 1973-1979 ; sédentaires 57 → 59 ; annulation de la décote 62 → 64 ; pivots refaits sur les articles 37-1 (âges) et 13 (décote) | huit périodes 2025-2034 ; l'âge opposable du cheminot né en 1975 passe de 52 à 54 ans, celui du né en 1965 à 53 ans (calendrier par année de liquidation) ; aucune pension ne bouge, les cas liquident après l'âge |
| `ratp` | idem, pivot sur l'article 13 qui n'a qu'une version | décret n° 2023-690 : article 6 (`LEGIARTI000047913991`, 54/59/64 ans dès 2025) et 51-1 (`LEGIARTI000047914257`, mêmes rampes 1972-1979, 1967-1974, 1962-1969) | mêmes huit périodes, mêmes âges opposables |
| `ieg` | idem ; pivot sur le seul décret n° 2011-290, à une version | décret n° 2023-692 (`JORFTEXT000047903232`) réécrit l'annexe 3 du statut, non consolidée dans LEGI : « l'âge mentionné à l'article L. 161-17-2 » et « cet âge abaissé de cinq ans » aux pensions dès 2025 — 57 → 59 ans des services actifs, générations 1961-1968 ; durée 170-172 (art. 45 I bis, plus exigeante d'un à trois trimestres que la table nationale, non portée) ; pivot sur l'annexe 3 (`LEGIARTI000006632496`, 21 versions) | périodes 2025-2026 (58 ans 9 mois) et 2027- (59 ans) ; l'âge opposable des agents nés en 1965 et 1975 passe de 57 à 59 ans |
| `ieg` 1984 | 6 % de retenue reconduits jusqu'en 1985, le chiffre du décret n° 84-63 manquant à LEGI | la notice du Journal officiel le porte : « art. 24 parag. 2 : 7 %, cotisations à compter du 01-01-1984 » (`JORFTEXT000000885345`) ; les six décrets frères (n° 69-265 à 90-772) touchent le paragraphe 8 de l'article 23, la cotisation aux caisses mutuelles d'action sociale, et non la retraite | période 1984-1985 à 7 % ; le compte notionnel rétroactif de l'agent né en 1925 gagne 2,1 %, celui de 1935 1,0 %, celui de 1955 0,3 % |
| `banque_de_france` | 10,29 % de 2011 à 2022 (le palier de 2019 servi douze ans), 11,10 % dès 2023 ; relèvement à 64 ans coupé au 1er septembre 2023 | les quatorze versions du règlement annexé (`LEGIARTI000006778516` → `LEGIARTI000047909725`) : 7,85 % jusqu'en 2012, 8,12 % (2013), 8,54 % (2014), puis l'échelle définitive 8,86 → 11,10 % de 2015 à 2022 ; la fermeture de 2023 ne relève rien (`LEGIARTI000047909413`), le relèvement date du 1er janvier 2025 (`LEGIARTI000047909725`, table de l'article 72, la même que la table nationale) | seize périodes ; le compte notionnel rétroactif de l'agent né en 1955 perd 5,3 %, celui de 1965 2,8 %, celui de 1975 1,9 % : ils avaient cotisé moins que 10,29 % de 2011 à 2018 |
| `opera_de_paris`, `comedie_francaise` | déclarés « relèvement non lu » | le décret n° 2023-840 (`JORFTEXT000048011057`) ne touche que carrières longues, minimum, retraite progressive et cumul : aucun relèvement d'âge, la fermeture est portée par le routage ; les versions de 1995, 2011 et 2017 lues (`LEGIARTI000006765538`, `LEGIARTI000024468762`, `LEGIARTI000029135161`, `LEGIARTI000029134341`) ne changent rien pour la catégorie modélisée (ballet à 40 ans ; durée par génération identique à la table nationale) | rien ; raisons `non_appliquee` réécrites |
| `marins` | pivots sur L. 14 et R. 13 seuls | R. 2 (`LEGIARTI000006791972` : 55 ans, 50 avec vingt-cinq ans de services), R. 11 (`LEGIARTI000006791987` : salaire forfaitaire de la catégorie des trois dernières années), R. 13 (`LEGIARTI000006791990` : 2 % par annuité, 37,5 annuités) confirment la fiche ; la grille des vingt catégories (décret n° 52-540, art. 1er, huit versions) n'est chiffrée au JORF que depuis 2008 (`JORFARTI000017964781` → `JORFARTI000051452700`) et exige une catégorie que la carrière ne porte pas | rien ; inventaire précisé |
| `port_strasbourg` | — | rien dans les deux index hormis le décret de 1925, l'affiliation au régime local et la liste de 2014 (`LEGIARTI000021290664`, `LEGIARTI000006742525`, `JORFARTI000029964983`) | rien ; inventaire précisé |

### Tranche B4 — les libéraux, décret par décret

Les montants annuels (forfaits, classes, prix du point) de 1998 à 2024 étaient déjà
lus au Journal officiel par `scripts/fetch/jorf_cotisations_liberales.py` ; ce qui
manquait, c'est la STRUCTURE des barèmes avant 1998 et les coupures de droit, que
les décrets consolidés portent version par version. Aucun montant d'époque n'est
dans ces textes — valeur de l'acte médical vétérinaire, cotisation de référence des
pharmaciens, bornes de revenu des classes : fixés par l'ordre, par le conseil
d'administration, par les statuts —, si bien que les périodes nouvelles disent ce
que le droit exigeait, et la grille ou le forfait le plus ancien, indexé sur les
prix, tient lieu de montant.

| Régime | Ce qui était faux | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `carpv_complementaire` | une période 1950-2026 ; pivot mal formé (neuf arrêtés du 10 juillet 2026 pris pour neuf versions) | décret n° 50-1318, art. 2, onze versions (`LEGIARTI000006776818` → `LEGIARTI000054168212`) : actes médicaux par âge (50/80/50 en 1954, 95/152/95 en 1967, 144/228/144 en 1982), classes de revenu en AMV dès le 2 décembre 1997 (B 480, C 600, D 720), points × prix d'achat dès 2015 (16/20/24 PA), assiette de l'année précédente dès 2022 | dix périodes ; rien sur les témoins (la grille de 2016 indexée sert de montant) |
| `cavp_complementaire` | deux périodes 1949-2025 et 2026- | décret n° 49-580, art. 2, dix versions (`LEGIARTI000006770075` → `LEGIARTI000054168167`) : option entre classes 1-9 (× 4 à 12 la référence) en 1978, 1-13 (× 5 à 17) en 1987, 3-13 en 2009, six classes d'office bornées en PASS (2 / 2,75 / 3,5 / 4,25 / 5) en 2015, onze classes dès 2020 | sept périodes ; rien sur les témoins |
| `cipav_complementaire` | 1979-2022 d'un bloc | décret n° 79-262, art. 2 : classes 1-10 de 4 à 40 points (`LEGIARTI000006767473`), refonte A-H de 36 à 468 points au 1er janvier 2013 (`LEGIARTI000026892951`) | deux périodes au lieu d'une ; rien sur les témoins |
| `cprn_complementaire` | 1962-2016 d'un bloc | décret n° 49-578, art. 2 : « 2 % et 2,5 % de la moyenne des produits de l'étude » en 1983 (`LEGIARTI000006763853`, soit les 4,5 % de la fiche), section C à 4,5 % en 2005 (`LEGIARTI000006763855`), taux par décret annuel dès 2014 (`LEGIARTI000028325795`) ; rien avant 1983 | quatre périodes au lieu d'une ; rien sur les témoins |
| `cavom_complementaire` | fiche commençant en 2016 : trente-sept ans sans complémentaire pour l'officier ministériel | décret n° 79-265, art. 2 : classes de points de 1980 (`LEGIARTI000006770098`), 1987 (`…099`), 2013 (`LEGIARTI000026892955`), bornes de revenu dans les statuts, hors index ; plafond transitoire 4 → 7 PASS 2016-2019 (`LEGIARTI000031875318`) | période 1979-2015 au taux de 2016 projeté en arrière, `estimee`, routée ; **l'officier ministériel né en 1955 gagne 71 % de pension actuelle, celui né en 1965 39 %, celui né en 1975 20 %** ; les comptes notionnels des générations 1925-1945 doublent |
| `cnavpl` | — | D. 642-3 en quinze versions : 8,6 %/1,6 % dès 2004 (`LEGIARTI000006738115`), 9,75 %/1,81 % en 2013 et 10,1 %/1,87 % en 2014 (`LEGIARTI000026704782`), 8,23 %/1,87 % dès le 19 juillet 2015 (`LEGIARTI000030910750`), 8,73 % dès 2025 (`LEGIARTI000049904651`) — la fiche coïncidait déjà ; L. 643-3 version de la loi du 30 décembre 2025 (`LEGIARTI000053280388`, pensions dès le 1er septembre 2026) : majoration pour trimestres cotisés avant l'âge légal, non portée | rien |
| `cavamac_complementaire`, `carmf_complementaire` | — | le décret porte un taux contractuel constant (6,30 % ; 14 %) et la fiche les taux appelés : notes de réconciliation | rien |
| `cavec_complementaire`, `carcdsf_complementaire`, `carpimko_complementaire`, `ircec_raap`, `cnbf`, `cnbf_complementaire` | — | hors LEGI ou déjà millésimés par le Journal officiel ; rien à couper | rien |

Ce qui reste : les montants d'avant 1998 (AMV, cotisation de référence, bornes des
classes), fixés hors index ; la section B des notaires ; la majoration de 2026 des
libéraux ; les coupures informatives restantes de la carte (versions de rédaction).

### Tranche B5a — un étage de plus sur des statuts existants

Deux régimes de l'inventaire qui n'étaient prêtés à personne et dont les textes
sont dans LEGI : l'ASV des médecins conventionnés, troisième étage financé aux
deux tiers par l'assurance maladie, et le régime additionnel des maîtres de
l'enseignement privé sous contrat. Le troisième candidat de la tranche, les
complémentaires des conjoints de commerçants et du bâtiment (Organic), reste
`a_modeliser` : la pension du régime des conjoints est un droit DU CONJOINT
(D. 635-35, D. 635-36), que la carrière individuelle du modèle ne porte pas ; la
ligne d'inventaire est réécrite avec les identifiants (décret n° 50-60, art. 2,
`LEGIARTI000006781230` ; D. 635-36 `LEGIARTI000006738096`).

| Régime | Ce qui manquait | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `asv_conventionnes` | aucune fiche : le médecin du modèle n'avait que la CNAVPL et la CARMF, sans le tiers de sa pension que l'ASV représente | décret n° 72-968, art. 2 (`LEGIARTI000024871109`) : 30,16 points par an de 1972 à 1993, 27 depuis, « au prorata du nombre de trimestres cotisés » — d'où `points_par_trimestre_valide` ; D. 645-2, version par version : 30 fois la consultation en 1985 (`LEGIARTI000006738371`), 45 en 1993 (`…373`), 52 en 1995 (`…375`), 60 de 1999 à 2011 (`…376` → `LEGIARTI000023380413`) ; D. 645-3 : part des caisses « au double » (`LEGIARTI000006738166`), égale du 30 mars 1993 au 8 juillet 1994 (`…167`) ; décret n° 2011-1644 : forfait 4 300 → 4 850 € de 2012 à 2016 (art. 1, `LEGIARTI000024853551`), cotisation d'ajustement 0,25 → 3,8 % sous cinq plafonds (art. 2, `LEGIARTI000033090911`), 4 % dès 2026 (`LEGIARTI000052567960`), neuf points d'ajustement au plus (art. 3, `LEGIARTI000024853554`), valeur de service 13 € puis 11,31 € pour les points liquidés dès 2017 et 11,82 € en 2025 (art. 4, `LEGIARTI000024853556`, `LEGIARTI000033090908`, `LEGIARTI000052567955`) | vingt et une périodes, la part du médecin seule (statut sans employeur) ; le médecin né en 1975 au salaire moyen gagne 1 742 € par mois de pension actuelle (+80 % : un régime forfaitaire pèse d'autant plus que le revenu est bas — à 100 000 € il pèserait un tiers), celui né en 1925 448 € ; +6 à +14 % en notionnel rétroactif, par ses propres cotisations. Niveau `estimee` : le tarif C n'est pas une série du dépôt, les points d'ajustement sont pris au plafond de neuf |
| `enseignants_prive_additionnel` | aucune fiche, famille dite `additionnel_capitalise` quand le régime est en répartition ; cotisation dite « 1,5 % partagée » | décret n° 2005-1233, art. 2 (`LEGIARTI000006436188`, rémunération versée par l'État, sans plafond), art. 7 (`LEGIARTI000027090124` : 5, 7, 8 % des pensions de base et complémentaire, puis 8 % × part des services d'après 2005 + 2 % × part d'avant) ; arrêté du 28 juillet 2006, art. 1 : 0,75 % + 0,75 % (`LEGIARTI000006253469`), 1 % + 1 % dès 2013 (`LEGIARTI000027090163`), 1,5 % + 1,5 % dès juin 2024 par paliers de 1,2 à 1,4 % jusqu'en 2026 (`LEGIARTI000049688551`) | six périodes, famille `special`, pension par rendement (0,085 → 0,045 selon l'année de liquidation, `estimee`) faute d'asseoir un régime sur les pensions des autres ; statut nouveau `maitre_enseignement_prive`, six témoins (342) : +236 € par mois de pension actuelle pour le maître né en 1975 par rapport au non-cadre, +15 € pour celui de 1945, rien avant |
| `organic_conjoints_batiment` | identifiant faux (l'art. 16 du décret 70-368 pris pour le régime lui-même) | décret n° 50-60 art. 2, D. 635-35, D. 635-36 (0,50 %/1,82 % 1985-1998, 1,5 %/3,5 % 1998-2003), D. 635-35-1 | rien : droit du conjoint, ligne réécrite |

Ce qui reste de B5a : les barèmes ASV des chirurgiens-dentistes (décret 2007-458 :
dix points par forfait, ajustement 1,45 %), des sages-femmes (2017-1812), des
auxiliaires médicaux et des directeurs de laboratoire (2007-597), lus mais non
portés ; les points d'ajustement proportionnels au revenu sous 68 000 € ; le tarif
de la consultation de 1985 à 2011.

### Tranche B5b — des statuts nouveaux, l'index suffisant

Sept statuts et cinq fiches, tous lus dans LEGI ou, pour les barèmes de points
que les caisses seules publient, sur leurs sites (IRCEC, Caisse des dépôts). Deux
lignes de l'inventaire n'ont pas de fiche parce que ce ne sont pas des régimes :
l'affiliation des élus locaux à l'Ircantec et le micro-social, qui ne sont qu'un
routage ; elles restent `a_modeliser` avec leur statut et ce qui manque.

| Régime | Ce qui manquait | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `cps_saint_pierre_et_miquelon` | aucune fiche | loi n° 87-563, art. 5 (`LEGIARTI000030930361`, `LEGIARTI000054477924`) : durée par génération de 150 (avant 1956) à 172 trimestres (1974), âges décalés de sept générations sur L. 161-17-2 ; décret n° 89-110, art. 9 (`LEGIARTI000006774247`) : 108 trimestres en 1987, plus quatre par an jusqu'à 150 en 1998, taux et coefficient de R. 351-27 ; décret n° 2017-1000, art. 3 (`LEGIARTI000034740766`) : R. 351-29 étendu | trente-deux périodes, taux et plafond prêtés du régime général ; statut `salarie_saint_pierre_et_miquelon` (1987-, Arrco du non-cadre) : même pension actuelle que le non-cadre pour la génération 1975, 41 % de moins pour 1945 (trois années sans régime avant 1987 ne se rattrapent pas) |
| `cssm_mayotte` | aucune fiche | décret n° 87-175, art. 2 (`LEGIARTI000006770150`) : 55 ans et 120 trimestres à titre transitoire ; décret n° 2003-589 : 64 trimestres en 2003 plus quatre par an (`LEGIARTI000006781028`), âge de 55 à 60 ans de 2003 à 2010 (`LEGIARTI000006781021`), âge par génération de 60 à 62 ans (`LEGIARTI000026514429`) puis 63 ans et 9 mois pour 1968-1969 (`LEGIARTI000049915788`, `LEGIARTI000054059636`), durée par génération de 120 à 172 dès 2018 (`LEGIARTI000033155436`), coefficient de 2,5 % à 1,25 % (`LEGIARTI000033155432`), taux plein à l'âge plus cinq ans (`LEGIARTI000026514415`) | trente-quatre périodes ; statut `salarie_mayotte` (1987-, sans complémentaire) : 26 % de moins que le non-cadre pour la génération 1975, faute d'Agirc-Arrco |
| `ircec_racd`, `ircec_racl` | aucune fiche, deux populations confondues avec l'artiste-auteur | décret n° 64-226, art. 2 (`LEGIARTI000006761271`) : 8 % des droits ; décret n° 61-1304, art. 1 (`LEGIARTI000006781613`) ; mémo 2026 de l'IRCEC : 6,5 % au RACL, points à 4,78 € et 0,421 € (RACD), 10,304 € et 0,618 € (RACL) | une période chacune, rendements 8,8 et 6,0 centimes ; statuts `auteur_dramatique` et `auteur_lyrique` : +32 % et +18 % de pension actuelle sur l'artiste-auteur (génération 1975) |
| `gerants_debits_tabac` | aucune fiche | arrêté du 13 novembre 1963, art. 5 (`LEGIARTI000006787840`, participation du fonds au double), art. 5 bis (`LEGIARTI000006787842`, 2 % des remises brutes dès 1990), art. 6 (plafond de remises), art. 17 (`LEGIARTI000006787896`, point à 1 F en 1963) ; Caisse des dépôts : point à 4,94 € d'achat et 2,42 € de service | deux périodes, part du gérant seule, rendement de 49 centimes par euro du gérant (le fonds paie les deux autres tiers) ; statut `gerant_debit_tabac` : +63 % de pension actuelle sur le commerçant pour la génération 1975 — le revenu saisi tient lieu de remises, ce qui surestime un débit qui vend aussi presse ou jeux |
| `elus_locaux_ircantec` | pas de statut | loi n° 72-1201, art. 1 (`LEGIARTI000006338235`), L. 2123-28 (`LEGIARTI000006390053`) | statut `elu_local` : Ircantec seule de 1973 à 2012, régime général en plus depuis 2013 ; 27 % de moins que le contractuel public pour la génération 1975 (quarante ans sans base) ; pas de fiche, la ligne le dit |
| `micro_entrepreneurs` | pas de statut | L. 133-6-8 (`LEGIARTI000033712872`, abattements de 71, 50 et 34 %), D. 131-6-3 (`LEGIARTI000034163578`) | statut `micro_entrepreneur` : les régimes du commerçant sur le revenu reconstitué, témoins identiques à ceux du commerçant ; les seuils de chiffre d'affaires restent à porter |

Ce qui reste de B5b : le seuil de L. 382-31 des élus, le SMIG mahorais et le
plafond local des deux caisses d'outre-mer, les barèmes anciens du RAVGDT (ceux du
RACD et du RACL sont versés le 1er janvier 2027), la cotisation micro-sociale
réellement versée.

### Tranche B5c — les régimes sans texte dans l'index, lus sur les sites des institutions

Huit lignes de l'inventaire n'avaient ni décret ni arrêté dans le JORF ou dans LEGI.
Décision de l'utilisateur : lire les sites. `scripts/fetch/sites_institutionnels.py`
garde la pièce — quatorze pages et PDF dans `data/brut/sites_institutionnels/`, le
texte des PDF extrait à côté —, et chaque fiche cite la phrase qu'elle en tire ;
rien n'est recontrôlé automatiquement, toutes ces fiches sont au niveau `estimee`.
Sept fiches, six statuts ; l'Imprimerie nationale sort du champ (régime éteint fin
2013 au décès du dernier pensionné, dix affiliés en 2007 selon le programme 195) ;
les régimes professionnels intégrés restent `a_modeliser`, la ligne citant l'accord
bancaire du 13 septembre 1993 et le complément différentiel qu'il institue.

| Régime | Ce qui manquait | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `assemblees_parlementaires` | aucune fiche, « ni barème ni règlement » | règlement de la Caisse de pensions des députés au 1er janvier 2018 : retenue sur l'indemnité parlementaire, de résidence et de fonction (art. 5), 64 ans dès la génération 1969 et trois mois par génération depuis 1961 (art. 8), valeur de l'annuité de 2,11 % (jusqu'en 2008) à 1,9628 % (après 2028) et 40 à 43 annuités (art. 21), liquidation aux paramètres du soixante-quatrième anniversaire (art. 21 ter) ; arrêté des Questeurs n° 15-043 : retenue de 9,34 % (2015) à 10,85 % (2020) ; Sénat : 62 à 64 ans et 43 annuités (12 juillet 2023), à sa propre fiche, `senateurs`, estimée | vingt-deux périodes, retenue du député seule (la part de l'Assemblée n'est pas écrite) ; statut `parlementaire` : 84,4 % de l'indemnité pour 43 annuités, 27 % de moins que le fonctionnaire de l'État au même revenu pour la génération 1975 |
| `cese_membres` | aucune fiche | règlement de la caisse au 1er janvier 2025 : retenue « égale à 3,42 fois » celle de L. 61 sur la rémunération de base (art. 4), âge de L. 161-17-2 et cinq ans de mandat (art. 7), 2,11 % puis 1,82 % (dès le 28 octobre 2013) de « 2,06 fois la rémunération » par annuité, plafond des trois quarts (art. 17) ; fermeture aux membres désignés dès le 1er septembre 2023 | treize périodes, le revenu saisi pris pour l'assiette de référence (retenue divisée par 2,06) ; statut `membre_cese` à clause du grand-père (régime général et Arrco pour les désignés depuis 2023) : 75 % de l'indemnité en 41 annuités, 35 % de moins que le fonctionnaire pour la génération 1975 |
| `cps_polynesie`, `cps_polynesie_tranche_b` | aucune fiche, « rien n'est lu » | CLEISS : tranche A « 70 % × salaire mensuel moyen × (nombre de mois cotisés / 456 mois) » sur les 180 meilleurs mois des 240 derniers, 62 ans et 456 mois depuis 2023, 23,53 % (15,69 + 7,84) jusqu'à 269 000 FCFP ; tranche B : 17,43 % entre 269 000 et 525 000 FCFP, points au « salaire minimum horaire de référence (1 024,74 FCFP) » valant « 1 024,74 FCFP par 2 % soit 20,49 FCFP » | deux fiches (assiette nouvelle `tranche_1_2_pass`, moteur Python et JS), rendement de 11,5 centimes pour la tranche B ; statut `salarie_polynesie` : +19 % sur le non-cadre pour la génération 1975 (70 % au lieu de 50 % de base, sans complémentaire) |
| `cafat_nouvelle_caledonie` | aucune fiche | CLEISS et CAFAT : 14 % (9,80 + 4,20) jusqu'à 548 600 FCFP, points par division des cotisations « par une valeur de référence » non publiée alors (lue depuis, fiche `cafat_valeurs_du_point`), point à 256,09 FCFP, 60 ans et 6 mois en 2023 jusqu'à 62 ans en 2026, 37 années en 2026, décote de 1,5 % par trimestre dans la limite de dix | cinq périodes, rendement estimé à 10 centimes ; statut `salarie_nouvelle_caledonie` (avec l'Arrco du non-cadre) : même pension actuelle que le non-cadre pour la génération 1975 |
| `wallis_et_futuna` | « pas de régime de retraite obligatoire […] recensé » | CPSWF : « salaire moyen des 15 meilleures années multiplié par le taux […] 2,60 % pour les 15 premières années avec 1,30 % par année supplémentaire », 60 ans, quinze ans de cotisation ; cotisation de 17,1 % (2009) à 27 % (2020), part salariale de 3,7 à 7 % | le régime existe ; treize périodes, 58,5 % pour 120 trimestres ; statut `salarie_wallis_et_futuna` : +4 % sur le non-cadre pour la génération 1975, moitié moins pour 1925 (rien avant 1975) ; borne du test des parts salariales abaissée à un cinquième pour cette seule fiche |
| `fonctionnaires_pacifique` | aucune fiche | DRHFP de Nouvelle-Calédonie : « une annuité […] ouvre droit à 2 %, et 40 annuités […] à 80 % du traitement de base », cotisations de 10,8 % (agent) et 25,1 % (employeur) jusqu'en septembre 2023, 13 % et 28,8 % en 2027, minoration « 35 % avant 57 ans […] 10 % entre 59-60 ans », âge « de 60 à 62 ans sur 6 ans » dès 2025 | huit périodes (la fiche est la CLR ; les fonctionnaires de Polynésie relèvent de la CPS) ; statut `fonctionnaire_pacifique` : +7 % sur le fonctionnaire de l'État pour la génération 1975 (80 % au lieu de 75 %) |
| `imprimerie_nationale` | « date de fermeture à confirmer » | programme 195 : dix affiliés en 2007, extinction fin 2013 | ligne passée `hors_champ` : aucun assuré vivant |

Ce qui reste de B5c : la part des assemblées et le règlement du Sénat, la
valeur de référence des points CAFAT d'avant 2015, les plafonds locaux du Pacifique (les
plafonds nationaux tiennent lieu), les barèmes d'avant 2009 à Wallis et d'avant
2023 en Nouvelle-Calédonie, la table exacte de l'âge de la CLR, le complément
bancaire des régimes intégrés.

### Tranche B5d — les quatre dernières lignes

| Ligne | Ce qui manquait | Ce qui est lu | Ce que ça déplace |
|---|---|---|---|
| `elus_locaux_ircantec` | le seuil de L. 382-31, « que le statut ne lit pas » | L. 382-31 (`LEGIARTI000026790815`) : l'indemnité n'est « assujettie aux cotisations de sécurité sociale [que] lorsque [son] montant total est supérieur à une fraction, fixée par décret, de la valeur du plafond » — la moitié (D. 382-34, hors index) | le routage sait lire un SEUIL : `seuil_pass: {regime_general: 0.5}` sur la période 2013- du statut, `Affiliations.regimes()` reçoit le revenu et le plafond de l'année (Python et JS, un test dans chaque langue) ; un élu à 16 000 € n'a que l'Ircantec, à 24 000 € le régime général aussi. La ligne devient « portée par un statut », couverture nouvelle `routage` (inventaire, site, tests) |
| `micro_entrepreneurs` | « pas un régime mais une manière de cotiser » | L. 133-6-8 (`LEGIARTI000033712872`), D. 131-6-3 (`LEGIARTI000034163578`) : la cotisation micro-sociale ventilée reproduit celle du commerçant sur le revenu reconstitué (24,7 % contre 24,75 %), les trimestres se valident sur ce revenu depuis 2023 | `routage` : le statut `micro_entrepreneur` porte la ligne ; restent les seuils de chiffre d'affaires d'avant 2023 et les variantes de l'abattement |
| `organic_conjoints_batiment` | aucune fiche ; « droit du conjoint » | D. 635-32 (`LEGIARTI000006738054`), D. 635-34 (`…056`, un droit du conjoint), D. 635-35 (`…057`, cotisation additionnelle de tous les assujettis), D. 635-36 : 0,50 %/1,82 % (`…095`), 1,5 %/3,5 % (`…096`), 2,5 %/3,95 % (`…097`) sur deux tranches au tiers du plafond (assiettes nouvelles `plafonnee_033_pass`, `tranche_033_1_pass`) ; décret n° 50-60 : articles vides, régime fermé le 25 mars 1998 (`LEGIARTI000006781229`) | une COTISATION SANS DROIT PROPRE, huit périodes de 1973 à 2003, rendement nul : le commerçant, le buraliste et le micro-entrepreneur la versent au compte notionnel (+0,9 % de pension rétroactive pour la génération 1975, +8 % pour 1945), le scénario actuel ne leur sert rien ; le volet bâtiment reste hors fiche |
| `regimes_professionnels_integres` | aucune fiche ; « le modèle leur applique l'Arrco et l'Agirc » | IFRAP, « La réforme des retraites des banques » : « 72 à 75 % du dernier salaire pour une carrière complète de 42 ans, c'est-à-dire 1,667 % par année », Sécurité sociale comprise ; « cotisation [de] 12 à 20 % de la masse salariale » ; droits figés au 31 décembre 1993 (accord du 13 septembre 1993) | une fiche 1947-1993 portant le COMPLÉMENT (35 % du dernier salaire en 168 trimestres, 16 % de cotisation, `estimee`) pour toutes les populations intégrées ; statut `salarie_regime_professionnel_integre` (426 témoins) : +49 % de pension actuelle sur le non-cadre pour la génération 1925, +17 % pour 1945, rien pour 1975 (entré après 1993) |

Ce qui reste de B5d : l'élu qui a cessé toute activité (assujetti sous le
seuil), le complément bancaire différentiel et son rabot de 1994, les barèmes
propres de la CPPOSS, de la CGRCE, des CCI, de l'IRREP et de la CAMARCA, la
pension du conjoint comme droit dérivé.

### Feuille de route B5 — ce que le script montre à lire

`python scripts/calendrier_regimes.py --carte` (le tableau est dans
[`limites.md`](limites.md)) compte, pour chaque fiche, les versions d'articles
pivots qui commencent sans qu'une période commence. Ce que ces nombres disent
pour les tranches suivantes :

- **Bruit à connaître.** `msa_rco` (24) et `carmf` (1) : la valeur du point
  change chaque année, c'est `valeurs_point.csv` qui la porte, pas la fiche.
  `regime_general` (14), `cnracl` (17), `fonction_publique_etat` (7),
  `fspoeie` (4), `msa_salaries` (3) : versions de rédaction (renvois,
  codification) d'articles dont les paramètres sont déjà lus à la génération
  par les tables de `legislation/` ; à relire une fois pour le confirmer, sans
  attendre de coupure.
- **Restes de B2.** Le règlement du port autonome de Strasbourg, à demander ;
  la grille des salaires forfaitaires des marins, qui attend une saisie de
  catégorie.
- **Restes de B3.** L'âge de liquidation de l'IPACTE et de l'IGRANTE (articles
  absents de LEGI) et le barème de l'UNIRS restent à demander à la Caisse des
  dépôts et à la fédération.
- **Puis B5**, les dix-huit régimes à modéliser de l'inventaire, par
  population décroissante — B5a à B5d ci-dessus les ont tous portés : plus
  aucune ligne `a_modeliser`, deux lignes « portées par un statut ».
