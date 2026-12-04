# La CAVAMAC réduite comme sa base dès juin 2016, et non plus dès août 2026

**La demande.** Première étape du moteur de la CAVAMAC après son intégration
(`2026-12-04-cavamac-integree.md`) : une règle sûre au texte et indépendante des
choix D1 à D4 du dossier, corrigée sous la règle 1 du projet. Sur Opus 5.5, relue
sur Fable 5.2 ; aucun autre chantier sur la CAVAMAC.

**Le texte.** L'arrêté du 4 mai 2016 (JORFARTI000032511119, publié le 11, en
vigueur le 12), annexe, II, 3°, remplace l'article 14 des statuts de 2011 —
complémentaire « suspendue pour la même durée » que la base — par : « Un assuré
peut poursuivre ou reprendre une activité professionnelle sous réserve du respect
des dispositions mentionnées aux articles L. 161-22, L. 161-22-1 A, L. 643-6 et
D. 643-10 et D. 643-10.1 ». L'arrêté du 4 août 2023 et le règlement de 2026 le
redisent : « dans les mêmes conditions que pour le régime de base ».

**Fait.** Dans la fiche `cumul_emploi_retraite_complementaires_des_liberaux` et
`REGLES_DES_SECTIONS` (`moteur/js/droit/cumul.js`), la ligne d'août 2026 devient
celle de juin 2016, premier mois entier. Le test
`test_la_complementaire_des_agents_d_assurance_suit_sa_base_depuis_juin_2016`.

**Ce qui bouge.** Rien tant que la base est suspendue (2016) ; de janvier 2017 à
juillet 2026, quand la base libérale est réduite du dépassement. Agente née en
janvier 1954, partie à 62 ans, reprise à 62 ans et 3 mois au double du salaire
moyen : en 2017, sa complémentaire de 410,40 € par mois, servie entière, est
réduite de tout son montant (dépassement supérieur).

**La relecture.** Fable 5.2 : quatre retouches de prose faites (intitulé, textes
lus, historique, citation du test) ; l'interprétation déclarée en approximation :
le texte de 2016 ne dit pas ce que devient la pension complémentaire, et le
modèle lui ôte le dépassement entier, comme à celle de 2026. Au lot du
propriétaire, sans bloquer.

**Reste, au moteur de la CAVAMAC** : le capital unique sous 1 500 points (D3), la
longue carrière (D2), l'année de cessation due en entier, le taux d'appel (D1) ;
les droits du cumul depuis septembre 2023 (`seconde_pension`).
