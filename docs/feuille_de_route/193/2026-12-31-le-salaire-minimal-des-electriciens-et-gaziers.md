# Le salaire minimal de calcul des électriciens et gaziers (action 193, 31 décembre 2026)

La branche a une seconde garantie, à côté du minimum de pension entré au modèle le même jour : ses pensions se
calculent sur un salaire au moins égal à celui d'un niveau de ses grilles. Le modèle ne l'avait pas. Il servait donc
trop peu à ses agents les moins payés et à leurs survivants.

**La règle.** Le salaire minimal est celui du coefficient 268,3 jusqu'en 2007, relevé tous les deux ans jusqu'à 271,5
en 2016, à l'ancienneté de l'agent. Après trente-quatre ans de services, il vaut 2 432 € par mois en 2026, sur treize
mois, et une carrière entière donne au moins 1 976 € de pension par mois. Avant 2017, il fallait quinze ans de services,
ou être invalide. Il faut depuis la durée ou l'âge du taux plein, ou être invalide ou parent d'un enfant invalide ; qui
pouvait déjà partir avant 2017 garde les quinze ans. La réversion, elle, n'a plus de condition (annexe 3 au statut
national, article 19, I et IV ; décret n° 2011-290, article 25).

Pension de la branche, en euros bruts par mois :

| Cas | En | Avant | Après |
|---|---|---|---|
| Embauché à vingt ans, payé 60 % du salaire moyen, parti à cinquante-cinq ans en février 2009 | 2009 | 1 305 € | 1 699 € |
| Le même | 2026 | 1 649 € | 2 163 € |
| Même salaire, quarante-quatre ans de services, parti en février 2015 | 2015 | 1 688 € | 2 004 € |
| Même salaire, parti en février 2003, avant que le statut écrive la règle | 2026 | 1 356 € | 1 866 € |
| Né en 1953, dans un bureau de la branche de vingt-cinq à quarante-deux ans, payé la moitié du salaire moyen, pension en février 2015, que le minimum porte ensuite à 856 € | 2015 | 410 € | 658 € |
| Né en 1958, le même emploi de vingt-cinq à trente-neuf ans, pension en février 2020 avec une décote : il n'y a pas droit | 2026 | 357 € | 357 € |
| La réversion de ce dernier, mort en mars 2026 | 2026 | 193 € | 302 € |

- **Peu de pensions, davantage de réversions.** Au 1er janvier 2026, la garantie porte 4 655 pensions d'agents sur
  136 001 et 5 134 réversions sur 38 310 (annuaire statistique de la caisse, page 20).
- **La pension suit les relèvements.** Le coefficient dépend de la « période de versement » : une pension en cours monte
  encore un peu en 2010, 2012, 2014 et 2016, et la réversion avec elle. Celles d'avant juillet 2008 reçoivent la
  garantie ce jour-là.
- **L'ordre est celui de la caisse** : la pension et sa surcote, relevées au salaire minimal, puis la majoration pour
  enfants, puis le minimum de pension (circulaire n° 2026/03 du 25 novembre 2026).
- **Le salaire de base de la branche entre aux données**, de février 2005 à janvier 2027
  (`data/reference/legislation/salaire_national_de_base_ieg.csv`). Les accords de la branche en donnent une partie, ses
  fédérations le reste ; les taux publiés enchaînent les montants, à sept centimes près en 2008.
- **Le site le dit** : le chemin de la pension nomme ce que chaque relèvement ajoute, et la carte de la réversion
  prévient quand le survivant a la garantie sans que l'agent l'ait eue.

Contrôles : les grilles de salaires du 1er janvier 2015 et du 1er janvier 2027 se refont au centime. Un historien de la
branche écrit 1 971 € par mois pour une carrière entière à Paris en 2024 ; la formule donne 1 966 €.

**Relecture.** Un second Claude a refait le calcul de son côté, sur neuf cents carrières, cent quarante-neuf décès et
cent vingt réversions : la règle est juste, huit cas particuliers ne l'étaient pas. Chacun est corrigé, avec un test :

- l'agent mort en service comptait aussi les services qu'il aurait faits après son décès ; puis, mort en janvier, il
  gardait le salaire de base de décembre ;
- le départ d'un 1er janvier ajoutait une année de prix au salaire de décembre, 5 % de trop en 2022 ;
- la mère partie en plusieurs fois comptait une part de la garantie dans ses trimestres pour enfants ;
- la réversion ouverte le 1er janvier 2017 suivait les conditions de la veille ;
- l'ancien agent mort avant sa retraite avait le coefficient de son décès, au lieu de celui de son départ de la
  branche ;
- l'agent sorti un 31 décembre et parti plus tard perdait la hausse des pensions du lendemain, 5,3 % en 2024 ;
- l'agent passé à un autre emploi, puis mort le mois suivant, était pris pour un agent mort en service.

Deux règles s'y ajoutent. Les réversions en cours changent de coefficient comme les pensions. Et le salaire minimal de
qui prend sa pension longtemps après avoir quitté la branche suit les revalorisations des pensions, comme le veut
l'article 18 ; il suivait les prix, 2,5 % de plus en moyenne, et entre 4 % de moins et 11 % de plus selon les dates.

Le code est dans `moteur/js/droit/salaire_minimal_ieg.js` ; la règle, dans la fiche `assiette_minimale_ieg`.

**Reste** :

- une question à poser à la CNIEG : depuis le 1er septembre 2023, le texte borne le total des pensions de l'agent au
  montant d'un décret jamais paru, « ou [au] montant résultant de l'application du I si celui-ci est plus élevé ». Le
  modèle n'applique pas ce plafond. L'autre lecture réduirait la garantie de quiconque a une autre pension. La SNCF a la
  même phrase, et la même question attend sa caisse (`138/2026-10-19-etape-9-minimum-de-pension-sncf.md`) ;
- le lieu du dernier travail, que la saisie ne demande pas : le modèle prend la majoration résidentielle la plus basse,
  24 %, et Paris a 25 %, soit 16 € par mois sur une carrière entière ;
- les départs pour conjoint invalide, inaptitude, longue maladie ou accident du travail, qui donnent la garantie sans le
  taux plein et que la saisie ne demande pas ; et le départ anticipé pour handicap, que le modèle ne calcule pas ;
- la revalorisation des pensions de la branche avant 2009 : elles suivaient les salaires, dont on a maintenant la série
  depuis 2005, quand le modèle les mène comme celles du régime général (fiche `revalorisation_regimes_speciaux`). Reste
  à savoir d'abord si les retraités ont eu les 4,5 % de janvier 2008, qui rendaient aux actifs une prime ;
- le salaire de l'agent lui-même a le défaut que la relecture a trouvé au salaire minimal : au départ d'un 1er janvier,
  le modèle y ajoute une année de prix. Né en novembre 1959 et payé 1,2 fois le salaire moyen, l'agent parti le
  1er décembre 2021 a 3 442 € par mois ; né en décembre et parti le 1er janvier 2022, 3 622 €, soit 5,2 % de plus. La
  SNCF, la RATP et la caisse des clercs de notaires sont calculées de même (`moteur/js/droit/liquider.js`) : un chantier
  à part, après lecture de leurs textes ;
- de juillet 2008 à mars 2013, la réversion d'un retraité commençait « le premier jour du trimestre suivant le décès »
  (article 22, I) ; le modèle la fait commencer le mois suivant.
