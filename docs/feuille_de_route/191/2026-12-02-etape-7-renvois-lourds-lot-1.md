# Les renvois les plus lourds, premier lot : le salaire annuel moyen, la décote et la surcote du régime général, l'Agirc-Arrco, l'Arrco, la décote du fonctionnaire de l'État

**La demande.** L'étape 7 de la note 0009 passe, après le rangement des
renvois sans effet (`2026-12-02-etape-7-rangement-dernier-lot.md`), aux
trente plus lourds du classement du 22 novembre
(`2026-11-22-etape-4-classement-des-renvois.md`, rangs 1 à 31 sans le 24),
par lots de six : chacun lu au texte, relu par une autre session, et
quelques règles contrôlées en Catala hors du dépôt. Ce lot prend les rangs 1
à 6. Le 2 décembre, sur Opus 5.5. Aucun autre chantier ne touchait les
fichiers communs.

**Cité, trois renvois.** Le compteur des renvois sans texte passe de 247 à
244. Le paquet change de ces seules citations ; aucun des 935 témoins de
simulation ni des 86 rendus de page ne bouge.

- Régime général, la surcote, au 1er janvier 2004 : loi n° 2003-775,
  article 25 (JORFARTI000001644265), qui crée L. 351-1-2 ; « IV. - Les
  dispositions du présent article sont applicables aux périodes accomplies
  à compter du 1er janvier 2004 ». Le taux, 0,75 % par trimestre, est celui
  de D. 351-1-4 (décret n° 2004-156, en vigueur le 19 février), que la fiche
  porte déjà. Aucune pension n'a de surcote avant le 1er avril 2004.
- Fonctionnaire de l'État, le barème de la décote, au 1er janvier 2004 :
  loi n° 2003-775, article 66, III, dans sa version de LEGI qui porte le
  tableau (LEGIARTI000006758610) : « Jusqu'en 2005 : Sans objet », puis
  « 2006 : 0,125 % : Limite d'âge moins 16 trimestres », jusqu'à 2019. La
  table `decote_fonction_publique.csv` en est la copie exacte. La relecture
  a fait préférer cet identifiant à celui du Journal officiel
  (JORFARTI000002020831), dont le texte indexé n'a pas le tableau.
- Régime général, la décote, au 1er avril 1983 : décret n° 45-0179,
  article 70, rédaction du décret n° 82-628 (LEGIARTI000006760657), « pour
  l'application des articles L. 331, deuxième alinéa, et L. 332 » dans leur
  rédaction de l'ordonnance n° 82-270, qui « entreront en vigueur le 1er
  avril 1983 » (article 9, LEGIARTI000006275868) : « Pour chaque trimestre
  ainsi retenu, le coefficient de minoration à appliquer au " taux plein "
  est 2,5 p. 100 ». La fiche `decote_regime_general` cite désormais ces deux
  textes dans sa version de 1983, qui les supposait absents de l'index.

**Corrigé, sans effet : la décote du régime général ne s'ouvre plus en
1972.** Le renvoi `decote_par_generation` était posé sur les six lignes du
1er janvier 1972 au 31 mars 1983. Aucun texte ne le fait alors : le taux
croît avec l'âge seul (fiche `decote_avant_1983`, article 72-1 du décret
n° 45-0179 en 1972), et la fiche du renvoi « ne dit rien de ces pensions ».
Le renvoi ne s'ouvre plus qu'au 1er avril 1983. Rien ne bouge : sans lui,
le moteur prend le taux de la ligne, 2,5 %, celui que la table rendait pour
toute génération d'avant 1944. Le salarié agricole (rang 17) porte le même
renvoi depuis 1972, pour un lot suivant ; son texte de 1983 est l'article 55
du décret n° 50-1225 (LEGIARTI000006774002).

**Relevé, trois renvois.**

- Régime général, le salaire annuel moyen par génération, au 1er janvier
  1994 : R. 351-29-1, créé par le décret n° 93-1022, article 7
  (JORFARTI000001742251), vaut depuis le 28 août 1993. Le jour diffère,
  sans effet : nul né en 1934 n'a soixante ans avant 1994. Les nombres
  d'années, onze pour 1934 jusqu'à vingt-quatre pour 1947, sont ceux de
  `annees_salaire_reference.csv`. La rédaction de 1993 donnait vingt-cinq
  ans à toute pension d'après 2007, quelle que soit la naissance ; celle du
  27 avril 2007, la génération seule : aucune pension de 2008 n'a vu la
  première.
- Agirc-Arrco, les coefficients d'anticipation, au 1er janvier 2019 : accord
  du 17 novembre 2017, article 84 (KALIARTI000036731926), en vigueur ce
  jour-là ; ses deux tables sont celles du moteur. Mais le renvoi ouvre le
  fichier du régime : le contrôle Z3 y voit une surprise, le régime n'ayant
  aucune ligne avant. C'est la question réservée au point d'arrêt, comme
  pour l'article 85, 3, au lot des complémentaires publiques : l'identifiant
  est ici pour ce jour-là.
- Arrco, l'abattement, au 1er janvier 1961 : l'accord du 8 décembre 1961
  (`textes/apportes/accord_1961_12_08_arrco.md`) ne porte aucun barème de
  prestations, et n'est pas dans KALI. La version de la fiche reste
  supposée. La relecture note que le moteur abat au trimestre là où le
  barème d'alors se lisait sans doute à l'année ; aucun texte lu ne le dit.

**Relu à l'aveugle sur Opus 5.5, dans un contexte neuf.** Le relecteur a lu
les textes avant le travail. Les six conclusions sont confirmées, texte,
jour et valeur. Deux remarques restent hors du lot : avant 1983, l'article
70 de 1973 majore « par année » quand le modèle compte au trimestre (fiche
`decote_avant_1983`) ; la ligne 2020 de la table des fonctionnaires est la
jonction avec L. 14 seul, au niveau `haute`.

**Catala**, hors du dépôt
(`essais/2026-12-02-catala-renvois-lourds-lot-1/` dans les fichiers du
projet) : les articles 84 et 85, 3, de l'accord de 2017 et le tableau de
l'article 66, III, écrits depuis les seuls textes, contre le moteur :
2 841 cas, aucun écart ; une faute volontaire en donne 42.

**Contrôle Z3.** Aucune surprise, une fois l'Agirc-Arrco retirée (110 s).
Tests rapides verts.

**Ce qui suit.** Le deuxième lot, rangs 7 à 12 : la décote de la CNRACL, la
durée requise du régime général de 1983, le salaire annuel moyen des
salariés agricoles, les points des exploitants agricoles, l'abattement de
l'Ircantec, la proratisation du régime général.
