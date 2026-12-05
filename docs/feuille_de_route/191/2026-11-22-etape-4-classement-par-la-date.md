# Étape 4 de la note 0009, deuxième session, suite : les renvois sans texte, classés par le poids de leur date

**Reprise, au 22 novembre 2026.** Les 294 renvois d'un régime à une fiche
qui ne citent aucun texte sont classés par ce que changerait leur date
décalée d'un an : l'étape corrige des dates, et ce classement remplace,
pour l'ordre des lots, celui de la note du même jour qui ôtait le renvoi.
Les lots prennent les trente premiers des 81 renvois dont la date déplace
des pensions, six par six, chacun lu au texte et relu sur Opus par une
autre session. Le rangement prend les 213 autres. Parmi eux, 132 ouvrent
leur suite de périodes : on vérifie au texte le renvoi lui-même et la date
de création du régime, en commençant par les plus lourds de l'autre note.
Les deux attendent la réponse du propriétaire sur les deux axes des
fichiers de régime, puis le tour sur `main`.

Le 22 novembre 2026, au matin, sur Opus 5.5, après une relecture à froid
de la note 0009 par une autre session. Elle concluait « ajuster, pas
changer », mais jugeait que le premier classement mesurait la mauvaise
chose : il ôtait le renvoi, quand l'étape corrige des dates. Ainsi le
salaire de référence de 1994 a sans doute déjà sa date juste. Quant aux
abattements de l'Arrco et d'Agirc-Arrco, ils pesaient par l'écart au
défaut des interrupteurs, que l'on sait faux. Elle notait aussi que les
fichiers de régime mêlent les deux axes, la date d'effet et la génération,
en périodes annuelles : la question va au propriétaire. Aucun fichier du
dépôt n'est touché hors ces deux notes. Le script (`poids_date.py`,
`classer_date.py`) et le tableau complet (`classement_date.csv`) sont dans
les fichiers du projet (`architecture/191-etape-4b-classement/`).

**La mesure.** Pour chaque renvoi, dans sa seule suite de périodes, deux
copies du paquet du jour. Dans la première, la bascule est retardée d'un
an : les périodes de la série reprennent le champ de la période d'avant, et
son repli pour l'âge d'ouverture, l'âge du taux plein et la durée requise ;
on mesure les départs de l'année de la bascule. Dans la seconde, elle est
avancée d'un an : les périodes d'avant prennent le champ de la série et son
repli ; on mesure les départs de l'année d'avant. Quinze carrières par
sens, de l'affiliation type du régime (55, 60, 62, 65 et 67 ans ; début à
18, 22 et 30 ans). Le poids est celui de l'autre note : l'effectif du
régime fois l'écart relatif moyen de la pension du scénario 1, chaque écart
plafonné à 100 %, chaque cas d'avant 1990 compté au centième, divisé par le
nombre de cas. Les effectifs et les quatre hypothèses sont les mêmes.

**Ce que cela dit.** Le poids dit l'enjeu de la date, non la chance qu'elle
soit fausse : le salaire de référence de 1994 reste en tête, décalé d'un an
il bouge 18 cas sur 30 de 3,7 % en moyenne, et sa date se vérifie vite.

**Le partage.** 81 renvois ont une date qui déplace des pensions.
132 ouvrent leur suite : ils n'ont pas de bascule à décaler, leur date est
la création du régime ou de la tranche. 81 autres ont une date qui ne
change rien aux cas mesurés. Des 100 renvois que l'autre note rangeait,
91 restent sans effet et 9 remontent : les durées requises de 2008 et 2009
des sept régimes spéciaux (IEG, SNCF, CRPCEN, RATP, Banque de France,
Comédie-Française, Opéra), où la réforme change la durée propre de la
période, l'assiette plancher des exploitants de 1990 et les classes de
l'Ircec de 1981.

**Ce qui change dans les trente.** Dix-sept restent. Sortent la durée
requise du régime général de 1983 et la décote par génération de 1972, dont
la date ne change rien, et les abattements de l'Arrco de 1961 et
d'Agirc-Arrco de 2019, qui ouvrent leur suite. Entrent la durée requise des
exploitants agricoles, de la fonction publique de l'État et de la CNRACL
de 2004, la décote de la CNAVPL de 2004, la surcote de l'Ircantec de 2010,
l'abattement de la Carmf de 2000 et la décote de la CRPCEN de 2008.

