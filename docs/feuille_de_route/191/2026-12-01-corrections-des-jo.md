# Les corrections tirées des fac-similés du Journal officiel : l'ordre de marche

**Reprise, au 1er décembre 2026.** Les numéros du Journal officiel téléchargés
fin novembre ont donné vingt corrections du modèle, dont quinze sans décision
du propriétaire ; le tableau de cette note les donne dans l'ordre, avec leur
texte et leur exemple. Chacune s'écrit par son test d'abord, dans une copie du
dépôt à part, se relit à l'aveugle dans un contexte neuf et passe le contrôle
Z3 ; une seule session les publie sur `main`, l'une après l'autre. Sont
publiées : la fiche des élus locaux, les trois fiches des cultes
d'Alsace-Moselle, et neuf des quinze corrections, les n° 1 à 6 et 10 à 12. Les
sections de la fin disent, correction par correction, ce qui est publié. Le
rangement des renvois sans texte, arrêté le 24 novembre, reprend quand les
quinze sont publiées. Quatorze décisions attendent le propriétaire : trois
paragraphes de la note les donnent.

**La demande.** Le 1er décembre 2026, le propriétaire demande ce qui
empêche d'exploiter les lectures du Journal officiel faites depuis le
24 novembre, puis d'automatiser autant que possible, sur Fable 5.2 à
l'effort maximal, chaque correction relue sur Fable 5.2 avant d'être
publiée. Écriture et relecture se font donc sur le même modèle, dans deux
contextes séparés ; la règle du dépôt en voulait deux.

**Ce qui retenait les corrections.** Une consigne d'ordre du 24 novembre :
attendre la fin du rangement des renvois sans texte, septième étape de la
note de décision 0009, qui tenait les fiches, les témoins et les compteurs.
Or ce rangement est à l'arrêt depuis son premier lot, publié le 24 novembre
(`2026-11-24-etape-7-rangement-premier-lot.md`) : depuis, `main` n'a reçu
que deux commits du robot de GitHub, aucune demande de fusion n'est ouverte
et aucune session n'y travaille. Il lui reste près de quatre-vingts renvois
à citer et les trente plus lourds à lire, une vingtaine de sessions. Les
corrections passent donc devant, en un seul chantier ; le rangement reprend
ensuite au lot des régimes spéciaux de 2008, et son point d'arrêt ne bouge
pas. Ses points réservés ne sont pas touchés : le régime social des
indépendants au 1er juillet 2006, la Cavimac forfaitaire de 1979, le jour
d'entrée en vigueur d'un texte d'avant 2004 sans date propre.

**Où sont les lectures.** Dans les fichiers du projet, hors du dépôt :
`architecture/jo-manquants-audit/exploitation-1.md`, `exploitation-2.md` et
`exploitation-3.md`, qui citent chaque texte, sa page et son exemple ; les
fac-similés, dans `fac-similes-jo/`, 457 fichiers. Ce dossier est plein
depuis le 1er décembre : plus rien ne s'y enregistre, et ce chantier écrit
tout au dépôt.

**Les vingt corrections.** Les quinze premières s'appliquent sans attendre :
l'écart avec le texte est net. Les exemples sont ceux des lectures ; chaque
correction les refait en test, à la main, avant de toucher au modèle.

