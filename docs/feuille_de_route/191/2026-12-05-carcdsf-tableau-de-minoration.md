# La complémentaire de la CARCDSF : le tableau de minoration de 2011 et de 2012

Troisième étape de l'intégration du dossier de la CARCDSF du 24 novembre 2026
(après `2026-12-05-carcdsf-sages-femmes.md` et
`2026-12-05-carcdsf-points-au-prix-de-l-annee.md`).

## Ce qui change (règle 1)

Statuts de 2011, article 19, I, b : avant l'âge du taux plein, le coefficient
de minoration « est fonction de la génération […] et du nombre de trimestres
qui sépare » la date d'effet d'un départ au taux plein de celle de la pension,
selon « le tableau joint en annexe », que l'arrêté du 9 juillet 2012 remplace.
Le modèle servait 1,25 % par trimestre aux nés avant 1955 (table `carcdsf_2011`
de `ages_regimes.csv`, niveau `estimee`).

- Les deux tableaux, transcrits de l'image du JO par le dossier, entrent dans
  les versions `statuts_de_2011`, `statuts_de_2011_modifies_en_2012` et
  `statuts_de_2017` de la fiche `carcdsf_minoration_age_seul`
  (`minoration_par_trimestres_d_anticipation` : par génération, de 0 à 20
  trimestres). La fiche entre dans les fiches datées du paquet.
- `tableauDeMinoration` (`moteur/js/droit/liquider.js`) lit la version de la
  date d'effet et la colonne de la génération ; `abattementRegimeDeBase` rend
  1 moins le pourcentage du nombre de trimestres (le trimestre entamé compte
  entier, comme avant ; écart déclaré aux approximations). Les exonérations
  (mères, inapte, catégories) passent après, inchangées.
- Le tableau tranche l'année entamée des nés avant juillet 1951 : un trimestre
  d'anticipation, 5 %.

## Ce qui bouge

| Chirurgien-dentiste, carrière complète | Avant | Après |
|---|---|---|
| Né en janvier 1953, pension au 1er janvier 2015 à 62 ans (17 trimestres) | 0,7875 | 0,765 |
| Né en janvier 1953, à 63 ans (13 trimestres) | 0,8375 | 0,818 |
| Né en janvier 1954, à 64 ans (11 trimestres) | 0,8625 | 0,8395 |
| Né en janvier 1950, à 64 ans et 9 mois (1 trimestre) | 0,9875 | 0,95 |
| Né le 1er janvier 1951, pension au 1er juillet 2011 (18 trimestres) | 0,775 (10 007,53 €) | 0,75 (9 684,70 €) |

Les nés depuis 1955 ne bougent pas : 1,50 % par trimestre, au tableau comme
avant. Tests : `test_la_carcdsf_minore_au_tableau_de_2011_et_2012`
(`tests/test_sections_sante.py`), et le cas de juillet 2011 des statuts de 2011
refait au tableau, avec le témoin des servis.

## Ce qui reste

- Les règles de liquidation d'avant 2007 (statuts du Bulletin officiel).
- Les autres complémentaires libérales au rendement (CARPIMKO, CAVEC, CPRN,
  CAVAMAC), qui pourraient acheter leurs points de même.
