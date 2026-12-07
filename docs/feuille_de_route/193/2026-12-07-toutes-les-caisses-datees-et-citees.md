# Toutes les caisses datées ou expliquées, et les textes de chaque fiche

Le 7 décembre 2026, le propriétaire veut la page des caisses traitée en entier
avant tout autre chantier. L'inventaire de ce qui manquait sur `main` : les
dates de 56 organismes sur 77 ; aucun texte cité dans les 18 fiches ; les
sections de la CNAVPL sans effectifs ; fin 2018 des réserves.

**Les dates.** 31 organismes de plus portent `creation` ou `fin`, avec leur
texte, lu dans l'index JORF ou LEGI de la DILA (titres et articles) : l'Urssaf
(décret n° 60-452), la CSSM (ordonnance n° 96-1122, articles 22 et 35, au
1er janvier 1997), la CPS de Saint-Pierre-et-Miquelon (ordonnance n° 77-1102),
la CAFAT (arrêté n° 58-390/CG, JONC, cité par le n° 58-391), la CFE (loi
n° 84-604, article 15), la CRPN (loi n° 51-482, décret n° 52-43), l'IRCEC
(décret n° 62-420), la CRFOM (loi du 14 avril 1924, article 71), la CLR de
Nouvelle-Calédonie (décret n° 54-48), la caisse du CESE (loi n° 57-761), la
CAMR (loi du 22 juillet 1922), la Cavimac (loi n° 78-4), l'APC (arrêté du
6 mars 1963, au visa de l'arrêté du 9 mai 1995), l'Imprimerie nationale
(1927-2013), l'APFR (décret n° 2005-1150), la CNRV, les caisses des retraites
ouvrières et des assurances sociales, l'UNIRS, et les onze sections des
libéraux, CREA comprise : toutes instituées par l'article 3 du décret
n° 48-1179 du 19 juillet 1948 (« institution de 14 sections
professionnelles », résumé du JORF), les sages-femmes fondues dans la CARCDSF
en 2009 (décret n° 2008-1421), la CREA dans la Cipav en 2004 (décret
n° 2004-461). Les 25 autres portent `dates_de_ses_regimes`, la raison pour
laquelle elles gardent les dates de leurs régimes : un ensemble de caisses (9),
une caisse d'employeur (5), l'État, ou un texte fondateur que le dépôt n'a pas
(ENIM, Banque de France, Opéra, Comédie-Française, CRFM, Wallis-et-Futuna…).

**À savoir.** La CPS de Polynésie est datée de 1956 par une réponse
ministérielle à l'assemblée de Polynésie (2022), non par son texte, et l'UNIRS
par l'accord du 15 mai 1957, hors JORF : les deux le disent. Le
découpage du décret de 1948 en sections n'est lu que dans son résumé : la
liste des quatorze reste à lire au fac-similé du JO du 24 juillet 1948.

**Les fiches.** Chacune finit par « Les textes » : 36 références, dont 33
liées à Légifrance — les articles en vigueur des codes (L. 351-1, R. 351-9,
R. 351-29, L. 241-3 8° pour la Cnav ; L. 13 à L. 15 du code des pensions ;
L. 732-24 et L. 732-63, les 85 % du Smic des exploitants…), et les décrets
de chaque régime spécial, la loi n° 2023-270 pour ceux fermés en 2023.

**Les tests**, vus rouges : `test_gestionnaires.py`, chaque organisme a ses
dates ou sa raison ; `test_page_caisses.py`, les 31 dates et leurs textes, la
raison sur la ligne, les textes de chaque fiche.

**Reste.** Les effectifs des sections de la CNAVPL (rapport de chaque
section, la Cipav en a un pour 2024 : 489 454 assurés, 207 807 prestataires) ;
fin 2018 des réserves ; les textes fondateurs des 25.
