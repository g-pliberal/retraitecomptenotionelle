# Trois règles des JO écrites une seconde fois en Catala, et prouvées

Essai du 1er décembre 2026, mené à côté du chantier « Appliquer les
corrections tirées des JO ». Rien n'a été écrit sur `main` ni dans les
fichiers communs du dépôt : tout est sur cette branche, qui ne se fusionne
pas.

## En bref

- **Catala et Z3 tournent dans l'environnement.** Catala 1.3.2, Z3 et le
  module de preuve de Catala s'installent en dix-neuf minutes. Aucune preuve
  n'est simulée.
- **Les trois règles sont écrites depuis les textes, à l'aveugle**, et figées
  avant d'ouvrir la note du chantier, les fiches et le moteur. Le module de
  preuve ne trouve ni trou ni chevauchement dans aucune. Six fautes semées
  exprès, un trou et un chevauchement par règle, sont toutes détectées, avec
  la date exacte en contre-exemple. Les 59 cas calculés à la main passent.
- **Comparées au modèle publié, les trois règles retrouvent chacune l'erreur
  que sa correction vise.** Deux comparaisons apportent du neuf : le
  militaire, que le texte de 1946 range parmi les agents visés de 1950 à
  1985 et que le modèle laisse de côté ; le policier, que les décrets de 1948
  et de 1953 excluent de la prolongation de deux ans.
- **Les corrections n° 2, 12 et 13 n'étaient pas encore écrites** quand
  l'essai s'est fini. Les n° 2 et 12 sont comparées simulées (la borne
  déplacée dans une copie du modèle), la n° 13 à sa description dans la note
  du chantier. Les bancs ont été relancés le soir sur leurs vrais commits :
  aucun écart nouveau (dernière section).
- **Aucune question pour le propriétaire** : aucun des textes lus n'est
  ambigu. La décision n° 3 de la note du chantier (étendre la prolongation aux
  agents territoriaux et hospitaliers) reste la sienne ; les textes sont
  donnés plus bas, sans trancher.

## Ce que la preuve garantit, et ce qu'elle ne garantit pas

Chaque règle est une suite de versions datées. Le module de preuve démontre
que, pour toute date et toute situation, une version et une seule s'applique :
aucune date sans règle, aucune date avec deux règles contraires. Il ne dit pas
que les valeurs sont celles du droit : cela tient aux citations, article par
article, et aux cas calculés à la main.

Une limite rencontrée : le module refuse une condition qui lit une autre
variable de la règle. Les conditions sont donc écrites en entier dans chaque
version.

## 1. Travailleurs manuels : 41 ans d'assurance dès l'été 1977 (correction n° 2)

Le texte : décret n° 77-844 du 22 juillet 1977, article 1er (JO du 27 juillet
1977, p. 3932).

- **Modèle publié** : 1 328 040 cas comparés (dates d'effet de 1970 à 1990,
  âges de 59 à 66 ans, 150 à 180 trimestres). Un seul écart, celui que la
  correction vise : pour les pensions d'août 1977 à mars 1978, le texte exige
  164 trimestres et le modèle 168. Exemple : 60 ans, 164 trimestres, pension
  du 1er janvier 1978, taux de 65 ans au texte, refusé par le modèle.
- **Correction simulée** (la borne de la fiche ramenée au 27 juillet 1977) :
  aucun écart sur les 1 328 040 cas.
- Une remarque sans effet : le décret n'a pas de clause d'entrée en vigueur,
  il vaut un jour franc après sa publication, soit le 29 juillet 1977 et non
  le 27. Une pension part le premier d'un mois : la première pension à 41 ans
  est celle du 1er août 1977 dans les deux cas.

## 2. Activité accessoire d'un agent de régime spécial : aucun droit au régime général dès octobre 1950 (correction n° 12)

Le texte : décret n° 50-1080 du 17 août 1950, articles 1er, 3 et 8 (JO du
2 septembre 1950, p. 9496), qui prend effet le 1er octobre 1950.

- **Modèle publié** : 18 615 cas (74 statuts principaux, trois activités
  cumulées, années 1946 à 2030). Le modèle n'écarte l'activité accessoire que
  de 1981 à 2014 ; le texte l'écarte dès les paies d'octobre 1950. Exemple :
  cheminot né en janvier 1935, salarié du privé en plus de 1970 à 1974 à
  0,3 fois le salaire moyen, parti à 60 ans. Le modèle lui sert 754,85 € par
  an du régime général pour vingt trimestres, le texte rien : 19 187,89 € au
  modèle, 18 433,04 € au texte.
