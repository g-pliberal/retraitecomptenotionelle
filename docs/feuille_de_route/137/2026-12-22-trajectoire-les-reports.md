# TRAJECTOiRE : trois accords rompus, le modèle juste, le contrôle corrigé

**Le constat.** La confrontation hebdomadaire est rouge aux courses des 7, 14
et 21 décembre 2026 : 3 accords rompus, 12 nouveaux, les mêmes sur la version
épinglée (3.3.2) et sur la dernière (3.8.0). TRAJECTOiRE n'a donc rien
déplacé ; le dépôt, si. Le témoin figé rejoué à chaque commit entre la
course verte du 30 novembre et celle du 7 décembre donne les commits.

**Les ruptures, une par une.**

- *`cor_10_1955`, points Arrco (−26,1 % puis −29,4 %)* : la correction du
  4 décembre, voulue. L'accord du 8 décembre 1961, annexe I, article 4, ne
  vise que le personnel « âgé de vingt et un ans », jusqu'à la fin de 1973 ;
  TRAJECTOiRE donne des points dès 1973 à qui a dix-huit ans. Même cause aux
  points Arrco des cas 2, 2 bis, 3 et 4 de 1955. Le test d'octobre l'avait
  déjà déclarée (`ARRCO_AVANT_21_ANS`).
- *`cor_2_1964` et `cor_10_1964`, régime général (+1,5 %)* : la correction du
  2 décembre. Ces assurés partent en janvier 2026 et en juillet 2025 avec 170
  trimestres. L. 161-17-3 en demande 171 à la génération 1964, et 170 aux
  seules pensions « prenant effet à compter du 1er septembre 2026 » (loi
  n° 2025-1403, article 105, VI). Leur carrière longue n'est pas ouverte au
  jour demandé : le dépôt sert l'Agirc-Arrco ce jour-là, à son coefficient,
  et la base au 1er septembre 2026. TRAJECTOiRE demande 170 trimestres à la
  génération, sans lire la date d'effet : l'écart est le sien. La question que
  la note du 20 novembre laissait à lire au texte est donc tranchée. L'écart
  de 1,5 % est celui du salaire annuel moyen, déjà là, qu'une décote d'un
  trimestre cachait.

**Le défaut du contrôle.** Les 12 accords nouveaux étaient faux : 170
trimestres et le taux plein sont ceux de septembre 2026, comparés à un départ
de janvier. Le script dit désormais le report (`report_regime_general`, en
mois) et marque `autre_date` ce qui se lit à cette autre date, qui ne compte
plus comme un accord. `cor_10_1970`, reporté de deux ans, y perd un accord de
même nature.

**Ce qui bouge.** Aucun résultat du modèle. La référence récrite : 524 accords
sur 824 quantités, au lieu de 529 sur 818. Les autres écarts déplacés viennent
de la retraite forfaitaire agricole corrigée le 4 décembre (action 131).

**Pour la suite.** `python scripts/confronter_trajectoire.py --temoin` rejoue
le témoin sans R ; avec `--figer`, il admet ce que le dépôt a déplacé, une
fois chaque rupture expliquée.
