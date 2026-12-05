# L'IRCEC : l'inapte du RACL sans coefficient de 2014 à mai 2025

**La demande.** Écart B12 du relevé du 5 décembre (`ecarts/2026-12-05-releve-des-ecarts.md`),
premier volet : de 2014 à mai 2025, le RACL minorait l'inapte. Règle 1 ; aucun autre
chantier ouvert sur l'IRCEC (règle 2 vérifiée).

**Le texte.** Règlement du RACL, article 21, a), rédaction de l'arrêté du 21 novembre 2013
(JORFARTI000028254004), en vigueur le 1er janvier 2014 : taux plein « sans application de
coefficient de minoration » « à partir de l'âge prévu à l'article L. 161-17-2 du code de la
sécurité sociale, lorsque l'adhérent a été reconnu inapte au travail par le régime général
des travailleurs salariés ». L'arrêté du 17 avril 2024 n'y touche pas ; celui du 13 mai
2025 renvoie à L. 351-1-5 (période suivante, déjà servie par la voie du taux plein de base).

**Fait.** `ircec_racl.yaml`, période 2014-2025 : `age_sans_coefficient_de_l_inapte:
age_legal_par_generation` (`inapteSansCoefficient`, déjà au moteur). Fiche
`minoration_racl_2014_2024` complétée. Test d'abord : `tests/test_ircec_auteurs.py`
(inapte né en 1955 à 62 ans, né en 1953 à 61 ans et demi ; le valide garde 25 %).

**Ce qui bouge.** Auteur lyrique né en 1955, de 25 à 62 ans, reconnu inapte, parti en
2017 : RACL de 2 778,56 € à 3 704,75 € par an (coefficient 0,75 levé, +33 %). Aucun des
1 011 témoins ni des 86 rendus de page ne bouge (aucun inapte lyrique parmi eux).

**Reste.** Second volet de B12 : avant 2014, l'ouverture suit l'âge légal de la
génération, l'annexe de 2013 dit 60 ans. Depuis le 3 mai 2024 (arrêté du 17 avril 2024),
l'article 21 ouvre aussi le taux plein à l'assuré handicapé dès l'âge de L. 351-1-3 :
non vérifié au moteur pour le RACL.
