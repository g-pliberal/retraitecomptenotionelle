# La complémentaire de la CARCDSF : les cotisations achètent des points au prix de l'année

Deuxième étape de l'intégration du dossier de la CARCDSF du 24 novembre 2026
(la première : `2026-12-05-carcdsf-sages-femmes.md`).

## Ce qui change (règle 1)

- **Des points, et non plus le rendement.** Décret n° 50-28, article 2 : la
  classe I obligatoire ouvre douze points de 1981 à 1985, l'appel général
  dix-huit de 1986 à 1996, le forfait six depuis 1997 ; la proportionnelle se
  divise par « le coût d'acquisition d'un point […] attribué au titre de la
  cotisation forfaitaire ». Le prix (forfait du décret annuel / ses points) et
  la valeur de service de 1955 à 2026 entrent dans `valeurs_point.csv` par
  `scripts/fetch/carcdsf_points.py` et deux sources de `verifier_donnees.py`
  (`moyenne` pour ce que disent les décrets et la caisse, `estimee` pour les
  douze points présumés d'avant 1981, les prix interpolés de 1983, 1986-1988 et
  1991, la valeur de service d'avant 1999 et des années introuvables).
- **La fiche du dossier remplace les cotisations** : forfait de chaque année en
  euros courants, taux de 2004 à 2008 au décret (9,50 à 9,85 %), assiette de 1
  à 5 plafonds de 1997 à 2011 (`tranche_1_5_pass`, nouvelle, Python et portage),
  revenu de l'avant-dernière année jusqu'aux cotisations de 2017 (statuts de
  2011, art. 6), de la dernière depuis 2018. Rien n'est appelé avant 1955.
- La dispense des deux premières années, avant 2012, que la fiche du dossier
  portait sur le décret n° 50-28 qui ne la dit pas, n'est pas reprise : le
  revenu de N-2 la rend sans objet.

## Ce qui bouge

| Cas (née en janvier, partie au 1er janvier) | Avant | Après | Au texte |
|---|---|---|---|
| Dentiste née en 1955, installée en 1981, partie à 67 ans | 14 860,51 € | 18 250,03 € (662,43 points × 27,55 €) | 18 202,29 € pour 1981-2021, + 1,73 point de janvier 2022 au prorata |
| Dentiste née en 1935, 1961-1999, partie en 2000 | 5 542,67 € | 11 530,97 € | 11 499,76 € |
| Sage-femme née en 1955, 1985-2021 | 3 235,95 € | 3 154,47 € | 114,5 points, 3 154,48 € |

Témoins : les sept dentistes de `simulations.json` montent de 0,4 à 34 % au
scénario 1 (les sages-femmes y perdent aussi la complémentaire d'avant 2009 de
l'étape 1, que les témoins n'avaient pas encore). Dans `test_sections_sante.py`,
les montants des coefficients de minoration et de majoration sont refaits au
nouveau taux plein (coefficients inchangés) ; la dispense de la dentiste
installée en 2027 ne retire plus que la part de 2028 (737,80 €), celle de 2027
n'ayant pas de revenu de 2026 où s'asseoir. Après 2026, faute de prix publié,
les cotisations restent au rendement.

Relu sur Fable 5.2 : aucun défaut bloquant ; ses quatre défauts mineurs (deux
tolérances de test trop larges, la référence de la dispense de 1997, l'origine
de trois prix) sont corrigés.

## Ce qui reste

- **Le tableau de minoration de 2011 et de 2012** (`minoration_par_trimestres`),
  transcrit dans le dossier (`carcdsf_minoration_2011_2012.csv`).
- Les règles de liquidation d'avant 2007 (65 ans, 5 % par année d'anticipation)
  que publiait la caisse ; les statuts d'avant 2007 restent à lire.
- La classe : les autres complémentaires libérales encore au rendement
  (CARPIMKO, CAVEC, CPRN, CAVAMAC) pourraient acheter leurs points de même.
