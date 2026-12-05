# Les fonctionnaires de Nouvelle-Calédonie : le décret de 1954 lu, le régime intégré

**La demande.** Lire en entier le décret n° 54-48 du 4 janvier 1954, qui crée
la caisse locale de retraites de Nouvelle-Calédonie, et que la fiche disait
introuvable (« notice seule » dans l'index JORF). Le texte est dans les
fac-similés du projet : JORF du 16 janvier 1954, p. 639 à 646, 57 articles.
Puis intégrer la fiche du régime, préparée le 24 novembre hors du dépôt.

**Ce que dit le décret.** Pension d'ancienneté à 60 ans et 30 ans de services
effectifs (art. 4). 2 % des émoluments par annuité liquidable (art. 13), mais
les services civils ne comptent que pour les cinq sixièmes de leur durée
(art. 11, I, 2°), et 37,5 annuités au plus, 40 avec les bonifications de
zone (art. 11, III). L'échelon tenu six mois (art. 12). Ni minoration par
l'âge, ni indemnité de résidence sur la pension. Retenue de 6 %, contribution
de 20 % (art. 2 et 50). Le seul texte modificatif des fac-similés, le décret
du 30 mars 1955, ne change que la validation des services auxiliaires.

**Ce qui change.** La version `avant_2003` passe des valeurs du code de 2013,
projetées en arrière, aux valeurs du décret : 75 % sur 180 trimestres, soit
1/60 des émoluments par année de services. Trente ans de services donnent
50 % au lieu de 60 % : 15 000 au lieu de 18 000 pour 30 000 d'émoluments
(−16,7 %). Les cotisations de 1954 passent de 9,5 % + 20,5 % à 6 % + 20 %.

**Ce qui reste supposé.** Les rédactions du décret d'après 1955, faites par
des délibérations du territoire, ne sont pas lues. Le code de 2013 compte les
services en entier : les cinq sixièmes ont pris fin entre 1955 et 2013, à une
date non lue. Le décret est gardé jusqu'au 30 juin 2003, faute de mieux, ce
qui sous-estime sans doute les pensions des dernières décennies. La bascule
est déclarée présumée (`test_regle_de_chacun.py`). Juridoc, où se lit le
Journal officiel de la Nouvelle-Calédonie, ne répondait pas le 5 décembre.

**Intégré.** La fiche de régime en dix versions de liquidation (1954 à 2032),
la fiche de la pension refaite, la fiche nouvelle de la minoration des
pensions servies, trois tables (`abattements_clr_par_version.csv`,
`calendriers_clr_par_version.csv`, `minorations_clr_par_version.csv`),
`tests/droit_clr.py` et 130 cas chiffrés (`test_cas_chiffres_clr.py`), dont
trois sur le décret, vus rouges sur l'ancienne fiche. Deux exemples du
gouvernement de 2018 entrent au témoin, l'un en écart connu (0,56 au lieu
de 0,584, le barème approché par une décote au trimestre). Les taux de
cotisation au jour attendent l'action 182.

**Lectures retenues, à confirmer par le propriétaire.** « X ans au plus » des
barèmes de 2014 à 2023 lu à l'âge révolu ; le minimum de Lp. 232-3, II, lu tel
quel ; les « années de services effectifs » des réductions du barème, sans les
bonifications, que le vocabulaire du décret appuie sans le prouver ; le
revenu saisi, majoré de 73 %. Aucune ne change ce que calcule le moteur, qui
ne lit ni le barème, ni le minimum, ni l'indemnité.

**Relu sur Fable 5.2** : les chiffres justes ; treize retouches de rédaction,
reportées (services militaires, bonifications aux cinq sixièmes, assiette de
1954, services arrêtés à 60 ans, bascule présumée).
