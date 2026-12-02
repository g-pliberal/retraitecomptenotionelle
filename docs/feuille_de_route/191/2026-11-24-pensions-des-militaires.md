# Les pensions des militaires dans les versions de leurs fiches

Le 24 novembre 2026, à la demande du propriétaire, qui veut chaque régime
rempli au format de la note de décision 0009, et sur la préparation du
23 novembre qu'il a acceptée avec ses valeurs par défaut, quatre fiches des
pensions militaires sont écrites version par version, chaque valeur citée à
son texte. Le travail s'est fait hors de `main` : l'étape 7 de la note occupe
les fichiers communs, et l'intégration viendra ensuite, un régime à la fois.
Les fiches et leurs tables forment un correctif déposé dans les fichiers du
projet, avec un second, qui corrige deux données que le moteur lit déjà.

**Les textes lus.** Dans l'index LEGI et l'index du Journal officiel du dépôt,
mis à jour le 23 novembre : L. 6, L. 12, L. 13, L. 14, L. 24 et L. 25 du code
des pensions civiles et militaires, toutes leurs rédactions depuis 1964 ;
R. 14 à R. 21 et D. 12 ; L. 4139-16 du code de la défense ; la loi n°
2003-775 (articles 48, 66 et 80), la loi n° 2005-270 (article 91), la loi n°
2010-1330 (articles 22, 23, 33, 35, 36, 38, 53 et 118), les décrets n°
2011-754 et n° 2011-2103, la loi n° 2014-40 (article 42), la loi n° 2023-270
(article 10, XXIV et XXX) et la loi n° 2025-1403 (articles 104 et 105) ; la
loi n° 48-1450, transcrite dans le dépôt. Sur Légifrance, les tableaux de
L. 4139-16, dont l'index aplatit les cellules fusionnées. Sur les sites de la
caisse et du ministère : la page du service des retraites de l'État sur le
calcul de la pension des militaires, sa page sur l'ouverture des droits, et
la brochure du ministère des armées de juillet 2025.

**Les quatre fiches.**

- `limite_age_militaires`, récrite : huit versions, de 1972 à 2026, et la
  table par grade de chaque rédaction de L. 4139-16
  (`legislation/limites_age_militaires_par_version.csv`, 406 lignes). Sans
  grade saisi, la limite présumée est celle du sous-officier de gendarmerie
  et de l'officier des armes, les corps les plus nombreux : cinquante-six et
  cinquante-sept ans avant 2011, cinquante-huit et cinquante-neuf après la
  marche, au lieu de la plus haute de chaque catégorie. La préparation
  disait cinquante-huit ans pour l'adjudant : son tableau dit cinquante-deux.
- `decote_des_militaires`, née : les deux décotes de L. 14, II, depuis 2004,
  et la table des deux âges qui choisissent entre elles, par génération,
  version par version (`legislation/ages_decote_militaires_par_version.csv`).
  Le décret n° 2011-2103 vaut depuis le 1er janvier 2012, lendemain de sa
  publication.
- `ouverture_pension_militaire`, née : neuf versions, de 1964 à 2026, la
  liquidation dès la radiation (L. 24, II) et la jouissance différée (L. 25),
  avec leurs deux tables, la durée de services par année où l'ancienne est
  atteinte (`legislation/services_exiges_militaires_par_version.csv`) et l'âge
  différé par génération (`legislation/age_jouissance_differee_militaires_par_version.csv`).
- `bonifications_campagne_services_aeriens`, née : six versions, de la loi de
  1924 à 2026, les bénéfices de campagne et la bonification pour services
  aériens ou sous-marins (L. 12, c et d), au-delà du maximum jusqu'à 80 %,
  dans la durée d'assurance depuis 2004, et sous la condition de quinze ans de
  services effectifs depuis le 11 novembre 2010 (loi n° 2010-1330, article
  53, IV, que l'article 118 ne date pas : l'index LEGI la date du 1er juillet
  2011). La règle manque au moteur.

**Les écarts, chiffrés sur le moteur.** Pension de l'État seule, en euros par
an à la date d'effet.

- L'officier des armes né en janvier 1969, parti à cinquante-cinq ans sans la
  durée : 26 957 € pour le moteur ; treize trimestres de décote au texte,
  22 576 € (−16,25 %).
