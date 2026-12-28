# L'année où l'on change d'emploi se compte au mois (action 193, 28 décembre 2026)

Suite de `2026-12-27-le-minimum-de-la-ratp-et-les-agents-entres-avant-dix-huit-ans.md`, dont elle ferme le premier reste.

**Ce qui était faux.** Le modèle donnait l'année entière à l'emploi qui en occupait le plus de mois : l'autre y perdait ses
mois, son salaire et ses trimestres. Chaque emploi garde désormais les siens, dans son régime.

| Régime | Ce que le texte compte de l'année |
|---|---|
| Fonction publique et régimes spéciaux | les services de date à date (code des pensions, R. 26 ; SNCF, décret n° 2008-639, article 12) |
| Régime général, salariés agricoles, artisans et commerçants | le salaire ou le revenu de l'année, tous emplois réunis (code de la sécurité sociale, R. 351-9 et D. 634-1) |
| Professions libérales et cultes | les mois ; les points et les classes se lisent sur le revenu rapporté à l'année |
| Exploitants agricoles | rien pour le statut pris après le 1er janvier (code rural, R. 731-57) ; les mois jusqu'à la cessation, à qui prend un autre métier (R. 731-83) |
| Navigants | les jours, trente par mois (code des transports, R. 6527-28), et le salaire moyen divisé par eux (R. 6527-36) |

| Carrière | Avant | Après |
|---|---|---|
| Né en janvier 1960, salarié du privé embauché aux IEG en septembre 1985, parti en janvier 2022 : sa pension des IEG | 155 trimestres, 35 757 € par an | 157 trimestres, 36 079 € |
| À l'État d'octobre 1982 à avril 2005, puis salarié : sa pension de l'État | 10 782 € | 11 444 € |
| Né en juillet 1955, admis à la SNCF à dix-sept ans, parti à cinquante-cinq | 146 trimestres | 148 |
| Né en janvier 1962, militaire en 1985, à l'État de septembre 2000 à mai 2001, puis à la commune, parti en janvier 2024 : sa pension de la CNRACL | 90 trimestres, 14 682 € | 93 trimestres, 15 171 € |
| Né en janvier 1968, salarié en 1990, navigant depuis octobre 2000, parti en janvier 2024 : sa pension de navigant | 14 892 € | 14 235 € |
| Député de juillet 2002 à juin 2017 | 34 190 € | 34 811 € |

L'effet va dans les deux sens : celui qu'on embauche en septembre gagne ses quatre mois, celui qu'on embauche en octobre n'a
plus l'année entière.

**Trois règles voisines, corrigées au passage :**

- l'année où la limite d'âge arrête un agent public n'a plus que ses mois de services, et non quatre trimestres : c'était un
  reste de la note `2026-12-26-le-service-national-des-regimes-speciaux.md` ;
- le maître du privé radié pour invalidité un 1er janvier l'est de l'emploi qu'il tenait la veille : 21 165 € par an, et non
  16 116 ;
- la pension militaire laissée à part, quand l'emploi civil a duré moins d'un an, n'a plus la prime de police ni le cinquième
  des contrôleurs aériens que cet emploi y ajoutait : 14 654 €, et non 17 878, à l'ancien militaire devenu onze mois policier.

**Sur le site**, une activité peut désormais s'ajouter sous le statut qu'on a quitté dans l'année : la saisie la refusait.

**Les vérifications.** Un second Opus a relu le code et les textes quatre fois. Chaque faute qu'il a trouvée est corrigée,
avec son test écrit d'abord, valeur posée à la main (`tests/test_annee_du_changement.py`, `tests/test_limite_age.py`,
`tests/test_invalidite.py`, `tests/test_services_au_mois.py`). Quand l'emploi change un 1er janvier, rien ne bouge : 498 carrières
sur 500 tirées au hasard, les deux autres pour l'année de la limite d'âge.

La règle est dans la fiche `un_statut_par_annee` et dans celles des régimes ; le code, dans `carriere.js`
(`mois_des_statuts`, une ligne par statut l'année d'un changement), `compter.js`, `coordonner.js`, `acquerir.js` et
`liquider.js`.

**Reste** :

- l'année que coupe une maladie, un chômage ou un congé va encore entière à ce qui en occupe le plus de mois ; un relevé
  importé garde un seul statut par année ;
- le chômeur dont un régime s'ouvre tôt, ancien policier, cheminot ou navigant : le modèle cesse de l'indemniser à l'âge de ce
  régime, quand le code du travail lit celui du régime général (L. 351-19, puis L. 5421-4). Né en janvier 1960, policier de
  1980 à 2001 puis salarié, au chômage de 2016 à 2021 : 20 391 € par an, et non 27 261 €. C'est l'étape suivante ;
- le navigant sans emploi : le modèle lui compte des années que sa caisse ne valide pas, ou pas dans le montant de la pension
  (R. 6527-28 et R. 6527-29 ; notice « Validations gratuites, versements de cotisations et rachats » de janvier 2026) ;
- l'ancien militaire sans pension militaire qui entre à la commune : ses années d'armée vont au régime général, quand la
  CNRACL les compte (L. 5, 2° du code des pensions ; décret n° 2003-1306, article 8) ;
- le fonctionnaire rétabli au régime général : l'année où il entre ou part y vaut ses trimestres civils, quand le salaire
  porté au compte en validerait jusqu'à quatre (code de la sécurité sociale, D. 173-16 et R. 351-9) ;
- la pension différée d'un agent que la limite d'âge arrête suit les revalorisations depuis le 1er janvier suivant, et non
  depuis le mois de sa radiation : un demi pour cent au plus ;
- une activité de front, l'année où l'on change d'emploi : la part de l'année couverte est la plus longue des deux, et non
  leur réunion ; ajoutée sous le statut quitté, elle donne ses options, temps partiel ou micro-entreprise, à tout le revenu ;
- l'agent des IEG entré en mai 1960 : 110,33 trimestres au lieu de 111,33 ;
- la pension prise un 1er janvier dans un régime au dernier salaire lit le salaire de l'année qui commence : aux IEG, 38 945 €
  au lieu de 38 716 à qui est né en janvier 1961.
