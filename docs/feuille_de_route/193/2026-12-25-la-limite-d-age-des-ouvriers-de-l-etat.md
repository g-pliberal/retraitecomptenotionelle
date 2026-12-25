# La limite d'âge des ouvriers de l'État suit leurs années insalubres (action 193, 25 décembre 2026)

Trouvé en écrivant `2026-12-25-les-services-des-emplois-classes.md`. Le modèle donnait la limite
de soixante-deux ans à tout ouvrier de l'État dont le dernier emploi est insalubre, et à lui
seul. Le décret n° 2004-1057 (article 1er) la donne « pour le personnel ayant effectivement
accompli dix-sept ans de services dans des emplois comportant des risques particuliers
d'insalubrité » : qui est embauché tard dans un tel emploi ne les a pas, et qui les a garde cette
limite s'il passe à un autre emploi. Carrières saisies au site, toutes pensions, en euros de
l'année du départ :

| Ouvrier de l'État | Avant | Après |
|---|---|---|
| né en 1981, salarié, emploi insalubre dès 50 ans : premier départ estimé, en euros de 2026 | 62 ans, 2 221 € par mois | 64 ans, 2 701 € par mois |
| né en 1958, même carrière, parti à 65 ans | 26 703 € par an, radié à 63 ans et 8 mois | 29 755 €, à 65 ans |
| né en 1955, emploi insalubre de 22 à 42 ans, puis l'atelier jusqu'à 66 ans | 39 447 €, à 66 ans | 33 137 €, radié à 62 ans et 5 mois |
| né en 1960, même carrière, jusqu'à 67 ans | 46 981 €, à 67 ans | 40 309 €, radié à 63 ans et 5 mois |

- **La règle** : quinze ans de travaux insalubres pour qui les a atteints avant juillet 2011,
  puis un peu plus chaque année jusqu'à dix-sept ans pour qui atteint quinze ans depuis 2015
  (décret n° 2011-2103, article 6). Sans eux, la limite est celle des autres ouvriers. La
  limite basse n'ouvre donc plus jamais la pension : elle demande les années qui ouvrent déjà
  l'âge anticipé (fiches `limite_age_ouvriers_etat` et `pension_a_la_limite_d_age`).
- **La page** dit d'où vient cette limite : « 62 ans, après vos années de travaux insalubres ».
- **Le maintien jusqu'à soixante-dix ans**, depuis septembre 2023, va à qui a la limite de
  soixante-sept ans, même dans un emploi insalubre ; qui a ses dix-sept ans est prolongé
  jusqu'à soixante-sept.

**Contrôle.** La limite, récrite à part depuis les textes par deux lectures séparées, est la
même sur 22 661 carrières tirées au sort, puis sur 8 000 autres. Avant et après, sur 5 200
carrières, seules bougent celles qui passent par un emploi insalubre de l'État.

**Ce que les textes ne disent pas**, et que la fiche déclare : l'ouvrier qui achève ses
dix-sept ans après soixante-deux ans atteint sa limite ce jour-là ; et l'emploi insalubre n'est
pas compté dans la « catégorie active », que l'article L. 556-1 écarte du maintien.

**Une tolérance non servie.** Le ministère de la défense a laissé des ouvriers travailler après
la limite insalubre, jusqu'au 30 juin 2014 au plus tard, et leur pension a compté ces
trimestres « à titre dérogatoire » jusqu'au taux plein (réponse à la question écrite n° 17570,
JO du 16 juillet 2013). Le modèle les arrête à la limite. 250 à 300 dossiers étaient en attente
en janvier 2013.

**Reste.** Les limites d'âge des ouvriers avant octobre 2004, que des décrets de 1954 à 1960
fixaient : le modèle suppose soixante ans. Et, de la note précédente : l'engagé sans pension
militaire devenu agent de la CNRACL ; la bonification de l'égoutier ; la durée requise de la
mère de trois enfants née depuis septembre 1966 et partie avant septembre 2023 ; la carrière
longue du sédentaire (`dureeRequiseAvantSoixanteAns`) ; l'âge minoré de la police d'avant 1957
et des surveillants d'avant 1996 ; et les deux doctrines à relire au site de la CNRACL.
