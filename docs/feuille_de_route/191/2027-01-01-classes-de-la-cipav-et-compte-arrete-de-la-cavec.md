# La Cipav et la CAVEC : les bornes des classes, le revenu qui range, les débutants et le report

Correction au titre de la règle 1 du projet : trois écarts relevés le 31 décembre 2026 dans
les notes de cette action, vérifiés dans les textes avant d'être corrigés. Règles :
`cotisation_par_classes_liberales` et `surcote_par_age_seul`.

## Ce qui était faux

- **Cipav, les bornes des classes d'avant 2019** étaient celles de 2019 ramenées au plafond.
  La première classe s'y arrêtait vers 26 000 € ; elle allait à 39 810 € en 2008, 40 605 € en
  2009 et encore 41 050 € en 2013, avant de tomber à 26 420 € en 2014. Au salaire moyen, le
  modèle cotisait donc une classe trop haut, jusqu'à doubler les points.
- **Cipav, l'année du revenu** : le modèle rangeait l'assuré sur le revenu de l'année même. Les
  statuts disent « de l'avant-dernière année » jusqu'en 2015 (article 3.4).
- **Cipav, la valeur du point d'avant 2011** était celle de 2011 ramenée par les prix.
- **CAVEC, le report après 65 ans** : jusqu'au 4 septembre 2018, la majoration ne porte que sur
  « le compte de points arrêté au 31 décembre de l'année du 65e anniversaire » (statuts, article
  3.14), puis « à la fin du trimestre » depuis le 24 février 2012. Le modèle majorait tout.
- **Les débutants dispensés**, sans cotisation ni points, n'étaient pas servis.
- **Une première année incomplète** rangeait l'assuré, un ou deux ans après, comme s'il l'avait
  gagnée en entier. C'était aussi vrai à la CAVOM et à la CARPV.

## Ce qui les remplace

- **Les bornes publiées de 2008 à 2022** : guides de la caisse, Direction de la sécurité sociale
  ([COR, 8 avril 2009, document n° 11 bis](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-1140.pdf)),
  ordre des architectes, Syndicat français des ostéopathes, GERESO. Avant 2008, aucune n'est
  publiée : celles de 2008 suivent le plafond de l'année du revenu (CONVENTION).
- **Les six décrets annuels qui manquaient**, 1979 à 1983 et 1989, lus au fac-similé.
- **Le revenu d'il y a deux ans jusqu'en 2015**, sans régularisation, comme la caisse le faisait.
  La Cour de cassation l'a jugé contraire au droit (25 janvier 2018, n° 17-10.833) : le modèle
  suit la caisse.
- **Le point** de 2000 à 2009, tiré du rendement que la CNAVPL publiait, 16,10 % en 2000 et
  9,98 % en 2009 : 24,65 € en 2009, comme l'écrit le guide de la caisse.
- **Les débutants** ([document n° 11](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-1139.pdf),
  annexe 3, et guides de la caisse). À la Cipav : quatre trimestres avant trente ans jusqu'en
  2006, rien en 2007 et 2008, la première année civile à tout âge de 2009 à 2018, puis en 2019
  sous le plafond seulement, et rien depuis 2020. À la CAVEC : la première année avant trente ans
  jusqu'en 2007, SUPPOSÉ en quatre trimestres civils et depuis 1957.
- **`surcote_compte_arrete`**, champ nouveau, arrête les points majorés de la CAVEC.

## Ce qui bouge

La complémentaire seule, en euros de 2026 par an : homme né le 15 mai, installé à 25 ans, sans
enfant.

| Cipav, né en | Départ | Au salaire moyen | Au double | Au quadruple |
|---|---|---|---|---|
| 1945 | 65 ans | 8 582 → 4 242 € | 33 200 → 22 891 € | 38 177 → 38 655 € |
| 1950 | 65 ans | 9 778 → 5 095 € | 36 500 → 24 330 € | inchangée |
| 1959 | 67 ans | 9 525 → 6 731 € | 33 972 → 24 766 € | 52 990 → 48 809 € |
| 1965 | 67 ans | 10 391 → 8 418 € | 31 545 → 25 900 € | 59 251 → 54 030 € |
| 1980 | 67 ans | 12 737 → 12 059 € | 34 582 → 32 509 € | 76 079 → 72 280 € |
| 1990 | 67 ans | 13 972 → 13 903 € | 37 874 → 37 839 € | 84 264 → 83 363 € |

| CAVEC, né en | Départ | Au salaire moyen | Au double |
|---|---|---|---|
| 1945 | 65 ans | 14 986 → 14 596 € | 28 002 → 27 612 € |
| 1948 | 70 ans | 21 368 → 20 231 € | 46 135 → 43 835 € |
| 1959 | 67 ans | 18 671 → 18 245 € | 40 560 → 40 042 € |
| 1980 | 67 ans | 23 646 → 23 226 € | 55 246 → 54 737 € |

