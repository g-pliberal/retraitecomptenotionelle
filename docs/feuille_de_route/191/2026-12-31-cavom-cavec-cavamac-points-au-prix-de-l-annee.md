# Les complémentaires de la CAVOM, de la CAVEC et de la CAVAMAC : chaque année achète ses points à son prix

Correction au titre de la règle 1 du projet, suite de
`2026-12-31-carpimko-points-au-prix-de-l-annee.md` : même défaut, même remède. Le
31 décembre 2026, les six autres caisses que cette note nommait sont contrôlées ;
toutes ont le défaut, sur tout ou partie de la carrière.

| Caisse | Ce qui était au rendement de l'année du départ | Où elle en est |
|---|---|---|
| CAVOM (officiers ministériels) | depuis 2016, à 6,12 % | corrigée ici |
| CAVEC (experts-comptables) | toute la carrière, à 8,33 % | corrigée ici |
| CAVAMAC (agents d'assurance) | toute la carrière, à 5,04 % | corrigée ici |
| CNBF (avocats), complémentaire | 1979 à 2016, à 8,5 % | corrigée le même jour, avec son taux d'avant 2015 : `2026-12-31-cnbf-points-au-prix-de-l-annee.md` |
| CARPV (vétérinaires) | avant 2001, à 7,01 % | corrigée le même jour : `2026-12-31-carpv-points-d-avant-2001.md` |
| CPRN (notaires), section C | avant 2004, à 4,49 % | le prix du point n'est publié nulle part |

## Ce qui les remplace

- **Le prix du point** (`salaire_reference`). À la CAVOM jusqu'en 2015 et à la CAVEC,
  la première classe du décret annuel divisée par ses points ; à la CAVOM depuis 2016,
  la « valeur d'achat du point » que porte le décret lui-même ; à la CAVAMAC, le
  coefficient de référence de la caisse (2009, 2018, 2023 à 2027), et la valeur de
  service divisée par 5,04 % les autres années depuis 2005.
- **La valeur de service**, à la CNAVPL et à la Direction de la sécurité sociale
  ([document n° 11](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-1139.pdf)
  et [n° 11 bis](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-1140.pdf) de
  la séance du COR du 8 avril 2009), au COR en 2018, aux guides et brochures des caisses.
- Trois récupérateurs les saisissent (`scripts/fetch/cavom_points.py`,
  `cavec_points.py`, `cavamac_points.py`), sept sources de `verifier_donnees.py` les
  confrontent.
- **Les classes**, refaites sur la grille de 2009 que donne le document n° 11 bis : ses
  bornes de revenu à la CAVOM et à la CAVEC ; à la CAVEC, la grille A à H appelée au
  1er janvier 2009 et non en 2008, comme la CNAVPL l'écrit ; les montants de 1980 à 1983
  et de 1989, lus au fac-similé. Avant 2009, le revenu est celui de l'avant-dernière
  année, que la CNAVPL dit de règle, et les bornes celles de 2009 ramenées au plafond de
  cette même année : un revenu qui suit le plafond garde sa classe.

**Les cas types de l'administration ressortent.** En 2009, un et deux plafonds de revenu
achètent 2 et 28 points d'alors à la CAVOM, 284 et 708 à la CAVEC, et les commissions
d'un plafond 334,43 points à la CAVAMAC : les tests les posent, et le modèle les rend.

## Ce qui bouge

La complémentaire seule, en euros de 2026 par an, aux réglages ordinaires du site,
installée à 25 ans.

| Née le 15 mai | Départ | CAVOM, salaire moyen | CAVOM, au double | CAVEC, salaire moyen | CAVEC, au double | CAVAMAC, salaire moyen |
|---|---|---|---|---|---|---|
| 1945 | 65 ans | 7 315 → 4 540 € | 31 276 → 26 623 € | 15 162 → 14 986 € | 28 860 → 28 002 € | 10 385 → 11 656 € |
| 1959 | 67 ans | 8 928 → 7 124 € | 32 461 → 25 582 € | 17 245 → 18 671 € | 43 027 → 40 560 € | 12 514 → 12 937 € |
| 1965 | 67 ans | 9 632 → 8 678 € | 29 559 → 24 532 € | 18 553 → 19 159 € | 46 309 → 42 917 € | 12 984 → 13 262 € |
| 1980 | 67 ans | 13 078 → 13 093 € | 28 709 → 27 187 € | 23 257 → 23 646 € | 55 410 → 55 246 € | 14 257 → 14 187 € |

À la CAVOM, la baisse vient des classes. En 2009, l'administration met le revenu d'un
plafond dans la classe spéciale, de 2 points ; la grille de 2014, que le modèle ramenait,
l'y mettait en classe B, de 8. Et le revenu de l'avant-dernière année retarde le passage
d'une classe à l'autre. Le sens est sûr, le montant ne l'est pas : de 1980 à 2008, le
salaire moyen est juste à ce seuil, et les bornes de ces années ne sont publiées nulle
part. Vingt-trois tests figeaient l'ancien calcul ; ils se posent désormais sur les
décrets, les guides des caisses et les cas types de 2009.

Relu deux fois par un second Opus 5.6, qui a refait dix carrières hors du moteur, au
dixième d'euro près. Ses remarques sont reprises : les cinq décrets de la CAVEC, la classe
A de la CAVOM de 1980 à 1986, l'année du revenu et le plafond qui lui répond, la CAVEC
d'avant 1980 bornée à la classe 5.

## Ce qui reste

- Les bornes de revenu d'avant 2009, et l'année du revenu, aux statuts, au Bulletin
  officiel. La valeur de service de la CAVOM d'avant 2000, de la CAVAMAC d'avant 2005.
- La CAVEC majore toute la pension au-delà de 65 ans, quand ses statuts de 2008 à 2018 ne
  majorent que les points acquis avant : les points d'une année sont maintenant connus.
- La CAVAMAC d'avant juillet 2011 : la CNAVPL donne en 2009 des coefficients de 0,72 à
  60 ans à 0,93 à 64 ans, et 5 % de plus par an de 65 à 69 ans ; la fiche sert 0,75 à
  0,95 et rien après 65 ans.
- La Cipav : ses bornes d'avant 2013 sont celles de 2019 ramenées, quand le document
  n° 11 bis donne celles de 2009 ; ses décrets de 1979 à 1983 sont au dépôt, non saisis.
