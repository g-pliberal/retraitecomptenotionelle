# Les renvois les plus lourds, cinquième et dernier lot : l'âge du taux plein de 1983, l'abattement du RCO des artisans, la durée des salariés agricoles, la surcote des commerçants, l'âge légal de 1994, l'abattement du RCI ; et le point d'arrêt

**La demande.** L'étape 7 de la note 0009 passe les trente renvois les plus
lourds du classement du 22 novembre
(`2026-11-22-etape-4-classement-des-renvois.md`) par lots de six. Ce lot
prend les rangs 26 à 31, après le quatrième
(`2026-12-02-etape-7-renvois-lourds-lot-4.md`) ; le rang 24, d'avant 1983,
n'en était pas. Le 2 décembre, sur Opus 5.5. Aucun autre chantier ne
touchait les fichiers communs. Après lui, le point d'arrêt : la fin de
cette note rassemble ce que le propriétaire tranche.

**Cité, deux renvois.** Le compteur des renvois sans texte passe de 235 à
233.

- Régime général, l'âge du taux plein, au 1er avril 1983 : décret
  n° 45-0179, article 70, rédaction du décret n° 82-628
  (LEGIARTI000006760657), le même texte que la décote et la durée requise
  de cette ligne : la minoration court sur « le nombre de trimestres
  correspondant à la durée séparant l'âge auquel leur pension prend effet de
  leur soixante-cinquième anniversaire », et l'ordonnance n° 82-270
  « entrer[a] en vigueur le 1er avril 1983 » (article 9). La version
  `ordonnance_de_1982` de la fiche `age_annulation_decote` cite désormais
  l'article 70 ; elle reste supposée, l'article 1er de l'ordonnance n'étant
  ni dans l'index LEGI ni dans l'index JORF, qui n'en a que le titre.
- Commerçants, la surcote, au 1er janvier 2004 : L. 634-2, rédaction de la
  loi n° 2003-775 (LEGIARTI000006743946) : les prestations sont
  « calculées, liquidées et servies dans les conditions définies [...] à
  l'article L. 351-1-2 », « applicables aux périodes accomplies à compter du
  1er janvier 2004 » (article 25, IV) ; D. 634-1 (LEGIARTI000006737962) y
  rend applicable D. 351-1-4, 0,75 % par trimestre. La fiche
  `surcote_regime_general` le note dans ses lectures, et rattache à sa
  version de 2009 les rédactions de L. 634-2 (2023) et de D. 634-1 (2026)
  en vigueur, que la citation l'obligeait à suivre (le cliquet des
  rédactions sans statut passe de 9 140 à 9 138).

Rien ne bouge : 65 ans et le barème du régime général étaient déjà ceux du
moteur. Exemple tiré du texte, à la main et au moteur : un salarié né le
1er avril 1920, parti le 1er avril 1984 avec 141 trimestres ; quatre
trimestres le séparent de soixante-cinq ans, neuf des 150 ; le plus petit,
quatre : taux de 50 % × (1 − 4 × 2,5 %) = 45 %.

**Relevé, trois renvois**, sans citation : aucun texte ne les fait le jour
où leur ligne s'ouvre.

- Salariés agricoles, la durée requise, au 1er janvier 1994 : R. 351-45,
  II, rédaction du décret n° 93-1022 (LEGIARTI000006749449), leur est
  applicable par l'article 20 du décret n° 50-1225, rédaction du décret
  n° 90-161 (LEGIARTI000006773934 : « d) Le titre V »), depuis le 28 août
  1993. Le jour diffère, sans effet, comme pour leur salaire moyen au
  deuxième lot : jusqu'en 1993, la durée de R. 351-45 est 150 trimestres
  pour les nés avant 1934, qui n'ont pas soixante ans avant 1994.
- Régime général, l'âge légal, au 1er janvier 1994 : R. 351-2, rédaction de
  1985 (LEGIARTI000006749340), « fixé à soixante ans ». Rien ne change en
  1994 ; la ligne s'ouvre ce jour-là pour la durée et le salaire moyen.
  Sans effet : la ligne d'avant porte soixante ans elle aussi.
- RCO des artisans, l'abattement, au 1er janvier 2008 : aucun texte. Les
  arrêtés qui modifient le règlement en 2003, 2007 et 2009
  (JORFARTI000001092635, JORFARTI000017871580, JORFARTI000021059798) ne
  touchent pas à l'abattement ; le tableau de 1984 n'est publié qu'en
  analyse. Le barème de l'annexe 2 du RCI (2013) est l'approximation que la
  fiche `abattement_rci` déclare déjà. Au point d'arrêt.

**Réservé, un renvoi.** Le RCI, l'abattement, au 1er janvier 2013, ouvre le
fichier de son régime. Le texte est lu : règlement de l'arrêté du 9 février
2012, article 12 (LEGIARTI000054891893) et annexe 2 (LEGIARTI000054892591),
en vigueur ce jour-là, de 1 % à un trimestre manquant à 22 % à vingt.

