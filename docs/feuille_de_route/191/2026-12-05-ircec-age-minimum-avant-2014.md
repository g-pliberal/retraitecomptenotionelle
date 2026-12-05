# L'IRCEC : soixante ans, âge minimum d'avant 2014, pour toute génération

**La demande.** Écart B12 du relevé du 5 décembre (`ecarts/2026-12-05-releve-des-ecarts.md`),
second volet : avant 2014, l'ouverture du RACL suivait l'âge légal de la génération.
Règle 1 ; aucun autre chantier ouvert sur l'IRCEC (règle 2 vérifiée).

**Le texte.** Arrêté du 21 novembre 2013 (JORFARTI000028254004), annexe de chacun des
trois règlements (RAAP, RACL, RACD), colonne « COEFFICIENT ACTUEL » : « Age minimum de
liquidation 60 », « Age normal de liquidation 65 », sans distinction de génération. L'âge
de L. 161-17-2 n'entre qu'avec les colonnes 1953, 1954, 1955 et l'article 21 (27 au RAAP)
récrit, au 1er janvier 2014. Le RAAP et le RACD portaient la même erreur, du même texte :
corrigés ensemble.

**Fait.** Les trois fiches, période d'avant 2014 : `age_ouverture: 60`, sans
`age_ouverture_par_generation`, texte cité. Test d'abord : `tests/test_ircec_auteurs.py`
(né en 1952, âge légal 60 ans et 9 mois : 60 ans en 2012, 62 ans pour 1955 en 2017).
`tests/test_regle_de_chacun.py` déclare la bascule de 2014-2015 pour les trois régimes.

**Ce qui bouge.** Aucun montant, aucun témoin. Le moteur fait liquider une
complémentaire en points avec sa base (`basesDAbord`, `SANS_LEUR_BASE`) : l'âge
d'ouverture de la base, toujours au moins égal à 60 ans, décide. Né en 1952, auteur
lyrique de 25 à 60 ans : RACL toujours liquidé avec le régime général à 60 ans et
9 mois, 2 205,53 € par an (coefficient 0,70).

**Reste, à Gilles.** Le règlement du RACL ne lie pas la liquidation à celle de la base
(article 21 : « sur demande », seul l'âge et, pour l'inapte, la reconnaissance du régime
général). Faire liquider le RACL à soixante ans avant sa base, avant 2014, demande de le
mettre dans `SANS_LEUR_BASE`, pour toutes les périodes : carrière longue comprise, où le
RACL de 2014-2025 n'a pas de taux plein anticipé. Chantier plus lourd, pratique de la
caisse inconnue : question pour le lot du jour.

**Vérifié sans corriger : l'assuré handicapé depuis le 3 mai 2024.** L'arrêté du 17 avril
2024 (JORFARTI000049490796) ouvre le taux plein, sans coefficient, « à partir de l'âge
prévu à l'article L. 351-1-3 », « pour les assurés handicapés, dès lors que la pension du
régime de base des travailleurs salariés est liquidée » : RACL (art. 21, a), RAAP
(art. 27, a) et RACD. Le moteur ne le sert à aucun des trois. Auteur lyrique né en juin
1966, handicapé depuis 1990, parti en juillet 2024 à 58 ans (motif « handicap » au
régime général) : RACL au coefficient 0,55 (1 968,03 €), RAAP à 0,75 ; né en 1968,
parti en juillet 2026 : RACL et RAAP à 0,75 ; l'auteur dramatique de 2024, RACD à 0,75.
Prochain chantier IRCEC (règle 1).