Né en 1959, au salaire moyen, l'affilié de la Cipav voit sa pension entière passer de 21 998 à
19 204 €, et son scénario 2 de 14 134 à 12 672 € : il cotisait trop aussi. Le calcul à la main :
2 329,23 points à 2,89 €, 6 731,46 €. À la CAVOM, l'année incomplète seule : 14 911 → 14 761 €.

**Le libéral type de la page Coût passe de 1,5 à 1,9 salaire moyen**, dans le même envoi. Le 20
novembre, son revenu avait été réglé sur la Cipav d'alors ; une fois les classes corrigées, il ne
touchait plus que 1 627 € par mois en 2024, la moitié des carrières complètes que la Drees publie
(3 220 €), et le contrôle avec le COR le refusait. À 1,9, il en touche 2 282, comme avant (2 302).

## Ce qui le recoupe

- **Les deux cas types de l'administration en 2009** : 988 € et 4 points à un plafond de revenu,
  6 916 € et 28 points à deux. Le modèle les rend au centime.
- **L'architecte aux 70 000 € de 2006**, en classe 7 à 6 468 € en 2008 (les Cahiers de la
  profession, n° 31, page 26) : de même.
- **Les moyennes de la caisse** en 2017 ([COR, 20 décembre 2018, document n° 7](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-4388.pdf),
  page 17) : 3 532 € de pension complémentaire à la Cipav, 15 171 € à la CAVEC. Au salaire moyen,
  carrière entière, le modèle servait à la Cipav deux à trois fois cette moyenne.

## Ce qui reste

Trouvé en chemin, non corrigé ; ce qu'il faut pour le reprendre.

- **La date d'effet au premier jour du trimestre civil**, non du mois. À la CAVEC, depuis le 2
  mars 2008 (statuts, article 3.15 ; 2018, partie 2, article 14 ; règlement de 2026, article
  1.1.5). À la Cipav, jusqu'au 31 décembre 2007 (les Cahiers de la profession, n° 28). C'est de
  la donnée : `effet_au_trimestre_civil: [2008-03-02, null]` aux périodes de la CAVEC depuis
  2008, `[1979-01-01, 2008-01-01]` à celles de la Cipav ; puis les listes `TRIMESTRE_CIVIL`,
  `EFFETS_AU_TRIMESTRE_CIVIL` et `EFFETS_AU_PREMIER_DU_MOIS` de
  `tests/test_sections_liberales.py`, et la fiche `date_effet_mois_suivant`.
- **Cipav, la réduction avant 65 ans jusqu'en 2006** : 5 % par année manquante quelle que soit la
  durée (Cahiers n° 28 : les règles ne sont « désormais alignées sur celles du régime de base »
  que depuis 2007). Le modèle sert le taux plein à 60 ans à qui a la durée. Couper la période de
  2000 à 2008 au 1er janvier 2007, et une fiche sur le modèle de `cavec_minoration_age_seul`.
- **La première et la dernière année au trimestre civil** (Cipav, article 3.7 ; CAVEC, article 3.6
  depuis 2012) : le champ `prorata_au_trimestre_civil` existe. Le modèle compte les mois, et fait
  cotiser dès l'installation, avant l'affiliation.
- **Passer de la profession libérale réglementée à la non réglementée**, toutes deux à la Cipav,
  range encore deux ans dans la classe la plus basse (`ClassesCotisation.revenuRetenu` lit
  l'affiliation, non le régime ; `entreeAuRegime` d'`acquerir.js` montre comment faire).
- **Les petites pensions versées en capital**, les réductions de cotisation sur demande, la
  réversion de la CAVEC coupée au 1er janvier 2009, sa majoration du 1er janvier au 1er mars 2008.
- **Au régime de base**, la dispense des débutants d'avant 2004, que les statuts des sections
  ouvraient aussi.
- **Non lus** : les statuts d'avant 2007 (Cipav) et 2008 (CAVEC), au Bulletin officiel ; les
  bornes de la Cipav de 2011, de 2012 et d'avant 2008. De 2008 à 2015, elles n'ont pris que 3,7 %
  quand le plafond en prenait 19 : la convention les met peut-être trop bas avant.
- **Chez les autres libéraux**, la même annexe 3 dispense aussi, en 2009, les médecins de moins de
  quarante ans et les dentistes leurs deux premières années : le modèle ne les sert que depuis
  2026 et 2012. À vérifier, comme les débutants de la CAVAMAC (GERESO, fiche G 90).

## La relecture

Un second Opus 5.6, qui n'a pas écrit la règle, l'a relue sur les textes et refait hors du moteur.
Il a fait corriger l'année incomplète, que le modèle annualisait, le plafond exact de 2019, et deux
sources citées à contresens, le Défenseur des droits (décision n° 2022-075) et la dispense de la
CAVEC, présentée comme lue alors qu'elle est déduite. Il a aussi vu qu'une seconde profession de la
Cipav rouvrait la dispense : c'est corrigé. Il n'a pas refait les bornes de 2008, 2010 et 2013.
