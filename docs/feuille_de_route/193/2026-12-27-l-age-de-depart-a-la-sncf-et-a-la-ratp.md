# L'âge de départ à la SNCF et à la RATP : les services et les enfants (action 193, 27 décembre 2026)

Suite de `2026-12-27-le-depart-des-meres-aux-ieg.md`. Le modèle ouvrait à tout agent de ces deux entreprises, dès
cinquante à cinquante-quatre ans, l'âge des conducteurs de train et des machinistes, sans lui demander d'années de
services, et ne servait aucun des départs que les enfants avancent.

**La règle des services.** L'âge le plus bas demande vingt-cinq ans au « tableau B » de la RATP, vingt-sept depuis la
réforme de 2011 ; à la SNCF, de conduire à cet âge ou depuis, ou de l'avoir fait quinze ans, puis dix-sept. Sans eux,
le droit s'ouvre à l'âge de tous les autres agents, cinquante-cinq à cinquante-neuf ans à la SNCF, soixante à
soixante-quatre à la RATP, avec leur durée et leur décote.

**Les enfants.** Dans les deux entreprises, l'agente qui a trois enfants, ou un enfant invalide à 80 %, part à tout âge
après quinze ans de services ; les trois enfants et les quinze ans doivent être là avant 2017. À la RATP, chaque enfant
né avant juillet 2008 retire en outre un an à l'âge et un an aux services ; à qui ne réunit ces conditions que depuis
2017, dix mois, puis de moins en moins, et plus rien depuis 2022.

Pension de l'entreprise en euros par an, au salaire moyen, avant la majoration pour trois enfants :

| Entreprise | Née en | Services | Enfants | Son droit s'ouvre | Départ | Avant | Après |
|---|---|---|---|---|---|---|---|
| SNCF | janvier 1970 | depuis 1995 | 3 | à 40 ans, et non 51 ans et 4 mois | 45 ans | fermé | 13 996 € |
| SNCF | janvier 1980 | depuis 2008 | 1, invalide | à 43 ans, et non 52 | 44 ans | fermé | 9 652 € |
| RATP | janvier 1965 | depuis 1988 | 2 | à 48 ans, et non 50 | 50 ans | 18 158 € | 19 610 € |
| RATP | janvier 1973 | depuis 1993 | 2 | à 51 ans et 8 mois, et non 52 ans et 3 mois | 64 ans | 49 246 € | 51 591 € |
| RATP | janvier 1970 | depuis 2002 | aucun | à 59 ans, et non 51 ans et 4 mois | 64 ans | 33 231 € | 32 648 € |
| RATP | janvier 1970 | de 2000 à 2019 | aucun | à 64 ans, et non 51 ans et 4 mois | 64 ans | 18 861 € | 15 659 € |
| SNCF | janvier 1960 | de 1999 à 2008 | aucun | à 55 ans, et non 50 | 62 ans | 7 585 € | 7 210 € |

- **La pension bouge à départ égal** : la durée exigée se lit l'année où le droit s'ouvre, et la décote se compte de
  cinq ans après. La conductrice de deux enfants née en 1973 pouvait partir en septembre 2024 : elle garde la surcote
  dès soixante-deux ans.
- **Le temps partiel** ne compte dans les années de conduite qu'à raison de sa fraction (SNCF, article 7, IV), et comme
  un temps plein à la RATP (article 19).
- **Le parent d'un enfant invalide a le minimum de pension de la SNCF** à tout âge et sans le taux plein, depuis 2017,
  s'il a vingt-cinq à vingt-sept ans de services selon l'année (article 15) : à 30 % du salaire moyen, 15 135 € par an
  au lieu de 6 259 à la conductrice née en janvier 1975, entrée à dix-neuf ans et partie à quarante-sept.
- **Les pères n'ont rien** : les décrets demandent d'avoir arrêté ou réduit son travail pour chaque enfant, que la
  saisie ne porte pas. La Cour de cassation a jugé cette condition contraire à l'égalité des hommes et des femmes, à la
  SNCF, le 19 décembre 2019 (n° 18-16.974) ; le décret et la caisse la gardent. La page de résultats le dit au père, et
  l'envoie à sa caisse.
- **L'emploi reste supposé** : le formulaire n'offre que « SNCF » et « RATP », et le calcul prend l'agent pour un
  conducteur de train ou un agent du tableau B. En 2017, moins d'un départ sur dix à la SNCF était d'un agent de
  conduite, et environ quatre sur dix à la RATP du tableau B (Cour des comptes, juillet 2019). La page le dit à qui
  cet emploi change quelque chose.
- **L'âge à attendre**, quand le départ demandé n'est pas ouvert : à qui travaille encore, la page dit aussi celui où
  continuer ouvrirait son droit plus tôt, dans tous les régimes ; à qui n'a plus besoin de travailler, le seul âge de
  sa carrière longue (`pages.js`, `attenteDuDroit`).
- **L'estimation de qui ne travaille plus au départ demandé** le remettait au travail aux départs plus tardifs, quand il
  l'avait dit au champ « Interruptions » : l'interruption court maintenant jusqu'à eux (`Saisie.partantA`). Au salaire
  moyen, le salarié né en mai 1968, entré en septembre 1990 et sans activité depuis 2028 lit 2 179 € par mois à
  soixante-sept ans, et non 2 436.

Aucune des deux caisses ne publie d'exemple chiffré : les attendus sont posés à la main sur les décrets
(`tests/test_ouverture_du_droit_sncf_ratp.py`), et les conditions recoupées au rapport de la Cour des comptes.

Le code est dans `moteur/js/droit/sncf_ratp.js` ; ce qu'il partage avec l'électricité et le gaz, dans
`regimes_speciaux.js` ; les règles, dans les fiches `age_ouverture_sncf_ratp`, `depart_anticipe_parents_sncf` et
`depart_anticipe_parents_ratp`.

**Reste** :

- demander l'emploi au formulaire : conduite ou autre à la SNCF, tableau B, tableau A ou services sédentaires à la RATP ;
- la règle de l'enfant invalide à la SNCF depuis 2025 : le modèle compte la décote par la durée sur celle de la
  génération, le texte peut se lire deux trimestres plus bas (article 35, II) ;
- la pension de réforme, que les deux décrets servent à tout âge et sans décote (SNCF, articles 2 et 13, I ; RATP,
  articles 6 et 24, I) : le modèle la sert à l'âge de l'emploi, et la minore ;
- le minimum de pension de la RATP (décret n° 2008-637, article 27) ;
- le plafond de la pension majorée pour enfants de la SNCF, de la RATP et des industries électriques et gazières ;
- la carrière longue qui ouvrait le droit avant 2025, dont le modèle ne garde pas les règles d'alors ;
- l'âge à attendre à qui dit être parti une année passée, avant que son droit ne s'ouvre : l'estimation se tait sur le
  passé, et la page ne dit que l'âge de la carrière arrêtée ce jour-là.