| N° | Correction | Texte lu | Exemple |
|---|---|---|---|
| 1 | Régime général : le minimum en soixantièmes vaut dès le 1er juillet 1974, non le 12 mai 1976 | décret n° 75-109, articles 8 et 20, JO du 26 février 1975 | 65 ans en octobre 1975, 40 trimestres : au moins 2 333 F par an (355,71 €) au texte, aucun minimum au modèle |
| 2 | Travailleurs manuels : taux plein à 41 ans d'assurance dès le 27 juillet 1977, non le 16 mars 1978 | décret n° 77-844, JO du 27 juillet 1977 | 60 ans, 164 trimestres, pension de janvier 1978, salaire moyen de 30 000 F : 15 000 F par an au texte, 7 500 F au modèle |
| 3 | Salaire annuel moyen de 1948 : les trimestres d'après 60 ans complètent ceux d'avant | décret n° 49-328, article 74, § 6, JO du 12 mars 1949 | né en 1887, pension de 1955 : moyenne de 150 000 F au texte, 128 000 F au modèle |
| 4 | Agirc : l'ajournement dure jusqu'au 30 juin 1956, la nouvelle table part du 1er juillet 1955 | avenant du 14 juin 1955, arrêté du 28 mars 1956, JO du 12 avril 1956 | cadre de 67 ans en avril 1955, 1 000 points : 1 100 servis au texte, 1 000 au modèle |
| 5 | Militaires non officiers : plus haute limite d'âge à 60 ans, non 57, depuis le 14 juillet 1972 | annexe de la loi n° 72-662, JO du 14 juillet 1972 | départ saisi à 59 ans en 1990 : radié à 57 ans au modèle, deux annuités de moins |
| 6 | Libéraux : le départ minoré à 60 ans n'existe que depuis décembre 1984 | décret n° 84-1112, JO du 13 décembre 1984 | quinze ans d'assurance, demande à 60 ans en 1980 : rien avant 65 ans au texte |
| 7 | Artisans et commerçants d'outre-mer : exonération dès 1976, abattement jusqu'en 1981 | décret n° 75-1098, JO du 27 novembre 1975 | commerçant de La Réunion, 2 000 F en 1980 : exonéré au texte, un trimestre validé au modèle |
| 8 | IPACTE : les points commencent en 1949 ; les liquidations d'avant 1971 ont leur table | décret n° 51-1445, article 3, JO du 18 décembre 1951 | 26 000 F de cotisations en 1950 : 500 points au texte, aucun au modèle |
| 9 | Mines : le forfait de 1946 vaut 450 F le trimestre, non 708 | décret n° 46-2769, article 147, JO du 3 décembre 1946 | trente ans de services, 55 ans en décembre 1946 : 54 000 F par an au texte, environ 85 000 F à la méthode de la fiche |
| 10 | Cavimac : le maximum de pension de 1982 est de 12 750 F | arrêté du 22 décembre 1981, JO du 4 février 1982 | 12 750 F par an au texte, 12 151 F au modèle |
| 11 | Saint-Pierre-et-Miquelon : cotisation vieillesse de 8,5 % jusqu'en 1989 | arrêté du 12 septembre 1983, article 6, JO du 9 octobre 1983 | salarié payé 60 000 F en 1988 : 5 100 F de cotisation au texte, 9 030 F au modèle |
| 12 | Régimes spéciaux : l'activité accessoire n'ouvre rien au régime général dès octobre 1950, non 1980 | décret n° 50-1080, article 3, JO du 2 septembre 1950 | cheminot salarié du privé en plus de 1970 à 1974 : vingt trimestres validés au modèle, aucun au texte |
| 13 | État, catégorie active : deux ans de prolongation possibles de 1948 à 2009 | décret n° 48-1907, article 2, JO du 19 décembre 1948 ; décret n° 53-711 | né le 1er mars 1945, départ saisi à 64 ans : radié le 1er mars 2007 au texte, le 1er mars 2005 au modèle |
| 14 | Allocation supplémentaire, 1970 à 1981 : douze lignes concordent avec leurs décrets | onze JO de 1969 à 1981 | aucun montant ne bouge ; les lignes passent de « haute » à « certifiée » |
| 15 | Deux bornes sans effet chiffrable | lois n° 83-430 et n° 75-1280 | plancher de la pension substituée ouvert au 1er avril 1983 ; « soixante-dix ans » au Collège de France |
| 16 | Ordonnance n° 82-270, article 9 : deux publics au taux plein dès le 1er juillet 1982 | JO du 28 mars 1982 | chômeur de 61 ans, 120 trimestres : 16 000 F au texte, 9 600 F au modèle ; les chômeurs s'appliquent, les contractuels attendent la décision 1 |
| 17 | Artisans et commerçants : majoration de durée après 65 ans dès juillet 1984, non 1990 | loi n° 84-575, article 15, JO du 10 juillet 1984 | commerçant parti à 68 ans en 1987 : 14 600 F par an au texte, 11 200 F au modèle ; décision 2 |
| 18 | Exploitants agricoles anciens combattants : retraite dès 60 ans de 1975 à 1989 | décret n° 74-426, article 2, JO du 16 mai 1974 | prisonnier de guerre né en 1916 : retraite en avril 1976 au texte, en avril 1981 au modèle ; décision 4 |
| 19 | Ouvriers de l'État : avant 1979, la réversion se partage par moitié avec l'ex-épouse | décret n° 65-836, article 19, JO du 2 octobre 1965 | pension de 20 000 F : 5 000 F à la veuve et 5 000 F à l'ex-épouse au texte ; décision 5 |
| 20 | Cumul de deux minimums : la loi date la limite du 1er avril 1983, la Cnav du 1er décembre 1984 | loi n° 83-430, articles 6 et 7, JO du 1er juin 1983 | rien à corriger : le scénario 1 suit la caisse, la fiche dira l'écart |

