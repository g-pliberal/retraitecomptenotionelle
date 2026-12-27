# Les années au foyer vont au régime général ; le chômeur en fin de droits valide un an, ou cinq (action 193, 27 décembre 2026)

Deux défauts plus anciens, vus en corrigeant le chômage des fonctionnaires
(`2026-12-27-les-fonctionnaires-malades-ou-au-chomage.md`). Pensions en euros par an, tous régimes,
hors minimum vieillesse, à 25 000 € par année travaillée ; les mères sont nées en 1960, ont trois
enfants, dont la majoration est comprise, et partent à 67 ans :

| Carrière | Avant | Après |
|---|---|---|
| Au foyer de 1985 à 2004, puis à l'hôpital jusqu'en 2023 | 12 387 € | 17 383 € |
| Infirmière libérale depuis 1985, au foyer de 1995 à 2004 | 15 992 € | 21 008 € |
| Pasteure de 1985 à 2023, de même | 13 570 € | 14 493 € |
| Avocate depuis 1985, de même | 34 162 € | 32 982 € |
| Exploitante agricole, de même | 27 586 € | 24 512 € |
| Au privé de 1980 à 2015, trois ans de chômage indemnisé, cinq sans indemnité, départ à 64 ans | 21 963 € | 23 844 € |
| Né en 1965, au privé, deux ans de chômage indemnisé, deux sans indemnité, puis au privé, départ à 64 ans | 23 094 € | 22 319 € |

- **Le parent au foyer est affilié au régime général, quel que soit son métier** (L. 381-1 : « affilié
  obligatoirement à l'assurance vieillesse du régime général »), par la CAF ou par la MSA (R. 381-1). La
  CNAF y cotise sur le SMIC. Le modèle laissait l'année à la caisse du métier : l'avocate et l'exploitante y
  gagnaient des trimestres qu'elles n'ont pas, l'infirmière libérale n'en tirait rien.
- **Ce salaire ouvre une pension à lui seul.** Le modèle ne liquidait au régime général que si l'assuré y avait
  aussi travaillé.
- **Les trimestres pour enfants suivent** : le régime général les accorde « par priorité » à qui y a été
  affilié (R. 173-15).
- **L'exploitant parti avant 2002** compte ces années dans la durée qu'exige la pension majorée de référence,
  sans qu'elles entrent dans son montant (code rural, D. 732-109, 1° et dernier alinéa), et avec elles les
  trimestres des enfants, que le régime général porte alors : le même alinéa les excepte du plafond de quatre
  par an, il les compte donc.
- **Le chômeur dont l'indemnisation s'arrête valide un an, ou cinq** s'il a alors cinquante-cinq ans et vingt ans
  de cotisations, jusqu'à ce qu'il retravaille (R. 351-12, 4°, d ; circulaire Cnav n° 2017-1, fiche 3.3,
  point 2 ; service-public.fr, F31249). Les six trimestres de la « première période » ne vont qu'à celui qui
  n'était pas indemnisé, une fois, et plus après une fin de droits validée. Rien ne se valide à partir de
  l'âge du taux plein. Le modèle donnait les six trimestres à tous, sans les cinq ans et à tout âge, lisait
  les cinquante-cinq ans un an trop tôt, et ramenait à un an le senior qui retravaillait ensuite.
- **Une activité, même petite, arrête cette fin de droits au mois où elle s'ouvre** (« il cesse alors de
  bénéficier des trimestres assimilés »). Ouverte pendant l'indemnisation et gardée ensuite, elle ne laisse rien
  valider ; celle d'avant le chômage et le mandat d'un élu n'arrêtent rien. La circulaire ne dit pas ces trois
  cas : c'est la lecture du modèle.
- **Les années dont le relevé porte déjà les trimestres** gardent les leurs, et entrent dans la même limite que
  celles, à venir, que la personne ajoute.
- **La lettre du texte se lit aussi autrement** : la première période sans indemnité, même après l'allocation,
  vaudrait un an et demi, et les cinq ans ne viendraient qu'ensuite. L'étude d'impact de 2020 le suppose (la
  carrière heurtée du dépôt, qui passe de six trimestres à quatre pour la génération 1980). Le modèle suit la
  caisse.
- **Le code** : `moteur/js/droit/coordonner.js` (`rangerLesParentsAuFoyer`), `acquerir.js`,
  `moteur/js/carriere.js` (`limiterChomageNonIndemnise`) ; fiches `avpf` et `chomage_non_indemnise`.

**Reste** :

- l'agent public ou d'un régime spécial au foyer plus longtemps que son régime ne le compte (trois ans par
  enfant né depuis 2004), ou pour un enfant né avant : la loi le laisse au régime général, le modèle garde
  l'année à son régime ;
- les circulaires de la Cnav de 1980 (n° 39-80) et de 2011 sur le chômage non indemnisé, à lire quand sa base
  rouvrira : ce que garde le senior qui retravaille avant cinq ans ;
- vu en passant, sans effet sur un départ possible : une artisane de 1979 à 2017, au foyer de 2018 à 2021, qui
  demande à partir à soixante et un ans, avant l'ouverture de tout droit, lit 21 749 € ou 19 915 € selon le
  métier déclaré pour ses années au foyer.
