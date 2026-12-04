# Le conjoint agricole d'avant 1986 : la retraite forfaitaire, s'il n'a pas d'autre pension

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Un reste de la note
`2026-12-04-conjoint-agricole-d-avant-1994.md`.

**Lu.** Code rural (ancien), article 1122, rédaction du 5 juillet 1980
(LEGIARTI000006581025) : le conjoint du chef « perçoit la retraite de base
prévue au 1° de l'article 1121 s'il n'est pas lui-même bénéficiaire d'un
avantage au titre d'un régime de sécurité sociale ». Le 8 janvier 1986 (loi
n° 86-19, LEGIARTI000006581026), l'article ne vise plus que la réversion, et
l'article 1122-1 (029) donne au conjoint la forfaitaire « dans les
conditions prévues au 1° du premier alinéa de l'article 1121 », sans
condition de non-cumul ; de même en 1990, 1992 et 1994 (030 à 032). La
condition ne vise que le conjoint : les membres de la famille de 1980 ont la
forfaitaire « dans les mêmes conditions » que le chef.

**La correction.** Fiche neuve `retraite_forfaitaire_du_conjoint_agricole`,
à la date d'effet : avant le 1er janvier 1986, les trimestres de
`collaborateur_agricole` sortent du forfait quand un autre régime de base ou
intégré sert une pension à la même date (`trimestresDuConjointSansForfait`,
dans `liquider.js`, qui liquide ces régimes à part ; la pension majorée de
référence le lit aussi). La borne suit la période de la loi n° 86-19 de
`regimes/msa_non_salaries.yaml`, qui ouvre le départ à 64 ans dès janvier.

**La relecture** (Fable 5.2) a relevé deux défauts, corrigés : des
trimestres sans pension ailleurs (assurances sociales, une année salariée)
ôtaient le forfait ; la borne du 8 janvier laissait la condition à une
pension de janvier 1986 liquidée sous la loi nouvelle. Deux tests de plus.

**Ce qui bouge.** Née en 1918, salariée de 1936 à 1949, conjointe de 1952 à
1982, partie à 65 ans en 1983 : 1 300,29 € de forfait deviennent 0 €.
Cheffe de 1970 à 1982 au lieu de conjointe : le forfait de ses 52 trimestres
de cheffe, 545,28 €. Aucun témoin ne bouge (aucun n'est conjoint avant 1986).

**Avant 1980.** La loi n° 52-799 transcrite au dépôt (titre II, art. 12 à
22) ne parle pas du conjoint ; son titre Ier, qui modifie la loi n° 48-101,
ne l'est pas. La fiche suppose la même condition depuis 1955 (`a_relire`).

**Reste.** Le simulateur ne distingue pas le conjoint de l'aide familial :
la condition vise aussi l'aide familial pensionné ailleurs, qui avait la
forfaitaire « dans les mêmes conditions » que le chef (question au
propriétaire). La conjointe écartée avant 1986 pouvait la demander sous la
loi nouvelle ; le simulateur, qui liquide une fois, ne la lui sert pas. Avant 1986, le
forfait était entier à vingt-cinq ans d'activité (art. 1121, 1980), le
modèle le proratise sur 150 trimestres. Les conditions de non-cumul des
plans de revalorisation de 2000 à 2005 (« qui ne bénéficient pas d'un autre
avantage de retraite »), à voir avec le plan de 1994.
