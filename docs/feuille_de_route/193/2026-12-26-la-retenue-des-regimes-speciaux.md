# La retenue des agents de six régimes spéciaux suit ses décrets (26 décembre 2026)

La note sur l'analyse de ChatGPT laissait cinq régimes à reprendre, et les mines à revoir : nos
fiches y portaient de longs taux uniques, quand des décrets en donnent les marches.

**L'erreur était plus ancienne que 2018.** Selon le régime, les fiches étaient fausses depuis
1930 ou pour certaines années seulement, dans un sens ou dans l'autre. La retenue de l'agent, en % du traitement :

| Régime | 1983 | 1990 | 2000 | 2010 | 2018 | 2026 | Avant : 1983, 2010, 2018 et 2026 |
|---|---|---|---|---|---|---|---|
| SNCF | 6 | 8,9 | 7,85 | 7,85 | 8,79 | 10,95 | 7,9 ; 8,92 ; 10,85 ; 10,85 |
| RATP | 6 | 8,9 | 7,85 | 12 | 12,55 | 12,95 | 7,85 ; 12,29 ; 12,29 ; 12,29 |
| Électricité et gaz | 6 | 8,9 | 7,85 | 12,13 | 12,68 | 12,78 | 6 ; 12,29 ; 12,29 ; 12,29 |
| Opéra, Comédie-Française | 6 | 8,9 | 7,85 | 7,85 | 8,84 | 11,10 | 10,85 partout |
| Mines | 6 | 8,9 | 7,85 | 7,85 | 7,85 | 7,85 | 8,05 partout |

De 1984 à 1991, les six suivent les mêmes marches que les fonctionnaires : 7 %, 7,7 %, 7,9 %,
8,9 %, puis 7,85 %. Le taux d'une année est celui du 1er janvier, comme à la fonction publique ; la
fiche de l'électricité et du gaz prenait trois de ces marches un an trop tôt.

**Ce qui bouge.** Aucune des 1 026 pensions témoins du système actuel. Soixante-douze changent aux
comptes notionnels qui ne comptent que la part de l'agent (scénario 2), et soixante-dix, bien moins,
à ceux qui y ajoutent la part de l'employeur. L'agent né en 1965, entré à 21 ans et parti à 64 ans,
en pension brute par an l'année du départ :

| Scénario 2 | Avant | Après |
|---|---|---|
| SNCF | 5 238 € | 4 974 € |
| RATP | 5 879 € | 6 132 € |
| Électricité et gaz | 6 064 € | 6 366 € |
| Opéra | 6 215 € | 5 009 € |

La fiche de paie de 2026, pour un traitement de 40 000 € : 40 € de retenue de plus par an à la
SNCF, 264 € à la RATP, 196 € à l'électricité et au gaz, 100 € aux deux théâtres.

**Ce qui est déduit, et non lu.**

- *La RATP avant 1991.* Son règlement n'est pas au Journal officiel. Seule l'arrivée est lue : « de
  8,9 % à 7,85 % » (décret n° 91-226). La fiche lui prête les marches communes.
- *La SNCF en 1984.* Le décret vise les salaires versés à partir du 17 janvier ; la fiche compte
  toute l'année à 7 %, comme le cahier syndical, le salaire de janvier se versant en fin de mois.
- *La SNCF avant 1947.* Un cahier d'histoire syndical donne 5 % en 1911 et 6 % au 1er janvier 1947 ;
  le jour de la hausse n'est pas connu.
- *Les théâtres avant 1968 et les mines avant 1984.* Le taux de 6 %, lu dans les notices de
  décembre 1983, est prolongé en arrière.
- *La remise de 42 F par mois*, versée depuis février 1991 pour compenser la CSG, n'est pas comptée,
  comme à la fonction publique.

Au passage, la note des mines disait leur gestion passée à la Cnav : c'est la Caisse des dépôts qui
les gère (décret n° 46-2769, article 15), et la Cnav ne fait que les équilibrer depuis 2025.

Le détail et les sources : `docs/regimes.md`, « La retenue des agents de six régimes spéciaux », et
les notes de chaque période dans les fiches. Tests : `tests/test_retenue_des_regimes_speciaux.py`.