La ligne 1 revient en partie sur la correction du 22 novembre
(`2026-11-22-textes-anciens-du-journal-officiel.md`), qui avait retiré le
minimum en soixantièmes avant 1976.

**Les branches déjà écrites.** Trois dossiers par régime étaient écrits et
testés sur des branches jamais publiées. La fiche des élus locaux, relue
sur Fable le 25 novembre, est publiée ce jour. Les trois fiches des cultes
d'Alsace-Moselle attendaient leur relecture, lancée ce jour. La branche de
la CAVOM ne part pas seule : elle corrige la cotisation par classes, mais
éloignerait la pension du texte tant que les points ne sont pas servis
(17 011 € par an avec les classes seules, 24 120 € aujourd'hui, environ
30 000 € en points, pour l'assuré né en 1959 au double du salaire moyen).

**Les huit décisions soumises au propriétaire le 1er décembre.**

1. Les contractuels de 1982 (ordonnance n° 82-270) : les repérer par leur
   dernière affiliation à l'Ircantec, comme approximation déclarée.
2. Artisans et commerçants : appliquer la majoration après 65 ans dès le
   11 juillet 1984, sans avoir lu le barème des caisses de 1984 à 1989.
3. La prolongation de deux ans : l'étendre aux territoriaux et aux
   hospitaliers, sur une preuve indirecte.
4. Les exploitants agricoles anciens combattants de 1975 à 1989 : ouvrir le
   chantier du moteur.
5. La réversion des ouvriers de l'État avant 1979 : ouvrir le chantier du
   partage par moitié, moteur et saisie.
6. La CAVOM : servir la complémentaire en points, avec les classes.
7. La CRPCEN : la part vieillesse de la cotisation de 1984 à 2017.
8. La CPRN : la classe du notaire rangé d'office avant 1983.

**Publié le 1er décembre : la fiche des élus locaux.** Les cinq commits des
24 et 25 novembre sont rejoués sur `main` : la fiche
`elus_locaux_affiliation`, en dix versions, ses tests, et la ligne
d'inventaire du régime, qui cite trois textes de plus. Le paquet du site
est refait, et le cliquet des rédactions sans statut passe de 9 150 à
9 142. Aucun résultat ne bouge : la fiche dit le droit et chiffre ce que
le statut n'en porte pas, l'intégration au moteur vient plus tard.

**L'organisation, revue le 1er décembre.** À la demande du propriétaire, les
corrections s'écrivent de front, chacune dans une copie du dépôt à part, et
chacune se relit à l'aveugle : le relecteur lit d'abord le fac-similé et écrit
sa propre règle, puis seulement ouvre la correction. Le contrôle Z3 des
propriétés du droit passe avant chaque envoi, et non plus seulement après. Les
n° 1 à 5 s'écrivent dans ce chantier ; les n° 6 à 10 et 11 à 15, dans deux
autres sessions, qui remettent chacune sur une branche, sources seules. Une
seule session refait les fichiers fabriqués et les compteurs, et publie sur
`main`, une correction après l'autre. Une troisième session récrit en Catala
trois règles à conditions (n° 2, 12 et 13) et compare sa règle au moteur, avant
et après la correction. Le forfait de Fable 5.2 s'est épuisé le 1er décembre
en fin d'après-midi : l'écriture et la relecture passent alors sur
Opus 5.5, à l'effort `high`, et les quatre écritures que la fin du forfait a
coupées sont reprises et vérifiées sur ce modèle.

**Publié le 1er décembre : les fiches des cultes d'Alsace-Moselle.** Les trois
fiches écrites les 24 et 29 novembre, la pension, le décompte des services et
la réversion des ministres des cultes, sont relues sur Fable 5.2 avant l'envoi.
La relecture a relevé vingt-cinq constats, tous portés dans les fiches : deux
erreurs corrigées, le paiement du trimestre qui suit le décès, dû seulement
quand le pensionné laisse une veuve ou des descendants, et le compte des
alinéas de l'article 10 de la loi sur les cultes ; des hypothèses déclarées là
où les versions se disaient lues pour plus que leurs textes ; des conditions
et des textes omis. Aucune citation n'était infidèle. La note de ces fiches,
`2026-11-24-cultes-d-alsace-moselle-au-texte.md`, en donne le détail dans sa
dernière section. Aucun résultat ne bouge : le moteur ne lit pas encore ces
fiches.

**Correction n° 6, écrite le 1er décembre : l'allocation des libéraux ne
s'anticipe que depuis le décret n° 84-1112.** Le décret n° 49-456 du 30 mars
1949, article 2 (Journal officiel du 2 avril 1949, p. 3429), fixe l'entrée en
jouissance de l'allocation « au premier jour du trimestre civil qui suit la
demande sans pouvoir être antérieure au soixante-cinquième anniversaire ». Les
coefficients d'anticipation naissent du décret n° 84-1112 du 7 décembre 1984,
article 2 (Journal officiel du 13 décembre 1984, p. 3840) : 0,75 à soixante
ans, 0,95 à soixante-quatre. Le modèle servait l'allocation dès soixante ans, à
0,75, depuis 1949 ; il attend désormais soixante-cinq ans avant le 13 décembre
1984, et ouvre l'anticipation au 1er janvier 1985. Exemple : né le 15 juin
1915, salarié puis libéral, parti à soixante ans le 1er juillet 1975, il
recevait aussitôt son allocation de libéral, 580,81 € par an, à 0,75, à vie ;
il la reçoit le 1er juillet 1980, entière, 774,41 € par an. Le libéral seul qui
demande ce départ n'a plus rien d'ouvert avant soixante-cinq ans. Restent
déclarés : la condition d'exercice de l'article 7, levée en 1983 ; l'allocation
servie à la première date ouverte, minorée, à qui pouvait attendre.

**Correction n° 10, écrite le 1er décembre : le maximum de pension des cultes
en 1982, et trois cotisations forfaitaires.** L'arrêté du 22 décembre 1981
(Journal officiel du 4 février 1982, p. 460), article 1er : « Pour l'année
1982, le montant annuel du maximum de pension mentionné à l'article 39 du
décret du 3 juillet 1979 susvisé est fixé à 12 750 F » ; ses articles 2 et 3
fixent les cotisations forfaitaires à 3 290 F pour l'assuré, 1 380 F de
solidarité. L'arrêté du 8 janvier 1980 (Journal officiel des 21 et 22 janvier
1980, p. 341) fixe la solidarité de 1979 à 815 F. Faute de ces textes à
l'index, le modèle estimait 12 151 F, moyenne géométrique de 1981 et 1983, puis
3 135 F, 1 405 F et 1 032 F. Exemple : ministre du culte né en mars 1917, cent
cinquante trimestres, parti à soixante-cinq ans le 1er avril 1982 : 1 852,41 €
par an, désormais 1 943,72 €, 599 F de plus. Plus aucune année n'est estimée
dans les deux tables. Reste déclarée : l'entrée en jouissance au trimestre
civil jusqu'en juin 1998, que le modèle date au mois.

