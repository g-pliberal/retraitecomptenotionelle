# L'analyse de Muse Ember : aucun régime ne manquait, la retraite des buralistes d'avant 2018 était fausse (27 décembre 2026)

Le propriétaire a donné la liste des régimes de retraite faite par Muse Ember. Même méthode que
pour les sept IA d'avant : chaque nom cherché dans les fiches, chaque écart vérifié dans un texte
ou un document officiel.

**Ce que Muse Ember avait, et nous non : aucun régime.** Sa liste nomme 47 de nos régimes en
cours, quand celle de Perplexity en nommait 38, celle de Grok 44, celle de DeepSeek 52, celle de
ChatGPT 62 et la meilleure de Claude 64. Ses dates de fermeture sont les nôtres.

**Ce qui était faux chez nous : la durée des gérants de débits de tabac.** Leur régime
d'allocations viagères s'ajoute à leur pension de commerçant. Jusqu'en 2017, les juges le
tenaient pour un régime de base, dont la durée compte avec celle des autres (Cour de cassation,
17 janvier 2007, n° 05-13.395). La loi de financement pour 2018 l'a exclu, pour les pensions
prises depuis le 1er janvier 2018 (loi n° 2017-1836, article 42). Le modèle l'excluait pour
toutes. Il compte maintenant quatre trimestres par année de gérance, ceux du commerce compris,
pour les pensions d'avant : fiche `ravgdt_duree_d_assurance`.

**Ce qui bouge**, en pension brute par an, tous régimes, chaque année au revenu dit :

| Carrière | Avant | Après |
|---|---:|---:|
| né en 1950, salarié de 1970 à 1993 à 20 000 €, buraliste de 1994 à 2011 à 4 000 €, parti à 62 ans | 12 063 € | 14 910 € |
| né en 1950, buraliste de 1972 à 2009 à 3 000 €, parti à 60 ans | 4 060 € | 4 457 € |
| né en 1948, salarié de 1970 à 1999 à 20 000 €, buraliste de 2000 à 2012 à 2 000 €, parti à 65 ans | 16 505 € | 17 960 € |
| né en 1948, salarié de 1966 à 1995 à 9 000 €, buraliste de 1996 à 2007 à 2 000 €, parti à 60 ans | 7 478 € | 11 423 € |
| né en 1944, salarié de 1961 à 1980 à 2 000 €, buraliste de 1981 à 2010 à 2 000 €, parti à 67 ans | 11 101 € | 10 618 € |
| le premier, buraliste à 20 000 € | 22 083 € | 22 083 € |

Le premier gagne 24 % : il avait 140 trimestres sur 162, il en a 168, et sa décote devient une
surcote. Le quatrième gagne 53 % : il atteint le taux plein, qui ouvre le minimum contributif. Le
cinquième perd 4 % : il avait déjà le taux plein par son âge, et le minimum contributif, que
chaque régime verse au prorata de sa durée, baisse quand la durée totale dépasse celle qu'il faut.
Rien ne bouge pour qui validait ses années par son commerce, ni pour une pension prise depuis
2018, ni dans aucun témoin des simulations.

**La lecture retenue** est dans la fiche, avec ce qu'on sait des juges et des caisses. Aucun texte
ne dit combien de trimestres vaut une année de ce régime en points : le modèle en compte quatre,
pour tous. À un par an, le premier aurait 13 555 €. C'est une lecture favorable à l'assuré : les
caisses ont refusé ces trimestres dans plusieurs des litiges lus.

**La même faute ailleurs.** Un stage de formation, un contrat d'apprentissage ou les trimestres
rendus à Mayotte ne tiennent pas non plus à une année de salaire :

- la surcote les croyait acquis dès le premier jour de la carrière, et commençait trop tôt : né
  en 1953, salarié de 1975 à 2015, en stage la première moitié de 2016, salarié en 2017, on avait
  7,5 % de surcote à 65 ans au lieu de 5 % ;
- une période à l'étranger s'ajoutait au stage dans la même année, qui comptait alors plus de
  quatre trimestres.

**Les autres corrections.** La fiche des cultes d'Alsace-Moselle dit que la pension va aussi aux
employés des secrétariats religieux. La page des buralistes dit que le revenu saisi compte en
entier à leur pension de commerçant, alors qu'ils peuvent en ôter les remises sur le tabac. Une
liste officielle de plus est confrontée aux fiches (`drees_2026_diversite`). Les deux articles
qui font payer les régimes fermés à la Cnav sont relus dans l'index LEGI, ce qui manquait à
`docs/regimes.md`.

**Le compte** : inchangé, 67 régimes en cours, dont 58 calculés, et 23 fermés ; 107 fiches.

**Ce que Muse Ember dit de faux** est à `docs/regimes.md`, « l'analyse de Muse Ember », chaque
point avec son texte. Le plus visible : elle verse à l'Agirc-Arrco tous les agents recrutés après
la fermeture de leur régime, quand ceux du Conseil économique, social et environnemental vont à
l'Ircantec.

**Relecture.** Un second Opus 5.6, qui n'avait pas écrit la règle, l'a relue deux fois. La première
a fait récrire le calcul : les trimestres étaient ajoutés au total sans que la surcote, la
carrière longue et le minimum les lisent. La seconde a comparé 863 carrières tirées au sort, avant
et après : le calcul est juste, rien ne bouge pour une pension prise depuis 2018, et 20 des 657
pensions d'avant baissent. Elle a fait corriger quatre phrases, qui prêtaient aux juges et aux
caisses plus qu'ils n'en disent.

**Reste.**

- Combien de trimestres les caisses comptaient par année de gérance, et à qui : question prête
  pour la Cnav et la Caisse des dépôts, dans `questions-aux-caisses.md`.
- La réserve de la loi pour les « décisions passées en force de chose jugée » : le modèle ne
  demande pas à l'assuré s'il a gagné son procès avant 2018. Il peut saisir les trimestres de son
  relevé.

Tests : `tests/test_ravgdt.py`, `tests/test_periodes_assimilees.py`, `tests/test_etranger.py`,
`tests/test_listes_officielles.py`.
