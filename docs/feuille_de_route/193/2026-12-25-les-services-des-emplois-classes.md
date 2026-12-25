# Le policier parti tôt a l'âge anticipé (action 193, 25 décembre 2026)

Trouvé en écrivant `2026-12-24-le-droit-de-chaque-regime.md`. Le modèle ne lisait que l'emploi
classé tenu le plus longtemps, sous sa seule durée : le policier parti avec dix-sept à
vingt-sept ans de services attendait l'âge légal. Le code des pensions compte ses services
comme services actifs, et lui ouvre 59 ans (L. 24, I, 1°). Agents nés en mai 1980, à la saisie
par défaut du site, en euros de 2026 par mois :

| Carrière | Avant | Après |
|---|---|---|
| policier de 22 à 44 ans, puis salarié : la pension de l'État | 1 225 €, à 64 ans | 1 111 € dès 59 ans, 1 307 € dès 62 ans |
| le même, toutes pensions, à 64 ans | 2 478 € | 2 559 € |
| surveillant de prison de 24 à 42 ans, puis salarié, toutes pensions, à 64 ans | 2 086 € | 2 233 €, dont celle de l'État dès 59 ans |
| policier de 22 à 42 ans, puis fonctionnaire sédentaire | 3 416 €, à 64 ans | 2 501 € dès 59 ans, 3 378 € dès 62 ans |
| aide-soignant de 20 à 30 ans, policier jusqu'à 42 ans, puis salarié | 2 639 €, à 63 ans et 1 mois | 1 952 € dès 59 ans |
| douanier de 20 à 32 ans, policier jusqu'à 46 ans, puis salarié | 2 742 €, à 63 ans et 1 mois | 1 996 € dès 59 ans |
| égoutier de 22 à 42 ans, puis agent territorial | 3 006 €, à 64 ans | 1 820 € dès 54 ans, 2 433 € dès 57 ans |

- **Les services** de tous les emplois classés s'ajoutent, super-actifs compris, de l'État à la
  CNRACL ; et l'égoutier, à qui le modèle opposait les vingt-sept ans de la police, a ses douze
  ans d'égouts et ses trente-deux ans de services (fiche `services_des_emplois_classes`).
- **Jusqu'en août 2023**, l'âge minoré n'allait qu'à l'agent qui l'atteignait dans son corps.
  Et la décote se comptait jusqu'à la limite d'âge du dernier grade, même quitté plus tôt ; elle
  le reste pour qui est né avant 1958, avant 1963 à l'âge anticipé, avant 1968 à l'âge minoré
  (fiche `pension_a_la_limite_d_age`).
- **L'année du barème**, pour la durée requise et la décote, est celle où l'âge et les services
  sont réunis (fiches `categorie_active_duree_requise` et `decote_fonction_publique`).
- **Le parent de trois enfants** garde l'ancien calcul s'il avait au 1er janvier 2011 l'âge
  d'ouverture de son emploi, ou s'il en était à moins de cinq ans. Le modèle lit cet âge aux
  âges et aux durées de services d'avant la loi (fiche `depart_anticipe_parents_trois_enfants`).
- **La carrière longue** du fonctionnaire demande la durée de sa génération, et non celle de
  son emploi classé (fiche `duree_requise_carriere_longue_fonction_publique`).

**Des pensions baissent**, quand le modèle prêtait un droit que l'agent n'a pas. En euros par
an, celle de l'État :

| Carrière | Avant | Après |
|---|---|---|
| policier né en janvier 1966, sédentaire à 52 ans, parti en février 2024 | 32 334 € | 25 713 € |
| ouvrier de l'État insalubre né en 1960, fonctionnaire à 48 ans, parti à 62 ans | 31 247 € | 23 683 € |
| policière née en 1965, au privé à 45 ans, trois enfants, partie à 58 ans | 25 390 € | 22 670 € |
| contrôleur aérien né en 1962, au privé à 50 ans, parti à 57 ans et demi | 16 679 € | 15 561 € |

**D'autres montent** hors du tableau de tête : la policière née en 1965, en poste depuis 1988,
trois enfants, partie à 48 ans, 12 877 → 19 343 € ; l'ancien policier né en décembre 1962,
dix-huit ans de services, parti en octobre 2023, 8 769 → 10 291 €.

**La page Coût** ne bouge qu'aux arrondis : moins d'un millième de point de PIB pour les
scénarios notionnels, rien pour le système actuel. Des 1 019 simulations témoins, trois bougent,
celles de l'agent super-actif de la CNRACL, de 1,2 % au plus.

**Contrôle.** La règle, réécrite à part depuis les textes, donne les mêmes âges et les mêmes
durées sur 9 400 carrières tirées au sort. Sur 19 552 départs de mères de trois enfants, quinze
diffèrent, d'un même enchaînement rare : ouvrière de l'État insalubre en janvier 2011, entre
deux emplois de fonctionnaire.

**Reste.** La limite d'âge de l'ouvrier de l'État n'est de 62 ans qu'après dix-sept ans de
travaux insalubres (décret n° 2004-1057, article 1er) ; le modèle la lui donne sans les
compter. L'engagé sans pension militaire devenu agent de la CNRACL laisse ses années d'armée
au régime général. L'égoutier n'a pas sa bonification de la moitié du temps (décret
n° 2003-1306, article 15). La mère de trois enfants née depuis septembre 1966 et partie avant
septembre 2023 a la durée de la loi de 2023, un trimestre de trop. La carrière longue du
sédentaire lit encore avant l'heure les bornes d'âge de 2023 (`dureeRequiseAvantSoixanteAns`).
La police d'avant 1957 et les surveillants d'avant 1996 n'avaient pas l'âge minoré ; le modèle
le leur donne. À relire sur le site de la CNRACL, fermé du 25 au 27 décembre : les travaux
insalubres d'un ouvrier de l'État devenu fonctionnaire, et l'âge où la décote de l'ancien
égoutier s'annule depuis septembre 2023.