**Correction n° 1, écrite le 1er décembre : le minimum en soixantièmes du
régime général dès le 1er juillet 1974.** Le décret n° 75-109 du 24 février
1975 (Journal officiel du 26 février 1975), article 8, récrit l'article 70-2 du
décret de 1945 : sous quinze années d'assurance, « le minimum de base est
réduit à autant de soixantièmes que l'assuré justifie de trimestres
d'assurance » (p. 2261) ; son article 20 l'applique « aux avantages prenant
effet postérieurement au 30 juin 1974 » (p. 2262). Le modèle n'ouvrait ces
soixantièmes qu'au 12 mai 1976, avec le décret n° 76-404, qui ne fait que
renuméroter l'article. Exemple : né le 15 septembre 1910, quarante trimestres,
pension du 1er octobre 1975 : 40/60 × 3 500 F = 2 333 F, soit 355,71 € par an,
au lieu de 258,38 €. La correction du 21 novembre, qui retirait ces
soixantièmes avant mai 1976, reste juste avant le 1er juillet 1974. Aucun cas
témoin ne bouge ; sur une grille d'essai de 3 168 carrières, 321 bougent,
toutes du régime général et sous soixante trimestres. Restent : le décret n°
75-464 du 9 juin 1975, pour les salariés agricoles, à lire au fac-similé ;
l'assiette de la bonification pour enfants, minimum entier ou réduit (53,36 €
ou 35,57 € dans l'exemple, avec trois enfants), soumise au propriétaire.

