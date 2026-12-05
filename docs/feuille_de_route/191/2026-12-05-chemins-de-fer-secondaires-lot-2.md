# Les chemins de fer secondaires, deuxième lot : l'écrêtement et le minimum

**La demande.** Après le premier lot (commit a5aae1e), l'écrêtement de l'article 13
et le minimum de l'article 17 bis (règle 1, sans décision du propriétaire) ; aucun
autre chantier sur ce régime. Sur Opus 5.5, relu sur Fable 5.2.

**Le texte.** Loi du 22 juillet 1922, article 13, 4° (1943) puis 5° : la part de la
pension entre le premier et le deuxième seuil compte pour moitié, entre le deuxième
et le troisième pour un tiers, entre le troisième et le quatrième pour un quart, et
rien au-delà ; seuils des arrêtés de révision, en anciens francs avant 1960.
Article 17 bis (décret n° 70-126, depuis le 1er mars 1970) : la pension qui
rémunère trente années de services, ou vingt-cinq dont quinze en catégorie B, ne
peut être inférieure à la somme de l'arrêté, « sous réserve de l'article 13-4° »,
les trois quarts du salaire moyen.

**Fait.** `ecreteeEtRelevee` (moteur/js/droit/liquider.js) écrête aux seuils de la
version de `pension_chemins_fer_secondaires`, puis relève au minimum de
`minimum_pension_chemins_fer_secondaires`, que `FichesDatees` charge désormais ;
les années comptées sont celles que la pension liquide (stage ôté), la catégorie B
celle de `ouvrir.derogationActive`. Les arrêtés ne remplaçant que la somme, le
chargeur reconduit les conditions du décret aux versions qui ne les écrivent pas ;
la somme présumée du second semestre 1986, en table datée, se lit à la date
d'effet. L'avantage passe à `integre` ; la fiche du minimum, à « approchée ».
Huit tests (tests/test_chemins_fer_secondaires.py), valeurs posées à la main.

**Ce qui bouge.** Sédentaire parti en février 1980 après trente années
d'affiliation, salaire moyen 5 720 € : 2 860 € → 3 240,76 € (21 258 F). Le même
après 44 années, salaire moyen 45 760 € : 33 557,33 € → 22 293,40 € (écrêtée à
146 235 F). Aucun témoin ne bouge.

**La relecture** (Fable 5.2) : un défaut, corrigé sous un test (la somme présumée
de 1986, une table datée, n'était jamais servie) ; la référence des seuils de 1957
(décret n° 57-1174, non l'arrêté) corrigée au test.

**Reste**, en lots : la majoration pour enfants au père comme à la mère ; la limite
d'âge ; la revalorisation de la caisse jusqu'en 1992 ; la réversion ; la part des
employeurs ; les coefficients de 1984 à 1992 ; le champ de saisie de la catégorie.
Et deux limites relevées : les services d'avant 1930, que le statut ne route pas
(affiliations.yaml part de 1930, la loi de 1923) ; la validation des services
d'avant affiliation (décret n° 70-126, article 6).
