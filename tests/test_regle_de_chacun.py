"""Le droit de chacun, et non celui de la génération de l'année (action 121).

« Mon site doit représenter toutes les personnes encore vivantes » : pour
toute génération de 1920 à 2005, chaque statut et chaque régime qu'il route,
le modèle trouve une règle DATÉE — une période de la fiche — à toute année où
l'assuré peut partir, de cinquante à soixante-dix ans, et cette règle est la
SIENNE : l'âge d'ouverture et la durée requise qu'elle lui oppose ne
dépendent pas de l'année où il part, une fois cet âge atteint. Une fiche qui
écrivait, pour chaque année, l'âge de la génération qui l'atteint cette
année-là donnait à chacun la règle d'une autre génération ; une table qui
commençait en 2004 rendait au fonctionnaire parti plus tard la durée de sa
génération, au lieu de celle de l'année où son droit s'était ouvert.

Le droit lui-même compte parfois à l'année d'effet de la pension : la règle
d'une génération y change avec l'année où elle part. Ces régimes se déclarent
un à un, texte en main, avec les années où la règle bascule
(``A_L_ANNEE_D_EFFET``). Ceux dont la variation n'a pas encore été confrontée
à leur texte se déclarent aussi, comme tels (``A_RELIRE``) : c'est la suite de
l'action 121 ; ceux dont le texte a été cherché sans être trouvé se déclarent
présumés (``PRESUMES``), avec ce qu'on a cherché. Une bascule hors des années
déclarées échoue, et une déclaration qui ne sert plus se retire.

Le balayage construit une carrière par statut et par génération, partie à
soixante-dix ans, puis la décline à chaque âge de départ : l'âge d'ouverture
et la durée requise ne dépendent pas des lignes au-delà du départ. Une seule
en dépend, dont la carrière se bâtit à chaque départ (``SERVICES_APRES_L_AGE``).
"""

from __future__ import annotations

from collections import defaultdict

import pytest

from facade import Simulateur
from retraite_notionnelle import pont

#: De la plus ancienne génération vivante à la plus jeune en âge de travailler.
GENERATIONS = range(1920, 2006)
#: Les âges de départ balayés, en années pleines.
AGES_DE_DEPART = range(50, 71)
#: Le statut dont les services s'achèvent après l'âge qu'ils ouvrent, trente,
#: puis trente-deux ans pour l'égoutier. La durée requise est celle du mois où
#: ils sont faits (fiche ``services_des_emplois_classes``), et la carrière
#: portée à un départ garde entière l'année de ce départ, qui les achèverait
#: trop tôt.
SERVICES_APRES_L_AGE = {"fonctionnaire_territorial_hospitalier_super_actif"}

