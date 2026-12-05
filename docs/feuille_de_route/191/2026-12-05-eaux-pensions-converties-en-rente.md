# La Compagnie des eaux : la pension d'avant 1991 convertie en rente au 1er janvier 1991

**La demande.** Le 5 décembre, Q97 du lot du 4 décembre (écart A14) : le
transfert de 1991 convertit en rente les pensions déjà servies. Sur Opus 5.5 ;
aucun autre chantier sur ce régime.

**Fait.** « Les agents de la CGE, titulaires au 31 décembre 1990 d'une pension
de retraite servie par le régime spécial [...] ont droit à une rente
garantie », point de départ « 1er janvier 1991 », de « 129 300 F x 50 x n /
100 X 150 » (83/91, § 111 ; 49/91, § 21), revalorisée par les coefficients
« parus postérieurement » (83/91, § 125). `PENSIONS_CONVERTIES_EN_RENTE`
(`liquider.js`) et `PensionServie._convertieEnRente` (`revalorisation.js`) :
la pension liquidée avant le millésime du forfait vaut la rente au
1er janvier 1991, puis suit le régime général. [HYPOTHÈSE] Avant, elle suit
les prix, comme la ligne supposée qui la ramène par les prix.

**Ce qui bouge.** Aucun témoin. Né en 1925, à la compagnie de 1955 à 1984,
parti en avril 1985 : servi fin 1991 7 947,74 € au lieu de 7 974,20 €, en
2026 13 454,99 € au lieu de 13 499,77 €. La mère de deux enfants (136/150) :
9 007,44 € au lieu de 9 037,42 € fin 1991.

**Vérifié.** Trois tests neufs dans `tests/test_compagnie_generale_eaux.py`,
rouges puis verts ; la suite rapide.

**Reste.** La CCI de Roubaix au 1er janvier 1998 (34/98, § 31), même
mécanisme, hors de ce chantier ; le pensionné de moins de soixante ans au
transfert (rente différée, 83/91, § 122), que la ligne d'avant 1991, ouverte
à soixante ans, ne produit pas.