- L'officier des armes né en janvier 1966, radié à sa limite d'âge de
  cinquante-neuf ans : 19 903 € avec dix trimestres de décote pour le moteur ;
  aucune décote au texte, 22 746 € (+14,3 %).
- Le sergent né en janvier 1979, radié à sa limite de quarante-sept ans avec
  seize ans de services : le moteur attend cinquante-quatre ans ; le texte
  sert la pension dès la radiation, sept ans plus tôt.
- L'officier né en septembre 1961, parti à quarante-cinq ans avec vingt ans
  de services : le moteur sert sa pension différée en février 2012, à
  cinquante ans et quatre mois, par une montée que nul texte n'écrit ; L. 25
  dit cinquante-deux ans depuis le 1er juillet 2011, octobre 2013.
- Le non-officier né en mars 1975, parti à quarante ans avec seize ans de
  services : le moteur lit le XXIV, G, de 2023 à la date, et sert en octobre
  2028 ; la caisse le lit par génération et la loi de 2025 l'écrit ainsi :
  janvier 2028.
- L'adjudant né en janvier 1972, radié à sa limite de cinquante-deux ans :
  27 000,53 € pour le moteur ; avec douze trimestres de campagne,
  29 189,76 € (+8,1 %) ; avec les 17,2 trimestres moyens du jaune
  budgétaire, 30 138,43 € (+11,6 %).

**Ce qui bouge à l'intégration.** La présomption de limite d'âge, que la
fiche récrite porte déjà dans ses paramètres : 16 témoins de simulation sur
935 au scénario 1, de −20,08 % (`limite_age_officier`) à +2,14 %
(`statut_militaire_1965`), huit aux scénarios 3 et 5 ; aucune page ; quatre
tests qui supposaient l'ancienne présomption, récrits avec la nouvelle
(`test_limite_age.py`, `test_emploi_retraite.py` et son jumeau JavaScript,
`test_bonifications_emplois.py`). Le second correctif ne déplace aucun
témoin. Trois cliquets baissent et seront à abaisser : les versions lues sans
trace de leur lecture (153 à 151), sans leurs deux preuves (237 à 234), les
rédactions sans statut (9 150 à 9 132) ; la carte de justesse du tableau de
bord passe de 978 à 1 004 parties. Les autres fiches et tables ne changent
aucun résultat tant que le moteur ne les lit pas.

**Ce qui reste.** Au moteur : la saisie du grade et des deux bonifications,
la lecture des tables des versions, la liquidation à la limite d'âge, le
choix de la décote par la limite du grade. Au propriétaire : la montée de 50
à 52 ans de 2011 à 2015 pour les nés de juillet 1961 à 1964, que le texte ne
fait pas et que le moteur fait ; la recommandation est le texte. La fiche
`militaires_duree_requise`, encore en prose, est à récrire avec la durée
requise des emplois classés, qui partage sa règle.

**La fusion du 2 décembre 2026.** Le 1er décembre, un autre chantier a publié
la fiche `limite_age_militaires` avec le statut de 1972 lu au Journal
officiel. Les deux fiches sont fusionnées en neuf versions : `avant_1972` et
`statut_de_1972` viennent de cette lecture, les sept versions de 2005 à 2023,
avec leurs tables par grade, viennent d'ici. Sans grade saisi, de 1972 à
2005, le modèle n'oppose plus la plus haute limite de la catégorie, mais
celle du sous-officier de gendarmerie, cinquante-cinq ans (annexe du statut),
et celle du colonel des armes, cinquante-sept ans (loi n° 75-1000, article 2,
lue au Journal officiel du 31 octobre 1975) : c'est la présomption que le
propriétaire a retenue le 24 novembre. La colonne des officiers de 1972 à
1975 n'est pas relue. L'âge de la pension différée passe à cinquante-deux ans
sans palier pour les nés de juillet 1961 à 1964 : l'article L. 25 l'écrit, et
l'article 22 de la loi n° 2010-1330 ne vise que les fonctionnaires. Le renvoi
daté de `ouverture_pension_militaire` à la colonne des limites est retiré :
les deux versions d'avant 2005 ne portent qu'une présomption.
