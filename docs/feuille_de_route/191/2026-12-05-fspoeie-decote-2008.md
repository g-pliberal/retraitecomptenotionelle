# Les ouvriers de l'État : la décote de 2008, à 0,325 %

**La demande.** Lot du 4 décembre tranché par les sources, Q59 (règle 1).
Sur Opus 5.5, relue sur Fable 5.2. Seul chantier sur le régime.

**Fait.** Le décret n° 2004-1056, article 50, III, lu dans l'index LEGI
(versions du 5 octobre 2004 et du 1er juillet 2011) : le tableau de la loi
n° 2003-775 (article 66, III), sauf 2008, « 0,325 % » au lieu de 0,375 %,
jamais rectifié. Le fspoeie a sa table, `legislation/decote_ouvriers_etat.csv`
(`DecoteOuvriersEtat`, clé `decote_ouvriers_etat` du paquet), que
`decoteOpposable` lui donne quand le barème est celui de la fonction
publique ; la CNRACL et l'État gardent la leur. Test d'abord
(`tests/js/fspoeie-decote-2008.test.js`), attendus posés à la main.

**Relecture.** Fable 5.2 : table conforme au décret, sélection limitée au
fspoeie, attendus justes ; un commentaire faux du test, corrigé.

**Ce qui bouge.** Ouvrier né le 1er février 1948, parti à soixante ans avec
152 trimestres sur 160 : huit trimestres de décote, taux 73,05 % au lieu de
72,75 %, soit +104,71 € par an (25 497,03 € au lieu de 25 392,32 €). La
fiabilité du barème des ouvriers passe de `certifiee` à `haute` de 2006 à
2020 : le décret est lu à la main, sans confrontation automatique.

**Reste.** Ce que le fonds a servi en 2008 : question à la Caisse des dépôts.
Ensuite, Q126, la réversion des ouvriers de l'État d'avant 1979.