#: (régime, paramètre) : premières et dernières années de départ où la règle
#: d'une génération peut basculer, et le texte qui le veut ; plusieurs plages
#: quand le texte en veut plusieurs.
A_L_ANNEE_D_EFFET = {
    ("cafat_nouvelle_caledonie", "age"): ((2009, 2014, (
        "délibération n° 458 du 8 janvier 2009, article 4, rédaction de 2009 (JONC "
        "n° 8281) : l'anticipation de vingt trimestres en 2009, deux de moins chaque "
        "1er juillet jusqu'à dix en 2013, vingt jusqu'au 30 juin 2013 pour qui avait "
        "35 ans au 1er janvier 2009")), (2023, 2075, (
        "délibération n° 458 du 8 janvier 2009, articles 1er à 4, rédaction de la "
        "délibération n° 59/CP du 24 février 2022 : « 60 ans et six mois à compter "
        "du 1er janvier 2023 », six mois de plus chaque 1er janvier jusqu'à 62 ans "
        "en 2026 (Juridoc, lu le 13 octobre 2026) ; article 4 : douze à dix-huit "
        "trimestres d'anticipation avec 39 ans d'assurance, atteints plus tard par "
        "qui part plus tard"))),
    ("cafat_nouvelle_caledonie", "duree"): (2023, 2026, (
        "même délibération : la durée qui évite l'abattement, 35 ans et 6 mois en "
        "2023, six mois de plus par an jusqu'à 37 ans")),
    ("gerants_debits_tabac", "age"): (2005, 2005, (
        "arrêté du 13 novembre 1963, article 11, rédaction de 1987, « dès soixante "
        "ans révolus » ; le modèle ne l'écrit qu'aux dates d'effet depuis le 1er "
        "janvier 2005, l'étape du moteur ne touchant qu'à la période depuis 2005 "
        "(fiche ravgdt_age_et_reduction)")),
    ("cps_polynesie", "age"): (
        (1987, 1987, "délibération n° 87-11 AT du 29 janvier 1987, art. 5 : la "
         "pension s'ouvre à 60 ans, à 50 avec quinze ans, au lieu de 55 ans "
         "(délibération n° 67-110, art. 2), pour les pensions qui entrent en "
         "jouissance depuis le 1er janvier 1987 (LexPol, lu le 24 novembre 2026)"),
        (2012, 2019, "loi du pays n° 2012-22, art. LP 1er à LP 3 et LP 6 : le "
         "départ anticipé à 52 ans pour les pensions entrées en jouissance après "
         "le 16 novembre 2012, un semestre de plus chaque année jusqu'à 55 ans ; "
         "loi du pays n° 2019-6 : l'âge légal et l'âge suffisant de 65 ans le "
         "1er juillet 2019 (LexPol, lu le 24 novembre 2026)"),
        (2020, 2026, "loi du pays n° 2019-6 ; arrêté n° 993 CM, art. 36 : l'âge "
         "légal suit l'année du départ, 60 ans et 6 mois en 2020 jusqu'à 62 ans "
         "en 2023 ; qui pouvait partir par anticipation avant le 1er juillet "
         "2019 et ne le peut plus après (nés de 1962 à 1964) n'atteint l'âge "
         "légal qu'en 2024, 2025 ou 2026, où la bascule se lit (LexPol, lu le "
         "24 novembre 2026)")),
    ("cps_polynesie", "duree"): (
        (1987, 1987, "délibération n° 87-11 AT : 70 % pour 35 années, au lieu "
         "de 1,7 % par année de la délibération n° 67-110"),
        (2020, 2026, "arrêté n° 993 CM, art. 36 : la durée d'assurance "
         "suffisante, 429 mois en 2020 jusqu'à 456 mois en 2023 ; lue en 2024 "
         "à 2026 au premier départ permis des nés de 1962 à 1964")),
    ("cps_polynesie_tranche_b", "age"): (
        (2012, 2019, "délibération n° 95-180 AT, art. 2 : la tranche B par "
         "anticipation « avec la pension de base », dont l'âge monte de 52 à 55 "
         "ans (loi du pays n° 2012-22) ; l'âge légal le 1er juillet 2019"),
        (2020, 2026, "délibération n° 95-180 AT, rédaction de la loi du pays "
         "n° 2019-6, art. LP 2 et LP 2-2, et arrêté n° 993 CM, art. 18 : les âges, "
         "lus jusqu'en 2026 comme pour elle")),
    ("cps_polynesie_tranche_b", "duree"): (2020, 2026, (
        "délibération n° 95-180 AT, art. LP 2-2, et arrêté n° 993 CM, art. 18 : la durée suffisante, qui "
        "fait l'abattement")),
    ("crpcen", "duree"): (1977, 1977, (
        "décret n° 77-44, article 4, II, au § 2 de l'article 22 du décret n° 51-721 : "
        "des cinquantièmes jusqu'à 75 % à compter du 1er février 1977, au lieu des "
        "soixantièmes jusqu'à 70 % du décret n° 70-654 ; la bascule se lit en 1977, "
        "entre cinquante-six et cinquante-sept ans pour les nés de 1920, entre "
        "cinquante-cinq et cinquante-six pour ceux de 1921")),
    ("cultes_alsace_moselle", "age"): (2001, 2002, (
        "arrêté du 29 mai 2001, à l'article 7 du règlement du 19 mars 1910, « 65 » "
        "remplacé par « 60 » à compter du 25 juin 2001 (fiche "
        "cultes_alsace_moselle_pension, version arrete_2001) : l'âge qui présume "
        "l'incapacité est celui de la date d'effet, pour toute génération")),
    ("fonctionnaires_pacifique", "age"): (2025, 2028, (
        "code des pensions de retraites des fonctionnaires de Nouvelle-Calédonie, "
        "Lp. 221-1, loi du pays n° 2024-10 : la condition d'âge s'apprécie « à la "
        "date d'admission à la retraite », 60 ans et 6 mois en 2025 jusqu'à "
        "62 ans en 2028")),
    ("cssm_mayotte", "age"): (2003, 2012, (
        "décret n° 2003-589, article 2 : 55 ans pour les pensions prenant effet "
        "en 2003, 2004 et 2005, un an de plus par an jusqu'à 60 ans en 2010 ; la "
        "génération depuis le décret n° 2012-1168")),
    ("cssm_mayotte", "duree"): (2003, 2018, (
        "décret n° 2003-589, article 9 : 64 trimestres pour les pensions prenant "
        "effet en 2003, quatre de plus chaque année jusqu'en 2017 ; la génération "
        "depuis 2018 (décret n° 2016-1246)")),
    ("cps_saint_pierre_et_miquelon", "duree"): ((1987, 1998, (
        "décret n° 89-110, article 9 : la durée se lit à la date d'entrée en "
        "jouissance, 108 trimestres en 1987, puis 110 et quatre de plus par année "
        "civile jusqu'à 150")), (2017, 2017, (
        "ordonnance n° 2015-896, art. 4, 3° : la durée à la génération vaut pour "
        "les pensions prenant effet à compter du 1er juillet 2016, et le décret "
        "n° 89-110 sert encore, à 150 trimestres, celles de janvier à juin : le "
        "départ de février 2016 garde l'ancienne durée, celui de février 2017 "
        "prend celle de sa génération"))),
    ("crpnpac", "duree"): (2012, 2012, (
        "R. 426-11 du code de l'aviation civile, rédaction du décret "
        "n° 2011-1500 : trente annuités pour le taux plein des pensions prenant "
        "effet à compter du 1er janvier 2012, et non plus vingt-cinq")),
    ("crpnpac_tranche_2", "duree"): (2012, 2012, "la même caisse, la même règle"),
    ("crpnpac", "age"): ((1985, 1985, (
        "R. 426-15-1 du code de l'aviation civile, rédaction du 1er juillet 1984 "
        "(LEGIARTI000006845221) : l'entrée en jouissance « prend effet "
        "immédiatement lorsque la cessation d'activité est postérieure à l'âge de "
        "quarante-cinq ans accomplis, pour l'affilié qui compte vingt-cinq "
        "annuités » ; le départ de février 1984 garde les cinquante ans d'avant")),
        (1996, 1996, (
            "R. 426-15-1, rédaction du 1er juillet 1995 (LEGIARTI000006845222) : "
            "l'anticipation suit désormais la valeur N du fonds, que le modèle ne "
            "lit pas (fiche crpn_ouverture_du_droit, version valeur_n_de_1995) : "
            "le départ de février 1996 retrouve les cinquante ans"))),
    ("crpnpac_tranche_2", "age"): ((1985, 1985, "la même caisse, la même règle"),
                                   (1996, 1996, "la même caisse, la même règle")),
    ("opera_de_paris", "age"): (2002, 2002, (
        "décret n° 68-382, article 6, rédaction du décret n° 2002-347 du "
        "12 mars 2002 (LEGIARTI000006765539) : quarante ans pour tout le ballet "
        "dès le 14 mars 2002, quarante-cinq avant pour les hommes, sans "
        "disposition transitoire sur l'âge d'ouverture (lu le 14 octobre 2026)")),
    ("banque_de_france", "age"): (2007, 2012, (
        "règlement annexé au décret n° 2007-262, article 26 "
        "(LEGIARTI000006778516) : soixante ans pour les pensions qu'il régit, « à "
        "compter du 1er avril 2007 » (article 1er du décret, "
        "JORFARTI000001483411), jour depuis lequel la fiche le fait liquider ; "
        "avant, les cinquante-cinq ans de l'ancien régime, non relus. Puis la table de "
        "l'article 72, par génération (lu le 14 octobre 2026). Les nés de 1949 "
        "à 1952, qui partaient à cinquante-cinq ans, ne peuvent plus partir "
        "avant soixante : leur premier départ sous le règlement tombe de 2009 "
        "à 2012")),
    ("banque_de_france", "duree"): (2008, 2012, (
        "même règlement, article 69 : la durée lue à la date où l'agent est "
        "susceptible de liquider, 150 trimestres jusqu'en mars 2007 ; avant le "
        "1er avril 2007, celle de l'ancien régime ; de 2009 à 2012, la même "
        "bascule, au premier départ que le règlement ouvre aux nés de 1949 à "
        "1952")),
    ("msa_non_salaries", "age"): (1986, 1990, (
        "ancien code rural, article 1120-1, version du 8 janvier 1986 "
        "(LEGIARTI000006581005), qu'écrit la loi n° 86-19 : l'âge minimum « à "
        "soixante-quatre ans à compter du 1er janvier 1986 », un an de moins chaque "
        "1er janvier jusqu'à soixante ans le 1er janvier 1990 (action 175, écart "
        "lourd n° 3 des circulaires, lu le 16 novembre 2026)")),
    ("cci_paris", "age"): (1999, 1999, (
        "modifications du 21 juin 1999 au règlement (JORFTEXT000000398294), titre B, "
        "article 2 : pour une pension prenant effet depuis le 1er novembre 1999, « le "
        "départ dès 60 ans est possible » à qui n'a pas le taux plein du régime "
        "général, avec un abattement ; l'agent du titre B parti avant attendait "
        "soixante-cinq ans (action 191, lu le 4 décembre 2026)")),
    ("cci_paris", "duree"): (1998, 1998, (
        "règlement annexé à l'arrêté de 1997 (JORFTEXT000000752576), titre A, "
        "article 5 : « A compter du 1er janvier 1998 » la pension est le produit "
        "des annuités de référence par le rendement de chacune ; chaque annuité "
        "pèse le taux de son année, et la durée de l'année du départ ne décide "
        "plus de rien (action 191, lu le 4 décembre 2026)")),
    ("cnbf", "age"): (2004, 2004, (
        "loi n° 2003-775, article 97, II (JORFARTI000002429604) : L. 723-10-1, "
        "l'âge de L. 351-1 et la durée du taux plein, « entrent en vigueur le "
        "1er janvier 2004 »")),
    ("cnbf_complementaire", "age"): (2004, 2004, (
        "règlement annexé au décret n° 79-316, article 11 (LEGIARTI000006772063) : "
        "« les conditions d'âge prévues par la réglementation du régime de base », "
        "soixante-cinq ans jusqu'à la bascule de la CNBF en 2004, ci-dessus "
        "(action 193, lu le 28 décembre 2026)")),
    ("regime_general", "duree"): (2003, 2003, (
        "R. 351-45, rédactions de 1993 et de 1995 (LEGIARTI000006749449, "
        "LEGIARTI000006749450) : 160 trimestres « aux pensions prenant effet "
        "postérieurement au 31 décembre 2002, quelle que soit la date de "
        "naissance » (I) ; avant, 150 pour les nés avant 1934 et l'escalier de "
        "151 à 159 des nés de 1934 à 1942 (II) ; 159 pour le né en décembre "
        "1942 parti le 1er janvier 2003 (III). Le régime général, et les "
        "régimes qui lui empruntent sa durée, basculent donc en 2003 pour les "
        "nés de 1933 à 1942 (relu le 3 novembre 2026, action 175, étape 4)")),
    **{(code, "duree"): (2003, 2003, (
        "la durée du taux plein du régime général, que la fiche du régime lui "
        "oppose : sa bascule de 2003 (R. 351-45, ci-dessus)"))
       for code in ("cancava", "organic", "organic_conjoints_batiment", "msa_salaries",
                    "cavimac", "ircec_raap", "ircec_racd", "ircec_racl",
                    "carpimko_complementaire",
                    "cavp_complementaire", "carcdsf_complementaire",
                    "cipav_complementaire", "arrco_tranche_2_entreprises_nouvelles")},
    ("cavimac", "age"): (2007, 2007, (
        "décret n° 2006-1325 du 31 octobre 2006, article 2 (JORFARTI000001085913) : "
        "l'âge de la pension d'avant 1998 « est également abaissé à soixante "
        "ans », dès sa publication le 1er novembre 2006, sans disposition "
        "transitoire ; la fiche coupe au 1er janvier 2007 (lu le 14 octobre "
        "2026)")),
    ("asv_conventionnes", "duree"): (2003, 2017, (
        "arrêté du 1er décembre 2016 (JORFARTI000033538061), article 12 des "
        "statuts : la retraite en temps choisi, à taux plein à l'âge légal "
        "« sans décote ni durée », pour les pensions de 2017 et après ; avant, "
        "la durée du régime de base (lu le 14 octobre 2026), et sa bascule de "
        "2003 (R. 351-45, ci-dessus)")),
    ("carpimko_complementaire", "age"): (2016, 2016, (
        "arrêté du 31 juillet 2015 (JORFARTI000031255547), article 12 quater des "
        "statuts : soixante ans pour les générations 1955 et antérieures, que la "
        "fiche sert à partir de 2016 ; avant, elle lit l'âge légal de la "
        "génération, faute d'avoir lu les statuts de 1968 modifiés (relu le "
        "14 octobre 2026)")),
    ("cprn_complementaire", "age"): (2014, 2024, (
        "article 18 des statuts, rédaction de l'arrêté du 16 décembre 2013 : "
        "l'âge de L. 161-17-2 « différé de vingt-quatre mois » pour les nés à "
        "compter de 1954 ; rédaction de l'arrêté du 29 novembre 2023 "
        "(JORFARTI000048679350), en vigueur le 1er janvier 2024 : l'âge légal "
        "(table `cprn_2014`, relu le 14 octobre 2026)")),
    # La section B se liquide aux âges de la section C (cprn_section_b.yaml).
    ("cprn_section_b", "age"): (2014, 2024, (
        "article 18 des statuts, rédactions de l'arrêté du 16 décembre 2013 et "
        "de celui du 29 novembre 2023, comme la section C (table `cprn_2014`)")),
    # Le régime d'Alsace-Moselle sert une allocation « en principe égale » à
    # celle de la section C, aux mêmes âges (cprn_colmar_metz.yaml).
    ("cprn_colmar_metz", "age"): (2014, 2024, (
        "article 6 du règlement du régime (arrêté du 31 mai 2017, "
        "JORFARTI000034975971), qui renvoie à la complémentaire de tous les "
        "notaires : article 18 de ses statuts, comme la section C (table "
        "`cprn_2014`)")),
    ("comedie_francaise", "age"): (1993, 1997, (
        "décret n° 93-430 du 22 mars 1993 (JORFTEXT000000345623), article 6 du "
        "décret n° 68-960 (LEGIARTI000006765430) : soixante ans pour les "
        "artistes aux appointements dès le 25 mars 1993, cinquante-cinq avant "
        "pour les hommes ; aucune disposition transitoire dans ses huit "
        "articles. De 1994 à 1997, la même bascule, au premier départ que le "
        "décret ouvre aux nés de 1934 à 1937 (lu le 14 octobre 2026)")),
    **{(code, "duree"): (1983, 2003, (
        "accord ASF du 4 février 1983 pour l'Agirc et l'Arrco, article 16, 6° c), "
        "de l'arrêté du 30 décembre 1970 pour l'Ircantec (LEGIARTI000006381610) : "
        "« à compter du 1er avril 1983 », la durée du taux plein au régime de "
        "base annule le coefficient d'anticipation ; avant, l'âge seul, et la "
        "période ne porte aucune durée — les 160 trimestres du relevé sont le "
        "repli du moteur, que l'abattement par l'âge seul ne consulte pas (relu "
        "le 14 octobre 2026). Puis la bascule de 2003 de cette durée (R. 351-45, "
        "ci-dessus)"))
       for code in ("agirc", "agirc_entreprises_nouvelles", "arrco",
                    "arrco_tranche_2", "ircantec")},
    ("carcom", "duree"): ((1983, 2003, (
        "les mêmes bascules que l'Arrco, dont la CARCOM reprend les lignes : "
        "l'ASF du 4 février 1983, puis la bascule de 2003 (R. 351-45, ci-dessus)")),
        (2024, 2027, (
            "la durée du régime général que la ligne lit à la génération : la "
            "loi n° 2023-270 (L. 161-17-3, pensions prenant effet à compter du "
            "1er septembre 2023), puis sa suspension par la loi n° 2025-1403, "
            "article 105 (pensions prenant effet à compter du 1er septembre "
            "2026), et la fin de la suspension en 2028. Le mineur de fond l'ouvre "
            "à soixante ans (accord de 2017, article 85, 1 ; tests/test_carcom.py), "
            "avant l'âge légal de sa génération : ses départs de soixante ans à "
            "cet âge traversent ces dates, que le salarié, qui attend l'âge "
            "légal, ne voit pas"))),
    ("ircec_raap", "age"): (2014, 2015, (
        "arrêté du 21 novembre 2013 (JORFARTI000028254004), annexe du règlement : "
        "jusqu'au 31 décembre 2013, « Age minimum de liquidation 60 » pour toute "
        "génération (colonne « COEFFICIENT ACTUEL ») ; depuis le 1er janvier 2014, "
        "l'âge de L. 161-17-2. Né en 1952 ou 1953, le départ de 2013 ouvre à 60 "
        "ans, celui de 2014 ou 2015 à l'âge légal")),
    ("ircec_racd", "age"): (2014, 2015, (
        "arrêté du 21 novembre 2013 (JORFARTI000028254004), annexe du règlement : "
        "jusqu'au 31 décembre 2013, « Age minimum de liquidation 60 » pour toute "
        "génération (colonne « COEFFICIENT ACTUEL ») ; depuis le 1er janvier 2014, "
        "l'âge de L. 161-17-2. Né en 1952 ou 1953, le départ de 2013 ouvre à 60 "
        "ans, celui de 2014 ou 2015 à l'âge légal")),
    ("ircec_racl", "age"): (2014, 2015, (
        "arrêté du 21 novembre 2013 (JORFARTI000028254004), annexe du règlement : "
        "jusqu'au 31 décembre 2013, « Age minimum de liquidation 60 » pour toute "
        "génération (colonne « COEFFICIENT ACTUEL ») ; depuis le 1er janvier 2014, "
        "l'âge de L. 161-17-2. Né en 1952 ou 1953, le départ de 2013 ouvre à 60 "
        "ans, celui de 2014 ou 2015 à l'âge légal")),
}

