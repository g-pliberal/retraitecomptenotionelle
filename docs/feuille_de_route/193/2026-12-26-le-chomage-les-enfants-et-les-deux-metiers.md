# La surcote compte juste le chômage, les enfants et les deux métiers (action 193, 26 et 27 décembre 2026)

Suite de `2026-12-26-la-surcote-des-cinq-autres-regimes.md`, qui laissait trois régimes avec les
mêmes erreurs : la Banque de France, l'Ircantec (la complémentaire des contractuels publics) et la
Carpimko (celle des auxiliaires médicaux). Elles y sont corrigées, avec celles trouvées au même
endroit, surtout dans la surcote des mères, créée en 2023.

Pensions en euros par an, celle du régime nommé, ou de tous les régimes pour les mères de famille :

| Qui | Trimestres payés avant | Après | Pension avant | Pension après |
|---|---|---|---|---|
| Agent de la Banque de France né en janvier 1950, entré en janvier 1972, au chômage en 2012, parti en janvier 2013 | 7 | 3 | 32 087 € | 30 612 € |
| Contractuel public né en janvier 1950, entré en janvier 1968, commerçant aussi depuis 2005, parti en janvier 2013 | 18 | 12 | 9 000 € | 8 696 € |
| Contractuelle publique née en janvier 1950, mère de deux enfants, entrée en janvier 1972, partie en janvier 2013 | 2 | 12 | 8 079 € | 8 577 € |
| Auxiliaire médical né en janvier 1962, entré en janvier 1981, commerçant aussi depuis 2005, parti en janvier 2027 | 7 | 10 | 4 202 € | 4 347 € |
| Auxiliaire médical né en juin 1960, entré en avril 1981, parti en octobre 2023 | 2 | 3 | 4 853 € | 4 912 € |
| Mère de deux enfants née en janvier 1969, salariée depuis janvier 1999, commerçante aussi depuis 2005, partie en janvier 2033 | 4 | 0 | 33 453 € | 32 449 € |
| Mère de deux enfants née le 1er janvier 1969, salariée depuis janvier 1990, partie en janvier 2033 | 4 | 3 | 36 373 € | 36 046 € |
| Mère de deux enfants née le 15 mai 1970, salariée depuis mars 1995, partie en août 2034 | 0 | 2 | 35 493 € | 36 162 € |
| Mère de trois enfants née en janvier 1969, fonctionnaire de l'État depuis janvier 1990, partie en juillet 2033 | 0 | 4 | 56 539 € | 59 297 € |
| Mère de deux enfants née le 1er janvier 1964, fonctionnaire de l'État depuis janvier 1981, partie en juillet 2026 | 0 | 2 | 41 541 € | 42 580 € |

- **Le chômage.** Un trimestre de chômage compte dans la durée, sans donner de surcote : les textes ne
  paient que les trimestres cotisés. Le modèle le remplaçait par un trimestre travaillé avant que la
  durée soit atteinte.
- **Deux métiers la même année.** Une année ne donne jamais plus de quatre trimestres, quel que soit
  le nombre de métiers (article R. 351-5 du code de la sécurité sociale). Le modèle en comptait huit.
  L'erreur gonflait la surcote de l'Ircantec et celle des mères. À la Carpimko, elle la réduisait :
  elle faisait croire que la durée du taux plein était atteinte plus tard.
- **Les enfants, à l'Ircantec.** Son texte paie les trimestres cotisés après la durée du taux plein, et
  les trimestres des enfants comptent dans cette durée. Sa base documentaire dit la même chose : la
  surcote paie les trimestres faits après la date « à laquelle est atteint le taux plein ». Son site est
  fermé jusqu'au 28 décembre : regarder alors si une page parle des enfants.
- **Le mois du départ.** L'année du départ ne valide que des trimestres civils entiers. Le modèle les
  étalait sur tous ses mois. L'Ircantec et la surcote des mères y perdaient un trimestre selon le mois
  du départ : c'était le point 4 de l'action 134. Le mineur parti en décembre 2008 à cinquante-cinq
  ans et demi y perdait 29 € par an.
- **La Banque de France jusqu'en mai 2012.** Son règlement arrondissait la durée d'assurance au
  trimestre supérieur (article 15). Le modèle en gardait la fraction : un trimestre de décote de trop
  à l'agent né en mars 1951, entré en février 1972 et parti en avril 2011, 27 818 € au lieu de
  27 924 € ; un de surcote en moins à qui était parti avant 2009.
- **La Carpimko.** La majoration part du mois où la durée est atteinte. Le modèle le cherchait de
  trois mois en trois mois, et perdait un trimestre à une carrière sur neuf.

**La surcote des mères a deux règles.** Depuis le 1er janvier 2025, celle des salariées est la surcote
ordinaire ouverte un an plus tôt (article L. 351-1-2-1) : elle compte des trimestres civils entiers, et
celui où tombe l'âge ne compte pas. Le modèle suivait encore la rédaction de 2023. Celle des
fonctionnaires, des libérales et des avocates paie l'année qui précède l'âge légal ; le modèle y
perdait les mois de l'année d'entrée. Il prenait aussi pour âge légal celui, plus précoce, que la loi
de 2010 laisse aux mères de trois enfants : elles n'avaient aucune surcote de mère. Et les
fonctionnaires, les libérales et les avocates nées en 1964, parties avant septembre 2026, quand leur
âge légal était encore de 63 ans, n'avaient rien non plus. Aucune circulaire de la Cnav n'est encore
parue : le texte seul décide. Un doute reste pour les fonctionnaires qui partent avant leur âge légal :
leur texte (article L. 14, IV) renvoie aux conditions de la surcote ordinaire, qui veut cet âge atteint.
Le modèle leur sert la surcote, que la CNRACL présente comme « une surcote à un âge anticipé » ; sans
elle, la dernière ligne du tableau reviendrait à 41 541 €.

Contrôle : chaque correction relue par un second Claude, qui a lu les textes de son côté, et environ
22 000 carrières tirées au hasard, recomptées mois par mois par des calculs à part, sans écart.

Fiches `surcote_banque_de_france`, `decote_banque_de_france`, `surcote_ircantec`, `surcote_par_age_seul`,
`surcote_parentale`, `pension_mines`.

**Reste** :

- le départ anticipé pour carrière longue : une année à la fois travaillée et chômée peut y donner
  plus de quatre trimestres cotisés, quand l'article D. 351-1-2 en admet quatre ;
- la retraite de base des professions libérales avant 2004 : deux métiers libéraux la même année y
  donnent huit trimestres de points, au lieu de quatre (`acquerir.js`) ;
- à la Cavamac (agents d'assurances), la surcote compte les trimestres cotisés à n'importe quel
  régime, quand son texte dit « dans le présent régime » : à vérifier ;
- la surcote des parents, que le modèle ne sert pas encore dans sept régimes dont les textes la
  prévoient : la Banque de France, les clercs de notaire, les cultes, les exploitants agricoles, la
  SNCF, la RATP et les électriciens. Une exploitante née le 1er janvier 1969, installée en janvier
  1986, mère de deux enfants et partie en janvier 2033, y perd environ 1 000 € par an.