**Correction n° 2, écrite le 1er décembre : les travailleurs manuels au taux
plein pour 41 ans d'assurance dès la pension du 1er août 1977.** Le décret n°
77-844 du 22 juillet 1977 (Journal officiel du 27 juillet 1977, page 3932),
articles 1er et 2, remplace « quarante-deux ans d'assurance » par « quarante et
un ans d'assurance » à l'article 70-2 du décret du 29 décembre 1945 et, pour
les salariés agricoles, à l'article 55-2 du décret du 21 septembre 1950, sans
date propre. Le modèle les datait du 16 mars 1978, à tort. La fiche sert les
quarante et un ans dès la pension du 1er août 1977. Exemple : né le 15 décembre
1917, 164 trimestres, travail pénible, pension du 1er janvier 1978, salaire
annuel moyen de 30 000 F : avant, 7 500 F ; après, 15 000 F. Aucun cas témoin
ne bouge. Restent la pension du 1er juillet 1977, à quarante-deux ans au texte,
à quarante et un selon la lettre ministérielle du 27 novembre 1978, que le
propriétaire tranchera ; l'assuré d'Alsace-Moselle, que le décret n° 77-1027 ne
met à quarante et un ans que dès la pension du 1er octobre 1977, déclaré en
approximation ; le décret n° 76-1177, sans fac-similé.

