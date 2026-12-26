# La liste de Grok : aucun régime ne manquait, deux métiers étaient mal rangés (26 décembre 2026)

Le propriétaire a donné la liste des régimes de retraite obligatoires faite par Grok.
Même méthode que pour Mistral et Gemini : chaque nom cherché dans les fiches, chaque
écart vérifié dans un texte ou un document officiel.

**Ce que Grok avait, et nous non : rien.** Il nomme 44 de nos 68 régimes en cours, et
aucun que nous n'ayons pas. Sa liste suit un tableau de l'Union Retraite, « Les régimes
de retraite en France » (mars 2026), qui dit, métier par métier, qui cotise où.

**Ce que sa source a fait trouver.** Les listes déjà confrontées disaient quels régimes
existent, aucune qui y cotise. Le tableau est maintenant recopié dans
`_listes_officielles.yaml`, et un test y confronte chacun de nos statuts. Deux erreurs :

- *Les pilotes, les hôtesses et les stewards* cotisaient chez nous à l'Agirc-Arrco en plus
  de leur caisse. Ils n'en relèvent pas : la CRPN est leur seule complémentaire. Leur
  fiche de paie portait de même deux contributions qu'ils ne doivent pas.
- *Les professeurs du privé sous contrat* recrutés depuis 2017 sont à l'Ircantec, et ceux
  d'avant étaient cadres, à l'Agirc, jusqu'en 2018. Nous les tenions tous pour des
  salariés non cadres.

**Ce que les relectures ont fait corriger en plus.** Un second Opus a relu ces règles cinq
fois, et chaque passe a trouvé des cas rares : la retraite additionnelle des professeurs
du privé, qui demande dix-sept ans d'enseignement depuis 2015, qui rend les cotisations en
une fois à qui ne les a pas, et qui ne compte que la part de l'enseignement ; leur
avantage temporaire, qui comptait toute la carrière ; et le retour après quelques mois
ailleurs, qui fait perdre leur régime aux professeurs, aux clercs de notaire et aux
agents de l'électricité et du gaz.

**Ce qui bouge dans le simulateur.** Pensions brutes par an, l'année du départ, au salaire
moyen sauf mention :

| Qui | Avant | Après |
|---|---|---|
| Steward né en 1963, de 28 à 63 ans | 53 310 € | 46 493 € |
| Hôtesse née en 1966, de 24 à 60 ans, 1,2 fois le salaire moyen | 56 551 € | 48 338 € |
| Pilote né en 1966, de 24 à 60 ans, 4 fois le salaire moyen | 167 534 € | 118 726 € |
| Professeure née en 1963, de 24 à 64 ans | 26 439 € | 27 989 € |
| Professeure née en 1993, recrutée en 2017, 64 ans | 51 704 € | 57 108 € |
| Professeure de 2007 à 2016 seulement, née en 1957, 67 ans | 30 001 € | 29 708 €, et 3 690 € une fois |
| Clerc de notaire né en 1980, salarié ailleurs d'avril à juin 2024, 64 ans | 35 947 € | 30 813 € |

**Le compte** ne change pas : 68 régimes en cours, 105 fiches.

**Ce que Grok dit de faux.** Le régime du port de Strasbourg est fermé depuis 2016, non
ouvert. Quatre caisses de retraite supplémentaire sont obligatoires, quand il les dit
toutes facultatives. Les petits régimes d'outre-mer ne s'éteignent pas : la Polynésie et la
Nouvelle-Calédonie comptent chacune plus de 60 000 cotisants. Le CESE n'admet plus de
nouveaux membres dans son régime depuis septembre 2023.

**Reste.**

- Les taux de complémentaire des maîtres du privé, de 1981 à 2007 (décret n° 80-6) : plus
  hauts que ceux du privé, que le modèle leur prête. La professeure née en 1963 y perd
  environ 1 500 € par an, celle née en 1950 environ 2 100 €. C'est l'étape suivante.
- Le service national fait avant d'entrer dans la fonction publique : la pension de l'État
  devrait le compter (L. 5 du code des pensions), le modèle ne le fait pas. Il le perd
  aussi quand un fonctionnaire parti trop tôt passe au régime général.
- La retraite additionnelle des professeurs du privé est gelée tant que son régime n'est
  pas en équilibre, et réversible à moitié ; le modèle la revalorise et ne la reverse pas.
- La fiche de paie du ministre du culte et celle du maître du privé suivent le profil du
  salarié du privé (`docs/limites/5-ante-bis-fiche-de-paie.md`).
- Les congés de maladie des vrais fonctionnaires ne comptent pas dans la durée de services
  qui ouvre leur pension : trouvé en chemin, non corrigé.

**Les taux de l'étape suivante, lus au décret n° 80-6.** Part de l'État et part minimale du
maître réunies, taux contractuels ; le taux d'appel s'y ajoute, réparti à proportion.

| Depuis | À l'Arrco (article 2) | À l'Agirc (article 3) |
|---|---|---|
| 10 janvier 1980 | 6,5 % (LEGIARTI000006455610 et 615) | 8 % |
| 1er janvier 1981 | 6,1 % (LEGIARTI000006455611) | 16 % du certifié ou de l'agrégé, 14 % du professeur de collège ou de l'adjoint d'enseignement, 8 % des autres échelles (LEGIARTI000006455616) |
| 1er janvier 1993 | 6,8 % (LEGIARTI000006455612) | mêmes taux ; le professeur des écoles à 16 %, le maître auxiliaire à 8 % (LEGIARTI000006455617) |
| 1er janvier 1994 | 7,4 % | l'auxiliaire à 10 %, puis 12 % en 1995, 13 % en 1996, 14 % en 1997 (LEGIARTI000006455618) |
| 1er janvier 1995 | 8 % | mêmes taux |
| 15 septembre 2002 | 8 % sous le plafond ; au-dessus, pour qui n'est pas cadre, 12 %, 14 % en 2004, 16 % en 2005 (LEGIARTI000006455613) | 16 % pour tous (LEGIARTI000006455619) |
| 7 février 2007 | ceux de l'accord (LEGIARTI000006455614) | ceux de la convention (LEGIARTI000006455620) |

Le modèle leur prête, hors taux d'appel, ceux du privé : à l'Arrco, 4 % jusqu'en 1995, puis de
4,5 % en 1996 à 6 % en 1999 ; à l'Agirc, 8 % jusqu'en 1993, puis de 10 % en 1994 à 16 % en
1999. Il ne connaît pas l'échelle du maître : il faudra en présumer une.

Le détail et les sources : `docs/regimes.md`, « la liste de Grok ». Tests :
`tests/test_listes_officielles.py`, `tests/test_regimes_du_navigant.py`,
`tests/test_regimes_des_maitres_du_prive.py`, `tests/test_retrep_moteur.py`,
`tests/test_retour_crpcen_ieg.py`.
