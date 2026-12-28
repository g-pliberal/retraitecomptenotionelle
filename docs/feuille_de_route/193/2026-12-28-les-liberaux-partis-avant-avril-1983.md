# Les libéraux partis avant avril 1983 ont le taux plein à 65 ans (action 193, 28 décembre 2026)

Suite de `2026-12-27-la-pension-servie-des-medecins-et-des-sages-femmes.md`, qui laissait les deux premiers défauts en reste.

**L'âge du taux plein.** Depuis le 1er avril 1983, une fiche commune donne cet âge selon la date de la pension. Avant, chaque
régime garde l'âge que sa fiche écrit, et dix complémentaires des professions libérales écrivaient 67 ans, l'âge de la loi de
2010. Qui partait à 65 ans en 1980 perdait donc jusqu'à 10 % de sa complémentaire, selon la durée d'assurance qui lui manquait.
Le régime de base des libéraux sert alors son allocation à 65 ans : l'entrée en jouissance est fixée au trimestre civil qui suit
la demande, « sans pouvoir être antérieure au soixante-cinquième anniversaire [...] » (décret n° 49-456, article 2,
LEGIARTI000006764242, en vigueur du 2 avril 1949 au 13 décembre 1984 ; soixante ans pour l'inapte). Les dix régimes : les
prestations supplémentaires des médecins et des chirurgiens-dentistes, les complémentaires des médecins, des
chirurgiens-dentistes, des pharmaciens, de la Cipav et des avocats, les trois sections des notaires. La fiche des officiers
ministériels et celle des conjoints du bâtiment écrivaient aussi 67 ans, sans effet.

**Les points des médecins avant 1981.** Le médecin conventionné a eu 24,12 points par an, puis un arrêté du 11 mars 1981 a porté
ce nombre à 30,16, années passées comprises. Ces dispositions « ne visent que les allocataires dont les droits ont été liquidés à
une date d'effet postérieure au 31 décembre 1980 »
([CARMF, rapport du directeur de 2012](https://www.carmf.fr/doc/documents/rapport/rapport-du-directeur-2012.pdf), p. 66). Le
modèle comptait 30,16 points à tout le monde. Il en compte maintenant 24,12 à qui part avant 1981, et la pension en cours les
garde.

**L'année où le régime devient obligatoire.** Ces points s'acquièrent « à compter du 1er juillet 1972 » (même page). Le modèle
comptait l'année 1972 entière : il n'en compte plus que le second semestre, quelle que soit la date du départ. Le régime des
auxiliaires médicaux est devenu obligatoire de même au 1er juillet 1975, celui des directeurs de laboratoire au 1er juillet 1981.
Le modèle leur comptait bien la moitié de l'année, mais répartie sur ses quatre trimestres : l'infirmière installée en mars 1975
n'avait que trois quarts de ses points de 1975. Un nouveau champ, `obligatoire_depuis`, compte dans les trois régimes les
trimestres exercés depuis ce jour.

**Ce qui bouge**, en euros bruts par an au départ, pour des hommes nés un 15 décembre, entrés à 28 ans, au salaire moyen, partis
à 65 ans le 1er janvier :

| | avant | après | part de la prestation supplémentaire, avant et après |
|---|---:|---:|---:|
| médecin, 1980 | 8 471,84 | 8 785,91 | 1 324,18 puis 1 103,12 |
| médecin, 1981 | 9 868,78 | 10 552,41 | 1 713,16 puis 1 797,76 |
| médecin, 1983 | 13 964,90 | 14 944,77 | 2 731,13 puis 2 896,65 |
| chirurgien-dentiste, 1980 | 5 251,73 | 5 576,21 | 299,01 puis 332,24 |
| pharmacien, 1980 | 4 601,06 | 4 853,23 | |
| notaire, 1980 | 3 964,44 | 4 145,89 | |

Le médecin de 1980 a 12,06 points de 1972 et 7 × 24,12 de 1973 à 1979, soit 180,90 points, à 40 F ; celui de 1981, 15,08 et
8 × 30,16, soit 256,36 points, à 46 F. Un médecin déjà installé en 1972 et parti d'avril 1999 à juin 2012 perd 15,08 points à
15,55 €, soit 234,49 € par an, et 220,62 € en 2026 : né le 15 décembre 1944, entré à 27 ans et parti le 1er janvier 2010, il a
37 539,40 € par an au lieu de 37 773,89 €. Dans la note du 27 décembre, les médecins nés en 1935 et en 1943 perdent de même
220,62 € en 2026. Leur compte notionnel, qui portait
la cotisation de toute l'année 1972, baisse aussi : pour ce médecin de 2010, part des caisses comprise, 17 483,07 € par an au
lieu de 17 531,62 €. La table du coût bouge de moins d'un millième.

**La fiche de paie de ces années.** Le compte et les points ne prenaient plus qu'un semestre de 1972, de 1975 ou de 1981 ; la
fiche de paie prélevait encore l'année entière, que GitHub a relevée (`test_la_fiche_preleve_ce_que_le_compte_recoit`). Elle suit
depuis (`partObligatoire`) : au médecin de secteur 1, 29,05 € de prestation supplémentaire en 1972 au lieu de 58,10 €.

**Ce qui est supposé.** Les statuts des complémentaires d'avant 1983 ne sont pas lus, sauf le règlement des avocats (décret
n° 79-316) : l'index du Journal officiel n'en a que les titres. Pour les notaires, la pension de coordination entre notaires et
clercs se sert elle aussi « à partir de soixante-cinq ans au plus tôt » (décret n° 61-1524, article 9, LEGIARTI000006775924).
Avant 65 ans, le modèle ouvre encore quelques complémentaires sans la base, dont celles des notaires, et leur ôte 5 % par année
manquante, au trimestre ou à l'année entière. Sauf chez les officiers ministériels, les experts-comptables et les vétérinaires, il
n'ôte rien à qui a sa durée d'assurance. Les textes de 1984 que nous avons, écrits pour l'allocation de base (décret n° 49-456,
article 2 bis, LEGIARTI000006764244) et pour d'autres sections, comptent 5 % par année d'âge révolue.

**Reste** :

- la date d'effet : le modèle sert la pension de base des libéraux, hors avocats, au premier du mois, le texte au premier du
  trimestre civil (R. 643-6 du code de la sécurité sociale, et l'article 2 cité plus haut). La règle est écrite et attend depuis
  novembre (`192/2026-11-12-etape-3-entree-en-jouissance-liberaux.md`). Le médecin qui a eu 65 ans en octobre ou en novembre 1980
  part donc au modèle avant le 1er janvier 1981, avec 24,12 points par an, quand sa pension de base ne commence au texte que ce
  jour-là ; si la prestation supplémentaire la suit, ce qu'aucun texte lu ne dit, il en a 30,16 ;
- les avocats d'avant 2004 : leur pension de base ne s'ouvre qu'à 65 ans (R. 723-30 et R. 723-35 du code de la sécurité sociale) et
  leur complémentaire suit « les conditions d'âge prévues par la réglementation du régime de base » (LEGIARTI000006772063). Le
  modèle leur ouvre les deux à 60 ans, et sans condition d'âge avant 1979 ;
- le médecin affilié avant juillet 1972, à titre volontaire : ses 30 points par an, portés à 37,52 en 1981, ne sont pas comptés ;
- les cotisations des médecins d'avant 2012, que le même rapport publie année par année (p. 78).