#: (régime, paramètre) : les années où la règle bascule aujourd'hui, et ce que
#: le relevé du 13 octobre 2026 en montre, faute d'en avoir lu le texte.
A_RELIRE: dict = {}

#: (régime, paramètre) : les bascules dont le texte a été cherché sans être
#: trouvé ; la règle d'avant est une présomption, déclarée avec ce qu'on a
#: cherché, et qui revient au propriétaire.
PRESUMES = {
    ("carmf_complementaire", "duree"): (2000, 2000, (
        "générations 1930 à 1939 : la durée de la génération avant 2000, aucune "
        "après. L'article 15 des statuts, lu dans leur seul état consolidé, sans "
        "date d'origine, minore par l'âge seul ; la fiche le sert depuis 2000, "
        "borne de période et non date d'un texte, et lit avant la décote du "
        "régime de base. Statuts d'avant 2000 cherchés le 14 octobre 2026, sans "
        "succès : ni LEGI ni JORF (résumés d'arrêtés seulement), ni le site de "
        "la CARMF, dont la chronologie date de 1979 la retraite à soixante ans "
        "« avec un coefficient d'abattement », indice d'une minoration par "
        "l'âge dès cette date")),
    ("fonctionnaires_pacifique", "duree"): (2003, 2004, (
        "générations 1934 à 1936 : décret n° 54-48 du 4 janvier 1954, art. 11, lu, "
        "les services civils aux cinq sixièmes, 37,5 annuités au plus, gardé "
        "jusqu'au 30 juin 2003 ; le code de 2013, qui les compte en entier, "
        "supposé dès le 1er juillet 2003. La fin des cinq sixièmes, entre 1955 et "
        "2013, n'est pas datée : délibérations du territoire non lues, le JONC "
        "d'avant 2003 injoignable le 5 décembre 2026")),
}


