# L'agent que la SNCF, la RATP ou les IEG ne pensionnent pas (action 193, 27 décembre 2026)

Suite de `2026-12-26-l-age-de-depart-des-electriciens.md`. Ces trois régimes ne servent de pension
qu'après quinze ans de services, un an depuis juillet 2008. Le modèle en servait une à tout agent, au
prorata de ses années et sur son dernier traitement. L'agent parti trop tôt reçoit en fait une pension
« de coordination » : calculée comme au régime général, payée par son ancien régime, avec une
complémentaire. Pensions en euros par an, tous régimes :

| Carrière | Avant | Après |
|---|---|---|
| Né en janvier 1960, à la SNCF ou à la RATP de 20 à 30 ans, puis au privé, non cadre, au salaire moyen ; départ à 64 ans | 31 239 € | 30 232 € |
| La même aux industries électriques et gazières (IEG) | 31 376 € | 31 376 € |
| Né en 1944, aux IEG de 1964 à 1974, puis au privé ; départ en 2004, à 60 ans | 18 142 € | 17 565 € |

- **La règle** (code de la sécurité sociale, D. 173-1 à D. 173-3 ; avant 1985, décret n° 50-132) :
  l'agent a droit « aux avantages dont [il aurait] bénéficié sous le régime général de sécurité
  sociale », et son régime en paie la part de ses années. Aux IEG, depuis juillet 2008, ces années
  retournent au régime général lui-même et à l'Ircantec (annexe 3 du statut, article 43) ; à
  l'Agirc-Arrco, quand elles n'étaient pas déjà à l'Ircantec le 31 mars 2018 (décret n° 2018-214), ce
  que le modèle lit sur la date du départ.
- **Les quinze ans de la RATP** sont à son décret (n° 2008-637, article 51, VI, puis 6, I) ; ceux de la
  SNCF, au règlement que cite la réponse à la question écrite n° 2213 (4 mai 1998).
- **La durée est celle de l'affiliation** : les congés de maladie, de maternité et d'accident de
  l'agent en fonctions y comptent, et l'invalidité que servent les IEG ; le congé qui finit la carrière
  en retarde la fin. L'agent mis en réforme à la SNCF ou à la RATP a sa pension quelle que soit sa
  durée : la page lui dit de déclarer une période d'invalidité.
- **Le calcul** est celui de la circulaire Cnav n° 2007/3 : le taux du régime général ; le salaire
  annuel moyen de la pension du régime général, ou celui des années du régime spécial s'il est
  meilleur, pour les pensions prises depuis le 16 juin 1987 ; les trimestres du régime spécial dans la
  place que ceux du régime général laissent sous la durée maximum ; un minimum contributif à
  part. Ses exemples 1 à 3 sont rejoués à `tests/temoins/exemples_officiels.yaml`. Avant juillet 1974,
  une seule pension de tous les salaires.
- **La complémentaire** est celle d'un salarié du privé à la SNCF (décret n° 2008-639, article 33) et à la
  RATP (décret n° 2008-637, article 44, 2°). Le modèle suppose l'agent non cadre.
- **Le personnel de la Caisse des mines** suit la même règle : ses deux salaires annuels moyens se
  comparent, quand le modèle n'en faisait qu'un.
- **Sur un relevé de carrière**, l'année d'entrée d'un régime spécial ne compte, pour cette durée, que
  ses trimestres : quatorze ans et demi n'en font plus quinze, à la SEITA et à la Caisse des mines
  aussi. La limite d'âge prend encore tout relevé pour des années pleines.
- **Un second Opus 5.6 a relu le calcul deux fois** : le partage des années avec le régime des artisans
  ou des commerçants laisse de côté celles que doit l'ancien régime ; aux IEG, c'est la date où le régime
  général commence, avant ou après juillet 2008, qui dit si la pension est coordonnée.
- **Aux IEG avant juillet 2008**, l'âge de soixante ans demande les quinze ans : l'agent né en mars 1948
  qui n'en a que dix ouvre son droit le 1er juillet 2008, à 151 trimestres et non 150.
- **La page de résultats** dit à cet agent pourquoi son régime ne le pensionne pas, qui paie, et ce que
  le calcul suppose.
- **Le code** : `moteur/js/droit/coordonner.js` (`anneeRetablie`), `compter.js`
  (`trimestresCoordonnes`), `liquider.js` (`pensionDeCoordination`, `partsDuMinimum`) ; la fiche
  `coordination_des_regimes_speciaux` dit, version par version, sous quel statut vont les années et quel
  salaire annuel moyen les liquide, et ses approximations.

**Reste** :

- la garantie du régime général à l'agent que son régime pensionne : quand la même part, calculée comme
  au régime général, dépasse sa pension, le régime la porte à ce montant (D. 173-3, dernier alinéa ;
  réponses n° 6199, 1550 et 44684). Le même code la calcule. À vue, 420 € par an à qui a seize ans de
  SNCF et de bons salaires ensuite ;
- le départ anticipé des parents d'enfants nés avant juillet 2008, aux IEG, à la SNCF et à la RATP (note
  précédente), et avec lui le congé parental et, aux IEG, l'année par enfant de la mère de trois
  enfants, dans la durée qui ouvre la pension ;
- la même coordination à la Banque de France, à la CRPCEN, à l'Opéra et à la Comédie-Française avant
  leurs réformes ;
- vu en passant : le fonctionnaire que son régime ne pensionne pas perd ses années de chômage d'après le
  service public, 100 trimestres au lieu de 108 à qui a eu deux ans de chômage ; la coordination, elle,
  les garde (`anneeRetablie`). Corrigé le même jour :
  `2026-12-27-les-fonctionnaires-malades-ou-au-chomage.md`.
