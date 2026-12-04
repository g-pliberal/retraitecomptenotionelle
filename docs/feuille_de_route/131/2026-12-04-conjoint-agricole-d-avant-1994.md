# Le conjoint et l'aide familial agricoles d'avant 1994 : la retraite forfaitaire seule

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. La correction B du
dossier du projet `architecture/droits-agricoles-avant-1981/`, sûre au texte.

**Lu.** Code rural (ancien), article 1122, rédaction du 5 juillet 1980
(LEGIARTI000006581025) : le conjoint du chef « perçoit la retraite de base
prévue au 1° de l'article 1121 ». Article 1122-1 : les membres de la famille
« ont droit à la retraite forfaitaire » (1980, LEGIARTI000006581028) ; « Le
conjoint [...] et les membres de la famille ont droit à la pension de retraite
forfaitaire » (1986, 1990, 1992 : 029 à 031), l'option de partage des points
du ménage en plus depuis 1992 ; le 1er janvier 1994 (032), l'aide familial
majeur a « également droit à la retraite proportionnelle ». La relecture a
lu l'article 1123 : la cotisation du 1°, b, n'est due que par le chef
jusqu'en 1993.

**La correction.** La fiche `retraite_proportionnelle_msa` a deux versions,
au `revenu.annee` : `famille_sans_proportionnelle` jusqu'au 1er janvier 1994,
`affiliations_sans_proportionnelle: [collaborateur_agricole]`, puis
`aide_familial_proportionnelle`. `acquerir.sansRetraiteProportionnelle` saute
ces années au régime de base (ni points ni rendement) ; leurs trimestres
restent, et le régime se liquide sur sa durée (`forfaitairesSeuls`).

**Ce qui bouge.** Née en 1930, collaboratrice de 1952 à 1989 à 10 000 € par
an, partie en 1990 : 4 276,27 € deviennent 2 082,15 €, la retraite
forfaitaire seule (− 51 %). Née en 1945, collaboratrice de 1975 à 2004,
partie en 2005 : 1990 à 1993 perdent leurs 30 points, et les années 1975 à
1989 leur rendement : 2 711,14 € deviennent 1 728,34 €.

**Les tests repris.** `test_simulateur.py` (les deux majorations de 1952 à
1972, où le conjoint servait de témoin : l'écart est désormais le rendement
du chef et sa majoration, refait à la main) ; `test_points_agricoles_de_1981.py`
(plus aucune cotisation) ; `test_minima_agricoles.py` : la révision de la
veuve collaboratrice, 1 548,28 € et 2 067,50 € au lieu de 468,91 € et
988,13 €, repris du moteur (les deux bougent de 1 079,37 €, l'écart que le
test vérifie restant 519,22 €) ; un chef repris en 1973 et non 1974, pour
rester au-dessus de dix-sept ans et demi reconstitués.

**Réserves de la relecture**, sans effet sur la correction : les années
d'avant le 5 juillet 1980, sans rédaction à l'index (même partage, selon le
dossier, dès la loi n° 52-799) ; la condition de l'article 1122, le conjoint
sans avantage d'un autre régime, non appliquée ; la ligne « cotisation » de
ces années quitte le relevé, alors que la cotisation individuelle a été
payée.

**Reste** : de 1994 à 2003, la décision n° 4 (conjoint et aide familial en
un seul statut) ; le plan de 1994 (correction C) ; les barèmes d'avant 1981.