**Correction n° 4, écrite le 1er décembre : à l'Agirc, l'ajournement jusqu'au
30 juin 1956 et la nouvelle table dès le 1er juillet 1955.** Le texte lu est
l'avenant du 14 juin 1955 à la convention des cadres du 14 mars 1947, articles
1er et 3, qu'étend l'arrêté du 28 mars 1956 (Journal officiel du 12 avril 1956,
pages 3552 et 3553). Le modèle servait la table des accords et cessait de
majorer les départs après soixante-cinq ans dès le 1er janvier 1955. Il garde
la table de 1947 jusqu'au 30 juin 1955, sert ensuite la table des accords,
égale à celle de l'avenant aux années pleines, et majore de 5 % par année de
report jusqu'au 30 juin 1956 ; ensuite, seul le cadre qui avait alors
soixante-six ans au moins garde le coefficient de cet âge. Exemple : à
soixante-sept ans, 1 000 points liquidés au 1er avril 1955 en donnaient 1 000 ;
ils en donnent 1 100. Aucun cas témoin ne bouge, le plus ancien étant né en
1905. Restent trois écarts lus : la revision des pensions déjà liquidées, la
table des accords entre deux anniversaires (0,91 à soixante-deux ans et neuf
mois, où l'avenant donne 0,88), l'effet au début du trimestre civil. Ne sont
pas lus l'avenant étendu le 31 octobre 1956 ni les deux délibérations étendues
le 18 août 1955.

**Correction n° 5, écrite le 1er décembre : la plus haute limite d'âge des
militaires non officiers à 60 ans depuis le 14 juillet 1972.** Le texte lu est
la loi n° 72-662 du 13 juillet 1972, article 33 et annexe, II (Journal officiel
du 14 juillet 1972, pages 7433 et 7442), que la loi n° 75-1000 (page 11229)
retouche sans toucher aux 60 ans des maîtres ouvriers. Le modèle radiait tout
non-officier à 57 ans, supposés. Il le radie à 60 ans quand il les atteint du
14 juillet 1972 au 30 juin 2005 ; avant, les 57 ans supposés restent, et de
2005 à 2011 les 57 ans des corps ordinaires. Saisi parti à 59 ans en 1990, il
n'est plus radié en 1988 : 148 trimestres au lieu de 140. Trois témoins
bougent : les non-officiers nés en 1925 (−3,18 %), 1935 (−1,55 %) et 1945
(+2,04 %). Celui de 1925, radié à 57 ans, comptait 144 trimestres de services
et 12 de bonification du cinquième, 156 sur 150, au taux de 78 %, le maximum
étant « porté à quarante annuités » par les bonifications (L. 14) ; radié à 60
ans, après 58, il perd la bonification : 156 trimestres ramenés à 150, au taux
de 75 %, sur un traitement plus haut. Restent l'avant-1972, l'annexe de 1976 à
2005, le statut de 2005, et la « plus haute » à trancher.

**Cinq décisions de plus, soumises au propriétaire le 1er décembre au soir.**
Les corrections en ont fait naître cinq, chacune avec une recommandation dans
le document de suivi : publier le forfait des mines de 1946 (correction n° 9,
retenue d'ici là), alors que les services d'avant 1930 ne comptent pas encore ;
servir quarante et un ou quarante-deux ans d'assurance à la pension du 1er
juillet 1977 des travailleurs manuels (n° 2) ; prendre, pour la plus haute
limite d'âge des militaires non officiers, celle de tous les corps ou celle des
corps ordinaires (n° 5) ; calculer la bonification pour enfants sur le minimum
entier ou sur le minimum réduit (n° 1) ; ouvrir, ou non, le chantier de la
révision des pensions déjà liquidées, que l'Agirc pratiquait en 1955 (n° 4).

**Correction n° 3, écrite le 1er décembre : au salaire annuel moyen de 1949,
les trimestres d'après 60 ans complètent ceux d'avant.** Le décret n° 49-328 du
7 mars 1949 récrit l'article 74 du décret de 1945 (Journal officiel du 12 mars
1949, page 2558). Son § 6 prend les quarante trimestres d'avant soixante ans,
complétés à défaut par les premiers d'après, ou les quarante d'avant l'entrée
en jouissance, au mieux. De juillet 1948 à 1972, le modèle ne complétait pas ;
il complète désormais, sauf les salariés agricoles, que le décret n° 51-727
laisse choisir sans complément. Né en 1887, parti en 1955 : vingt-quatre
trimestres à 100 000 F l'an avant soixante ans, puis seize à 225 000 F et seize
à 45 000 F. Le texte donne 150 000 F ; le modèle en donnait 128 000 et en donne
150 000. Sur l'exemple de la lecture, 145 714 F : il complète par années
entières. Aucun des 935 cas témoins ne bouge. Six carrières simples sur 72
perdent de 0,9 à 4,8 % : des salariés nés en 1890 et 1895, au-dessus du plafond
d'assujettissement, sans trimestre de 1940 à 1946, qui n'ont donc pas leurs
quarante trimestres avant soixante ans. Restent les décrets de 1951 et 1956,
sans fac-similé.

**Correction n° 11, écrite le 1er décembre : les taux de cotisation propres de
Saint-Pierre-et-Miquelon.** La ligne 11 du tableau était fausse des deux côtés.
L'arrêté du 12 septembre 1983 fixe bien 8,5 % à son article 6 (JO du 9 octobre
1983, p. 3060), mais l'arrêté du 20 mars 1984 (JO du 30 mars 1984) le remplace
par 9,5 % : « 5 p. 100 à la charge de l'employeur ; 4,50 p. 100 à la charge du
salarié ». Suivent 10,5 % au 1er septembre 1989 (arrêté du 11 juillet 1989, lu
dans son analyse), 11 % au 1er février 1996 et 11,5 % au 1er janvier 1998
(arrêté du 29 janvier 1996), la table du décret n° 89-110, article 38-3, de
2016 à 2025, puis les taux nationaux sous le plafond dès 2026 (loi n° 87-563,
article 4). Le modèle prêtait à l'archipel la série du régime général. Un
salarié payé 60 000 F en 1988 cotisait 8 880 F au modèle, à 14,8 % ; il en
cotise 5 700 F, dont 2 700 F à sa charge. Seul le compte notionnel baisse : la
pension, en annuités, ne bouge pas. Restent déclarés : les taux pris au 1er
janvier, le plafond national jusqu'en 2015, le non-salarié et la majoration de
cinq secteurs.

