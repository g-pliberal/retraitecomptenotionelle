# La retraite forfaitaire agricole entière, à l'AVTS jusqu'en août 2014, puis à l'AVTS de 2014 revalorisée

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Un reste de la note
`2026-12-04-forfait-agricole-a-vingt-cinq-ans.md`.

**Lu.** Code rural (ancien), article 1121, cinq rédactions de 1980 à 2004
(LEGIARTI000006581008 à 012) : le forfait entier est « égal à celui que fixe
l'article 1116 [...] pour l'allocation de vieillesse » ; article 1116
(LEGIARTI000006580998, seule version à l'index, datée du 22 juin 2000) :
« égal à celui de l'allocation aux vieux travailleurs salariés ». L. 732-24,
du 22 juin 2000 au 9 août 2014 (LEGIARTI000006585541 à 544) : « égal à celui
de l'allocation aux vieux travailleurs salariés » ; depuis le 10 août 2014
(loi n° 2014-892, art. 9, V ; LEGIARTI000029354474, 031688341) : « au
1er janvier 2014 et [...] revalorisé dans les conditions prévues à l'article
L. 161-23-1 ». La série de l'AVTS est au dépôt
(`legislation/pension_minimum_avant_1983.csv`, décrets certifiés jusqu'en 2003).

**La correction.** Un champ servi, `pension_forfaitaire_suit` : `avts` de
1981 au 9 août 2014, l'AVTS du premier jour du mois d'effet ; `pensions`
du 10 août 2014 à 2025, 3 359,80 € de 2014 par les coefficients de
L. 161-23-1 au taux général (0,3 % en 2020 : 3 629,01 € en 2023, que la MSA
publie à 3 628,98 €). `forfaitAgricoleEntier` (`liquider.js`) le lit, pour
la liquidation et pour les plans (`serviceEtForfait`). Avant 1981 et depuis
2026 : rien ne change.

**Ce qui bouge.** Cheffe de 1955 à 1982, effet en juillet 1983 : forfait
1 572,93 € → 1 791,28 €. Effet en juillet 2018 : 3 184,73 € → 3 390,07 €.
Effet en juillet 2025 : 3 736,50 € → 3 905,42 € (D. 732-62 : 3 905,37 €).
Onze témoins sur 988 bougent, tous agricoles, tous à la hausse, de 0,5 à
8,3 %. La pension majorée de référence de la grille du coût (51 M€ en
2024) tombe à zéro : la base qui monte l'absorbe.

**Relecture (Fable 5.2).** Citations de 1121 resserrées ; fiabilité bornée
par celle de l'AVTS de 2014 ; champ déclaré au schéma.

**Reste.** 1981 à 1989 repose sur 1116 lu dans sa version de 2000 : une
inférence. Avril à août 2014 garde l'AVTS du jour, 3 379,95 €, lecture
littérale non publiée par la caisse. Hors périmètre : depuis 2026, le
forfait de D. 732-62 suit les prix (`liquider.js`, chemin de 2026) quand le
texte le revalorise comme les pensions ; les pensions servies au 10 août
2014 suivent l'AVTS de 2014 ; avant 1981, au propriétaire.

**Le rouge du coût des avantages, réparé le même jour.** Sur la grille du
coût, la pension majorée de référence et la majoration de la retraite
proportionnelle n'avaient plus de montant, et `test_toute_ligne_sans_montant_dit_pourquoi`
le refusait. C'est le droit, non un défaut : le seul cas type agricole (un chef
à la moitié du salaire moyen) a, parti en 2010, une base de 7 754,31 € au-dessus
de la PMR entière, 7 671,96 € ; parti en 2005, l'AVTS de 2 956,24 € met
A = (MV1 − AVTS) / (37,5 × VP) à 33,885 points, sous ses 35,117. La raison
« cas type au-dessus » est écrite dans l'inventaire, le détail dans la note de coût.
Pour tenir le budget de mots de /avantages sans relever la limite, quatre
bases légales agricoles disent « code rural » une seule fois.