- **Correction simulée** (la règle partant de l'année 1951) : 11 242 accords,
  372 écarts, de quatre sortes.

**Le militaire, de 1950 à 1985 : écart nouveau (140 cas).** Jusqu'au
20 décembre 1985, les agents visés se lisent à l'article 61 du décret
n° 46-1378 du 8 juin 1946, dont le 1° nomme l'État « pour [son] personnel
relevant de la loi du 14 avril 1924 », la loi des pensions civiles et
militaires. Le militaire en est donc. Le modèle l'écarte de la règle pour
toutes les années, en lisant l'article R. 711-1 du code de 1985, qui ne nomme
plus que « les fonctionnaires, les magistrats et les ouvriers de l'Etat ». Sa
fiche déclare d'ailleurs ce point « non lu » pour 1981 à 1985. Exemple :
militaire né en janvier 1935, engagé de 20 à 45 ans, salarié du privé en plus
de 1970 à 1974, puis salarié du privé jusqu'à 65 ans. Le modèle lui compte
100 trimestres au régime général, soit 8 211,53 € par an ; le texte 80, soit
6 569,22 € : 1 642,31 € de trop par an. Après le 21 décembre 1985, le point
reste celui que la fiche déclare déjà (deux lectures).

**L'année 1950 (44 cas).** Le modèle compte par année entière, la règle
commence aux paies du 1er octobre. Borner la règle à 1951 laisse des droits à
trois mois qui n'en ont plus ; la borner à 1950 en ôterait à neuf mois qui en
ont. Exemple : cheminot né en janvier 1910, salarié du privé en plus la seule
année 1950 : quatre trimestres avec la borne à 1951, aucun avec la borne à
1950, alors que le texte garde les paies de janvier à septembre. La borne de
1951 est la moins fausse ; l'approximation est à déclarer.

**L'année 2015 (28 cas)** : six paies mensuelles sans droits au texte, celles de
janvier à juin, la règle s'éteignant le 19 juillet ; des droits toute l'année
au modèle. Approximation déjà déclarée par la fiche.

**Le fonctionnaire au service d'une personne publique (160 cas)** : depuis le
21 avril 1968, et encore après 2015, son activité accessoire ne lui ouvre
rien (décret n° 50-1080, article 7 bis, puis article D. 171-11). Le modèle lui
ouvre des droits à partir de 2015. Règle déjà déclarée « non portée » par la
fiche.

Restent hors de la comparaison : l'activité accessoire agricole, qui relève
d'un autre décret, et quatre statuts (RATP, SEITA, clercs de notaires, port
de Strasbourg) que le texte lu ne permet pas de classer, parce qu'ils
renvoient au décret du 28 octobre 1935, non lu. La fiche le déclare aussi.

À savoir : l'index LEGI ne garde de l'article 3 du décret de 1950 que sa
rédaction de 1980. C'est l'origine de l'erreur du modèle.

## 3. Prolongation de deux ans au-delà de la limite d'âge, État, catégorie active (correction n° 13)

Les textes : décret n° 48-1907 du 18 décembre 1948, articles 2 et 3 (JO du
19 décembre 1948, p. 12326) ; décret n° 53-711 du 9 août 1953, articles 1er
et 4 (JO du 10 août 1953, p. 7055) ; abrogation au 1er janvier 2010 par le
décret n° 2009-1744.

- **Modèle publié** : 23 040 carrières (dix statuts, naissances de 1870 à
  1965, sans enfant et avec trois enfants). Le modèle radie l'agent de
  catégorie active de l'État à sa limite ; le texte lui ouvre deux ans de
  plus quand il atteint sa limite entre le 21 décembre 1948 et le 31 décembre
  2009. Exemple : né en octobre 1921, limite de 60 ans atteinte en
  octobre 1981 : radié à 60 ans au modèle, jusqu'à 62 ans au texte. Avec
  trois enfants, un an de recul puis deux ans : 61 ans au modèle, 63 au
  texte. L'exemple de la note du chantier (né le 1er mars 1945, radié le
  1er mars 2007) sort de même de la règle Catala.
- **La correction n'est pas écrite.** Ce que la règle Catala porte et que sa
  description dans la note ne dit pas :

1. **Le policier est exclu** (décret de 1948, article 3, b ; décret de 1953,
   article 1er, dernier alinéa). Si la correction ouvre les deux ans à toute
   la catégorie active de l'État, le statut « policier » passerait à tort de
   55 à 57 ans. Les statuts de la police postérieurs à 1953 ne sont pas lus.
2. **Du 21 décembre 1948 au 31 août 1953, la prolongation vaut pour toutes les
   catégories**, sédentaires compris, sans dépasser 70 ans. Depuis le
   1er septembre 1953, elle ne reste qu'à la catégorie B dont la limite est
   sous 65 ans. Sans effet dans le modèle d'aujourd'hui, qui laisse le
   sédentaire en fonction jusqu'à 70 ans avant 1976.
3. **L'ordre** : le recul pour enfants d'abord, la prolongation ensuite, le
   tout plafonné à 70 ans.
4. **C'est une faculté** (« pourra être accordée », sur demande faite avant la
   limite, et sous condition d'aptitude). Le modèle présume la demande : à
   déclarer comme présomption.
5. **Le passage du 1er janvier 2010 n'est pas lu** (décret n° 2009-1744,
   articles 1er, 8 et 9, absents de l'index). La règle laisse finir ses deux
   ans à qui a atteint sa limite avant ce jour.
6. **Le personnel pénitentiaire** : son statut spécial n'est pas lu, la règle
   ne le classe pas.

