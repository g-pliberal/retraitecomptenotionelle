# Toutes les caisses, et leur démographie dans le temps

Le 6 décembre 2026, le propriétaire veut la page des caisses exhaustive, et,
pour chacune, ses dates de début et de fin, sa démographie, ses réserves, ses
recettes et ses dépenses dans le temps. Cette étape fait ce que le dépôt
portait déjà ; les réserves datées, les recettes et dépenses en euros et la
démographie des petites caisses restent à collecter.

**Ce qui est fait.** Chaque fiche de caisse gagne une sixième question,
« Combien de cotisants et de retraités, d'année en année » : la courbe de
2010 (2015 pour l'État, 2023 pour la CNRACL) à 2070, tirée des compléments du
COR de juin 2024 (`cotisants.csv`, `retraites_projetes.csv`), repère à 2023,
dernière année observée. Le paquet porte `caisses.<caisse>.demographie`.
Une table neuve, « Toutes les caisses », donne les 77 organismes de
`_gestionnaires.yaml` : leurs régimes, la création du plus ancien, la fin du
dernier (« aujourd'hui » s'il en reste un vivant), la caisse qui les a repris
(le gestionnaire du régime de leur `integre_dans`) et l'opérateur.

**À savoir.** Les dates sont celles des régimes, non des organismes : le RSI
y commence en 1979, avec le régime complémentaire des artisans qu'il a repris,
et non en 2006. Les dates propres des organismes sont à collecter, avec leurs
textes. La page dessine désormais des tracés : `caisses` rejoint
`AVEC_TRACES` dans `test_pages_en_dossier.py`.

**Les tests.** Trois, dans `test_page_caisses.py`, vus rouges : la série de
chaque caisse, recoupée à la valeur de 2024 publiée ; une courbe par fiche ;
une ligne par organisme du référentiel, avec les dates du RSI, de la Cancava
et de la CNRACL.
