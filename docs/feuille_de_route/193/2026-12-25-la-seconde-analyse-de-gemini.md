# La seconde analyse de Gemini : il nous manquait un régime obligatoire (25 décembre 2026)

Le propriétaire a donné la seconde des deux analyses de Gemini, 53 pages sur les régimes
de retraite. Même méthode que pour la première
(`2026-12-25-les-recherches-de-gemini.md`) : chaque nom cherché dans les fiches, chaque
écart vérifié dans un texte ou un document officiel.

**Ce que Gemini avait, et nous non.**

- *Le régime des notaires d'Alsace-Moselle* (`cprn_colmar_metz`), obligatoire depuis 1951,
  en plus de ceux de tous les notaires. Nous l'avions croisé le 6 novembre, à l'article 7
  du décret n° 2026-418, sans le calculer. Il a sa fiche, et le simulateur a un statut de
  plus, « Notaire libéral d'Alsace-Moselle ».
- *Les médecins titulaires des CHU*, à l'Ircantec depuis septembre 2024 pour leur
  activité hospitalière. La fiche ne les nommait pas.
- *La Banque de France* : la Caisse des dépôts liquide et paie ses retraites, depuis un
  décret de 2016. La fiche disait « gestion : sa caisse ».

**Ce que cette lecture a fait trouver.** La caisse des notaires publie chaque année le
prix et la valeur du point de sa section C, la part de la complémentaire qui suit les
revenus. Le modèle ne lisait pas ce prix : il servait toutes les cotisations au rendement
de l'année du départ. Il achète maintenant les points de 2004 à 2026 au prix de leur
année. La feuille de route signalait ces rapports depuis le 23 septembre.

**Ce qui bouge dans le simulateur.** Tous ces notaires ont prêté serment à 30 ans et
gagnent autour de trois fois et demie le salaire moyen, moins au début de la carrière et
plus à la fin : en 2025, 196 000 € pour celui né en 1959. Pensions brutes par an :

| Né en, parti à | Notaire, avant | Notaire, après | En Alsace-Moselle |
|---|---|---|---|
| 1950, 67 ans | 34 079 € | 34 766 € | 56 888 € |
| 1955, 65 ans | 28 861 € | 30 161 € | 47 497 € |
| 1959, 67 ans | 51 243 € | 47 867 € | 77 428 € |
| 1970, 67 ans | 64 699 € | 61 241 € | 97 092 € |
| 1985, 67 ans | 88 731 € | 87 313 € | 138 547 € |

**Le compte** : 68 régimes en cours, dont 58 calculés, et 105 fiches.

**Une règle à deux temps, qui est une lecture.** Jusqu'au 17 juillet 2026, le règlement
du régime d'Alsace-Moselle promettait la pension de la section C, pour une cotisation plus
basse. Celui du 18 juillet ne le dit plus. Pour les départs suivants, le modèle compte
donc les points que la cotisation achète depuis 2020. Le représentant de ces notaires dit
pourtant encore, en juillet 2026, que les deux pensions sont égales : si c'est vrai, nous
sous-estimons ces départs de 2 à 8 % de ce régime. Un second Opus a relu la règle deux
fois ; il a fait corriger les années 2020 à 2025.

**Ce que Gemini dit de faux.** Le port de Bordeaux n'a quitté son régime, en 2018, que
pour la maladie, la maternité et le décès. Les agents de change n'ont pas eu de régime
spécial. La SEITA a fermé en 1980, non en 1985, et le port de Strasbourg en 2016, non en
2015. L'Arrco couvre Saint-Pierre-et-Miquelon depuis 1988, non 1995. Les membres du
Gouvernement qu'elle met à l'Ircantec n'ont pour source qu'un site commercial.

**Reste.**

- Un relevé de points d'un notaire d'Alsace-Moselle : il dirait si la caisse complète
  encore sa pension, et combien de points elle a inscrits avant 2020.
- Le prix du point C en 2013, et tout ce qui précède 2004 ; le taux du régime
  d'Alsace-Moselle avant 2022, reconduit jusqu'en 1951.
- Le minimum de points de la section C, et sa cotisation assise sur les produits d'avant
  l'année, que le modèle ne sert pas.
- Les montants que Gemini tire du projet de budget de 2027, non recoupés.

Le détail et les sources : `docs/regimes.md`, « La seconde analyse ». Tests :
`tests/test_cprn_colmar_metz.py`, `tests/test_cprn_section_b.py`,
`tests/test_cprn_section_c.py`.
