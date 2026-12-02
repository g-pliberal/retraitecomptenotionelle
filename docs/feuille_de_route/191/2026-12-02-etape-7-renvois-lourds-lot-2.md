# Les renvois les plus lourds, deuxième lot : la décote de la CNRACL, la durée requise de 1983, le salaire moyen des salariés agricoles, les points des exploitants agricoles, l'abattement de l'Ircantec, la proratisation du régime général

**La demande.** L'étape 7 de la note 0009 passe les trente renvois les plus
lourds du classement du 22 novembre
(`2026-11-22-etape-4-classement-des-renvois.md`) par lots de six. Ce lot
prend les rangs 7 à 12, après le premier
(`2026-12-02-etape-7-renvois-lourds-lot-1.md`). Le 2 décembre, sur
Opus 5.5. Aucun autre chantier ne touchait les fichiers communs.

**Cité, trois renvois.** Le compteur des renvois sans texte passe de 244 à
241. Aucun des 935 témoins de simulation ni des 86 rendus de page ne bouge.

- CNRACL, le barème de la décote, au 1er janvier 2004 : décret
  n° 2003-1306, article 65, III (LEGIARTI000006400937, en vigueur ce
  jour-là) : « Jusqu'au 31 décembre 2019, sont fixés comme indiqué dans le
  tableau suivant : 1° Le taux du coefficient de minoration » ; « Jusqu'en
  2005 Sans objet », puis « 2006 0,125 % Limite d'age moins 16 trimestres »,
  jusqu'à 2019. C'est le tableau de l'État, que `decote_fonction_publique`
  porte déjà. La ligne cite le même article pour l'âge d'annulation.
- Régime général, la durée requise, au 1er avril 1983 : décret n° 45-0179,
  article 70, rédaction du décret n° 82-628 (LEGIARTI000006760657), le
  « taux plein » pour « une durée au moins égale à 150 trimestres », en
  application de L. 331 dans la rédaction de l'ordonnance n° 82-270, qui
  « entreront en vigueur le 1er avril 1983 » (article 9,
  LEGIARTI000006275868). Le même texte que la décote du lot 1, sur la même
  ligne. La version `cent_cinquante` de la fiche `duree_requise_par_generation`
  les cite désormais ; elle les supposait absents de l'index.
- Exploitants agricoles, les points de retraite proportionnelle, au 1er
  janvier 1990 : décret n° 80-808, article 8-1, inséré par le décret
  n° 90-832 (LEGIARTI000006769212 ; JORFARTI000001756798), publié le
  21 septembre 1990 : « A compter du 1er janvier 1990, le versement de la
  cotisation visée au b de l'article 1123 du code rural donne droit, pour
  l'année au titre de laquelle elle est due, à un nombre de points », de 15
  à M, « arrondi au nombre entier le plus proche », les grandeurs étant
  « celles en vigueur au 1er janvier de l'année considérée ».

**Relevé, deux renvois.** Leur texte vaut, mais pas à partir du jour où
leur ligne s'ouvre. Ils restent sans citation, comme le salaire moyen du
régime général au lot 1.

- Salariés agricoles, le salaire annuel moyen par génération, au 1er janvier
  1994 : R. 351-29-1 (décret n° 93-1022) vaut depuis le 28 août 1993. Il
  s'applique aux salariés agricoles par l'article 20 du décret n° 50-1225,
  rédaction du décret n° 90-161 (LEGIARTI000006773934) : « d) Le titre V, à
  l'exception des articles R. 351-37-1, R. 351-37-2 et du chapitre 7 ». Ce
  jour différent est sans effet : nul né en 1934 n'a soixante ans avant
  1994.
- Régime général, la proratisation, au 1er janvier 1994 : R. 351-6,
  rédaction de 1985 (LEGIARTI000006749347) : « La durée maximum […] est de
  150 trimestres ». Rien ne commence en 1994 : la règle vaut depuis le
  1er avril 1983, et le renvoi ne s'en distingue de la durée requise qu'à
  partir du 28 août 1993. Sans effet pour la même raison.

**Réservé, un renvoi.** L'Ircantec, l'abattement, au 1er janvier 1971,
ouvre le fichier de son régime : il attend le point d'arrêt, comme
l'Agirc-Arrco de 2019. Le texte est lu : l'arrêté du 30 décembre 1970,
article 16 (LEGIARTI000006381606), publié le 9 février 1971, « 55 ans 0,43
[…] 64 ans 0,96 ». Ses coefficients sont ceux de la fiche et de l'IGRANTE
d'avant : l'écart du 1er janvier au 8 février 1971 ne change rien.

**Relu à l'aveugle sur Opus 5.5, dans un contexte neuf.** Fable 5.2 avait
atteint sa limite d'usage. Le relecteur a lu les textes sans voir le
travail. Ses six verdicts sont ceux du lot, textes, jours et valeurs.
Trois remarques restent hors du lot. La ligne de la CNRACL de 2004 garde
un taux plat de 1,25 %, que le barème remplace. La fiche `salaire_annuel_moyen`
attribue la règle de 1994 à la loi du 22 juillet 1993 plutôt qu'au décret
n° 93-1022. La note de la ligne de l'Ircantec de 1971 nomme encore
`abattement_points: ircantec`.

**Contrôle hors du dépôt**
(`essais/2026-12-02-controle-renvois-lourds-lot-2/` dans les fichiers du
projet). L'article 8-1 de 1990 et le tableau de l'article 65, III, sont
écrits en Python depuis les seuls textes, et comparés au moteur : 4 265 cas
de 1990 à 2040, aucun écart. Une faute volontaire en donne 1 672. Catala
n'a pas pu s'installer dans ce conteneur.

**Contrôle Z3.** Aucune surprise (112 s). Tests rapides verts (7 135).

**Ce qui suit.** Le troisième lot, rangs 13 à 18 : les meilleures années
des exploitants agricoles en 2026, leur surcote en points, le salaire moyen
des commerçants, celui des indépendants en 2006, la décote des salariés
agricoles de 1972, leur surcote.