**Relu à l'aveugle sur Opus 5.5, dans un contexte neuf**, sur une copie de
`main` d'avant ce travail : Fable 5.2 avait atteint sa limite d'usage. Le
relecteur confirme les textes et les valeurs des six, le relevé des 2, 3
et 5 et la réserve du 6, et calcule le même 45 %. Il classe le 1 et le 4
en relevés, leurs articles valant dans LEGI depuis le 23 juillet 1982 et le
22 août 2003. Cette session les garde cités, selon la règle des lots
précédents : le jour cité est celui où le texte fait valoir la règle (la
décote du 1er avril 1983 au premier lot, la surcote des salariés agricoles
de 2004 au troisième). Il note deux ambiguïtés, déjà dans les fiches : le
prorata de D. 351-1-4 l'année des soixante ans, que le moteur n'applique
pas ; et l'article 12 du RCI, qui ne dit pas qu'on retient le plus petit
des deux décomptes.

**Contrôle hors du dépôt**
(`essais/2026-12-02-controle-renvois-lourds-lot-5/` dans les fichiers du
projet). Écrits en Python depuis les seuls textes, contre le moteur :
D. 351-1-4 pour 3 756 commerçants partis de 2004 à 2006 (2 416 avec
surcote), l'article 70 pour 7 035 salariés partis du 1er avril 1983 au
1er août 1993 (3 045 minorés) : aucun écart. Les fautes volontaires (le
trimestre de l'anniversaire compté, l'âge de 66 ans) en donnent 396 et
3 015. Catala n'est pas installé dans ce conteneur.

**Contrôle Z3.** Aucune surprise (122 s). Tests rapides verts (7 150).

## Le point d'arrêt de l'étape 7 : ce que le propriétaire tranche

Les trente renvois les plus lourds sont passés. Le compteur des renvois sans
texte est passé de 247 à 233 sur les cinq lots. Rien n'est tranché ici ;
chaque point renvoie à la note qui le détaille.

1. **La règle des renvois ouverts à la création de leur fichier.** Faire
   partir le fichier du régime du jour du texte, ou laisser le renvoi sans
   citation. Elle vaut pour les 57 renvois sans effet rangés à part
   (`2026-12-01-etape-7-rangement-complementaires-publiques.md`) et pour six
   des plus lourds, dont le texte est lu : l'Agirc-Arrco en 2019 (lot 1),
   l'Ircantec en 1971 (lot 2), le RSI en 2006, revenu moyen (lot 3), décote
   et proratisation (lot 4), la Cipav complémentaire en 1979 (lot 4), le RCI
   en 2013 (ce lot).
2. **La surcote des exploitants agricoles** (lot 3) : D. 732-42 passe à 1 %
   « au-delà de cent soixante-quatre trimestres » pour les nés avant 1949
   partis en 2007 ou 2008, là où le barème compte le cinquième trimestre de
   surcote (jusqu'à 1,75 point) ; et « la première année » peut se lire à
   l'année civile (jusqu'à 0,75 point).
3. **R. 26 et la durée qui ouvre la surcote du fonctionnaire** (lot 4) :
   arrondir ou non la durée d'assurance à quarante-cinq jours ; seize des
   4 088 cas du contrôle en dépendent.
4. **Le compte au jour** (lot 4) : le moteur compte au mois ; né le 15, le
   fonctionnaire pourrait gagner un trimestre d'arrondi.
5. **L'abattement du RCO des artisans de 2008 à 2012** (ce lot) et de
   l'Arrco en 1961 (lot 1) : aucun texte lisible ; le barème des caisses
   d'alors est au Bulletin officiel. Garder l'approximation, ou demander
   aux caisses.
6. **Le prorata de D. 351-1-4 en 2004 à 2006** (ce lot, fiche
   `surcote_regime_general`) : la pratique de la caisse est inconnue.
7. **Les points laissés aux rangements**
   (`2026-12-01-etape-7-rangement-regimes-speciaux-de-2008.md`) : la
   Cavimac forfaitaire de 1979 (deux renvois au salaire moyen qu'aucun
   texte ne fait), le jour d'entrée en vigueur d'un texte d'avant 2004 sans
   date propre, les clercs de notaires de 2008.

**Deux corrections à mener, hors de cette étape**, sans accord à demander
(règle 1 du propriétaire : le texte est clair, le modèle s'en écarte),
chacune dans une session à elle, puisqu'elles coupent une ligne et peuvent
changer des résultats :

- La surcote du code des pensions en 2009 (lot 4) : la loi n° 2008-1330,
  article 89, III, applique ses « trimestres entiers cotisés » et 1,25 %
  aux pensions prenant effet à compter du 1er avril 2009, et le décret
  n° 2008-1497 de même pour la CNRACL ; le modèle coupe au 1er janvier. Une
  pension de janvier à mars 2009 garde l'arrondi à l'entier supérieur.
- Les pensions de l'Agirc et de l'Arrco de janvier à mars 1983
  (`2026-12-02-etape-7-rangement-dernier-lot.md`) : l'arrêté d'agrément de
  l'accord du 4 février 1983 ne l'applique « à compter du 01-04-1983 » ; le
  modèle ouvre la ligne au 1er janvier.

**Ce qui suit.** Le propriétaire tranche ces points ; puis les renvois sans
texte qui restent, au-delà des trente, en séance neuve.
