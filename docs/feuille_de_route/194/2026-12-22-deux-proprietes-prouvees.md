# Action 194 : travailler plus longtemps ne baisse pas la pension, prouvé ; un fichier réécrit, toujours relu

Le 22 décembre 2026. Deux corrections reprises d'un dossier d'audit préparé hors
du dépôt, que le propriétaire a fait évaluer et dont il a accepté les parties
justes, une par une.

**La preuve.** Deux propriétés de la pension restaient « indécises » : Z3 ne
répondait pas dans ses dix minutes
(`2026-12-22-controle-z3-des-buralistes.md`). La pension est un produit : le
taux, la part de la durée, la surcote. Le contrôle prouve maintenant que chacun
tient ou monte quand on travaille plus longtemps, puis que leur produit suit
(`controle.prouvee_par_etapes` ; une propriété déclare ses `etapes` et ses
`termes`, dans `questions.py`).

- « Partir plus tard en continuant de travailler » : prouvée en une seconde,
  hors le passage à 160 trimestres du 1er janvier 2003, que la loi a voulu.
- « Depuis 2004, un mois de plus au travail » : prouvée en un tiers de seconde,
  sans exception.

Une étape qui ne se prouve pas ne conclut rien : la question se pose alors d'un
bloc, comme avant, et une faute ressort chiffrée. Le test annule la surcote des
départs depuis 2009 : né en octobre 1943, 59 % du salaire moyen en décembre 2008,
50 % en janvier 2009. La preuve porte sur la règle écrite pour Z3 — pension de
base du régime général, carrière continue —, que le contrôle compare au moteur ;
elle ne couvre ni la majoration de durée, ni le minimum contributif, ni la
carrière longue.

**La relecture.** `charger_yaml` reconnaissait un fichier à sa date et à sa
taille. Réécrit aussitôt avec autant de caractères, 14 devenu 15, il rendait
encore 14. Il compare maintenant les octets. Et `construire_donnees.py`, lancé
sur une copie des données, lisait le vocabulaire du dépôt ; il lit celui de la
copie.

**Ce qui bouge.** Rien : les données du site, reconstruites, sont les mêmes à
l'octet près, et aucun fichier du moteur ne change.

**Reste.** Quatorze autres chargeurs (les séries annuelles, la table de
mortalité, les tables tirées d'un YAML) reconnaissent encore un fichier à sa
date et à sa taille, pour ne pas relire le disque à chaque appel. Le défaut n'y
apparaît que si un même programme réécrit un fichier à la même longueur dans le
même instant : un test ou la fabrique, jamais le site. À reprendre si un test en
souffre.
