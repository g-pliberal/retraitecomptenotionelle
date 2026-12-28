# La décote de la complémentaire des artisans d'avant 2008 (28 décembre 2026)

**L'erreur.** Un artisan parti avant le taux plein de 1979 à 2007 voyait ses points complémentaires
abattus comme sa retraite de base : 2,5 % par trimestre pour les nés avant 1944, 50 % à vingt. Le
règlement du régime a toujours eu sa table, plus douce : 1 % par trimestre de 65 à 62 ans, 1,25 %
en deçà, 22 % à soixante ans (circulaire Cancava n° 1691 du 22 janvier 1979, annexe I). Le modèle
ne la servait que depuis 2008.

**La règle.** De 1979 au 30 juin 1984, l'âge seul compte, même à qui a toute sa durée ; l'inapte,
l'ancien déporté, l'ancien combattant ou prisonnier n'ont pas d'abattement. Depuis le 1er juillet
1984, la durée requise donne la pension entière à soixante ans, et la table se lit au plus petit
des deux décomptes.

**Ce qui bouge.** Artisan né en janvier 1943, installé à 30 ans, au salaire moyen, parti à
soixante ans : 2 185 € par an de complémentaire au lieu de 1 401 €.

**Une fausse piste fermée.** Les notes du 26 décembre opposaient à notre 7 % les 12,25 % de la
circulaire RSI n° 2008/059. Relue, elle parle du « régime en points », les points de base d'avant
1973 (circulaire Cancava n° 2004/15) : le modèle avait raison depuis 2008, et tort avant.

**Ce qui est supposé.** La table des trimestres de durée manquants de 1984 à mai 2009 n'est pas
lue ; le modèle y met celle de l'âge, que l'arrêté de 2009 donne aux deux. Pour les commerçants, la
circulaire RSI n° 2011/017 dit que la mise à jour de 2009 visait la référence à 160 trimestres.

**La relecture.** Un second Opus a relu les textes et comparé 190 carrières : barème et dates
confirmés, aucun autre régime ne bouge. Il a fait corriger deux exemptions : l'ancien invalide
restait abattu avant avril 1983 ; la mère de famille ouvrière devenue artisane était exemptée comme
à l'Agirc-Arrco, ce que le règlement des artisans n'écrit pas. Deux lectures sont déclarées à la
fiche : le plus petit des deux décomptes, et l'effet au trimestre.

**Reste.**
- *La réversion des artisans morts avant 2013* : le plafond de ressources qui manquait est à la
  base de la Cnav (`listes_baremes/rci_plafond_ressource_retraite_reversion_artisan_avant_2013.pdf`),
  et la circulaire n° 1691 donne la règle de 1979.
- *Les points de base d'avant 1973 de l'inapte*, minorés depuis juillet 1984, alors que la
  circulaire n° 2004/15 (1.1) range l'inapte hors de la minoration : l'article 3 du décret
  n° 73-937 ne le dit pas, à départager.

Tests : `tests/test_abattement_nrco.py`.
