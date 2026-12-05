# Le RETREP : le régime additionnel part avec l'avantage temporaire

**La demande.** La nuit du 4 au 5 décembre, la pièce suivante de l'écart
A21 (règle 1) : la date du régime additionnel, laissée par la note des
majorations pour enfants. Sur Opus 5.5. Seul chantier sur le régime.

**Le texte.** La liquidation « prend effet à la date à laquelle il est admis
au bénéfice : 1° D'une pension de vieillesse du régime général […] ; 3° Ou
d'un avantage temporaire de retraite servi par l'Etat », et « ne peut être
liquidée qu'une seule fois » (décret n° 2005-1233, article 6, fac-similé du
JO du 1er octobre 2005 dans les fac-similés du projet ; R. 914-139, lu dans
LEGI en sa rédaction du 3 juin 2011, en vigueur). La pension va au maître qui
ne touchait aucun avantage au 31 août 2005 et justifie de l'ancienneté de
l'article 3 de la loi n° 2005-5, quinze ans (R. 914-138) ; sinon, un capital
à la pension du régime général.

**Fait.** Le moteur faisait partir le régime additionnel avec le régime
général, à la fin de l'avantage. `retrep.departDeLAdditionnel` le fait
partir au début de l'avantage, motif `depart`, pour le maître de quinze ans
de services dont l'avantage commence depuis le 1er septembre 2005 ;
`departs.js` l'applique. La date et l'ancienneté sont un paramètre des
versions de la fiche depuis `instruction_de_2005` (`regime_additionnel`),
non des constantes du moteur (cinquième cliquet). L'incapable sans durée garde son capital avec le
régime général, un test le dit.

**Ce qui bouge.** Cas B, maîtresse née en janvier 1949, entrée à 28 ans,
partie à 60 ans en février 2009 : sa pension additionnelle, 188,46 € par an,
est servie dès février 2009 au lieu de mai 2013, cinquante et un mois plus
tôt. Le montant ne change pas : la fiche l'approche par des points, non par
la fraction des avantages perçus (article 7), qui reste à écrire.

**Reste.** Le montant de l'article 7, assis sur l'avantage ; puis les
autres pièces d'A21 de la note des majorations pour enfants.

**Le 5 décembre au soir.** Un test fixe le maître de l'échelle des
instituteurs : née en janvier 1952, partie à 55 ans en février 2007, son
additionnel part en février 2007 avec l'avantage, et non en août 2017 avec
le régime général ; l'ouverture à 62 ans de la fiche ne la retient pas
(R. 914-138, 2°). Le moteur le faisait déjà ; rien ne bouge.