**Agents territoriaux et hospitaliers : décision du propriétaire, non
tranchée ici.** Les textes de leur caisse font dépendre la prolongation d'une
décision statutaire de chaque collectivité (décret n° 49-1416 du 5 octobre
1949, article 2, II : « lorsqu'une collectivité aura décidé
statutairement… »). De 1949 à janvier 1955, les services comptés s'arrêtent à
60 ans pour la catégorie B. Les rédactions de 1955 et de 1965 gardent la
condition, celle de 2003 renvoie à la loi. Dans le banc, 3 660 des 11 520
carrières sans enfant sont celles d'agents de ces statuts qui gagneraient deux
ans si la règle de l'État leur était étendue.

## Textes non lus, à demander s'ils comptent

- Le décret d'avril 1968 qui crée l'article 7 bis du décret de 1950 (date
  prise dans LEGI).
- Le décret du 28 octobre 1935, article 23 (régimes de l'article 65 du décret
  de 1946 : RATP, SEITA, clercs de notaires, port de Strasbourg).
- Le décret n° 2009-1744, articles 1er, 8 et 9, et le décret n° 62-217.
- Les statuts de la police et du personnel pénitentiaire après 1953.
- Le texte qui compte dans la pension, avant 1964, les services faits en
  prolongation par un fonctionnaire de l'État.

## Ce que j'avais vu avant d'écrire

L'écriture n'a pas été tout à fait aveugle. Avant d'écrire, j'avais vu les
lignes « Le texte » des notes d'audit des fac-similés, qui donnent trois dates
(« première pension servie à 41 ans : 1er août 1977 », « 1er octobre 1950 »,
« jusqu'au 31 décembre 2009 »), et quelques lignes isolées de la note du
chantier ramenées par une recherche. Je n'avais ouvert ni la note elle-même,
ni les fiches, ni le moteur : ils ne l'ont été qu'après le gel des trois
règles, à 16 h 01 UTC, dont les empreintes sont dans `aveugle/SHA256`.

## Ce que l'essai dit de la méthode

Le gain est venu surtout de la seconde lecture des textes, indépendante, et
de la comparaison en masse avec le moteur. La preuve n'a trouvé aucune faute
dans ces trois règles, qui sont courtes ; elle garantit leurs bornes de dates,
et les fautes semées montrent qu'elle attraperait une borne fausse. Le coût :
dix-neuf minutes d'installation par environnement, puis une vingtaine de
minutes par règle, lecture des textes et banc de comparaison compris.

## Les bancs relancés sur les vraies corrections (1er décembre 2026, 18 h 27 UTC)

Les copies sont tirées hors du dépôt par `git archive` ; le paquet est refait
quand la branche ne porte que les sources.

- **N° 2, publiée** (`main` au commit 1009659c, paquet tel que publié) : aucun
  écart sur 1 328 040 cas. Le moteur rend, octet pour octet, ce que rendait la
  correction simulée. Sur ce même `main`, les bancs de l'activité accessoire
  et de la prolongation rendent exactement ce qu'ils rendaient sur 78a0db67.
  Sortie : `comparaison/sorties/travailleurs_manuels_n2_publiee_1009659c.txt`.
- **N° 12** (commit 2e67cef, tête de `claude/project-thread-yk8sz5`, paquet
  refait) : 11 382 accords et 232 écarts sur 18 615 cas, tous déjà déclarés
  par la fiche : l'année 1950 comptée entière (44 cas), l'année 2015 coupée
  (28), l'article D. 171-11 de 2015 à 2030 (160). Le militaire de 1951 à 1985
  est corrigé : ses 140 cas sont d'accord, et 1985 comptée entière l'est aussi,
  décembre 1985 relevant des deux lectures déjà déclarées. Aucun écart
  nouveau. Sortie : `comparaison/sorties/activite_accessoire_n12_2e67cef.txt`.
- **N° 13** (commit 32df880, tête de `claude/project-thread-yk8sz5`, qui
  porte aussi les n° 11, 12, 14 et 15, paquet refait) : aucun écart. Sur les
  carrières de l'État du banc, 2 473 accords sans enfant et 2 437 avec trois
  enfants : les 732 carrières d'actifs que le modèle publié radiait deux ans
  trop tôt sont toutes corrigées, et le policier reste à 55 ans. Sur la même
  tête, les bancs des n° 2 et 12 redonnent leurs verdicts. Sorties :
  `comparaison/sorties/prolongation_n13_32df880_*.txt`.
- **Une faute du banc, corrigée.** Au premier passage sur la n° 13, un écart
  restait : l'actif né en décembre 1888. Il venait du banc, qui datait la
  limite au premier du mois suivant l'anniversaire, quand le moteur la date à
  l'anniversaire, au 15 qu'il présume : l'agent atteint ses 60 ans le
  15 décembre 1948, avant le décret, et n'a pas droit aux deux ans. Le moteur
  avait raison. `comparer_pa.py` prend désormais l'anniversaire ; les sorties
  du modèle publié sont refaites avec lui, toujours 732 écarts.
