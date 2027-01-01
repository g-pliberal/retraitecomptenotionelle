# La réversion étudiée aux sources, et ce que coûterait chaque système

*Le 7 novembre 2026, le propriétaire ouvre le chantier 3 de l'action 186
par la réversion. Il demande plus de recherches, et ce que chaque système
coûterait par rapport au système actuel ; puis si le survivant d'un assuré
mort avant sa première pension touche une réversion, calculée selon les
droits qu'il aurait eus en partant de manière anticipée. Cinq recherches
menées en parallèle — la France, l'étranger, le décès avant la retraite, le
droit des survivants déjà servis, le chiffrage par le modèle — ont donné ce
rapport. Leurs notes et les scripts du calcul à côté sont restés dans le
brouillon de la session, hors du dépôt ; les hypothèses du calcul sont
écrites plus bas. Ce que le rapport conclut est une piste, pas une
décision : le propriétaire tranche (`docs/feuille_de_route_programme.md`,
chantier 3).*

## L'essentiel : couper la réversion rapporte moins que prévu

La proposition du dépôt ne sert plus aucune réversion, même aux 4,4 millions de survivants déjà servis, coupés le jour de la bascule. Elle économise ainsi en brut toute la réversion du droit actuel : **44 Md€ en 2026, 60 en 2040, 72 en 2070, soit 1,19 point de PIB en moyenne sur 2026-2070** (modèle). Mais la garantie vieillesse reverse aux survivants passés sous le plancher une part de ce qu'ils perdent, que le modèle affiche « pour mémoire » sans la retrancher. Net de ce surcoût, l'économie tombe à **0,84 point avec un recours plein et à 1,01 avec le recours de 50 % du modèle** (calcul à côté, le chiffre le plus fragile du dossier). La coupure du stock fait presque toute l'économie de 2026, mais ne pèse que **0,24 à 0,30 point net en moyenne**, car ce stock, d'un âge moyen de 80 ans, s'éteint de moitié en neuf ans. C'est pourtant la mesure la plus exposée en droit : aucun pays étudié n'a coupé les réversions de survivants âgés, et la Cour européenne des droits de l'homme condamne la suppression totale d'une pension sans transition. Le chemin suédois — rien pour les décès à venir, le stock gardé jusqu'à extinction — conserve **environ 70 % de l'économie nette**, pour un risque juridique minime. Côté doctrine, le « choix » du mariage peut être payé par le couple (rente sur deux têtes, partage des droits) presque sans coût public, quand le tarif italien fait payer 8 à 10 % de leur pension à tous les nouveaux retraités, célibataires compris ; « l'accident », lui, n'est couvert par rien. Quant à la question du propriétaire, le droit en vigueur sert bien une réversion quand l'assuré meurt avant sa retraite, mais pas « comme un départ anticipé » : elle se calcule sur la pension qu'il « eût obtenue » au jour du décès, sur ses seuls droits acquis et **sans décote**, sous les conditions propres au survivant ; dans la proposition, le compte d'un actif mort reste au système, et le verser au conjoint coûterait **13 Md€ de capital en 2026** (0,43 point).

*Lire les chiffres.* Chaque chiffre porte son origine. **(modèle)** est une sortie du modèle du dépôt tel qu'il est, au commit `4ca17bb1`, sous les réglages de la page Coût, avec la convention `supprimee` (le défaut) puis `servie` ; il retrouve exactement les chiffres ancrés du README (46,22 Md€ et 1,508 point en 2026). Ce modèle ne calcule pas la réversion : il la lit, comme la dépense de retraite du COR multipliée par la part des droits dérivés que le COR projette ([cout.py, l. 777-829](../../../src/retraite_notionnelle/cout.py)). **(à côté)** est un calcul fait hors du modèle, sur ses données et sous douze hypothèses (H1 à H12, détaillées sous « Neuf systèmes complets face au droit actuel »), par deux scripts de la session du 7 novembre, restés dans son brouillon et non versés au dépôt. Les systèmes complets sont la somme de leurs séries annuelles. **(publié)** est un chiffrage du COR, de l'étude d'impact de 2020 ou d'un organisme étranger. Les montants sont en euros courants et les points rapportés au PIB courant du modèle (3 065 Md€ en 2026, 4 500 en 2040, 8 352 en 2070). « + » marque une économie face au droit actuel (le scénario 1), « − » un coût.

## 4,4 millions de survivants, une dépense qui fond déjà de moitié

