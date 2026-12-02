# Les renvois les plus lourds, troisième lot : les meilleures années et la surcote des exploitants agricoles, le salaire moyen des commerçants et des indépendants, la décote et la surcote des salariés agricoles

**La demande.** L'étape 7 de la note 0009 passe les trente renvois les plus
lourds du classement du 22 novembre
(`2026-11-22-etape-4-classement-des-renvois.md`) par lots de six. Ce lot
prend les rangs 13 à 18, après le deuxième
(`2026-12-02-etape-7-renvois-lourds-lot-2.md`). Le 2 décembre, sur
Opus 5.5. Aucun autre chantier ne touchait les fichiers communs.

**Cité, quatre renvois, et un cinquième né cité.** Le compteur des renvois
sans texte passe de 241 à 237.

- Exploitants agricoles, les meilleures années, au 1er janvier 2026 : code
  rural, L. 732-24, rédaction du 1er janvier 2026 (LEGIARTI000053280317) :
  la pension des affiliés d'avant 2016 « cumule : 1° Un montant calculé dans
  les conditions prévues à l'article L. 732-18 [...] sur les bases des seuls
  revenus des années à compter du 1er janvier 2016 » et, au 2° b, la part des
  points d'avant 2016 ; ces dispositions « s'appliquent aux pensions prenant
  effet à compter du 1er janvier 2026 » (loi n° 2025-199, article 87, VIII,
  C), sous la double liquidation du B, que la ligne porte déjà.
- Exploitants agricoles, la surcote, au 1er janvier 2004 : L. 732-25-1
  (LEGIARTI000006585547) : la durée accomplie « après l'âge prévu à
  l'article L. 732-18 et au-delà de la durée minimale prévue à l'article
  L. 732-25, donne lieu à une majoration de la pension dans des conditions
  fixées par décret », « applicables aux périodes accomplies à compter du
  1er janvier 2004 » (loi n° 2003-775, article 99, VI). Le même identifiant
  cite le barème que la correction ajoute (ci-dessous).
- Salariés agricoles, la décote, au 1er avril 1983 : décret n° 50-1225,
  article 55, rédaction du décret n° 82-1054 (LEGIARTI000006774002) : « Pour
  chaque trimestre ainsi retenu, le coefficient de minoration à appliquer au
  " taux plein " est 2,5 p. 100 », l'article 1er de ce décret « entreront en
  vigueur le 1er avril 1983 » (son article 2, LEGIARTI000006272103). Comme
  au régime général au premier lot, le renvoi est ôté des six lignes de 1972
  à mars 1983, où le taux croît avec l'âge seul (fiche `decote_avant_1983`) :
  sans effet, le taux de la ligne étant celui que la table rendait.
- Salariés agricoles, la surcote, au 1er janvier 2004 : code rural, L. 742-3
  (LEGIARTI000006585724, en vigueur du 22 juin 2000 au 1er juillet 2004) :
  « sont applicables au régime des assurances sociales agricoles : 1° Les
  dispositions suivantes du livre III du code de la sécurité sociale : [...]
  titre V à l'exception du chapitre VII », où L. 351-1-2 crée la surcote des
  périodes accomplies depuis le 1er janvier 2004.

**Corrigé : la surcote des exploitants agricoles est datée comme le texte la
date.** Le moteur servait le taux plat de la période à tous les trimestres
cotisés depuis l'année de l'âge légal : 0,75 % jusqu'en 2008, 1,25 % ensuite,
sans dater ni la durée minimale ni l'anniversaire. D. 732-42 (décret
n° 55-753, article 29-1, en 2004 ; rédactions de décembre 2006 et du 1er
janvier 2009, LEGIARTI000006597433 et LEGIARTI000020090088) ne compte que la
durée « accomplie à compter du 1er janvier 2004, postérieurement au
soixantième anniversaire de l'assuré et au-delà de la durée minimale », retient
pour l'année de l'anniversaire « les trimestres civils entiers suivant celui
au cours duquel est survenu cet anniversaire », et gradue les taux depuis 2007 :
« 3 % par année pour la première année », « 4 % par année pour les années
suivantes », « 5 % par année après le soixante-cinquième anniversaire », puis
« pour les trimestres accomplis à compter du 1er janvier 2009, 5 % par année ».
C'est, date pour date, le barème de D. 351-1-4 : les lignes de la MSA des
non-salariés depuis 2004 portent désormais `surcote_bareme:
surcote_regime_general`, que le moteur sait déjà lire en points (la CNAVPL).

