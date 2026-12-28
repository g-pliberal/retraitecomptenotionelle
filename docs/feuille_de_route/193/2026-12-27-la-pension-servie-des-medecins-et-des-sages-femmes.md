# La prestation supplémentaire des médecins et des sages-femmes suit son décret (action 193, 27 décembre 2026)

Suite de `2026-12-27-la-revalorisation-du-jour-du-depart.md`, qui laissait les pensions en points en reste. L'action 191 avait
fait la même chose pour les chirurgiens-dentistes, les auxiliaires médicaux et les directeurs de laboratoire.

**La règle.** Chez les soignants conventionnés, la prestation supplémentaire (ASV) vaut un nombre de points multiplié par une
valeur que fixe un décret. Cette valeur « peut varier selon l'année durant laquelle les points ont été acquis et selon l'année
de liquidation de la pension » (L. 645-5 du code de la sécurité sociale). Elle vaut pour l'exercice, et une pension en cours
baisse avec elle. Le modèle, lui, servait à ces pensions la hausse générale des retraites.

Pour les médecins (décret n° 2011-1644, article 4), en euros par point :

| Exercice | Points d'avant 2006, pension prise avant 2011 | Points depuis 2006, ou pension prise de 2011 à 2016 | Pension prise depuis 2017 |
|---|---|---|---|
| jusqu'au 30 juin 2012 | 15,55 | 15,55 | |
| 2nd semestre 2012 | 15,25 | 13 | |
| 2013 | 14,80 | 13 | |
| 2014 | 14,40 | 13 | |
| 2015 à 2020 | 14 | 13 | 11,31 |
| 2021 | 14,06 | 13,05 | 11,36 |
| 2022 | 14,21 | 13,19 | 11,48 |
| 2023 et 2024 | 14,49 | 13,45 | 11,71 |
| depuis 2025 | 14,63 | 13,58 | 11,82 |

