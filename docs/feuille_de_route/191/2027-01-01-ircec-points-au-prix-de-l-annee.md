# Les artistes-auteurs (IRCEC) : des points au prix de chaque exercice, au RAAP, au RACD et au RACL

Correction au titre de la règle 1 du projet, suite de
`2026-12-31-carpimko-points-au-prix-de-l-annee.md` et des notes du même jour : la même
erreur, chez les trois complémentaires de l'IRCEC, avec six autres que leurs textes ont
montrées.

## Ce qui était faux

- **Le rendement de l'année du départ, pour toute la carrière** : 6,00 % au RACL et 8,81 %
  au RACD, quand le premier rendait 8,1 % en 2012 et le second 10 % jusqu'en 2019. Au RAAP,
  les seules années au taux, depuis 2016.
- **L'exercice.** Le RAAP et le RACL appellent les revenus de l'année d'avant (décrets
  n° 62-420 et n° 61-1304) : le modèle prenait le prix, le plafond et la classe de l'année
  même, et cotisait l'année du départ, qui n'est jamais appelée.
- **Le taux aménagé du RAAP**, pour qui cotise au RACD ou au RACL : 4 % dès les revenus de
  2016, et non 2,5, 3 et 3,5 % jusqu'à ceux de 2018.
- **Les bornes en points** : au RACL, 20 points par an au moins (85 avant 2014) et 2 750 au
  plus ; au RACD, 10 000 par an au plus. Le modèle avait des plafonds en euros de 2026.
- **Le maximum de la carrière**, que rien ne comptait : 120 000 points au RACD, 90 000
  avant 2014, et 55 000 au RACL (règlements, articles 19 et 20).
- **Le versement unique du RACL** sous 850 points, lu en décembre et resté sans effet faute
  de points.
- **La pension déjà prise** suivait la règle générale, et non la valeur du point.

## Ce qui les remplace

- **Les valeurs publiées** de 2017 à 2026, et en 2014 : guides de la retraite, dont ceux de
  [2017](https://www.mobilis-paysdelaloire.fr/sites/default/files/p_files/ircec_2017guideretraite_g1ir032017.pdf)
  et de [2026](https://www.ircec.fr/wp-content/uploads/2026/02/guide-de-la-retraite-ircec.pdf),
  rapports d'activité, décrets annuels.
- **Au RACL de 2012 à 2016**, les rendements que trace la
  [Cour des comptes](https://www.ccomptes.fr/sites/default/files/2025-07/20250716-S2025-0834-Ircec.pdf).
- **Avant**, des ESTIMATIONS (`scripts/fetch/ircec_points.py`) : au RAAP, le prix se lit dans
  le décret, qui fixe la classe de six points, et sa valeur de service s'estime ; au RACL,
  trois jalons, les 2,24 F de 1964, 1996 et 2012 ; au RACD, 10 %.
- **Après 2026**, le prix et la valeur du point suivent les prix.
- La fiche `ircec_points_de_l_annee`, neuve, porte la règle et ses réserves.

## Ce qui bouge

Les complémentaires de l'IRCEC, en euros de 2026 par an, aux réglages ordinaires du site,
pour qui commence à 25 ans et part à 65 ans (né en 1945) ou à 67.

| Né le 15 mai | Au salaire moyen | Au double | Au quadruple |
|---|---|---|---|
| **Auteur lyrique**, 1945 | 6 739 → 11 111 € | 11 080 → 19 823 € | 19 762 → 37 238 € |
| 1959 | 9 622 → 11 934 € | 17 371 → 21 998 € | 30 822 → 40 166 € |
| 1990 | 16 748 → 16 387 € | 33 438 → 32 699 € | 59 388 → 58 765 € |
| **Auteur dramatique**, 1945 | 12 597 → 13 977 € | 22 795 → 25 553 € | 43 192 → 42 734 € |
| 1959 | 15 860 → 16 648 € | 29 848 → 31 423 € | 55 775 → 58 552 € |
| 1990 | 23 220 → 23 241 € | 46 381 → 46 412 € | 85 275 → 78 115 € |
| **Artiste-auteur**, 1945 | 2 398 → 2 401 € | 2 398 → 2 401 € | 2 398 → 2 401 € |
| 1959 | 5 861 → 5 627 € | 9 850 → 9 382 € | 13 731 → 13 295 € |
| 1990 | 17 403 → 16 889 € | 34 748 → 33 738 € | 54 579 → 54 263 € |

L'auteur lyrique né en 1959, au salaire moyen, passe de 32 069 à 34 382 € de pension entière,
+ 7,2 %. L'écrivain bouge comme l'artiste-auteur. Le petit auteur lyrique, né en 1960 et payé
un dixième du salaire moyen depuis trente ans d'âge, perd sa rente du RACL, 409 € par an,
pour un capital de 2 617 €.

Relu par un second Opus 5.6, qui a refait 72 carrières hors du moteur, sans écart, et
comparé 93 statuts avant et après : seuls les quatre statuts d'auteurs bougent. Il a trouvé
deux phrases fausses, corrigées, et l'arrondi du dernier point ci-dessous.

L'envoi a cassé un contrôle que la suite ne joue pas, « Propriétés du droit » (Z3) : la ligne
du RAAP s'ouvre en 1961, un an avant le décret, et l'arrondi au centième vaut pour tout
l'exercice 2021, quand l'arrêté est d'octobre. Textes relus, ce sont deux cas attendus
(`proprietes_attendues.yaml`). Le contrôle durait aussi dix minutes : selon ce qu'il a rangé
avant elle, Z3 s'enlise sur une question qu'il résout d'ordinaire en une seconde. Elle se
repose maintenant au bout de vingt secondes, sous une autre graine.

## Ce qui reste

- **Les valeurs d'avant 2014** du RACD et du RACL : à demander à la caisse, ou à lire aux
  Journaux officiels du 30 juin et du 28 novembre 1970, du 25 mars 1975 et du 26 avril 1977,
  que nos fac-similés n'ont pas. Les bornes en points y sont supposées aussi.
- **Passé 120 000 points**, le RACD n'appelle plus qu'une solidarité de 1 à 4 % (article 16) :
  le modèle prélève encore 8 %, ce qui grossit le compte notionnel, non la pension. Les
  solidarités du RACL au-delà de 2 750 points n'y sont pas non plus.
- **Deux métiers d'auteur la même année**, de 2016 à 2019 : le RAAP arrondit à l'unité ses
  deux taux à part, quand la caisse arrondit leur somme, un point par an au plus.
- Non servis, parce qu'ils se demandent : le remboursement du RACD sous 900 points, le taux
  réduit de 4 % que le RAAP ouvre aux petits revenus, la cotisation volontaire du RACL.
- L'article 23 du RAAP arrête la cotisation à l'âge du taux plein « ou » au départ : le modèle
  retient le départ. En 1964 et 1965, le RACD appelait les droits de l'année d'avant.
- Les valeurs de 2027, que la caisse publiera en début d'année.