Six des 935 témoins de simulation baissent au scénario 1, de 2,0 à 5,0 % ;
aucun rendu de page ne change. Exemple : un exploitant agricole né en janvier
1945, installé à 21 ans, parti en février 2009 à 64 ans. Il atteint ses 154
trimestres en 2004 et ses 60 ans au 1er trimestre 2005 : quinze trimestres de
surcote, du 2e trimestre 2005 à la fin de 2008, dont quatre à 0,75 % et onze à
1 %, soit 14 %. Le moteur en comptait seize à 1,25 %, soit 20 % : sa pension
au départ passe de 15 158 € à 14 400 €. Né en 1955 et parti en 2019, il
atteint la durée à la mi-2017 : six trimestres et non huit, 7,5 % au lieu de
10 %. Un chef installé à 17 ans, né le 15 janvier 1962, gagne en revanche un
trimestre, celui de 2024 qui suit ses 62 ans et demi : 6,25 % au lieu de 5 %.

**Deux mots restent au propriétaire**, la correction prenant la lecture la
plus proche du barème du régime général. Pour les nés avant 1949 partis en
2007 ou 2008, D. 732-42 passe à 1 % « au-delà de cent soixante-quatre
trimestres » de durée totale, le barème au cinquième trimestre de surcote :
jusqu'à 1,75 point d'écart, dans les deux sens. Et « la première année »
peut se lire à l'année civile, le barème comptant les quatre premiers
trimestres : jusqu'à 0,75 point, pour les nés avant 1949 partis après 2008.
La fiche `surcote_regime_general` le note à relire.

**Relevé, un renvoi.** Commerçants, le revenu annuel moyen par génération,
au 1er janvier 1994 : R. 634-1-1, rédaction du décret n° 93-1022
(LEGIARTI000006751725), vaut depuis le 28 août 1993 : « Dix années pour
l'assuré né avant le 1er janvier 1934 ; Onze années pour l'assuré né en 1934
ou 1935 » et jusqu'à vingt-quatre pour 1952. Le jour diffère, sans effet,
comme le salaire moyen du régime général au premier lot : nul né en 1934 n'a
soixante ans avant 1994. Il reste sans citation.

**Réservé, un renvoi.** Le revenu annuel moyen du régime social des
indépendants, au 1er janvier 2006, ouvre le fichier de son régime : il attend
le point d'arrêt. Le texte est R. 634-1-1, rédaction du 15 février 2004
(LEGIARTI000006751726), en vigueur ce jour-là.

**Relu à l'aveugle sur Opus 5.5, dans un contexte neuf.** Fable 5.2 avait
atteint sa limite d'usage. Le relecteur a lu les textes sans voir le
travail. Il confirme les six verdicts, textes, jours et valeurs, et calcule
au texte les trois cas qu'on lui soumettait : 7,5 % pour le né de 1955,
comme le moteur ; 14,25 % pour le né de 1945 à la lecture de l'année civile,
qu'il juge la plus probable (« au titre d'une année civile »), 14 % sinon,
comme le moteur ; 14 % pour un né de 1940 parti en 2007, dont la durée
dépassait déjà cent soixante-quatre trimestres en 2004, où le moteur donne
13 %. Ce sont les deux lectures laissées au propriétaire. Trois remarques
hors du lot : le taux de 2004 se citerait plus exactement par le décret
n° 2004-156 (article 29-1 du décret n° 55-753, en vigueur le 19 février),
sans effet, aucun trimestre de surcote ne précédant avril 2004 ; la
rédaction de L. 732-24 en vigueur est celle de la loi n° 2025-1403, article
103, III ; la fiche `revenu_annuel_moyen_independants` cite pour 2004 la
rédaction de 2007 de R. 634-1-1 (LEGIARTI000006751727) et non celle de 2004
(LEGIARTI000006751726).

**Contrôle hors du dépôt**
(`essais/2026-12-02-controle-renvois-lourds-lot-3/` dans les fichiers du
projet). D. 732-42 écrit en Python depuis les seuls textes, contre le
moteur, sur 732 carrières d'exploitant partis de 2004 à 2011 : 561 écarts
avant la correction, jusqu'à 18,25 points ; 152 après, tous en 2007 et 2008,
au plus 1,75 point, ceux des « cent soixante-quatre trimestres ». Une faute
volontaire en donne 236. Catala n'est pas installé dans ce conteneur.

**Contrôle Z3.** Aucune surprise (140 s). Tests rapides verts (7 129).

**Ce qui suit.** Le quatrième lot, rangs 19 à 23 et 25 : le salaire moyen
des artisans, les cotisations par classes de la Cipav, la décote des
indépendants en 2006, la surcote de l'État et de la CNRACL en 2004, la
proratisation des indépendants en 2006.