**Correction n° 12, écrite le 1er décembre : l'activité accessoire de l'agent
d'un régime spécial.** Le décret n° 50-1080 (JO du 2 septembre 1950, articles 3
et 8) dispense de la cotisation vieillesse du régime général, depuis le 1er
octobre 1950, l'agent d'une branche de l'article 61 du décret n° 46-1378 qui y
exerce une activité accessoire, et ne lui ouvre rien. Le modèle ne la faisait
partir qu'en 1981. Elle court désormais des années 1951 à 2014 ; 1950, dont
neuf mois précèdent le décret, garde ses droits, approximation déclarée. Le
militaire, que l'article 61 vise par la loi du 14 avril 1924, en est jusqu'en
1985, par un paramètre de la fiche ; R. 711-1 ne le nomme plus ensuite. La
pratique de la caisse n'est connue que pour le fonctionnaire. De 1981 à 1985,
le décret n° 80-475 n'est lu qu'en résumé : version supposée. Exemple : un
cheminot né le 15 janvier 1925, salarié du privé à côté de 1970 à 1974, passe
de 13 439,28 € à 12 862,00 €, sans les 577,28 € du régime général.

**Une décision de plus, le 1er décembre au soir.** La correction n° 8, l'IPACTE
dès 1949, est prête et relue, mais retenue comme la n° 9 : elle rend exacte
toute pension prise depuis 1968, alors que le moteur, qui compte chaque année
au taux de 1968, sert trop aux pensions prises avant 1960 (né en 1897, entré en
1949, parti le 1er janvier 1959 : 191 € par an avant, 215 € après, 136 € au
texte). Le propriétaire dira s'il faut la publier en déclarant cet écart, ce
que recommande la session qui l'a écrite.

**Le contrôle Z3 du lot des n° 3, 11 et 12.** Il ne trouve aucun
contre-exemple, mais une propriété y reste indécise au délai de 600 s :
« partir plus tard en continuant de travailler ne baisse jamais la pension ».
Sa formule, écrite en SMT-LIB, est identique à celle que Z3 prouve en 106 s sur
le `main` d'avant le lot ; seul a changé ce que les autres propriétés posent
avant elle dans le contexte du solveur. Rendre cette preuve moins fragile reste
à faire.
