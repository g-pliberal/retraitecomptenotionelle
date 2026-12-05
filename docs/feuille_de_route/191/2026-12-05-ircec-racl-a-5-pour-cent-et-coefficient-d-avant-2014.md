# L'IRCEC : le RACL à 5 % jusqu'aux droits de 2010, et le coefficient d'anticipation d'avant 2014

**La demande.** Intégrer les corrections prêtes du dossier de l'IRCEC
(préparation du 24 novembre, fac-similés du projet lus les 29 et 30
novembre) : règle 1, sans décision du propriétaire. Sur Opus 5.5 ; aucun
autre chantier sur l'IRCEC. Sont faits ici les cas 4 et 5 du dossier ; le
seuil de 900 SMIC horaires et les minima de points suivent.

**Les textes.** Décret n° 61-1304, article 3 : « 5 p. 100 des droits perçus
pendant l'année précédente » (1961, 1966, 1978, 2004), « 6,5 % » depuis le
1er janvier 2012 (décret n° 2011-2074, LEGIARTI000025102783), donc sur les
droits de 2011. Arrêté du 21 novembre 2013 (JORFARTI000028254004), colonne
« COEFFICIENT ACTUEL » des trois annexes : 5 % par bloc de un à quatre
trimestres avant 65 ans au RAAP (25 % au plus), 6 % au RACD et au RACL
(30 % au plus) ; au RACD, l'ancien article 20 : « âgé d'au moins 65 ans ou
d'au moins 60 ans en cas d'inaptitude au travail ».

**Fait.** `ircec_racl.yaml` : 5 % jusqu'aux droits de 2010. Une fiche neuve,
`minoration_ircec_avant_2014`, et un mode `abattement_points:
ircec_avant_2014` (`abattementIrcec`, `moteur/js/droit/liquider.js`) : les
périodes d'avant 2014 des trois régimes prennent le taux plein à 65 ans et
ce coefficient, sans effet de la durée. L'inapte est sans coefficient dès
60 ans (lu au RACD, présumé ailleurs, comme le moteur le servait déjà).
Au-delà de vingt trimestres d'anticipation (sous 60 ans), aucun texte : la
décote du régime de base, comme avant.

**Ce qui bouge.** Auteur lyrique né en 1950, de 25 à 65 ans : RACL de
4 782 € à 3 818 € par an (−20 %). Auteurs nés en 1948, carrière complète,
partis à 60 ans en 2008 : aucun abattement avant ; RAAP −25 %, RACD et RACL
−30 %. Témoins : 13 sur 988 au scénario 1, tous des statuts d'auteur, de
−0,7 % à −9,5 %.

**Présumé, déclaré dans la fiche (`approchee`).** Le coefficient est lu tel
qu'il valait en novembre 2013, présumé depuis l'origine des régimes ; la
condition d'âge seul est présumée au RAAP et au RACL, et le troisième alinéa
de l'ancien article 20 du RACD n'est pas lu. Les règlements d'avant 2014
sont au Bulletin officiel, non au Journal officiel.

**La relecture** (Fable 5.2) : l'inapte du RAAP et du RACL perdait son taux
plein, et la carrière longue sous 60 ans un abattement sans texte ; corrigés
et testés. L'inventaire refait.

**Vérifié.** `tests/test_ircec_auteurs.py` (31), la suite rapide (8 289),
les confrontations légères et `test_simulateur.py`.

**Reste, hors de cette étape.** Le RACL de 2014 à 2025 minore l'inapte,
contre son article 21 a) ; l'âge d'ouverture d'avant 2014 suit l'âge légal
de la génération, l'annexe dit 60 ans (relevés par le relecteur).
