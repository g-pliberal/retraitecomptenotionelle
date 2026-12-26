# La décote de la complémentaire des commerçants, de 2004 à 2012 (26 décembre 2026)

**L'erreur.** Le commerçant parti avant le taux plein voyait sa complémentaire réduite par la
table du régime qui a suivi, né en 2013 : 0,78 à vingt trimestres manquants. Sa propre table est
au Journal officiel du 29 mai 2009 (arrêté du 2 avril 2009, JORFARTI000020676114) : 0,8362 à
vingt, 0,8951 à douze, 0,9905 à un. Une circulaire de la caisse de 2011 donne deux des mêmes
valeurs.

**La correction.** Une fiche neuve, `abattement_nrco`, porte la table ; `coefficientDuNrco`
(`moteur/js/droit/liquider.js`) la lit à la date d'effet. Depuis le 1er janvier 2013, ces points
prennent la table du RCI, comme avant.

**Ce qui bouge.** Commerçant né en janvier 1950, installé à 35 ans, au salaire moyen, parti à
60 ans en janvier 2010 : 867 € de complémentaire par an avant décote, 725 € servis au lieu de
676 €. Un seul des 1 033 témoins bouge, le conjoint collaborateur de commerçant né en 1945 :
0,08 % de plus au scénario 1. Aucun départ depuis 2013 ne change.

**Ce qui est supposé.** La table d'avant le 30 mai 2009 est introuvable : le règlement de 2004 est
« annexé » à un arrêté qui ne le publie pas. Le modèle sert celle de 2009 dès 2004, et la fiche le
dit. Elle est peut-être trop douce : les artisans avaient encore, au début de 2009, la décote du
régime de base. Les deux décomptes et l'exonération au taux plein sont déduits du règlement de 2012.

**La relecture.** Un second Opus a comparé les vingt valeurs au texte et 705 carrières avant et
après : seuls bougent les commerçants partis de 2004 à 2012. Il a trouvé l'indice des artisans.

**Reste.**

- *La décote des artisans partis avant juin 2009* : 7 % au modèle, 12,25 % dans la circulaire RSI
  n° 2008/059 pour un né en 1949, soit la décote du régime de base. Relire la circulaire d'abord :
  la base de la Cnav répondait « 503 ».
- *La table des commerçants d'avant 2009* : circulaire RSI n° 2009/035, note (1) du Journal
  officiel du 5 janvier 2005, Bulletin officiel.
- *La réversion d'avant 2013* : la fiche `reversion_rci` dit les règlements non publiés, quand
  l'article 6 du même arrêté donne 60 % dès 60 ans, sans la décote.
- *La retraite progressive du commerçant d'avant 2013* : le modèle sert une part de la
  complémentaire, que l'article 32 du règlement du RCI semble exclure.

Tests : `tests/test_abattement_nrco.py`.