@pytest.fixture(scope="module")
def releve():
    """Pour chaque (régime, paramètre), les générations dont la règle change
    avec l'année du départ, et ces années ; et les départs sans période dans
    un régime ouvert. Le portage lit chaque règle, en une demande
    (``pont.droit``) : la carrière partie à soixante-dix ans, qu'il bâtit
    une fois, portée à chaque âge de départ (``pont.CarriereSimple``,
    ``depart``), hors de ``SERVICES_APRES_L_AGE``."""
    simulateur = Simulateur()
    affiliations = simulateur.affiliations
    # (régime, statut, génération) -> [(âge de départ, année, âge, durée)]
    appels, departs = {}, {}
    lacunes = []
    for statut in affiliations.codes:
        periodes_du_statut = affiliations.periodes(statut)
        for generation in GENERATIONS:
            options = {"annee_naissance": generation, "sexe": "H", "affiliation": statut,
                       "age_debut": 22, "age_liquidation": 70}
            for age_depart in AGES_DE_DEPART:
                carriere = (
                    pont.CarriereSimple({**options, "age_liquidation": age_depart})
                    if statut in SERVICES_APRES_L_AGE
                    else pont.CarriereSimple(options, depart=age_depart))
                # Né en janvier, parti au mois qui suit son anniversaire.
                annee = generation + age_depart
                jour = f"{annee:04d}-02-01"
                codes = {code for p in periodes_du_statut
                         if p["debut"] <= annee <= (p.get("fin") or 9999)
                         for code in p["regimes"]}
                for code in sorted(codes):
                    if code not in simulateur.catalogue:
                        continue
                    regime = simulateur.catalogue[code]
                    periode = regime.a_la_date(jour)
                    if periode is None:
                        if regime.creation <= annee <= (regime.extinction or 9999):
                            lacunes.append((statut, code, generation, age_depart))
                        continue
                    cle = f"{code}|{statut}|{generation}|{age_depart}"
                    departs[cle] = (code, statut, generation, age_depart, annee)
                    appels[cle + "|age"] = ("ouvrir.age_ouverture", pont.MOTEUR,
                                            pont.Periode(code, jour), carriere)
                    # La durée d'une période qui liquide chaque annuité au
                    # taux de son année n'est que le dénominateur de ses
                    # annuités, qui pèsent chacune la durée de leur période
                    # (`annuites_au_taux_de_leur_annee`, la caisse du CESE) :
                    # la pension ne dépend plus de l'année du départ, et la
                    # durée de l'année de liquidation ne décide de rien.
                    if not periode.annuites_au_taux_de_leur_annee:
                        appels[cle + "|duree"] = ("ouvrir.duree_requise", pont.MOTEUR,
                                                  pont.Periode(code, jour), carriere)
    lus, echecs = pont.droit(appels)
    assert not echecs, list(echecs.items())[:5]
    lu = defaultdict(list)
    for cle, (code, statut, generation, age_depart, annee) in departs.items():
        duree = lus.get(cle + "|duree")
        lu[(code, statut, generation)].append((
            age_depart, annee, round(lus[cle + "|age"], 4),
            None if duree is None else duree[0]))
    variations = defaultdict(lambda: defaultdict(set))
    for (code, statut, generation), departs in lu.items():
        # Les départs à l'âge d'ouverture ou après, dans l'ordre.
        apres = sorted(d for d in departs if d[0] + 1e-9 >= d[2])
        for rang, parametre in ((2, "age"), (3, "duree")):
            for avant, depart in zip(apres, apres[1:]):
                if depart[rang] != avant[rang]:
                    variations[(code, parametre)][(statut, generation)].add(depart[1])
    return variations, lacunes


