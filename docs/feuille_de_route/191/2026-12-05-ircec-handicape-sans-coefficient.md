# L'IRCEC : l'assuré handicapé sans coefficient depuis le 3 mai 2024

**La demande.** Suite de la note `2026-12-05-ircec-age-minimum-avant-2014.md`, « vérifié
sans corriger » : règle 1. Aucun autre chantier ouvert sur l'IRCEC (règle 2 vérifiée).

**Le texte.** Arrêté du 17 avril 2024 (JORFARTI000049490796, JO du 2 mai, en vigueur le
3) : « à taux plein sans application de coefficients de minoration » « à partir de l'âge
prévu à l'article L. 351-1-3 […], pour les assurés handicapés, dès lors que la pension du
régime de base des travailleurs salariés est liquidée » ; RAAP, article 27, a ; RACD,
article 21, II ; RACL, article 21, a, que l'arrêté du 13 mai 2025 garde.

**Fait.** Champ de période `sans_coefficient_du_handicape` (schéma, `regimes.py`,
`construire_donnees.py`) ; `abattementPoints` rend 1 quand la liquidation est ouverte par
le handicap (`ouverture.motif`). Périodes coupées au 3 mai 2024 : RAAP, RAAP à taux
aménagé, RACD, RACL (2014-2025) ; la période du RACL de mai 2025 porte le champ. Gardes :
`test_coupures_au_mois` (trois régimes coupés au jour), cliquet des valeurs de repli relevé
de ce que la coupure recopie. Test d'abord : `tests/test_ircec_auteurs.py`.

**Ce qui bouge.** Auteur lyrique né le 1er juin 1966, auteur dès 22 ans, handicapé depuis
24 ans, parti au titre du handicap en juillet 2024 (58 ans et un mois) : RACL 2 566,43 →
4 666,23 € (0,55 → 1), RAAP 1 196,09 → 1 594,79 €, RAAP aménagé 1 142,07 → 1 522,76 € ;
l'IRCEC 4 904,59 → 7 783,78 € par an. Parti en avril 2024 : inchangé (RACL 0,50).

**Reste.** L. 351-1-4 (incapacité permanente) et L. 351-1-5 (inapte), que le même arrêté
ouvre au RAAP et au RACD : non vérifiés. L'assuré handicapé qui part après l'âge légal
sans le motif « handicap » n'est pas servi sans coefficient (limite). Le RACL liquidé sans
sa base reste la question du lot.
