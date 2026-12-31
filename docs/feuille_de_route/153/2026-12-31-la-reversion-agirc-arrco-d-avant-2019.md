# Action 153 : la réversion de l'Arrco et de l'Agirc pour un décès d'avant 2019

Le 31 décembre 2026. La session de l'Ircantec avait signalé que, pour un décès
d'avant 2019, le modèle ne reversait rien de la majoration pour enfants du
défunt, quand la caisse la reversait. La règle lue en entier, trois autres
erreurs sont apparues, dont deux touchent aussi les décès depuis 2019.

**Les sources.** Le guide réglementaire de l'Agirc et de l'Arrco, « Mise à jour
du: 10 mars 2016 » : son titre X, et son titre VIII, « Conditions d'ouverture des
droits », retrouvé dans une capture de Common Crawl du 17 janvier 2017 et déposé
au dossier du projet (`sources/agirc-arrco/`). La circulaire 2020-02-DRJ,
fiche 6, pour les décès depuis 2019. Les fiches B110 et C180 des éditions GERESO,
de 2011 à 2014, d'après les lettres-circulaires de l'Arrco. La convention du 14
mars 1947 et l'accord du 8 décembre 1961 eux-mêmes restent introuvables.

**La règle.**

| | Arrco | Agirc |
|---|---|---|
| Le conjoint reçoit 60 % | des droits du défunt sans son coefficient d'anticipation (VIII.4.2, 3, et VIII.4.3, 3) | de même (VIII.4.4, 4, et VIII.4.5.3) |
| Au plus | la retraite que le défunt touchait, majorations à part (VIII.4.2, 3 ; avant juillet 1996, B110) | de même |
| Sa majoration pour enfants | entière, sans coefficient, si la réversion prend effet depuis 1999 (X.4.2.2.2, X.4.2.3.2 et X.3.3.4.2) | à 60 % : elle « s'applique aux droits de réversion », donc sans coefficient non plus (X.4.1.2 et X.3.2.3.2) |
| Le plafond de cette majoration | se compare à ce que reçoit chaque conjoint (X.3.4.1) | de même |
| Le défunt a reçu un capital unique | pas de réversion (X.2.5.3.2, 2) | de même |

Depuis 2019, la circulaire garde les deux premières lignes (fiche 6, I.1.2.1).

Le signalement ne donnait la majoration de l'Agirc sans coefficient que pour une
retraite prise depuis 2012. Elle l'est à toute date : la majoration du retraité
d'avant 2012 garde son coefficient, mais celle du conjoint se calcule sur les
droits de réversion, qui ne le portent jamais.

**Les erreurs.** Le modèle ne reversait aucune majoration avant 2019 ; il prenait
les 60 % sur la retraite minorée, avant 2019 comme depuis ; il servait encore une
réversion après un capital unique versé avant 2019 ; et il appliquait le plafond
de la majoration avant le partage entre conjoints.

**Ce qui change.** La fiche `reversion_agirc_arrco` lit désormais ses quatre
versions d'avant 2019, qui étaient supposées ou sans texte cité. Le moteur en lit
la règle (`repriseDuCoefficient` et `partReversible`,
`moteur/js/droit/reversion.js`), et l'échéancier lui apporte la majoration du
défunt avant son plafond (`par_regime_avant_plafond`, `completer.js`). La page dit
ce que la réversion reprend de la décote, et comment chaque caisse reverse la
majoration. `tests/test_reversion_agirc_arrco_avant_2019.py` pose les montants à
la main, vus échouer d'abord.

**Un calcul à la main.** Une cadre née en 1950, mère de trois enfants, partie en
2012 avec un coefficient de 0,88 et morte en mai 2016. À l'Agirc, 8 345,20 points
à 0,4352 € font 3 631,83 € de droits : 60 %, soit 2 179,10 €, et 60 % de la
majoration de 290,55 € (10 %, servie à 80 %), soit 174,33 € ; 2 353,43 € par an. À
l'Arrco, 1 649,20 points à 1,2513 € font 2 063,64 € : 60 %, soit 1 238,19 €, et la
majoration de 10 % entière, 206,36 € ; 1 444,55 €. Le modèle rendait 60 % de ces
droits réduits à 0,88, sans majoration.

**Ce qui bouge.** Réversion par an, en euros de l'année du décès, trois enfants :

| Le défunt | Caisse | Avant | Après |
|---|---|---:|---:|
| non-cadre né en mars 1948, au salaire moyen, parti à 62 ans sans minoration, mort en mai 2015 | Arrco | 3 279,69 € | 3 737,77 € |
| cadre née en 1947, partie en 2009, morte en mai 2015 | Agirc | 6 772,41 € | 7 314,20 € |
| | Arrco | 3 671,64 € | 4 191,94 € |
| cadre née en 1950, partie en 2012 à 0,88, morte en mai 2016 | Agirc | 1 917,61 € | 2 353,43 € |
| | Arrco | 1 089,60 € | 1 444,55 € |
| la même, morte en mai 2020 | Agirc | 2 243,58 € | 2 509,27 € |
| | Arrco | 1 316,79 € | 1 467,75 € |

Vingt des 1 064 témoins de simulation changent de montant, dans la seule
réversion ; aucune pension propre ne bouge, dans aucun scénario. Dans l'un d'eux
(`reversion_revisee_quand_l_apport_du_menage_change`), le survivant perd la
majoration de 11,1 % du régime général, 802,39 € par an : sa réversion de l'Arrco,
3 396 € au lieu de 2 174 €, passe avec ses autres retraites le plafond de cette
majoration (L. 353-6). Deux pages rendues changent.

**La relecture.** Un second Opus a relu la règle avant l'envoi, les sources
d'abord : le calcul est juste, dix montants refaits. Il a fait corriger deux
phrases du site et la raison donnée à la limite d'avant 1999, et déclarer les deux
premiers points qui suivent.

**Reste.** Les deux premiers points sont les plus lourds, et se corrigent ensemble.

- La réversion de l'Agirc dès cinquante-cinq ans, pour un décès de mars 1994 à
  2018 : à 60 % si le survivant obtient la réversion du régime de base, ce que le
  modèle calcule déjà, au taux minoré de 52 à 58,4 % sinon (VIII.4.4, 2 à 4). Le
  modèle attend soixante ans : 26 510 € perdus pour le conjoint, né en avril 1965,
  d'un cadre mort en 2005.
- L'assuré mort en activité avant 2019 : pour une réversion liquidée depuis le
  1er décembre 2023, les règles de l'Arrco valent aussi pour les points de l'Agirc,
  l'âge et la majoration compris (avenant n° 19 du 14 décembre 2023, circulaire
  2024-5-DRJ). Lire l'avenant en entier d'abord.
- La majoration de l'Arrco d'une réversion prenant effet avant 1999 : aucun texte
  lu ne dit ce que chaque caisse en reversait. Le modèle la sert sans elle.
- La majoration pour enfants à charge, que la caisse reverse au conjoint, et le
  seuil du capital unique d'avant 2019, que le guide compare au montant brut de
  l'allocation, majorations comprises, et le modèle au nombre de points.
- Les autres écarts, plus étroits, sont déclarés dans la fiche.