def test_toute_generation_trouve_une_periode_dans_un_regime_ouvert(releve):
    """Une génération qui part l'année où son régime existe trouve une période
    de la fiche ; seule l'année d'avant la création, ou d'après l'extinction,
    n'en a pas."""
    _, lacunes = releve
    assert not lacunes, lacunes[:10]


def test_une_generation_garde_sa_regle_quelle_que_soit_l_annee_de_son_depart(releve):
    variations, _ = releve
    declares = {**A_L_ANNEE_D_EFFET, **A_RELIRE, **PRESUMES}
    hors = {}
    for cle, par_assure in variations.items():
        if cle not in declares:
            hors[cle] = sorted(par_assure.items())[:3]
            continue
        # Une plage, ou plusieurs quand le texte en veut plusieurs.
        plages = declares[cle] if isinstance(declares[cle][0], tuple) else (declares[cle],)
        annees = sorted({a for bascules in par_assure.values() for a in bascules})
        if any(not any(premiere <= a <= derniere for premiere, derniere, _ in plages)
               for a in annees):
            hors[cle] = ([plage[:2] for plage in plages], annees)
    assert not hors, (
        "L'âge d'ouverture ou la durée requise d'une génération change avec "
        "l'année de son départ, sans que le texte du régime soit déclaré le "
        f"vouloir : {hors}"
    )


