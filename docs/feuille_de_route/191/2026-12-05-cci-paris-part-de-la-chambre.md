# La CCI de Paris : la part de la chambre servie aux agents partis depuis 2006

**Reprise, au 5 décembre 2026.** Q36 du lot du 4 décembre, tranché par les
sources : la chambre sert sa prestation complémentaire, article 9, A et C, de
son dispositif (copie de 2017, non officielle). Faite : l'étape 1,
`liquidation.prestationDuRegimeFerme`. Restent, une étape par session, dans
cet ordre : la prestation transitoire de l'article 10, jusqu'au taux plein,
qui comble presque tout l'écart de l'exemple ci-dessous ; la revalorisation
au départ comme le salaire moyen (article 9, B), puis l'indexation sur le
point ; la garantie de l'annexe II (D) ; les départs anticipés de
l'article 11 ; la réversion. Commencer par `tests/test_cci_paris.py`, section
« la part de la chambre depuis 2006 », et l'approximation de la version
`adossement` de la fiche `cci_paris_transfert_2006`.

**Ce qui est fait.** Le maintien de droits de référence est la pension du
régime spécial au 31 décembre 2005, moins le régime général et l'Arrco
reconstitués des mêmes années, à taux plein, sans majoration ni abattement.
Deux liquidations fictives au 1er janvier 2006 des seules années de la
chambre le chiffrent : l'une garde ces années au régime spécial (champ
`au_regime_ferme` de la ligne, que `coordonner.retablir` respecte), l'autre
les rétablit. Pension du régime spécial et régime général sont ramenés aux
salaires de 2005, faute de la série du point. La prestation est servie à
l'agent à la chambre en 2005, et nulle part ailleurs depuis, dès que la
liquidation est ouverte, sans abattement (article 9, C).

**Ce qui bouge.** Né en janvier 1946, à la chambre de 1971 à 2005 à 80 % du
plafond, parti à soixante ans en février 2006 sans le taux plein : 8 411,54 €
par an avant, 11 622,09 € depuis, dont 3 210,55 € de la chambre (16 433,58 €
de régime spécial, moins 9 723,83 € de régime général et 3 499,20 € d'Arrco,
reconstitués). Le voisin né en 1945, parti en 2005, a 16 375,02 € : l'écart
restant est la décote du régime général et le coefficient de l'Arrco, que
l'article 10 couvre. Témoins du droit et des valeurs refaits : le champ neuf
change l'empreinte des carrières.

**Vérifié.** Neuf tests neufs ou récrits, vus rouges puis verts ; la suite
rapide, hors les pages toutes faites, déjà en retard sur `main`. Relu sur
Fable 5.2 : « publiable après corrections », toutes faites (la prestation
comptée deux fois au total contributif quand la majoration de durée se
mesure ; l'ancien agent parti avant 2006 servi à tort ; le régime général
reconstitué ramené à 2005 ; un test posé à la main ; la fiche complétée).
