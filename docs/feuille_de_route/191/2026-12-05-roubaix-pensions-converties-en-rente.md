# La CCI de Roubaix : la pension d'avant 1998 convertie en rente au 1er janvier 1998

**La demande.** Le 5 décembre, à la suite de la Compagnie des eaux (9425ded) :
le même mécanisme au 1er janvier 1998. Sur Opus 5.5 ; aucun autre chantier
sur ce régime.

**Fait.** Les titulaires au 31 décembre 1997 d'une pension du régime spécial
« ont droit, au 1er janvier 1998, à une rente à jouissance immédiate » s'ils
ont soixante ans, de 62 150 F pour cent cinquante trimestres (décret
n° 98-183, art. 5), revalorisée par les coefficients « parus postérieurement
au 1er janvier 1998 » (34/98, § 325). `cci_roubaix` entre à
`PENSIONS_CONVERTIES_EN_RENTE` (`liquider.js`) : la pension liquidée avant
1998 vaut la rente au 1er janvier 1998, sans le 1,011 de ce jour, puis prend
le 1,012 du 1er janvier 1999. [HYPOTHÈSE] Avant, elle suit les prix.

**Ce qui bouge.** Aucun témoin. Né en 1930, à la chambre de 1960 à 1989,
parti en avril 1990 (120 trimestres) : servi fin 1998 7 579,77 € au lieu de
7 649,86 €, fin 2018 9 722,25 € au lieu de 9 812,16 €. La mère de deux
enfants (136/150) : 8 590,40 € au lieu de 8 669,84 € fin 1998.

**Vérifié.** Trois tests neufs dans `tests/test_cci_roubaix.py`, rouges puis
verts ; le cas de Roubaix du test du jour d'effet de
`test_compagnie_generale_eaux.py` passe aux dates d'après 1998 ; la suite
rapide.

**Reste.** L'écart B14 (R. 173-15, à quelle pension la majoration s'ajoute)
touche la majoration de durée, non la revalorisation : autre chantier. Le
pensionné de moins de soixante ans au transfert (rente différée, art. 7),
que la ligne d'avant 1998, ouverte à soixante ans, ne produit pas.
