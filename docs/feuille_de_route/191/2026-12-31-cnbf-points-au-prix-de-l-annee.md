# La complémentaire des avocats (CNBF) : 3 et 6 % sur deux tranches, et des points au prix de l'année

Correction au titre de la règle 1 du projet, suite de
`2026-12-31-cavom-cavec-cavamac-points-au-prix-de-l-annee.md`. Le régime a deux
défauts de 1979 à 2016, et non un : le rendement de l'année du départ, comme les autres
caisses, et un taux de cotisation que nul texte ne donne.

## Ce qui était faux

- **Le taux.** Le modèle prélevait 8 % du revenu entier de 1979 à 2015, sans plafond. Le
  règlement annexé au décret n° 79-316 en veut 3 % sur une première tranche et 6 % sur
  une seconde (article 2, LEGIARTI000006772048), que l'assemblée générale arrête à quatre
  fois la première (rapport du Sénat de 1978, montants de 2012 à 2014).
- **Les points.** Il servait ces cotisations, revalorisées aux prix, au rendement unique
  de 8,5 %. Le règlement les divise par « le coût d'acquisition du point fixé chaque
  année » (article 9, LEGIARTI000006772058) : le rendement, de 12,5 % au projet de 1978,
  est de 11,07 % en 2012 et de 8,19 % en 2026.
- **La base**, au passage : la cotisation proportionnelle n'avait pas de plafond avant
  2016, quand les décrets la bornent depuis 1992.

## Ce qui les remplace

- **Les barèmes de la caisse** de [2015](https://www.cnbf.fr/wp-content/uploads/2024/11/BAREME-2015-16.01.2015.pdf)
  et de [2016](https://www.cnbf.fr/wp-content/uploads/2024/11/Bareme-2016.pdf) : le prix et
  la valeur du point, qui manquaient, et les cinq tranches de 2015.
- **Avant 2015, deux bouts et une règle entre les deux** (`scripts/fetch/cnbf_points.py`).
  En 1979, 10 F le point et 50 000 F de première tranche, que donnent les points gratuits
  du règlement et le [mémoire d'actuariat](https://www.institutdesactuaires.com/docs/mem/ec629c0c824c60802d6b1e340a1c7792.pdf)
  de 2017 ; le [rapport du Sénat n° 38](https://www.senat.fr/rap/1978-1979/i1978_1979_0038.pdf)
  du 25 octobre 1978 confirme les quatre fois et donne le rendement prévu. En 2012,
  39 860 € de première tranche et 159 440 € de plafond
  ([perlib.fr](https://perlib.fr/retraite/caisses-complementaires-de-retraite/cnbf)). Entre
  les deux, le plafond de la sécurité sociale porte le prix et la tranche : ESTIMÉ.
- **Le doublement du 1er janvier 1986** (décret n° 85-1374) : les points de première
  tranche acquis depuis 1979 et les points gratuits d'avant doublent. La pension prise
  avant compte 1,5 % et 60 points par an, celle d'après 3 % et 120
  (`taux_calcul_points_avant`).
- **Les points gratuits de 1979** (articles 15 et 16) : 120 par année de barreau, vingt-cinq
  au plus, à l'avocat qui exerçait cette année-là ; jusqu'à 720 de plus par an, quinze
  années au plus, à qui gagnait plus de 50 000 F.
- **L'arrondi à l'unité** des points de chaque année (article 9), et le revenu de l'année
  précédente jusqu'en 2005 ; de l'avant-dernière de 2006 à 2012, ce qui est SUPPOSÉ avant
  2012, avec le forfait de la base les deux premières années.
- **Après 2026**, le prix du point croît de 2,4 points de plus par an que sa valeur, comme
  le règlement le veut, et le rendement tombe à son plafond de 7,5 % en 2029. La ligne
  portait 8,5 % jusqu'en 2100.

## Ce qui bouge

La complémentaire seule, en euros de 2026 par an, aux réglages ordinaires du site,
installée à 25 ans.

| Née le 15 mai | Départ | Au salaire moyen | Au double | Au quadruple |
|---|---|---|---|---|
| 1945 | 65 ans | 8 659 → 6 216 € | 17 317 → 17 037 € | 34 634 → 39 463 € |
| 1959 | 67 ans | 10 144 → 6 188 € | 22 148 → 16 855 € | 48 046 → 42 193 € |
| 1965 | 67 ans | 10 479 → 7 104 € | 23 734 → 18 653 € | 51 656 → 45 406 € |
| 1980 | 67 ans | 12 112 → 10 274 € | 29 399 → 26 257 € | 57 408 → 52 816 € |
| 1990 | 67 ans | 13 796 → 12 954 € | 33 573 → 32 503 € | 57 508 → 56 260 € |

Née en 1959, au salaire moyen, sa pension entière passe de 29 298 à 25 342 €, − 13,5 %.
La baisse vient du taux : 3 % au lieu de 8 % sur la première tranche. Y gagne qui
exerçait déjà en 1979, par les points gratuits, s'il gagnait beaucoup ou s'il est parti
il y a longtemps : au salaire moyen, né en 1930 et parti en 1995, de 2 856 à 3 349 € de
l'époque, dont 1 578 € de points gratuits.

**Un ordre de grandeur extérieur.** La DREES donne à la CNBF une complémentaire moyenne de
1 078,60 € par mois en 2024, soit 13 057 points. Il en faut trente-cinq années à 1,7 fois
la première tranche : une carrière plausible, non une confirmation.

Relu trois fois par un second Opus 5.6, qui a refait 160 carrières hors du moteur, sans
écart, et trouvé le décret de 1985 et le rapport de 1978. Un ancien test figeait l'erreur
(`test_valeurs_du_point_des_avocats_sont_sourcees`) ; il est repris, et cinquante autres
se posent sur le règlement, les barèmes et ces deux textes.

## Ce qui reste

- Les barèmes d'avant 2015 : le prix du point de 1980 à 2013, les tranches et la valeur
  de service de 1980 à 2011, le taux d'appel voté de 1979 à 2011, le règlement approuvé le
  30 décembre 2005, au Bulletin officiel.
- Non servis : le doublement de 1986 aux pensions déjà prises, les points gratuits de qui
  était retraité en 1979 (article 17), les classes facultatives de 1988, le capital de qui
  a moins de 500 points.
- Après 2026, les tranches restent à 42 507 € : une hypothèse, qui relève la pension des
  carrières à venir. La caisse ne les a relevées que de 2 % depuis 2014.
- **La base des avocats** : la cotisation forfaitaire et la pension de 2015 (barème de la
  caisse) et de 1978 (rapport du Sénat, page 8), et le forfait de 2012 (perlib.fr), sont
  lus, non saisis. En 1978 le modèle prélève 2 879 F de forfait au lieu de 4 800 F, et sert
  31 616 F de pension au lieu de 30 000 F.
