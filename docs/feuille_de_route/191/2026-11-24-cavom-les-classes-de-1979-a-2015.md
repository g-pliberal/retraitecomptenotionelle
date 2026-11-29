# La complémentaire de la CAVOM cotise par classes de 1979 à 2015

Le 24 novembre 2026, dans la vague où chaque régime remplit sa fiche au
format de la note de décision 0009, une session par régime. Consigne du
coordinateur : ne rien publier sur `main`, ne toucher ni aux compteurs des
cliquets, ni aux témoins, ni aux sorties figées, que l'étape 7 occupe ; le
travail est déposé en patch dans les fichiers du projet
(`architecture/cavom-complementaire/`), à intégrer plus tard.

**Lu.** Le décret n° 79-265 dans l'index LEGI : l'article 1er (le régime naît
le 1er janvier 1979), l'article 2 dans ses rédactions du 24 juin 1980
(six classes, de deux à 28 points, une à quatorze fois la classe spéciale ;
D et E obligatoires en 1981 et 1982), du 13 mars 1987 (la classe A
supprimée, F à 40 points, vingt fois, obligatoire en 1988), du 30 décembre
2012 et du 1er janvier 2013 (18 à 360 points, mêmes multiples), les
articles 2-1, 4 et 6 ; le décret n° 2012-1522 (les points d'avant 2013
multipliés par dix). La classe spéciale de chaque exercice, aux décrets
annuels : lue de 1984 à 2015 dans les index, en 1982 et en 1989 au
fac-similé du Journal officiel. Le 29 novembre, aux fac-similés que le
propriétaire a téléchargés, la rédaction d'origine de l'article 2 (4 avril
1979) et les décrets annuels de 1979, 1980, 1981 et 1983 (n° 79-329,
80-448, 81-756, 83-600), et les arrêtés de statuts du 3 mars 1980 (au
numéro complémentaire du 30 mars), du 9 mars et du 20 mai 1987, dont le
Journal officiel ne donne que la notice. Le même jour, les décrets des
régimes de 1953 (huissiers) et de 1955 (autres officiers ministériels), de
1953 à 1978 : la version `avant_1979` de la fiche est lue ; les arrêtés qui
approuvent leur règlement et leurs statuts n'ont au Journal officiel que
leur notice, et le fac-similé du 30 avril 1955 saute de la p. 4324 à la
p. 4333, où sont les décrets n° 55-458 et 55-459.

**Le modèle** projetait en arrière, sur 1979-2015, le taux de la réforme de
2016 : 12,5 % du revenu jusqu'à huit plafonds. Les classes cotisaient bien
moins : la classe spéciale de 1984, 1 144 F, valait 1,1 % du plafond.

**Corrigé.** La grille de chaque rédaction et la classe spéciale de chaque
exercice entrent dans `classes_cotisation_epoques.yaml` ; les quatre lignes
de cotisation de 1979 à 2015 renvoient à la fiche `cavom_assiette_2016`
(`cotisation_par_classes`), qui gagne cinq versions : les régimes de 1953 et
de 1955 qui précèdent, puis celles de 1979, 1980, 1987 et 2013, supposées,
leurs approximations chiffrées. La couche des comptes notionnels garde la
fiche. Les bornes de revenu des classes ne sont dans aucun texte publié :
le modèle prend la grille de 2014 d'un mémoire d'actuariat, ramenée au
plafond. En 1979, aucun revenu ne range l'assuré : « La classe minimum
obligatoire est la classe B », les classes C, D et E étant d'option ; le
modèle appelle de tous la classe B, 2 760 F, et la classe spéciale de
chaque exercice est désormais celle de son décret, de 1979 à 2015.

**Ce qui bouge**, mesuré sur le paquet du dépôt où seuls les régimes et les
grilles sont refaits. Officier ministériel parti à 67 ans, carrière plate
commencée à 25 ans : né en 1959, au double du salaire moyen, la
complémentaire passe de 24 120,03 € à 17 011,37 € par an ; au salaire moyen,
de 12 060,02 € à 4 229,81 € ; né en 1990, de 50 590,09 € à 50 223,38 €. Les
cas figés de `test_sections_juridiques.py` : 13 564,47 € deviennent
8 952,88 € (né en 1959, valide, à 62 ans), 18 085,96 € deviennent
11 937,17 € (inapte), 16 635,98 € deviennent 12 090,47 € (né en 1965,
inapte, à 62 ans). Les décrets de 1979 à 1983, lus le 29 novembre, ne
touchent que les carrières commencées avant 1984 : né en 1950, parti en
2017, de 1 296,58 € à 1 341,12 € au salaire moyen, de 10 268,21 € à
10 220,59 € au double, au lieu des montants de 1982 ramenés au plafond.

**Ce que l'intégration refait.** Le paquet, les témoins et le témoin des
servis ; les trois valeurs figées ci-dessus ; l'inventaire ; le compteur des
rédactions sans statut de `data/reference/textes/perimetre.yaml`, que la
fiche abaisse de neuf.

**Reste.** Les points : le modèle sert les cotisations des classes au
rendement de 2026, 6,12 %, quand leurs points se payaient bien moins cher
(un euro de 1984 achetait de quoi servir 38,7 centimes par an en 2026, le
modèle lui en sert 13,7) ; comptées en points, les classes serviraient de
1,9 à 2,3 fois plus. La complémentaire en points, comme la Cipav le
20 novembre, demande les valeurs de service, trouvées pour 2012 à 2016,
2021, 2023 et 2026 seulement. Les bornes de revenu et l'année du revenu, aux
statuts, au seul Bulletin officiel du ministère : le Journal officiel ne
porte que la notice des arrêtés qui les approuvent. Les régimes de 1953 et
de 1955, lus, non servis : en classe I, l'officier ministériel qui n'est pas
huissier y acquiert 92 points de 1956 à 1978 ; les points des huissiers, la
valeur de service et la reprise de 1979 sont au règlement et aux statuts,
au Bulletin officiel. Le conjoint collaborateur, les exonérations et
l'option pour la classe supérieure, non servis.
