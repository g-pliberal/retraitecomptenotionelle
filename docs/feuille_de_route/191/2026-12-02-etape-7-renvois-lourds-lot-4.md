# Les renvois les plus lourds, quatrième lot : le salaire moyen des artisans, les classes de la Cipav, la décote et la proratisation des indépendants en 2006, la surcote de l'État et de la CNRACL en 2004

**La demande.** L'étape 7 de la note 0009 passe les trente renvois les plus
lourds du classement du 22 novembre
(`2026-11-22-etape-4-classement-des-renvois.md`) par lots de six. Ce lot
prend les rangs 19 à 23 et 25, après le troisième
(`2026-12-02-etape-7-renvois-lourds-lot-3.md`). Le 2 décembre, sur
Opus 5.5. Aucun autre chantier ne touchait les fichiers communs.

**Cité, deux renvois.** Le compteur des renvois sans texte passe de 237 à
235.

- Fonctionnaires de l'État, la surcote, au 1er janvier 2004 : code des
  pensions civiles et militaires, L. 14, III, rédaction de la loi
  n° 2003-775 (LEGIARTI000006362704, en vigueur du 1er janvier 2004 au
  18 décembre 2008) : le nombre de trimestres « de services effectués après
  le 1er janvier 2004, au-delà de l'âge de soixante ans et en sus du nombre
  de trimestres nécessaires » ; « Le nombre de trimestres correspondant est
  arrondi à l'entier supérieur dans des conditions définies par décret » ;
  « 0,75 % par trimestre supplémentaire, dans la limite de vingt
  trimestres ».
- CNRACL, la surcote, au 1er janvier 2004 : décret n° 2003-1306, article 20,
  II (LEGIARTI000006400883, en vigueur du 1er janvier 2004 au 1er janvier
  2009) : les mêmes mots, « arrondi à l'entier supérieur » sans renvoi à un
  décret.

**Corrigé : de 2004 à 2008, le trimestre entamé de surcote compte.** Le
moteur ne comptait que les trimestres entiers de services, la règle des
« trimestres entiers cotisés » que la loi n° 2008-1330 n'a posée qu'ensuite.
Pour une pension du code des pensions (État, CNRACL, ouvriers de l'État, dont
le décret n° 2004-1056, article 16, dit de même) prenant effet avant 2009, le
trimestre entamé avant la date d'effet compte désormais
(`coefficientSurcoteDatee`), même quand la durée d'assurance, arrondie au
trimestre, n'en laisse pas la place : elle n'est que la condition,
« supérieure au nombre de trimestres nécessaires ». Exemple : un fonctionnaire
de l'État né le 1er janvier 1940, entré à vingt ans, parti le 1er août 2004 :
sept mois de services depuis le 1er janvier 2004, trois trimestres et non
deux, 2,25 % au lieu de 1,5 % ; son taux passe de 76,125 % à 76,6875 %, sa
pension de 0,74 %. Le gain vaut au plus un trimestre, 0,75 % de la pension.
Aucun des 935 témoins ni des 86 rendus de page ne bouge.

**Relevé, un renvoi.** Artisans, le revenu annuel moyen par génération, au
1er janvier 1994 : R. 634-1-1, rédaction du décret n° 93-1022
(LEGIARTI000006751725), vaut depuis le 28 août 1993, pour les artisans comme
pour les commerçants (R. 634-1 vise les « professions artisanales,
industrielles et commerciales ») : « Dix années pour l'assuré né avant le
1er janvier 1934 ; Onze années pour l'assuré né en 1934 ou 1935 ». Le jour
diffère, sans effet, comme pour les commerçants au troisième lot : nul né en
1934 n'a soixante ans avant 1994. Il reste sans citation.

**Réservé, trois renvois**, qui ouvrent le fichier de leur régime et
attendent le point d'arrêt :

- Cipav complémentaire, les cotisations par classes, en 1979 : décret
  n° 79-262, article 1er (LEGIARTI000006767470) : « A compter du 1er janvier
  1979, il est institué un régime d'assurance vieillesse complémentaire
  obligatoire » ; les classes à l'article 2 (LEGIARTI000006767473 de 1979 à
  1985) : six classes de 4 à 40 points, la classe fixée « dans les conditions
  fixées par les statuts ».
- Régime social des indépendants, la décote et la proratisation (deux renvois), au 1er
  janvier 2006 : L. 634-2 (LEGIARTI000006743947, en vigueur du 3 août 2005 au
  22 décembre 2006) : les prestations sont « calculées, liquidées et servies
  dans les conditions définies [...] du premier au quatrième alinéas de
  l'article L. 351-1, à l'article L. 351-1-2 ».

**Relu à l'aveugle sur Opus 5.5, dans un contexte neuf.** Fable 5.2 avait
de nouveau atteint sa limite d'usage. Le relecteur a lu les textes sans voir
le travail. Il confirme les six verdicts, textes, jours et valeurs, et
calcule à la main les cas de l'exemple, au trimestre près : 1, 2, 3 et 4
trimestres pour des départs au 1er février, au 1er mai, au 1er août 2004 et
au 1er janvier 2005, comme le moteur corrigé. Il ne trouve, comme cette
session, aucun décret qui fixe pour l'État les « conditions » de l'arrondi
(R. 26 ne vise que les trimestres liquidables).

**Contrôle hors du dépôt**
(`essais/2026-12-02-controle-renvois-lourds-lot-4/` dans les fichiers du
projet). L. 14, III, écrit en Python depuis les seuls textes, contre le
moteur, sur 4 088 carrières de l'État et de la CNRACL parties de 2004 à
2008 : aucun écart après la correction ; la faute volontaire (l'arrondi
inférieur) en donne 704. Catala n'est pas installé dans ce conteneur.

**Contrôle Z3.** Aucune surprise (117 s). Tests rapides verts.

**Trois mots au point d'arrêt**, aucun tranché ici :

- La loi n° 2008-1330, article 89, III, applique ses « trimestres entiers
  cotisés » et son taux de 1,25 % « aux pensions prenant effet à compter du
  1er avril 2009 » ; le décret n° 2008-1497, article 7, II, de même pour la
  CNRACL. Le modèle coupe au 1er janvier 2009 : une pension de janvier à mars
  2009 perd l'arrondi à l'entier supérieur. C'est le renvoi de 2009, hors de
  ce lot ; la fiche `surcote_fonction_publique` le note à relire.
- Si R. 26 (« la fraction de trimestre égale ou supérieure à quarante-cinq
  jours est comptée pour un trimestre ») arrondit aussi la durée
  d'assurance qui ouvre la surcote, seize des 4 088 cas du contrôle en
  gagnent un trimestre : ceux dont la durée ne dépasse la durée requise que
  de deux mois. Le moteur, comme le texte de L. 14 lu seul, ne l'arrondit
  pas.
- Le moteur compte au mois : un fonctionnaire né le 15 du mois a ses
  soixante ans le 15, et l'arrondi au trimestre supérieur pourrait, compté au
  jour, lui donner un trimestre de plus. Et l'ouvrier de l'État né en 1940,
  dans la carrière simple du dépôt, n'a aucune surcote en 2004 : à voir,
  hors de ce lot.

**Ce qui suit.** Le cinquième lot, rangs 26 à 31 : l'âge du taux plein du
régime général en 1983, l'abattement des points des artisans en 2008, la
durée requise des salariés agricoles en 1994, la surcote des commerçants en
2004, l'âge légal du régime général en 1994, l'abattement des points du
régime complémentaire des indépendants en 2013.