La CARMF publie le même tableau pour 2012 à 2015
([rapport du directeur de 2012](https://www.carmf.fr/doc/documents/rapport/rapport-du-directeur-2012.pdf), p. 83).

**Avant 1999, le point des médecins n'est plus estimé.** Le même rapport publie le tarif de la consultation au 1er janvier de
chaque année, qui est la valeur du point jusqu'en 1993 (décret n° 72-968, article 2) : 20 F en 1972, 40 F en 1980, 70 F en 1985,
85 F en 1988, 90 F en 1991, 100 F en 1993. Le point suit ensuite les hausses des pensions, jusqu'à 106,14 F en 1998, et le
décret du 26 mars 1999 le ramène à 102 F, « en diminution de 3,9 % par rapport à celle de 1998 » (p. 68). Le modèle portait 85 F
de 1990 en arrière sur les prix, puis interpolait de 100 à 102 F. C'est la seconde lecture qui l'a vu.

Pour les sages-femmes (décret n° 2011-2002, article 2), le point reste à 6,10 €, sauf pour les points d'avant 2006 des pensions
prises avant 2012, revalorisés chaque 1er avril : 6,23 € en avril 2012, 7,70 € en avril 2026.

**Ce qui bouge**, en euros bruts par an, pour des femmes au salaire moyen :

| Qui | Au départ | En 2026, avant | En 2026, après |
|---|---|---|---|
| Médecin née en 1935, partie en 2000 | 12 837 | 18 818 | 12 077 |
| Médecin née en 1943, partie en 2008 | 15 258 | 19 412 | 14 298 |
| Médecin née en 1948, partie en 2013 | 12 558 | 14 920 | 13 118 |
| Médecin née en 1951, partie en 2018 | 13 990 | 16 262 | 14 621 |
| Sage-femme née en 1945, partie en 2010 | 2 855 | 3 592 | 3 488 |
| Sage-femme née en 1950, partie en 2015 | 3 404 | 4 020 | 3 404 |

Au départ, la prestation de deux groupes change. Prise du 1er janvier au 30 juin 2012, elle se compte à 15,55 € le point et non à
13 € : née en janvier 1947 et partie en février 2012, la médecin a 15 062 € par an au lieu de 12 592, puis 13 € le point en
juillet. Prise avant avril 1999, elle suit la vraie valeur du point : partie en 1985, 4 184 € par an au lieu de 4 363 ; partie
en 1998, 12 484 € au lieu de 11 950.

La pension de base d'un ancien salarié ou artisan devenu médecin bouge avec elle, parce que trois règles regardent le total des
pensions :

- la majoration de septembre 2023, que le total plafonne : née en février 1939, salariée jusqu'à 54 ans, partie en 2001, la
  médecin touche en 2026 du régime général 9 264 € au lieu de 8 083 ;
- le plafond du minimum contributif, pour qui part de janvier à juin 2012 : née en janvier 1950, salariée jusqu'à 48 ans, partie
  en février 2012, 2 766 € au lieu de 3 349 ;
- la hausse de janvier 2020, selon le total de décembre 2019 : 0,7 % au plus.

La pension servie des trois professions de l'action 191 passe de la fiabilité « estimée » à « moyenne », celle que la liquidation
donne à la valeur du point.

**Ce qui est approché.** Les valeurs des sages-femmes d'avril 2014 à mars 2024 ne sont pas lues : le modèle porte celle de 2013
par les prix de l'année écoulée, règle que suivent les deux dernières hausses que la caisse publie, et arrive en 2024 à 7,52 €
quand elle écrit 7,4955 €. Du 1er janvier au 27 mars 1999, il garde aux médecins la valeur de 1998, comme leur caisse l'écrit,
sans la hausse de 1,2 % que le texte alors en vigueur donnait. Après 2026, aucun texte ne dit la suite : les valeurs des
médecins suivent les prix, comme celle du régime, et la hausse d'avril des sages-femmes continue.

**Le moteur.** La grille d'une fiche distinguait deux classes de liquidation ; elle en prend autant que le décret en écrit
(`selon_la_liquidation`), et les trois fiches de l'action 191 passent à cette forme sans rien changer aux montants. Fiches
nouvelles : `asv_medecins_valeur_de_service`, `asv_sages_femmes_valeur_de_service`. Tests : `tests/test_asv_pension_servie.py`,
`tests/test_asv_tranches.py`.

**Reste** :

- la réversion des médecins partis avant 2006 : ses 300 premiers points gardent 15,55 € (décret n° 2011-1644, article 5), 138 €
  par an de plus au plus en 2026 pour le conjoint survivant ;
- les pensions en points dont la valeur n'est écrite que dans la fiche du régime : les débitants de tabac, les agents généraux
  d'assurance, les artistes auteurs. La hausse générale leur est servie à tort ;
- celles dont la fiche n'a pas de valeur du point : auxiliaires médicaux (Carpimko), experts-comptables (Cavec), auteurs
  dramatiques et compositeurs, conjoints du bâtiment, additionnel des maîtres du privé, Nouvelle-Calédonie, tranche B de la
  Polynésie. La hausse générale leur reste servie, faute de mieux ; de même les mines d'avant juillet 1992 ;
- les départs d'avant avril 1983 dans dix complémentaires libérales, celle et l'ASV des médecins comprises : le modèle y compte
  le taux plein à 67 ans, et retire 10 % à qui part à 65 ;
- les médecins partis avant 1981 : leurs années comptent 24,12 points et non 30,16 (décret n° 81-274), 25 % de trop au modèle ;
- les cotisations des médecins d'avant 2012 : le rapport de la CARMF les publie année par année depuis 1960 (p. 78), quand la
  fiche porte par les prix des tarifs que ce rapport dément pour 1985, 1995 et 1999 ;
- la page de résultats : sous le tableau « Système 1, de votre départ à aujourd'hui », elle range encore ces valeurs parmi celles
  que le modèle prolonge « par la règle du régime général ».
