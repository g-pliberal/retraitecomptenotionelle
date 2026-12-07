# Action 194 : la veuve remariée de 1948 à 1964, sa pension figée

Suite de `2026-12-07-reversion-des-fonctionnaires-avant-1948.md`, dont le
« Reste » nommait le gel de la pension de la veuve remariée (règle 1).

## Ce qui a changé

Loi n° 48-1450, article 32, X : « Les veuves remariées ou vivant en état de
concubinage notoire percevront, sans augmentation de taux, les émoluments dont
elles bénéficiaient antérieurement à leur nouvel état. » Loi n° 64-1339,
article 10 : elles en « recouvreront l'intégralité » à la dissolution du
nouveau mariage ou à la cessation du concubinage, ou, si c'est déjà fait, au
1er décembre 1964. La version `loi_de_1948` de `reversion_fonction_publique`
porte `gel_au_remariage` et `gel_leve_au_plus_tot` ; le moteur
(`gelAuRemariage`, `moteur/js/droit/reversion.js`) écrit à la ligne `gel` et
`gel_leve`, que la page dit. Le montant de la ligne, celui de la date d'effet,
ne bouge pas : aucun témoin ne déplace une pension (51 témoins de simulation
gagnent les deux champs, nuls).

Exemple : fonctionnaire mort en mars 1960, demi-pension de 15 000 francs par
an ; sa veuve se remarie en mai 1962. Avant : servie, revalorisée comme toute
pension. Désormais : figée à partir de mai 1962 ; divorcée en juin 1963, elle
la retrouve entière en décembre 1964 ; veuve de nouveau en septembre 1975,
de ce jour. Tests : `test_la_veuve_remariee_de_la_loi_de_1948_garde_sa_pension_figee`,
`test_le_gel_leve_avant_la_jouissance_differee_ne_fige_rien`,
`test_la_page_dit_la_reversion_figee_par_le_remariage`.

Relu sur Fable : une union close avant une jouissance différée à cinquante-cinq
ans ne fige rien (corrigé) ; l'article 10, transitoire, étendu à la veuve d'un
droit ouvert avant décembre 1964 qui se remarie après (article 2), dit à la
fiche.

## Reste

Le modèle ne sert la réversion qu'à sa date d'effet, en euros constants : le
gel se dit, il ne se chiffre pas année par année. Les cultes d'Alsace-Moselle
(version `decret_1955`, non portée) ont la même règle.