Fin 2024, **4,4 millions de personnes touchent une pension de réversion, à 87 % des femmes**, et pour 886 000 d'entre elles c'est la seule pension. Elles sont âgées (79 ans et 5 mois d'âge médian ; 32 % ont 85 ans ou plus), et 258 600 nouveaux bénéficiaires sont entrés en 2024 ([DREES, panorama 2026, fiche 03](https://drees.solidarites-sante.gouv.fr/sites/default/files/2026-10/Les%20retrait%C3%A9s%20et%20les%20retraites%20-%20%C3%89dition%202026.pdf)). La dépense va de **38,3 à 41,7 Md€ selon le champ**. L'enquête annuelle auprès des caisses compte 38,3 Md€ en 2024, dont 12,8 à la Cnav, 12,7 à l'Agirc-Arrco et 4,0 pour les fonctionnaires civils de l'État ([dépôt, droits_derives.csv](../../../data/reference/macro/droits_derives.csv), d'après l'EACR de la DREES). Le COR retient 38,7 Md€, soit 9,9 % des pensions et 1,3 % du PIB, versés à 91,5 % à des femmes ([COR, rapport de novembre 2025](https://www.vie-publique.fr/files/rapport/pdf/301012.pdf)). Les comptes de la protection sociale en comptent 41,7, et aucune source n'explique l'écart. C'est **presque le double de la moyenne de l'OCDE : 1,48 % du PIB en 2021, contre 0,80 %** ([OCDE, SOCX](https://sdmx.oecd.org/public/rest/data/OECD.ELS.SPD,DSD_SOCX_AGG@DF_SOCX_AGG,/all?startPeriod=2017&format=csvfilewithlabels)).

Les règles diffèrent selon le régime. Le régime général sert 54 % de la pension du défunt à partir de 55 ans, sous un plafond de ressources de 2 080 fois le SMIC horaire (24 710,40 € par an pour une personne seule en 2025), et sans durée de mariage. L'Agirc-Arrco sert 60 % à 55 ans, sans condition de ressources. La fonction publique sert 50 %, sans condition d'âge ni de ressources, mais après deux à quatre ans de mariage, sauf enfant ([COR, novembre 2025](https://www.vie-publique.fr/files/rapport/pdf/301012.pdf) ; [L. 38](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000053549564) et [L. 39 du code des pensions](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006362768)).

La réversion fait deux choses que la proposition doit remplacer. D'abord, elle **réduit d'un tiers l'écart de pension entre femmes et hommes**, de 37 % à 25 % en 2024 pour les résidents en France ([DREES, fiche 05](https://drees.solidarites-sante.gouv.fr/sites/default/files/2026-10/Les%20retrait%C3%A9s%20et%20les%20retraites%20-%20%C3%89dition%202026.pdf)) ; elle fait 19,3 % de la pension moyenne totale des femmes ([COR, rapport annuel de juin 2026](https://www.cor-retraites.fr/sites/default/files/2026-06/RA_2026_def.pdf)). Ensuite, elle maintient en moyenne le niveau de vie des veuves à peu près à celui du couple, même si leur taux de pauvreté reste de 15,8 %, contre 5,6 % pour les retraités en couple (même source, ERFS 2023).

Cette dépense décroît déjà d'elle-même. Elle faisait 16,5 % des pensions en 1990 ([Cour des comptes, 2015](https://l-opinion-brightspot.s3.amazonaws.com/b6/8c/868f03548722d8a796e2c5ba0c66/rapport-securite-sociale-2015-pensions-reversion.pdf)) et 14 % en 2002 ; le COR en attend 5,5 % en 2070 ([COR, novembre 2025](https://www.vie-publique.fr/files/rapport/pdf/301012.pdf)), soit 0,7 à 0,9 % du PIB ([COR, octobre 2023](https://www.cor-retraites.fr/sites/default/files/2023-10/Doc_13_R%C3%A9versions.pdf)). Les causes en sont connues : moins de mariages, des mères qui ont travaillé, un plafond de ressources plus souvent dépassé. Toute économie se mesure donc sur une base qui fond de moitié en part des pensions. Combien de veuves tomberaient au minimum vieillesse sans réversion, personne ne le publie (non trouvé).

Le modèle projette la réversion du droit actuel à **44,3 Md€ en 2026 (1,45 point de PIB), 60,3 en 2040 (1,34) et 72,4 en 2070 (0,87)**, soit 1,19 point en moyenne et 2 801 Md€ courants cumulés sur 2026-2070 (modèle ; [part_droits_derives.csv](../../../data/reference/macro/part_droits_derives.csv) ; [comptes_retraite.csv](../../../data/reference/macro/comptes_retraite.csv)). Les 46 Md€ et 1,5 point que le README annonce pour le scénario 3 en 2026 réunissent 44,3 Md€ de réversion et 1,9 Md€ d'économie sur les pensions directes des liquidations de 2026. La phrase « le scénario 3 n'économise en 2026 que la réversion » est donc exacte à 4 % près ([README](../../../README.md)).

Entre la DREES (38,3 Md€ en 2024) et le modèle (44,3 Md€ en 2026), l'écart se décompose entièrement. Il y a 3,4 Md€ d'écart de source, entre l'EACR et les comptes de la protection sociale. Il y a 0,85 Md€ de périmètre, quand le modèle passe de la dépense de la DREES à celle du COR. Le reste, 2,0 Md€, est la croissance nominale.

Deux faiblesses sont à garder en tête. D'abord, la projection mêle deux millésimes, sans mesure de ce que cela déplace : la part des droits dérivés date des compléments du COR de juin 2024, la dépense, du COR de 2026. Ensuite, sous la convention `servie`, le modèle verse une réversion calculée sur les pensions du droit actuel. Or les pensions notionnelles du scénario 3 n'en valent que la moitié en 2070 (rapport de 0,502). Il surestime donc ce que coûterait une réversion de pensions notionnelles.

La masse a deux parts, que la suite sépare toujours (à côté) :

| | 2026 | 2030 | 2040 | 2050 | 2060 | 2070 |
|---|---|---|---|---|---|---|
| **Stock** : survivants servis au 1er janvier 2026 (Md€) | 43,1 | 36,5 | 20,3 | 7,8 | 1,5 | ≈ 0 |
| **Flux** : réversion née des décès d'après la bascule (Md€) | 1,2 | 12,3 | 40,0 | 58,0 | 67,0 | 72,3 |
| Bénéficiaires du stock encore en vie (millions) | 4,4 au départ | 3,4 | 1,6 | 0,5 | 0,1 | ≈ 0 |

En 2026, **le stock fait 97 % du total**. D'un âge moyen de 80 ans, il s'éteint de moitié en neuf ans, et le flux le dépasse entre 2035 et 2036. Sur 2026-2070, le stock fait 23 % de la dépense cumulée, le flux 77 %. Ce partage est un calcul à côté (hypothèses H1 à H4). Le stock y a le profil par âge et par sexe des veufs de l'Insee, meurt comme la population générale et suit les prix, car le modèle n'a ni la pyramide des bénéficiaires ni leur mortalité.

Une petite part du flux naît de décès d'actifs, le cas qui intéresse le propriétaire. Seule la fonction publique la publie. En 2025, 1 463 réversions de l'État (5,7 % des attributions) et 707 de la CNRACL (7,0 %) sont nées d'un décès en activité. Elles sont servies en moyenne dès 46 à 57 ans, à des montants plus faibles d'un quart environ ([rapport sur les pensions de la fonction publique, PLF 2027, tableau B-11](https://www.budget.gouv.fr/documentation/file-download/34465)). Pour la Cnav et l'Agirc-Arrco, aucun chiffre n'a été trouvé.

## Aucun pays étudié n'a coupé les réversions des survivants âgés

Les systèmes étrangers se rangent moins par leur générosité que par leur réponse à la question du parti : qui paie ? Quatre pays à comptes notionnels encadrent le spectre.

**La Suède** n'ouvre plus de pension de veuve aux mariages conclus après 1989. À la place, elle verse une **omställningspension temporaire, 55 % des droits du défunt pendant douze mois**. Cette prestation est prolongée jusqu'aux 12 ans du plus jeune enfant et assortie d'un plancher non contributif ([Pensionsmyndigheten, « Till efterlevande », 2025](https://pensionsmyndigheten.se/content/dam/pensionsmyndigheten/blanketter---broschyrer---faktablad/broschyrer-och-faktablad/broschyrer/Till-efterlevande-25-01-webb.pdf)). Dans la part capitalisée, une rente sur deux têtes reste possible, au choix et aux frais du couple, contre une pension plus basse ([Pensionsmyndigheten](https://www.pensionsmyndigheten.se/forsta-din-pension/sa-fungerar-pensionen/vad-hander-pension-dor)).

**La Lettonie** ne sert aucune pension de survivant au conjoint, seulement 50 % de la pension du défunt pendant douze mois au conjoint déjà retraité ([loi « Par valsts pensijām »](https://likumi.lv/ta/id/38048-par-valsts-pensijam)).

**L'Italie** fait l'inverse. Elle sert 60 % au conjoint, sous condition de ressources, et **tarifie cette réversion dans le coefficient de conversion de tous**. À 65 ans, 1,460 des 19,049 années de rente du diviseur unisexe paient la réversion, ce qui abaisse de **7,7 % la pension de chacun, marié ou non** ([note technique du 19 novembre 2024, tableau C.2](https://www.lavoro.gov.it/temi-e-priorita-previdenza/focus/nota-tecnica-decreto-ct-2025)).

**La Pologne** a ajouté en 2025 à son système notionnel une réversion non tarifée. Le veuf y garde sa pension et y ajoute 15 % de la rente de survivant, 25 % à partir de 2027, sous un plafond de trois pensions minimales. 988 800 personnes la touchaient en mai 2026 ([loi FUS, art. 95a](https://api.sejm.gov.pl/eli/acts/DU/2025/1749/text.pdf) ; [ZUS, mai 2026](https://www.hajnowka.pl/aktualnosc/zus/8368-niemal-4-mld-co-miesiac-do-blisko-1-mln-wdow-i-wdowcow/printable/pdf)), et le fonds agricole dépasse déjà son budget ([Sejm, druk 3028](https://api.sejm.gov.pl/sejm/term10/prints/3028/3028.pdf)).

| Pays | Pour les décès à venir | Pour les survivants déjà servis lors de la réforme | Dépense de survivants, % du PIB (2021) |
|---|---|---|---|
| Suède (comptes notionnels) | rien de viager ; 55 % pendant 12 mois ; rente sur deux têtes facultative, payée par le couple | gardés aux femmes mariées au 31 décembre 1989 ; extinction vers 2060 | 0,20 |
| Lettonie (comptes notionnels) | rien pour le conjoint ; 50 % pendant 12 mois au conjoint retraité | — | 0,29 |
| Norvège | 2,25 fois le montant de base pendant 3 ans, avant 67 ans (depuis 2024) | coupées fin 2026, sauf personnes nées en 1970 ou avant à faibles revenus | 0,21 |
| Italie (comptes notionnels) | 60 % sous ressources, tarifé dans le coefficient de tous | 1995 : liquidées « gelées », selon le COR | 2,50 |
| Allemagne | 55 % viager (47 ans, enfant ou invalidité), sinon 25 % pendant 24 mois ; revenus imputés à 40 % ; partage optionnel | 60 % gardés pour les mariages d'avant 2002 (un conjoint né avant 1962) | 1,68 |
| Suisse | 80 % ; partage des revenus du mariage ; réforme en cours | réforme : gardées à 55 ans et plus | 0,51 (1,23 avec la LPP) |
| Pologne (comptes notionnels) | 85 % ; cumul de 15 puis 25 % depuis 2025 | réforme favorable, ouverte aux veuvages anciens | 1,50 |
| États-Unis | 100 % de la pension de base à l'âge plein ; entreprises : rente sur deux têtes par défaut, payée par le couple | — | 0,58 (2023) |
| France | 50 à 60 % viager | — | 1,48 |

Dépense : [OCDE, SOCX](https://sdmx.oecd.org/public/rest/data/OECD.ELS.SPD,DSD_SOCX_AGG@DF_SOCX_AGG,/all?startPeriod=2017&format=csvfilewithlabels) (programme « Survivors », prestations publiques en espèces). Règles : sources citées dans le texte.

Entre ces pôles, les autres pays combinent.

**L'Allemagne** sert une grande rente de veuve viagère, non tarifée, de 55 %, à 47 ans ou plus tôt avec un enfant de moins de 18 ans ou une invalidité ; sinon, une petite rente de 25 % pendant 24 mois. Elle impute 40 % des revenus du survivant au-delà d'une franchise ([§ 46](https://www.gesetze-im-internet.de/sgb_6/__46.html), [§ 67](https://www.gesetze-im-internet.de/sgb_6/__67.html) et [§ 97 SGB VI](https://www.gesetze-im-internet.de/sgb_6/__97.html)). Elle permet aussi aux époux de partager les droits du mariage à la place de la réversion, mais le gouvernement n'avait en 2019 aucun décompte de ceux qui le font ([Bundestag, 19/13899](https://dserver.bundestag.de/btd/19/138/1913899.pdf)).

**La Suisse** partage d'office les revenus des années de mariage et sert une rente de veuve de 80 %. En 2022, la Grande Chambre de la CEDH a condamné l'inégalité qui faisait perdre au veuf sa rente aux 18 ans du cadet, quand la veuve la gardait à vie (Beeler). Une réforme la remplacerait par une rente de parent survivant et une rente transitoire de deux ou trois ans. Elle était toujours en commission du Conseil des États au 22 octobre 2026, pour une économie attendue de 350 millions de francs en 2030, et jusqu'à 660 millions par an à moyen terme ([Curia Vista 24.078](https://www.parlament.ch/fr/ratsbetrieb/suche-curia-vista/geschaeft?AffairId=20240078)).

**Les États-Unis** juxtaposent les deux logiques. La Social Security sert 100 % de la pension de base du défunt à l'âge plein, sans tarif, au profit surtout des couples à un seul revenu ([CRS, R46182](https://www.everycrsreport.com/files/20200116_R46182_66998b131b9f94ccf5e7ef45873da125f1a6539c.html)). Les régimes d'entreprise, eux, doivent servir par défaut une rente sur deux têtes **actuariellement équivalente, que le couple paie**, et à laquelle on ne renonce qu'avec la signature du conjoint, devant notaire ou devant un représentant du régime ([29 U.S.C. § 1055](https://www.law.cornell.edu/uscode/text/29/1055)).

La dépense suit la conception. Elle reste sous 0,3 % du PIB là où le régime de base ne sert plus de réversion viagère. Elle atteint 1,5 à 1,7 % en Allemagne, en Pologne et en France, et 2,4 à 2,6 % en Italie, en Espagne et en Grèce ([OCDE, SOCX](https://sdmx.oecd.org/public/rest/data/OECD.ELS.SPD,DSD_SOCX_AGG@DF_SOCX_AGG,/all?startPeriod=2017&format=csvfilewithlabels)).

Toutes les réformes étudiées ont **protégé le stock**, et souvent au-delà. La Suède a gardé ses droits à toute femme mariée au 31 décembre 1989 : 262 000 veuves étaient encore servies en 2017, et la dernière devrait mourir vers 2060 ([Pensionsmyndigheten, 2017](https://www.pensionsmyndigheten.se/content/dam/pensionsmyndigheten/blanketter---broschyrer---faktablad/publikationer/svar-p%C3%A5-regeringsuppdrag/2017/%C3%84nkepensionens%20utfasning.pdf)). L'Allemagne a gardé le taux de 60 % aux mariages d'avant 2002 dont un conjoint est né avant 1962 ([§ 255 SGB VI](https://www.gesetze-im-internet.de/sgb_6/__255.html)). Le Royaume-Uni a préservé les droits des femmes veuves avant le 9 avril 2001 ([CEDH, Runkee et White](https://hudoc.echr.coe.int/eng?i=001-80478)). La Suisse, la plus dure, garderait les rentes en cours à partir de 55 ans (50 ans pour les bénéficiaires de prestations complémentaires) et ne supprimerait les autres qu'après deux ans au moins ([OFAS](https://www.bsv.admin.ch/fr/rentes-veuve-veuf)).

La Norvège est le seul cas trouvé de pensions de survivant en cours supprimées. Elle a coupé celles des survivants de moins de 67 ans après trois ans de préavis, sauf pour les personnes nées en 1970 ou avant à faibles revenus ([NAV](https://www.nav.no/gjenlevendepensjon)) ; deux pages de NAV divergent sur ce point. Selon le COR, l'Italie aurait « gelé » en 1995 les réversions déjà liquidées ([COR, octobre 2023](https://www.cor-retraites.fr/sites/default/files/2023-10/Doc_21_drts%20cjgx_%C3%A9tranger.pdf)), mais la clause elle-même n'a pas été lue.

Les effets mesurés annoncent ce que fera la garantie en France. En Suède, sans pension de veuve, la dépense de minimum de pension aurait été plus forte de 20 % en 2017, et celle d'allocation logement de 25 à 65 %. Les veuves qui n'en ont pas tombent bien plus souvent au minimum : 8 à 15 % d'entre elles, contre moins de 2 % ([Pensionsmyndigheten, 2017](https://www.pensionsmyndigheten.se/content/dam/pensionsmyndigheten/blanketter---broschyrer---faktablad/publikationer/svar-p%C3%A5-regeringsuppdrag/2017/%C3%84nkepensionens%20utfasning.pdf)). Aux États-Unis, malgré une réversion de 100 %, 14,6 % des veuves de 60 ans ou plus sont pauvres, contre 10,5 % des veufs ([CRS, R46182](https://www.everycrsreport.com/files/20200116_R46182_66998b131b9f94ccf5e7ef45873da125f1a6539c.html)).

## Le droit protège le stock bien plus que le flux

En droit interne, le législateur peut toujours modifier ou abroger les règles de retraite, avec deux limites. Il ne peut pas « priver de garanties légales des exigences de caractère constitutionnel », dont l'alinéa 11 du Préambule de 1946 ([2003-483 DC](https://www.conseil-constitutionnel.fr/decision/2003/2003483DC.htm) ; [2023-849 DC, § 91](https://www.conseil-constitutionnel.fr/decision/2023/2023849DC.htm)). Il ne peut pas non plus toucher « sans motif d'intérêt général suffisant » aux « situations légalement acquises » ([2013-682 DC, cons. 14](https://www.conseil-constitutionnel.fr/decision/2013/2013682DC.htm)).

Le Conseil constitutionnel n'a jamais jugé de baisse en euros d'une pension liquidée, encore moins d'une réversion. Sur les pensions en cours, il n'a validé que des sous-revalorisations d'un an, parce qu'elles étaient « exceptionnel[les] et limité[es] » : 7 € par mois au plus en 2014, 14 € en 2020. Il a d'ailleurs noté qu'un écart durable « affecte […] le caractère contributif des régimes » ([2014-698 DC](https://www.conseil-constitutionnel.fr/decision/2014/2014698DC.htm) ; [2019-795 DC, § 63-67](https://www.conseil-constitutionnel.fr/decision/2019/2019795DC.htm)). Qu'une réversion liquidée soit une « situation légalement acquise » est probable, mais c'est une inférence que la jurisprudence lue ne tranche pas. Sur la réversion elle-même, le Conseil a seulement jugé conforme de la réserver aux couples mariés, son objet étant de « compenser la perte de revenus » du survivant ([2011-155 QPC](https://www.conseil-constitutionnel.fr/decision/2011/2011155QPC.htm)).

La Cour européenne des droits de l'homme tient une pension de survivant servie pour un « bien » et trace une ligne nette entre réduire et supprimer.

Elle admet une **réduction raisonnable**, surtout temporaire ou assortie d'un plancher : 12 puis 8 % en pleine crise grecque ([Koufaki](https://hudoc.echr.coe.int/fre?i=001-120092)), moins de 11 % pendant trois ans au Portugal ([Da Conceição Mateus](https://hudoc.echr.coe.int/eng?i=001-128106)), une baisse temporaire épargnant les petites pensions en Serbie ([Žegarac](https://hudoc.echr.coe.int/eng?i=001-223123)).

Elle condamne en revanche la **privation totale ou massive**, surtout sans transition et quand la pension est le seul revenu. Par neuf voix contre huit, la Grande Chambre a jugé qu'une suppression dépourvue de « mesures transitoires adaptées » imposait une « charge individuelle exorbitante » ([Béláné Nagy](https://hudoc.echr.coe.int/fre?i=001-169917)). Une perte des deux tiers a aussi été condamnée ([Stefanetti](https://hudoc.echr.coe.int/eng?i=001-142400)).

Pour les survivants, la Cour juge « pas déraisonnable » de supprimer une prestation pour l'avenir en préservant les droits des personnes déjà veuves ([Runkee et White](https://hudoc.echr.coe.int/eng?i=001-80478)). Mais une règle nouvelle, imprévisible et sans période transitoire, qui fait perdre une pension de survivant viole l'article 1 du Protocole n° 1 : la Cour l'a jugé contre l'Espagne de 2023 à octobre 2025 ([Valverde Digon](https://hudoc.echr.coe.int/eng?i=001-222657) ; [Mendieta Borrego](https://hudoc.echr.coe.int/eng?i=001-245279)). Enfin, une différence entre veufs et veuves exige des « considérations très fortes » ([Beeler, Grande Chambre](https://hudoc.echr.coe.int/fre?i=001-220074)).

Le droit de l'Union pèse moins. La directive 79/7 exclut les prestations de survivants des régimes légaux ([EUR-Lex](https://eur-lex.europa.eu/legal-content/FR/TXT/HTML/?uri=CELEX:31979L0007)). Mais les pensions des fonctionnaires sont une « rémunération » ([Griesmar](https://eur-lex.europa.eu/legal-content/FR/TXT/HTML/?uri=CELEX:61999CJ0366)), tout comme la pension de survie d'un régime professionnel ([Ten Oever](https://eur-lex.europa.eu/legal-content/FR/TXT/HTML/?uri=CELEX:61991CJ0109)) : toute baisse de la réversion des fonctionnaires doit frapper également veufs et veuves.

En 2020, le Conseil d'État n'a vu « aucun obstacle d'ordre constitutionnel ou conventionnel » à une entrée en vigueur progressive, les différences de traitement étant « provisoires et inhérentes à la succession des textes ». Il a précisé que le nouveau régime de réversion ne vaudrait que pour les décès postérieurs à la bascule ([avis n° 399528, partie VII, § 130](https://www.conseil-etat.fr/Media/actualites/documents/2020/01-janvier/avis_retraite/vii-399528.pdf)).

La pratique politique française est constante. En 2004, le Premier ministre promet que « les personnes qui disposent actuellement d'une pension de réversion ne seront en rien affectées », et le décret sur les ressources est suspendu en quelques semaines, sous une majorité absolue ([QG n° 1688](https://questions.assemblee-nationale.fr/dyn/12/questions/QANR5L12QG1688.pdf)). En 2018, la ministre assure que « ces pensions subsisteront » ([QG n° 1052](https://questions.assemblee-nationale.fr/dyn/15/questions/QANR5L15QG1052.pdf)). En 2020, le projet de loi n'applique le nouveau régime aux conjoints de retraités qu'à partir de 2037 ([étude d'impact, p. 836-839](https://www.assemblee-nationale.fr/dyn/15/textes/l15b2623_etude-impact.pdf)). Aucun sondage sur la réversion n'a été trouvé.

Le dépôt lui-même note que la coupure n'est pas le traitement qu'il réserve aux autres avantages non contributifs : « La réversion fait exception, et par décision » ([docs/limites/5-bis-cout-agrege.md](../../../docs/limites/5-bis-cout-agrege.md)). La suppression n'est d'ailleurs pas écrite dans le programme ; elle est « déduite » de la règle « aucun avantage non contributif » ([docs/chiffrage_plf.md](../../../proposition/docs/chiffrage_plf.md)).

| Règle pour le stock | Moyenne 2026-2070, pt de PIB : brut → net (recours 100 % / 50 %) | 2026, Md€ | 2040, Md€ | 2070, Md€ | Risque juridique (inférence) |
|---|---|---|---|---|---|
| S1. Coupure le jour de la bascule (proposition) | +0,37 → +0,24 / +0,30 | +43,1 → +27,9 / +35,5 | +20,3 → +13,1 / +16,7 | ≈ 0 | **très élevé** : Béláné Nagy ; aucun précédent étranger |
| S2. Baisse de 20 % par an jusqu'au plancher, totale en 2030 | +0,20 (net par construction) | +6,8 | +13,1 | ≈ 0 | **moyen à élevé** : progressivité et plancher, mais retrait total au-dessus du plancher |
| S3. Gel en euros de 2026 | +0,05 → +0,04 | 0 | +4,4 → +3,5 | ≈ 0 | **faible à moyen** : 2019-795 DC ; gel italien de 1995 |
| S4. Maintien jusqu'à extinction | 0 | 0 | 0 | 0 | **minime** : Runkee et White ; avis du Conseil d'État de 2020 |

Tous les chiffres de ce tableau sont à côté (H1 à H6 et H12).

Ce tableau dit trois choses. La première : **la coupure cumule tout ce qui a fait condamner la Hongrie**. La suppression est intégrale et sans aucune transition. La pension est souvent le seul revenu : 886 000 survivants n'ont qu'elle. Les bénéficiaires, de 80 ans en moyenne, ne peuvent plus s'adapter. Et l'on retrouve le cas de l'arrêt Beeler, une vie organisée autour de la prestation. Sa seule défense plausible serait un plancher de subsistance garanti par ailleurs, la garantie vieillesse, et cette défense n'a jamais été jugée.

La deuxième : **le plancher fait l'essentiel du travail économique**. La baisse progressive (S2) atteint dès 2030 exactement l'économie nette de la coupure à recours plein (23,6 Md€), et sur 2026-2070 ne rapporte à recours plein que 0,03 point de PIB de moins qu'elle. Ce que la coupure rapporte de plus avec le recours de 50 % du modèle, c'est la garantie que les survivants les plus pauvres ne demandent pas. Mais S2, tel qu'il est chiffré, retire en 2030 toute la réversion de qui a une pension propre au-dessus du plancher. Pour eux, c'est une privation totale étalée sur cinq ans. Une baisse partielle et durable, plus sûre en droit, n'a pas été chiffrée.

La troisième : **garder le stock coûte, face à la coupure, 0,24 à 0,30 point de PIB en moyenne, net de garantie**, soit 28 à 36 Md€ en 2026, 13 à 17 Md€ en 2040 et rien en 2070. Le gel en euros, lui, ôte aux survivants 22 % de pouvoir d'achat en 2040 (sur le coefficient de prix du modèle) pour ne rapporter, au mieux, que 3,5 Md€ net (en 2040).

Pour le flux, aucune source lue ne voit d'obstacle de principe à ne plus servir de réversion pour les décès à venir. C'est le droit suédois, letton ou britannique, et le schéma que le Conseil d'État a accepté en 2020. La limite est la brutalité. Prenons une veuve âgée, mariée depuis cinquante ans à un retraité mort le lendemain de la bascule. Lui refuser toute réversion ressemble davantage au cas Valverde Digon, une règle « whose advent had not been foreseeable », qu'à Runkee et White. La Suède et l'Allemagne ont protégé les mariages conclus avant leur réforme, et le projet de 2020 repoussait à 2037 le cas des conjoints de retraités.

D'où la note « moyen » que le tableau général donne au flux. C'est une inférence : protéger les mariages anciens l'abaisserait, au prix d'une part de l'économie que les notes ne chiffrent pas. Une baisse de la réversion frapperait aussi des femmes à 87 % (91,5 % de la masse). Un grief de discrimination indirecte est plaidable ; aucun arrêt lu ne l'a jugé.

## Neuf systèmes complets face au droit actuel

Un système complet associe une règle pour les décès à venir (le flux) et une règle pour les survivants déjà servis (le stock, S1 à S4 ci-dessus). Les règles de flux chiffrées sont les suivantes :

| Règle | Contenu |
|---|---|
| F1 | aucune réversion |
| F2 | la réversion d'aujourd'hui, servie telle quelle |
| F3 | une réversion tarifée dans le coefficient de tous |
| F4 | une rente sur deux têtes, au choix du couple |
| F5 | le partage des droits du mariage |
| F6 | une réversion temporaire au veuvage précoce |
| F9 | le compte d'un actif mort, versé au conjoint |

Flux et stock s'additionnent, puisque le flux est chaque année la réversion du droit actuel moins le stock. Le tableau donne l'économie (+) ou le coût (−) de chaque système face au droit actuel. Il ne porte que sur la ligne de la réversion et sur le surcoût de garantie qu'elle entraîne, et laisse de côté l'effet de la bascule sur les pensions directes.

| Système (flux + stock) | Moyenne 2026-2070, pt de PIB : brut → net (recours 100 % / 50 %) | 2026, Md€ | 2040, Md€ | 2070, Md€ | Qui paie | Risque juridique (inférence) | Origine |
|---|---|---|---|---|---|---|---|
| *Référence : dépense de réversion du droit actuel* | *1,19* | *44,3* | *60,3* | *72,4* | *tous les cotisants, mariés ou non* | — | modèle |
| **A. Proposition actuelle** : F1 + S1 | +1,19 → +0,84 / +1,01 | +44,3 → +28,7 / +36,5 | +60,3 → +41,6 / +51,0 | +72,4 → +55,7 / +64,0 | tous les survivants, à venir et déjà servis ; l'impôt en reprend 15 à 29 % par la garantie | très élevé (stock) ; moyen (flux) | brut : modèle ; net : à côté |
| **B.** F1 + S2 (baisse jusqu'au plancher) | +1,03 → +0,81 / +0,92 | +8,0 → +7,7 / +7,8 | +53,1 → +41,6 / +47,4 | +72,4 → +55,7 / +64,0 | idem ; le stock garde le plancher sans le demander | moyen à élevé ; moyen | à côté |
| **C.** F1 + S3 (gel du stock en euros) | +0,87 → +0,64 / +0,75 | +1,2 → +0,8 / +1,0 | +44,4 → +32,0 / +37,7 | +72,4 → +55,7 / +64,0 | survivants servis (−22 % de pouvoir d'achat en 2040) et à venir ; impôt | faible à moyen ; moyen | à côté |
| **D. Chemin suédois** : F1 + S4 | +0,82 → +0,60 / +0,71 | +1,2 → +0,8 / +1,0 | +40,0 → +28,5 / +34,3 | +72,3 → +55,7 / +64,0 | survivants à venir ; impôt ; cotisants pour le stock jusqu'à extinction | minime ; moyen | à côté |
| **E.** D + F6 (réversion temporaire au veuvage précoce avec enfants, 700 €/mois) | +0,81 → +0,59 / +0,70 | +1,1 → +0,7 / +0,9 | +39,4 → +27,9 / +33,7 | +71,7 → +55,0 / +63,4 | comme D ; F6 par les cotisants, ou l'impôt si prestation familiale | minime ; moyen | à côté |
| **F. Tarif italien** : F3 (réversion à 54 % payée par une décote des pensions nouvelles) + S4 | +1,02 brut ; net non calculé | +2,3 | +57,9 | +72,4 | tous les nouveaux retraités, célibataires compris (−9,3 % pour la génération 1961, −7,8 % pour 1990) | minime ; non étudié | à côté |
| **G.** F4 (rente sur deux têtes au choix du couple) + S4 | +0,82 brut ; net entre celui de D et le brut, non calculé | +1,2 | +40,0 | +72,3 | le couple qui la choisit (−6 à −28 % sur la pension de l'assuré) | minime ; moyen pour qui ne la choisit pas | à côté |
| **H.** F5 (partage des droits acquis pendant le mariage) + S4 | +0,77 brut ; net d'au moins +0,55 à recours plein | +1,1 | +37,7 | +67,5 | le couple ; tous, pour le coût du diviseur unisexe (0,055 point) | minime ; non étudié | à côté |
| **I.** F2 (réversion d'aujourd'hui servie telle quelle, convention `servie`) + S4 | 0 | 0 | 0 | 0 | les cotisants, comme aujourd'hui | nul | modèle |
| *À ajouter à tout système :* F9 (compte d'un actif mort versé au conjoint) | −0,43 en 2026, −0,32 en 2040, −0,24 en 2070, en capital ; moyenne non calculée | −13,2 | −14,6 | −20,2 | les autres cotisants et retraités | sans objet | à côté |

Le modèle de coût ne simule pas de ménages : il lit la masse de réversion dans la projection du COR. Le simulateur sert bien, depuis le 28 septembre 2026, la réversion d'un conjoint déclaré, mais pour un cas type, non pour la population ; l'en-tête de [droits_derives.csv](../../../data/reference/macro/droits_derives.csv), écrit avant, dit encore que le modèle n'a « ni conjoint, ni date de décès, ni ressources du survivant ». Les règles qui dépendent des ressources ou des pensions du couple se chiffrent donc par les travaux publiés. Ces travaux sont faits dans le droit actuel, sur les seules réversions demandées après la réforme : le stock y est maintenu et l'effet est nul la première année. Pour les comparer au tableau précédent, la troisième colonne applique leur pourcentage à la réversion du modèle de l'année publiée. C'est un calcul, pas un chiffrage.

| Règle pour les décès à venir (stock maintenu) | Effet publié face au droit actuel | Sur la réversion du modèle (calcul) | Qui paie | Risque juridique |
|---|---|---|---|---|
| Plafond de ressources du régime général étendu à tous les régimes (COR, HC 5) | −17 % de dépense en 2070 (≈ 6,6 Md€ « aux masses de 2026 ») ; −18 % de bénéficiaires ([COR, mars 2025](https://www.cor-retraites.fr/sites/default/files/2025-03/1.Restitution%20simulations.pdf)) | +12,3 Md€ en 2070 (0,15 point) | survivants au-dessus du plafond, dans la fonction publique, à l'Agirc-Arrco et dans les régimes spéciaux | faible en droit : l'Allemagne admet l'imputation des revenus ([BVerfGE 97, 271](https://www.servat.unibe.ch/dfr/bv097271.html), date de mémoire), l'Italie borne la réduction aux revenus qui la causent ([162/2022](https://www.cortecostituzionale.it/stampa-pdf-pronuncia/2022/162)) ; lourd politiquement (décret de 2004 suspendu) |
| 70 % des retraites du couple, sans condition de ressources (projet de loi de 2020) | −2 Md€ (euros de 2017) en 2050, −5 % des masses ; −310 000 bénéficiaires ([étude d'impact, p. 835-836](https://www.assemblee-nationale.fr/dyn/15/textes/l15b2623_etude-impact.pdf)) | +3,3 Md€ en 2050 (0,06 point) | survivants dont la pension propre pèse lourd dans celle du couple ; réversion moyenne de la génération 1990 portée de 10 100 à 10 600 € | faible : le Conseil d'État l'a jugée régulière en 2020 |
| Deux tiers de la pension du défunt moins un tiers de celle du survivant (COR, EC 1) | −13 % en 2070 (≈ 5 Md€) ; 73 % de perdants dans la génération 2000 ([COR, mars 2025](https://www.cor-retraites.fr/sites/default/files/2025-03/Doc_01_Note%20de%20pr%C3%A9sentation%20g%C3%A9n%C3%A9rale_0.pdf)) | +9,4 Md€ en 2070 (0,11 point) | survivants à pension propre élevée ; gain au premier quintile | non étudié |
| Assurance veuvage plafonnée, ouverte aux concubins (COR, B1) | −50 % de réversion en 2070 ; −3,7 % de toutes les pensions (≈ 15 Md€) une fois relevés les droits familiaux ([COR, mars 2025](https://www.cor-retraites.fr/sites/default/files/2025-03/Doc_01_Note%20de%20pr%C3%A9sentation%20g%C3%A9n%C3%A9rale_0.pdf)) | +36 Md€ de réversion en 2070 (0,43 point), avant redéploiement | 30 % des hommes et 45 % des femmes nés en 2000 perdants ; 34 % des femmes gagnantes | non étudié |

Le calcul à côté pose douze hypothèses, regroupées par usage :

| Hypothèses | Objet | Contenu |
|---|---|---|
| H1 à H4 | le stock | Au 1er janvier 2026, il vaut la masse de 2025 du modèle (44,3 Md€) et suit les prix. Il a le profil par âge et par sexe des veufs de 60 ans ou plus de l'Insee et meurt comme la population générale. La réversion d'un veuf vaut 40 % de celle d'une veuve, hypothèse non sourcée. |
| H5 et H6 | la garantie | Pensions propres des retraitées de l'EIR 2020 × 0,85, les veuves étant plus âgées ; 20,1 % sans pension propre. Réversion log-normale de moyenne 745 € par mois, indépendante de la pension propre. Plancher de 1 050 € pour une personne seule ; 87,6 % de résidents. Pour le flux, pensions et réversions croissent de 0,7 % par an en termes réels, le plancher suit les prix. |
| H7 | F3 et F4 | Rentes calculées à 65 ans, sur les tables de génération par sexe, sans actualisation ; mari plus âgé de 2,6 ans ; parts de mariés à 65 ans de l'Insee. |
| H8 | F5 | Le partage porte sur 75 % de droits acquis pendant le mariage. |
| H9 et H10 | F9 | Compte d'un actif mort : carrière au salaire moyen du modèle, cotisée à 25,74 % ; 55 % des titulaires en couple ; population de moins de 48 ans reconstruite. |
| H11 | F6 | Parts de couples et d'enfants posées à la main ; 700 € par mois. |
| H12 | S2 et S3 | S2 retire 20 % de la réversion du stock par an, jusqu'à 100 % en 2030, sans faire passer un résident sous le plancher. S3 la gèle en euros de 2026. |

### Le budget : la garantie reprend un quart à un tiers de l'économie

Pour les finances publiques — les régimes, et l'État qui paie la garantie —, trois résultats dominent.

**D'abord, la garantie vieillesse reprend une part de toute économie faite sur des survivants modestes.** Le modèle la chiffre (800 € par mois, plus 250 € d'allocation d'isolement, recours de 50 % ; [config.py](../../../src/retraite_notionnelle/config.py)) mais ne la retranche pas des économies des scénarios : il l'affiche pour mémoire ([cout.py, l. 335-341](../../../src/retraite_notionnelle/cout.py)). Calculée à côté, la part de la réversion coupée que la garantie reverse vaut 0,405 pour le stock. Pour le flux, elle descend de 0,364 en 2026 à 0,263 en 2070. Il faut la multiplier par les 87,6 % de résidents et par le recours. À recours plein, **l'impôt reprend ainsi 23 à 41 % de l'économie brute selon l'année et l'hypothèse**, et l'expérience suédoise va dans le même sens.

**Ensuite, la règle du stock décide de l'économie jusqu'en 2035, celle du flux ensuite.** En 2026, la proposition économise 44,3 Md€ bruts, le chemin suédois 1,2. En 2070, les deux économisent 72 Md€ bruts. Garder le stock ne coûte donc rien à terme : 0,24 à 0,30 point en moyenne sur la période, soit environ 30 % de l'économie nette de la proposition.

**Enfin, les options qui ajoutent une dépense coûtent peu, sauf une.** Le partage des droits coûte 0,055 point, le surcoût du diviseur unisexe. La réversion temporaire au veuvage précoce coûte 0,011 point, moins de 1 Md€ par an. Seul le versement au conjoint du compte d'un actif mort, 13 à 20 Md€ de capital par an, dépasse 0,2 point.

Le tarif italien se lit à part. Face au droit actuel, il affiche la plus forte économie après la proposition, 1,02 point brut, mais pour une raison comptable. La décote frappe toutes les pensions nouvelles dès la bascule, alors que les réversions qu'elle finance ne viennent que des décennies plus tard : elles font 1,7 % des recettes la première année, 20 % la dixième, 95 % la trente-cinquième. L'excédent de transition, 424 Md€ courants cumulés sur 2026-2070, est donc une dette envers les cohortes décotées, pas une économie. En régime de croisière, le tarif italien rapporte autant que l'absence de réversion : il économise la réversion du droit actuel, sans priver de réversion les survivants des cohortes décotées. Mais les survivants des retraités d'avant la bascule n'y ont rien, et son économie nette n'a pas été calculée.

Les règles publiées rapportent bien moins, et plus tard. Généraliser le plafond de ressources du régime général ne réduit la dépense que de 17 % en 2070, et la règle des 70 % de 2020 de 5 % en 2050. Seule l'assurance veuvage du COR la divise par deux, en redéployant une part vers les droits familiaux. Un taux unique de 50 % ne gagnerait que 8 %, de l'ordre de 0,1 point de PIB en 2070 ([COR, janvier 2019](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-4406.pdf)), et supprimer la condition de ressources coûterait 30 % de plus ([COR, mars 2025](https://www.cor-retraites.fr/sites/default/files/2025-03/1.Restitution%20simulations.pdf)).

Une borne haute situe le plafond généralisé. En 2024, les régimes alignés, déjà sous condition de ressources, ne versent que 14,5 des 38,3 Md€. Les 23,8 Md€ restants sont servis sans condition, et un plafond n'en atteindrait qu'une fraction ([droits_derives.csv](../../../data/reference/macro/droits_derives.csv)).

### La répartition : qui porte la réversion

La question de répartition est distincte, et c'est elle que tranche la doctrine.

**Aujourd'hui, ce sont les autres cotisants qui paient** : « le financement des droits dérivés repose entièrement sur les régimes » ([COR, novembre 2025](https://www.vie-publique.fr/files/rapport/pdf/301012.pdf)). Le COR y voyait en 2019 des « transferts des cotisants non mariés vers des bénéficiaires mariés », « en contradiction avec le principe « un euro cotisé donne les mêmes droits » », et suggérait de faire financer cette solidarité par l'impôt ([COR, janvier 2019, doc. 11](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-4409.pdf)). Les hommes qui ouvrent un droit à réversion ont d'ailleurs des pensions plus élevées que la moyenne ([COR, octobre 2025](https://www.cor-retraites.fr/sites/default/files/2026-01/Doc_14_R%C3%A9version_effectivit%C3%A9%20et%20implications_P.%20Aubert_C.%20Bonnet.pdf)).

Chaque système déplace cette charge.

**Sans réversion (F1, S1 à S3), c'est le survivant qui paie** — à 87 % une femme —, avec l'impôt, qui en reprend un quart à un tiers par la garantie. L'écart de pension entre femmes et hommes, que la réversion réduit d'un tiers, se rouvre : en Suède, sans pension de veuve, il aurait été plus large de 770 couronnes par mois, sur un écart de 2 135 ([Pensionsmyndigheten, 2017](https://www.pensionsmyndigheten.se/content/dam/pensionsmyndigheten/blanketter---broschyrer---faktablad/publikationer/svar-p%C3%A5-regeringsuppdrag/2017/%C3%84nkepensionens%20utfasning.pdf)). Avec le recours de 50 % du modèle, une part de l'économie n'est que la garantie que les plus pauvres ne demandent pas.

**Avec le tarif italien (F3), ce sont tous les nouveaux retraités, célibataires compris**, qui paient 8 à 10 % de leur pension. C'est l'opposé de « le mariage est un choix », puisque le célibataire paie la réversion des mariés.

**Avec la rente sur deux têtes (F4) ou le partage (F5), c'est le couple.** L'assuré qui couvre son conjoint perd 6 à 28 % de sa pension selon le taux et l'écart d'âge (à côté, H7). Le partage transfère en moyenne 258 € par mois (euros de 2020) du conjoint aux droits les plus forts vers l'autre ; seul le surcoût du diviseur unisexe, dû à la plus longue vie de l'épouse, est mutualisé.

**Avec la réversion temporaire (F6) ou le compte de l'actif mort versé au conjoint (F9), ce sont les autres cotisants qui paient l'accident**, comme le veut la doctrine.

Deux mises en garde. Une rente payée par le couple n'est pas neutre si elle est facultative. L'Allemagne n'a aucun décompte des couples qui partagent leurs droits, et les États-Unis ont dû faire de la rente sur deux têtes le défaut, dont on ne sort qu'avec la signature du conjoint. L'antisélection — le couple choisit la rente quand le conjoint est en meilleure santé — n'est pas mesurée.

Le diviseur unisexe du dépôt a aussi une conséquence que la proposition n'a pas pesée. En Italie, les diviseurs masculin et féminin sont presque égaux (19,031 et 19,067 années), parce que la réversion qu'un homme laisse compense la plus longue vie d'une femme. Avec la réversion dedans, un coefficient unisexe est presque neutre entre les sexes ; sans elle, il ne l'est plus ([note technique italienne](https://www.lavoro.gov.it/temi-e-priorita-previdenza/focus/nota-tecnica-decreto-ct-2025)). Ce que le diviseur unisexe redistribue alors aux femmes n'a pas été mesuré.

### Ce que les notes tiennent pour fragile

Le chiffre le plus fragile est le surcoût de garantie. Il dépend de la distribution jointe de la pension propre et de la réversion des survivants, que personne ne publie, et du recours, que le modèle fixe à 50 %. Si toutes les réversions étaient égales, la part reprise sur le stock passerait de 0,405 à 0,469.

Le partage entre stock et flux a trois faiblesses. Il repose sur le profil des veufs de l'Insee, faute de la pyramide des bénéficiaires, lue dans le panorama de la DREES mais non portée au dépôt. Il pose sans source qu'un veuf touche 40 % de la réversion d'une veuve. Et il ignore la surmortalité du veuvage. La réversion du droit actuel, elle, mêle deux millésimes du COR.

Chaque option a aussi sa limite propre. Le tarif italien omet les abattements sous condition de ressources que contient le repère de 7,7 %. La rente sur deux têtes ne mesure pas l'antisélection. La réversion temporaire repose sur des parts de couples et d'enfants posées à la main. Le compte moyen d'un actif mort, 293 600 € à 55 ans, surestime sans doute celui des bas salaires et des chômeurs, qui meurent plus tôt.

Enfin, les chiffrages du COR sont faits à comportements d'activité et parcours conjugaux inchangés, et leurs « Md€ aux masses de 2026 » convertissent un effet de 2070 : ce n'est pas un gain budgétaire immédiat ([COR, mars 2025](https://www.cor-retraites.fr/sites/default/files/2025-03/Doc_01_Note%20de%20pr%C3%A9sentation%20g%C3%A9n%C3%A9rale_0.pdf)).

## Mort avant sa retraite : sans décote aujourd'hui, rien dans la proposition

**Oui, le droit en vigueur sert une réversion quand l'assuré meurt avant sa retraite, dans tous les régimes examinés. Mais il ne la calcule pas comme un départ anticipé.** Partout, la base est la pension « dont il eût bénéficié » ou « qu'il aurait pu obtenir au jour de son décès », sur ses seuls droits acquis et **sans décote** ([L. 353-1 CSS](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000047453693)).

Au régime général, cette pension est calculée « au titre de l'inaptitude au travail » ([R. 353-6](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000024113077)). Elle prend donc le taux plein de 50 %, « quel que soit l'âge de l'assuré au moment du décès », sur la durée arrêtée au trimestre qui précède le décès, et le survivant en touche 54 % ([Cnav, exposé « Retraite de l'assuré décédé »](https://legislation.lassuranceretraite.fr/#/expose?file_leaf_ref=retraite_reversion_montant_retraite_assure_decede_ex.aspx)). Dans la fonction publique, à la CNRACL, à la SNCF, à la RATP et aux IEG, « le coefficient de minoration n'est pas applicable » ([L. 14 du code des pensions](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000048844775) ; [CNRACL, art. 20](https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000054590030)). L'Agirc-Arrco et l'Ircantec reversent les points acquis sans coefficient d'anticipation ([guide Agirc-Arrco, 2024](https://carcept-prev.fr/sites/carcept/files/media/documents/2025/02/la-pension-de-reversion_septembre-2024.pdf) ; [Ircantec, art. 20](https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000049864855)).

Aucun régime ne projette la carrière jusqu'à l'âge de départ, sauf trois exceptions : les points gratuits de la complémentaire des exploitants agricoles, les « victimes du devoir » de la fonction publique et la pension du veuf invalide ([L. 732-62 CRPM](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000051289545) ; [L. 50](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000033814300) ; [R. 342-1 CSS](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006749333)). Le défunt jeune laisse donc une pension **au taux plein, mais courte** : plus que s'il était parti avec une décote, moins que s'il avait fini sa carrière. La réversion de base est relevée par un minimum de 3 983,29 € par an au 1er janvier 2025, entier dès 60 trimestres du défunt ([D. 353-1](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000053356066)). Le droit traite ainsi mieux le défunt qui n'avait pas liquidé que celui qui était parti avec une décote, dont la caisse reverse la pension décotée.

Les conditions pèsent sur le survivant, et elles laissent un trou. Au régime général et à l'Agirc-Arrco, il faut 55 ans ([D. 353-3](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000020090020)), sauf, à l'Agirc-Arrco, avec deux enfants à charge ou une invalidité. La fonction publique, le RAFP et les régimes spéciaux servent dès le décès, sans condition d'âge.

Le survivant de moins de 55 ans d'un salarié du privé n'a donc pas de réversion de base. Il a le **capital décès, 4 009 € quel que soit le salaire** ([Service-Public, F3005](https://www.service-public.gouv.fr/particuliers/vosdroits/F3005)), et l'**allocation de veuvage, 713,17 € par mois en 2025, pendant deux ans au plus et sous condition de ressources** ([COR, novembre 2025](https://www.vie-publique.fr/files/rapport/pdf/301012.pdf) ; [L. 356-1](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000023034909)). Cette allocation ne comptait plus que 4 700 allocataires fin 2020, selon un extrait de la DREES dont le document n'a pas été ouvert. S'y ajoutent, selon les cas, la rente d'ayant droit d'un accident du travail, 40 % du salaire ([R. 434-10](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000030730333)), la prévoyance obligatoire des cadres et, dans la fonction publique, un capital d'un an de rémunération ([Service-Public, F1544](https://www.service-public.gouv.fr/particuliers/vosdroits/F1544)).

Le COR propose de traiter ce veuvage précoce hors de la retraite, par la politique familiale ou la prévoyance ([COR, novembre 2025, p. 222-223](https://www.vie-publique.fr/files/rapport/pdf/301012.pdf)). Le HCFEA souhaitait en 2020 améliorer par la prévoyance le sort des veufs de moins de 55 ans ([HCFEA](https://hcfea.gouv.fr/sites/hcfea/files/files-spip/pdf/avis_pensions_de_reversion_20.04-2.pdf)).

Le scénario 1 du dépôt sait déjà traiter ce cas, depuis le 9 octobre 2026. Un décès déclaré avant le départ y liquide la pension que l'assuré « eût obtenue », sur la carrière arrêtée au trimestre du décès, sans décote ni coefficient, aux montants de l'année du décès ([reversion.py, l. 143-157](../../../src/retraite_notionnelle/droit/reversion.py)). L'exemple de la note d'étape mesure l'écart avec un départ anticipé ([note d'étape 138-4](../../../docs/feuille_de_route/138/2026-10-09-etape-4-assure-mort-avant-son-depart.md)). Une mère de trois enfants, morte à 54 ans en mai 2024 avec 157 trimestres sur 172, laisse **18 106,67 € de pension du régime général au taux plein, contre 14 711,67 € décotés** pour la même carrière d'une vivante. Son veuf reçoit à 55 ans 10 755,36 € du régime général et 3 938,37 € de l'Agirc-Arrco. Un fonctionnaire mort au même âge laisse 20 899,63 € au lieu de 15 674,72 € décotés, et sa veuve en touche la moitié dès le mois suivant.

Le modèle ne porte en revanche ni l'allocation de veuvage, ni le capital décès, ni la pension du veuf invalide, ni les régimes sans fiche (exploitants, libéraux, RATP). Une comparaison limitée aux retraites sous-estime donc ce que le droit actuel donne au survivant d'un actif ([docs/limites/3-systeme-actuel.md](../../../docs/limites/3-systeme-actuel.md)).

Dans la proposition, **le compte notionnel d'un assuré mort avant de liquider est perdu pour lui et reste au système**. Il n'est ni transmis, ni redistribué à sa génération, ni compté dans le diviseur, où la survie ne court qu'à partir de la liquidation ([docs/methodologie.md, l. 451-462](../../../docs/methodologie.md)). Le site le dit, « vos cotisations restent au système », seul le pilier capitalisé du scénario 6 revenant aux héritiers ([pages.js](../../../moteur/js/pages.js)). Ce capital éteint pèse **24,1 Md€ en 2026 (0,79 point de PIB)**, 26,5 Md€ en 2040 et 36,8 en 2070 (à côté, H9 et H10, sur 88 300 décès à 20-64 ans en 2026).

Les systèmes étrangers en font trois usages. **La Suède** le redistribue à la classe d'âge du défunt en gains d'héritage, et protège le conjoint par l'omställningspension, calculée sur un compte complété d'une « pension future supposée » quand le défunt avait moins de 66 ans ([Pensionsmyndigheten, 2025](https://pensionsmyndigheten.se/content/dam/pensionsmyndigheten/blanketter---broschyrer---faktablad/broschyrer-och-faktablad/broschyrer/Till-efterlevande-25-01-webb.pdf) ; [Orange rapport 2025](https://www.pensionsmyndigheten.se/statistik/publikationer/orange-rapport-2025/a-berakningsfaktorer.html)).

**L'Italie** convertit le compte du défunt en pension indirecte, avec le coefficient de 57 ans s'il meurt plus jeune (4,204 %, contre 5,250 % à 65 ans), et en sert 60 % au conjoint. Il faut que le défunt ait cotisé quinze ans, ou cinq ans dont trois dans les cinq dernières années ([loi 335/1995, art. 1, al. 14](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:1995-08-08;335~art1) ; [Corte costituzionale, 23/2017](https://www.cortecostituzionale.it/stampa-pdf-pronuncia/2017/23) ; [INPS, circulaire 185/2015](https://servizi2.inps.it/CircolariZIP/Circolare%20numero%20185%20del%2018-11-2015.pdf)).

**L'Allemagne** fait exactement ce que décrit le propriétaire. Elle projette la carrière du défunt jusqu'à 66 ans et 3 mois pour un décès en 2026, puis abat la pension de 0,3 % par mois de décès avant 65 ans, **10,8 % au plus** ([§ 253a](https://www.gesetze-im-internet.de/sgb_6/__253a.html) ; [§ 77 SGB VI](https://www.gesetze-im-internet.de/sgb_6/__77.html)).

Dans un compte notionnel, « les droits qu'il aurait pu avoir en partant de manière anticipée » ont une traduction directe : **le compte du défunt au jour du décès, converti par le diviseur de son âge**. Il n'y a pas de décote à appliquer, puisqu'un compte notionnel n'en a pas : à un âge jeune, le diviseur plus long donne à lui seul une rente plus faible, ce que l'Italie corrige par un âge plancher de 57 ans.

Deux formules couvrent l'accident. La première verse ce compte au conjoint survivant (F9). Elle coûterait **13,2 Md€ de capital en 2026 (0,43 point), 14,6 en 2040 (0,32) et 20,2 en 2070 (0,24)**, pour les 55 % de décès d'actifs en couple. La dépense de pensions n'apparaît qu'au départ du conjoint, puis rejoint en régime de croisière, à peu près, le capital transféré chaque année. Ce sont les autres cotisants et retraités qui paient, puisque ce capital cesse de financer le système.

La seconde est une réversion temporaire au seul veuvage précoce avec enfants (F6), à la suédoise. Elle coûte bien moins : **0,6 à 0,9 Md€ par an** en régime de croisière, pour 11 800 nouveaux survivants par an (à côté, H11, sur des parts posées à la main).

Les notes ne chiffrent ni la projection à l'allemande, qui créditerait des droits jamais cotisés, ni la pension indirecte à l'italienne. Au regard de la doctrine, le décès d'un actif est l'accident par excellence. C'est le premier que la proposition ne couvre pas, et le seul dont la couverture dépasse 0,2 point de PIB.

## Conclusion

La réversion n'est pas un seul objet, et la doctrine du parti le montre mieux que la proposition. Elle mêle une assurance contre la mort d'un conjoint actif — un accident, rare, que le droit actuel couvre mal avant 55 ans et que la proposition ne couvre plus du tout — et une rente viagère de veuve âgée, qui suit le choix du mariage et fait presque toute la dépense.

Un système fidèle à la doctrine les sépare. Rien de public pour le choix, mais une rente sur deux têtes payée par le couple, servie par défaut et à laquelle on ne renonce qu'avec la signature du conjoint, comme aux États-Unis, ou un partage des droits du mariage. Une couverture publique de l'accident, par une réversion temporaire au veuvage précoce ou par le versement au conjoint du compte de l'actif mort. Le stock gardé jusqu'à extinction. Avant le compte des actifs morts, ce système garde au moins 0,59 à 0,71 point d'économie nette en moyenne, environ 70 % de celle de la proposition. Il écarte le risque juridique que les notes jugent le plus élevé et couvre l'accident que la doctrine charge les cotisants d'assurer.

Deux leçons dépassent ce choix. La garantie vieillesse est la charnière du dossier. Elle fixe l'économie réelle, et elle est la seule défense juridique d'une baisse du stock. Au recours de 50 % que retient le modèle, une part de l'économie affichée n'est que la pauvreté de ceux qui ne la demandent pas : une garantie servie d'office rendrait le chiffre honnête et la mesure défendable.

L'autre leçon : le chiffrage propre reste à faire, et il demande peu de choses que le dépôt n'ait déjà à portée. Il faut la distribution jointe de la pension propre et de la réversion (EIR) et la pyramide des bénéficiaires que la DREES publie déjà. Il faut une population de couples pour le plafond de ressources et la règle des 70 %. Il faut enfin les données de la Cnav et de l'Agirc-Arrco sur les décès d'actifs, que personne ne publie.

## Ce que le propriétaire a tranché

Le 7 novembre 2026, à la lecture de ce rapport : « on garde les réversions
déjà servies jusqu'à extinction », et « pour la suite, on prend le G », la
rente sur deux têtes au choix du couple. Ce sont les décisions 16 et 17 de
`docs/feuille_de_route_programme.md` ; ce qui reste ouvert est sous son
chantier 3.

Le même jour, ses modalités (décisions 18 à 21) : « Par défaut avec
renonciation que les deux conjoints doivent signer » ; un taux de « 50% » ;
la garantie vieillesse servie « D'office » ; la rente ouverte à « Tous les
couples qui le demandent tant que c'est payé ». À la question du décès d'un
actif, le propriétaire demande d'abord ce que fait le système actuel.

Puis (décisions 22 à 24) : pour le décès d'un actif, l'option « (a) », la
traduction du système actuel — son compte converti en pension au jour du
décès, la moitié au conjoint ; au divorce après le départ, la rente acquise
à l'ex-conjoint, « oui mais il faut trouver un mécanisme pour lutter contre
les freeriders » ; le défaut « Seulement pour les mariés, les autres peuvent
demander mais ne l'obtiennent pas par défaut ».

Enfin (décisions 25 et 26) : la part du conjoint d'un actif mort « Tout de
suite avec des enfants à charge. 55 ans me paraît tôt » ; et contre les
abus, « quelque chose de simple et prouvable mathématiquement plutôt que des
conditions arbitraires ». La session en tire une piste, à valider, sous le
chantier 3 de la feuille de route du programme : les droits suivent
l'argent, au prix juste.

La piste validée (« oui, je valide », décision 27), le propriétaire en fixe
le périmètre (décision 28) : « On applique ces règles uniquement au scénario
6 » ; « les scénarios où l'on montre ce que l'on a cotisé ne montre que les
parts contributives ». Il demande d'ouvrir la session du modèle qui les
portera au scénario 6.
