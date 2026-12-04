# Les navigants de l'aviation civile : depuis 2022, la décote compte les annuités de la caisse

Le 4 décembre 2026, sur Opus 5.5. Écart A22 de la liste des écarts ouverts,
relevé par `2026-12-04-crpn-la-decote-de-2012.md` (« Restent »).

**Le texte** (fiche `decote_crpn`, version `trente_annuites_duree_seule`).
R. 426-11, II du code de l'aviation civile, rédaction du décret
n° 2021-1637, puis R. 6527-22 du code des transports : le taux plein à
« trente annuités acquises au titre des services valables pour la retraite
tels qu'ils sont définis à l'article R. 426-13 » (puis R. 6527-28), 5 % par
annuité manquante ; vingt et une à vingt-neuf pour le navigant né avant 1971
qui part à cinquante-cinq ans ou plus (décret n° 2011-1500, article 26, III).
Les services de la caisse seuls, non la durée tous régimes.

**Le code.** `trimestresDeDecote` (`moteur/js/droit/liquider.js`), branche
`decote_par_la_duree_seule`, lit `trimestresPropres`, les trimestres de la
caisse que la décote de 2012 à 2021 lisait déjà, au lieu de la durée tous
régimes. Aucun jumeau Python.

**Ce qui bouge** (`tests/js/crpn-decote-2012.test.js`, deux cas posés à la
main). Né le 1er février 1972, salarié de vingt-deux à trente ans, navigant
jusqu'à cinquante-quatre, parti en 2026 : vingt-quatre annuités de la caisse
pour trente, 30 % de décote ; sa pension de la caisse passe de 18 565 € à
12 996 € par an. Né en 1965, salarié douze ans, navigant de trente-quatre à
cinquante-sept ans, parti en 2022 : vingt-trois annuités pour vingt-quatre,
5 % ; de 15 521 € à 14 745 €. Le navigant de carrière complète ne bouge pas.

**Reste.** Les annuités comptées en trimestres, non en jours divisés par 360
(au plus 1,25 point), déjà déclaré à la fiche.