def test_une_declaration_qui_ne_sert_plus_se_retire(releve):
    variations, _ = releve
    for nom, declaration in (("A_L_ANNEE_D_EFFET", A_L_ANNEE_D_EFFET),
                             ("A_RELIRE", A_RELIRE), ("PRESUMES", PRESUMES)):
        inutiles = sorted(set(declaration) - set(variations))
        assert not inutiles, f"{nom} : {inutiles}"


def test_l_annuite_du_cese_garde_le_taux_de_son_mandat():
    """Le règlement de la caisse du CESE compte chaque annuité au pourcentage
    de son mandat (article 17) : vingt ans de mandat, de 1990 à 2009, pèsent
    15 annuités sur 142 trimestres et 5 sur 149, que la liquidation tombe en
    2004 ou en 2030, sur 142 ou sur 165 trimestres.
    Le portage liquide les vingt ans de mandat d'un conseiller entré à quarante
    ans, en 1990, et parti à soixante, sur les durées de son relevé
    (``pont.droit``)."""
    carriere = Simulateur().carriere_simple(
        annee_naissance=1950, sexe="H", affiliation="membre_cese",
        age_debut=40, age_liquidation=60)
    assert {ligne.annee for ligne in carriere.lignes if ligne.trimestres_valides} <= set(
        range(1990, 2011))
    lus, echecs = pont.droit({
        str(proratisation): ("liquider.annuites_au_taux_de_leur_annee", pont.MOTEUR, "cese_membres",
                        carriere, pont.DureesDuReleve(carriere), ("cese_membres",),
                        proratisation, 80)
        for proratisation in (142, 165)})
    assert not echecs, echecs
    for proratisation, trimestres in lus.items():
        assert trimestres / int(proratisation) == pytest.approx(60 / 142 + 20 / 149, abs=1e-4)


def test_les_registres_ne_se_recouvrent_pas():
    registres = (A_L_ANNEE_D_EFFET, A_RELIRE, PRESUMES)
    for i, un in enumerate(registres):
        for autre in registres[i + 1:]:
            assert not set(un) & set(autre)
