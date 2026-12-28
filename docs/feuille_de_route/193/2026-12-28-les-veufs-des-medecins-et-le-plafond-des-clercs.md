# Les veufs et veuves des médecins morts avant l'été 2026, et le plafond des clercs de notaire (action 193, 28 décembre 2026)

Suite de `2026-12-28-la-minoration-des-medecins.md`, dont les restes valent encore, hors la réversion d'avant 2026. Les sites de la CRPCEN, de la Caisse des dépôts (Banque de France), de l'Ircantec,
de la CNRACL et de la Cnav ont rouvert le 28 décembre à dix heures ; leurs pages répondent à une dizaine de questions des fiches.

**La réversion des médecins.** Le modèle ne servait rien de la complémentaire ni de l'ASV au conjoint d'un médecin mort avant le
18 juillet 2026, faute d'avoir lu les statuts, que le Journal officiel ne publie que par leurs modifications. Il les sert depuis 1981 :

- la caisse publie la même règle en 2008, 2009, 2011, 2016, 2021 et 2024 : 60 % de la complémentaire, 50 % de l'ASV, à soixante ans,
  après deux ans de mariage, partagés avec l'ex-conjoint non remarié, perdus au remariage ;
- l'arrêté du 7 janvier 2025, publié le 10, porte l'âge de soixante à soixante-deux ans (JORFARTI000050962838, II, 2°, et IV, 4°) : la
  note du 22 novembre (`130/2026-11-22-reversion-de-la-carmf.md`) le citait sans l'y avoir vu. Le modèle lit l'âge à la date où la
  réversion prend effet (`age_minimum_releve`), et non au décès ;
- avant 1981, la caisse ne donne que des morceaux (50 % jusqu'en 1972, 55 % ensuite, un point de plus par an depuis 1977 ; soixante ans
  depuis 1978 à la complémentaire, depuis l'arrêté du 11 mars 1981 à l'ASV) : ces décès restent non servis, et leur ligne le dit.

**Le plafond des clercs de notaire.** Leur pension majorée pour enfants ne dépasse pas leur salaire moyen (décret n° 90-1215,
article 97). Le modèle laissait la surcote au-dessus du plafond, en attendant la caisse. Elle écrit que la pension se calcule « salaire
annuel moyen x taux de pension x éventuel taux de décote ou de surcote », et que son montant, « augmenté de la majoration enfants, ne
peut pas dépasser le montant du salaire » : la surcote y compte.

**Ce qui bouge**, en euros bruts par an :

| | avant | après |
|---|---:|---:|
| veuve née en 1948 d'un médecin né le 15 mars 1945, parti à 65 ans en avril 2010, mort le 10 juin 2020, complémentaire | 0 | 7 821,32 |
| la même, ASV | 0 | 6 972,38 |
| la même, base : la majoration de 11,1 % des petites pensions tombe, ses réversions passant le plafond | 4 949,18 | 4 454,71 |
| veuve née en juin 1955 d'un médecin né le 1er juin 1950, parti à 62 ans en juin 2012, mort le 10 mars 2015, complémentaire | 0 | 8 013,03 |
| la même, ASV | 0 | 5 851,23 |
| clerc né en janvier 1955, entré en janvier 1975, parti à 67 ans, trois enfants | 49 985,56 | 45 441,41 |

Les médecins, entrés à 30 ans, ont gagné toute leur vie deux fois le salaire moyen ; le clerc suit le profil de carrière que le
formulaire propose, autour du salaire moyen. Quatre exemples publiés entrent dans
`tests/temoins/exemples_officiels.yaml`, et le modèle les rend : la surcote de Karima, la décote de Catherine et la surcote parentale de
Nathalie (CRPCEN), et l'exemple refait de la CNRACL, né le 1er janvier 1966.

**Ce que les sites ont dit d'autre**, noté dans les fiches :

- Banque de France : la majoration pour enfants et la surcote tiennent sous le traitement, comme le modèle le servait ; rien sur la
  surcote des parents, dont l'âge reste présumé.
- Cnav, circulaire n° 2022-26 : l'exemple d'un minimum contributif « écrêté : 134,7 euros » confirme la division du dépassement par 1,10
  à qui a la majoration pour enfants. Rien sur la surcote des parents dans le plafond de L. 173-2.
- CNRACL : la page de la surcote suit la suspension de 2026, aux âges du modèle ; un exemple d'avant y reste, qui donne à l'assuré
  né en 1964 la surcote des parents que la table de la page lui refuse.

**Ce qui reste, lu au passage.**

- L'instruction de la Sécurité sociale n° 2023/189 et la page de la CNRACL sur la revalorisation servent la hausse du 1er janvier aux
  seules pensions prises avant ce jour : la pension prise le jour même n'en a pas, aussi chez les fonctionnaires.
- La CRPCEN publie sa retraite anticipée pour handicap, un tiers de plus au prorata, et sa surcote à temps partiel « en proportion »
  du temps de travail : le modèle ne sert ni l'une ni l'autre.
- La réversion de la base des libéraux qui prend effet avant 2004 n'est pas servie, quand ses textes sont lus (fiche
  `reversion_cnavpl`).
- Les années d'invalidité du médecin conventionné donnent des points d'ASV (règlement de l'ASV, article 4) : c'est l'étape suivante.