**Les trente dont la date pèse le plus.**

| Rang | Régime | Renvoi | Bascule | Cas qui bougent | Écart moyen | Effectif | Rang à la première mesure | Exemple (pension annuelle) |
|---|---|---|---|---|---|---|---|---|
| 1 | regime_general | `salaire_reference_par_generation` | 1994 | 18 sur 30 | 3,666 % | 14 744 736 | 1 | bascule retardée, né en 1932, début à 22 ans, parti en 1994 à 62 ans : 13 841 € puis 12 747 € |
| 2 | regime_general | `surcote_bareme` | 2004 | 5 sur 30 | 1,618 % | 14 744 736 | 3 | bascule retardée, né en 1937, début à 18 ans, parti en 2004 à 67 ans : 18 793 € puis 21 689 € |
| 3 | fonction_publique_etat | `bareme_decote` | 2004 | 7 sur 30 | 4,782 % | 1 641 380 | 6 | bascule retardée, né en 1949, début à 22 ans, parti en 2004 à 55 ans : 19 857 € puis 14 148 € |
| 4 | msa_non_salaries | `meilleures_annees_non_salaries` | 2026 | 30 sur 30 | 6,766 % | 1 023 064 | 13 | bascule avancée, né en 1960, début à 18 ans, parti en 2025 à 65 ans : 26 461 € puis 29 827 € |
| 5 | msa_non_salaries | `duree_requise_par_generation` | 2004 | 18 sur 30 | 6,269 % | 1 023 064 | 46 | bascule retardée, né en 1949, début à 18 ans, parti en 2004 à 55 ans : 8 349 € puis 11 217 € |
| 6 | cnracl | `bareme_decote` | 2004 | 7 sur 30 | 4,532 % | 1 393 246 | 7 | bascule retardée, né en 1949, début à 22 ans, parti en 2004 à 55 ans : 18 037 € puis 12 851 € |
| 7 | msa_salaries | `salaire_reference_par_generation` | 1994 | 18 sur 30 | 3,701 % | 1 678 770 | 9 | bascule retardée, né en 1932, début à 22 ans, parti en 1994 à 62 ans : 13 662 € puis 12 569 € |
| 8 | regime_general | `duree_proratisation_par_generation` | 1994 | 4 sur 30 | 0,304 % | 14 744 736 | 12 | bascule retardée, né en 1939, début à 22 ans, parti en 1994 à 55 ans : 5 646 € puis 5 478 € |
| 9 | msa_salaries | `surcote_bareme` | 2004 | 5 sur 30 | 1,63 % | 1 678 770 | 18 | bascule retardée, né en 1937, début à 18 ans, parti en 2004 à 67 ans : 18 594 € puis 21 490 € |
| 10 | cnavpl | `decote_par_generation` | 2004 | 15 sur 30 | 5,929 % | 460 991 | 39 | bascule retardée, né en 1944, début à 30 ans, parti en 2004 à 60 ans : 6 420 € puis 7 731 € |
| 11 | fonction_publique_etat | `duree_requise_par_generation` | 2004 | 8 sur 30 | 1,482 % | 1 641 380 | 44 | bascule avancée, né en 1948, début à 22 ans, parti en 2003 à 55 ans : 19 382 € puis 18 170 € |
| 12 | msa_salaries | `duree_requise_par_generation` | 1994 | 2 sur 30 | 1,434 % | 1 678 770 | 28 | bascule retardée, né en 1939, début à 22 ans, parti en 1994 à 55 ans : 5 646 € puis 7 194 € |
| 13 | fonction_publique_etat | `surcote_bareme` | 2004 | 4 sur 30 | 1,4 % | 1 641 380 | 22 | bascule retardée, né en 1939, début à 18 ans, parti en 2004 à 65 ans : 25 582 € puis 29 420 € |
| 14 | msa_non_salaries | `surcote_points` | 2004 | 7 sur 30 | 2,242 % | 1 023 064 | 14 | bascule retardée, né en 1937, début à 18 ans, parti en 2004 à 67 ans : 14 276 € puis 12 000 € |
| 15 | cnracl | `duree_requise_par_generation` | 2004 | 8 sur 30 | 1,482 % | 1 393 246 | 48 | bascule avancée, né en 1943, début à 30 ans, parti en 2003 à 60 ans : 16 676 € puis 15 634 € |
| 16 | organic | `salaire_reference_par_generation` | 1994 | 18 sur 30 | 3,259 % | 601 234 (hypothèse) | 15 | bascule retardée, né en 1932, début à 30 ans, parti en 1994 à 62 ans : 5 554 € puis 5 148 € |
| 17 | cnracl | `surcote_bareme` | 2004 | 4 sur 30 | 1,4 % | 1 393 246 | 23 | bascule retardée, né en 1939, début à 18 ans, parti en 2004 à 65 ans : 21 964 € puis 25 258 € |
| 18 | cancava | `salaire_reference_par_generation` | 1994 | 18 sur 30 | 2,621 % | 601 234 (hypothèse) | 19 | bascule retardée, né en 1932, début à 30 ans, parti en 1994 à 62 ans : 6 922 € puis 6 516 € |
| 19 | ircantec | `surcote_points` | 2010 | 8 sur 30 | 0,665 % | 2 108 941 | 37 | bascule avancée, né en 1942, début à 18 ans, parti en 2009 à 67 ans : 24 464 € puis 25 341 € |
| 20 | rco_artisans | `abattement_points` | 2008 | 12 sur 30 | 2,321 % | 601 234 (hypothèse) | 27 | bascule retardée, né en 1953, début à 30 ans, parti en 2008 à 55 ans : 7 745 € puis 8 707 € |
| 21 | organic | `surcote_bareme` | 2004 | 5 sur 30 | 1,733 % | 601 234 (hypothèse) | 29 | bascule retardée, né en 1937, début à 18 ans, parti en 2004 à 67 ans : 15 223 € puis 17 652 € |
| 22 | cancava | `surcote_bareme` | 2004 | 5 sur 30 | 1,388 % | 601 234 (hypothèse) | 38 | bascule retardée, né en 1937, début à 18 ans, parti en 2004 à 67 ans : 18 977 € puis 21 406 € |
| 23 | msa_non_salaries | `bareme_points` | 1990 | 18 sur 30 | 0,704 % | 1 023 064 | 10 | bascule retardée, né en 1935, début à 30 ans, parti en 1990 à 55 ans : 2 122 € puis 2 070 € |
| 24 | cnavpl | `surcote_points` | 2004 | 5 sur 30 | 1,292 % | 460 991 | 33 | bascule retardée, né en 1937, début à 18 ans, parti en 2004 à 67 ans : 16 609 € puis 14 613 € |
| 25 | organic | `duree_requise_par_generation` | 1994 | 2 sur 30 | 0,958 % | 601 234 (hypothèse) | 64 | bascule retardée, né en 1939, début à 18 ans, parti en 1994 à 55 ans : 6 822 € puis 8 101 € |
| 26 | cancava | `duree_requise_par_generation` | 1994 | 2 sur 30 | 0,958 % | 601 234 (hypothèse) | 63 | bascule retardée, né en 1939, début à 18 ans, parti en 1994 à 55 ans : 8 493 € puis 10 085 € |
| 27 | msa_salaries | `duree_proratisation_par_generation` | 1994 | 4 sur 30 | 0,306 % | 1 678 770 | 47 | bascule retardée, né en 1939, début à 22 ans, parti en 1994 à 55 ans : 5 646 € puis 5 478 € |
| 28 | ircantec | `age_taux_plein_par_generation` | 2011 | 6 sur 30 | 0,226 % | 2 108 941 | 53 | bascule avancée, né en 1955, début à 18 ans, parti en 2010 à 55 ans : 12 033 € puis 12 493 € |
| 29 | carmf_complementaire | `abattement_points` | 2000 | 14 sur 30 | 4,986 % | 92 648 | 55 | bascule retardée, né en 1945, début à 18 ans, parti en 2000 à 55 ans : 21 955 € puis 26 204 € |
| 30 | crpcen | `bareme_decote` | 2008 | 9 sur 30 | 6,333 % | 70 377 | 52 | bascule retardée, né en 1941, début à 18 ans, parti en 2008 à 67 ans : 24 079 € puis 32 506 € |

Les lots suivent cet ordre, six par six ; les rangs 31 à 81 attendent le
point d'arrêt.
