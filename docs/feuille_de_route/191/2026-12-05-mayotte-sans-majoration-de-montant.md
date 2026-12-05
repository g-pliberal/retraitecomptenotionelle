# Mayotte : la majoration de montant pour trois enfants retirée

**La demande.** Lot du 4 décembre tranché par les sources, Q48 : retirer la
majoration de pension des parents de trois enfants, que le modèle servait à
Mayotte sans texte. Règle 1, sur Opus 5.5 ; seul sur Mayotte (le fil des
trimestres pour enfants avait fini, celui de l'inapte attend derrière).

**Le texte.** Ni le décret n° 87-175, ni l'ordonnance n° 2002-411, ni le
décret n° 2003-589 ne majorent la pension de l'assuré parent. Seule la
réversion l'est, par enfant de moins de seize ans (ordonnance, article 16,
LEGIARTI000025022529 ; décret, article 19, LEGIARTI000026514406).

**Fait.** `majoration_enfants` ôté des `avantages_non_contributifs` de toutes
les périodes de `cssm_mayotte` ; `mayotte_pension_de_base` et
`enfants_mayotte` (a_relire) le disent. Question à la CSSM, au dossier du
projet (questions-aux-caisses.md, Q48) : on la remet si la caisse la sert.
L'article 14-1 de l'ordonnance, qui remplace L. 351-10 et L. 351-12 par
son article 14 (le minimum), confirme qu'il n'y a pas d'équivalent mahorais.

**Ce qui bouge.** Née en 1950, à Mayotte de 1987 à 2009, mère de trois
enfants, partie en 2010 : la majoration de 601,30 € par an disparaît (10 %
de la pension). Témoins : aucun cas figé ; deux empreintes de carrières
tirées au hasard (`valeurs.json`).

**Vérifié.** `tests/test_mayotte.py` (156) ; suite rapide : seul le rouge
de `main` (`test_consignes`, CLAUDE.md à 202 lignes).
