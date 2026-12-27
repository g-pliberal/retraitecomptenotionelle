# L'âge de départ des électriciens et gaziers suit leurs services actifs (action 193, 26 décembre 2026)

Suite de `2026-12-26-les-services-actifs-des-electriciens.md`. Le modèle ouvrait la pension de tout
agent des industries électriques et gazières (IEG) à l'âge de qui a dix-sept ans de services actifs,
avec sa durée requise et l'âge où sa décote s'annule. L'agent de bureau part plus tard, de cinq ans
au plus. Agent né en janvier 1965, embauché en janvier 1987, pension du régime en euros par an :

| Services actifs déclarés | Droit ouvert, avant | Droit ouvert, après | Départ à 62 ans et 9 mois, avant | Après |
|---|---|---|---|---|
| aucun | 56 ans et 4 mois | 62 ans et 9 mois | 37 988 € | 34 256 € |
| 9 années | 56 ans et 4 mois | 59 ans | 39 153 € | 39 153 € |
| 17 années, ou rien de dit | 56 ans et 4 mois | 56 ans et 4 mois | 39 153 € | 39 153 € |

- **La règle** (annexe 3 du statut, articles 16 et 45) : l'âge des services sédentaires, soixante ans
  puis jusqu'à soixante-quatre pour 1970, s'abaisse d'un an pour trois années de services actifs,
  insalubres ou militaires, de cinq pour quinze, ou pour dix d'insalubres ; ces durées montent à cinq
  et dix-sept ans de 2017 à 2022. L'âge abaissé de n années est celui des sédentaires nés n années
  plus tôt, moins n ans : les tables du texte ne disent rien d'autre, et la fiche
  `age_ouverture_ieg_actifs` n'en porte qu'une.
- **Il faut aussi quinze ans de services**, dix-sept depuis 2022, congés et service national compris
  (circulaire de la caisse n° 2025/02). L'agent entré à quarante-cinq ans en 2010, qui ne dit rien de
  ses services, ouvre son droit fin 2026, à soixante et un ans et onze mois, et non à cinquante-six
  ans et quatre mois.
- **La durée requise et la décote suivent l'abaissement** : depuis 2025, la table de l'abaissement
  (Monsieur C, huit ans de services actifs, 171 trimestres) ; avant, la durée des soixante ans de
  l'agent de bureau, 164 trimestres et non 158 à celui de mai 1957.
- **Avant juillet 2008**, l'échelle est la même (Conseil d'orientation des retraites, 11 février 2009,
  documents 7 et 12), mais l'année d'appel ne compte pas parmi les quinze ans, « civils » selon la
  circulaire de 1952 ; l'agent qui n'a ni quinze ans actifs ni dix d'insalubres n'est mis à la retraite
  d'office qu'à soixante ans.
- **L'âge ne dépend pas de la date demandée** : le droit s'ouvre sous la première rédaction qui le
  donne pendant qu'elle est en vigueur. Celui que la réforme de 2008 ouvre ne remonte pas avant le 1er
  juillet 2008, et l'agent de bureau né en 1965 qui demande sa pension en 2024 lit soixante-deux ans et
  neuf mois, non soixante-deux.
- **La surcote part de l'âge des sédentaires quand le droit s'ouvre** : soixante-deux ans à qui l'a
  ouvert avant 2025, et non l'âge de sa génération (circulaire n° 2024-04, § 2). L'agent actif né en
  janvier 1967, entré à dix-huit ans et parti à soixante-quatre, a huit trimestres de surcote au lieu
  de trois, 47 123 € par an au lieu de 44 445 €.
- **Ni l'agent invalide ni l'agent handicapé n'ont de décote** (article 10, I, a ; circulaire n°
  2024/15, § 2 ; fiche `exemptions_de_decote_ieg`) : l'agent de bureau né en janvier 1960, embauché à
  vingt-quatre ans et parti à soixante-deux, en aurait subi quatorze trimestres, 25 737 € par an au
  lieu de 31 197 €. L'invalide est celui dont la pension d'invalidité commence pendant qu'il est aux
  IEG, ou dans l'année qui suit son départ (circulaire n° 2024/05, § 1) : passé au privé, il garde sa
  décote. La CRPCEN, l'Opéra et la Comédie-Française écrivent la même exemption, que le modèle ne sert
  pas encore.
- **L'agent invalide garde le classement de son dernier emploi**, pour l'âge et non pour la
  bonification (article 37 ; circulaire n° 2024/05, § 5.1) : l'agent actif né en 1965, entré en 1990
  et invalide en 2000, ouvre son droit à cinquante-six ans et quatre mois. Depuis 2025, tout invalide
  l'ouvre à soixante-deux ans au plus tard (article 16, I, 7° bis), sous la durée requise des services
  sédentaires, faute de texte qui en donne une autre.
- **Dix exemples de la caisse** sont rejoués à `tests/temoins/exemples_officiels.yaml`, dont six
  agents de bureau, avec leurs dates, leurs durées et leurs taux.
- **Le formulaire et la page** : la réponse change l'âge ; à l'agent de bureau qui demande trop tôt,
  la page dit l'âge à attendre ; au parent que cela touche, que le calcul ne sert pas son départ
  anticipé.
- **Le code** : `moteur/js/droit/ieg.js` ; les services se datent dans la carrière, les années
  déclarées étant prises pour les premières de l'emploi.

**Reste** : le départ anticipé des parents d'enfants nés avant juillet 2008 (articles 16, 3° et 4°,
puis 45, VI et VII), encore ouvert aux nés jusqu'en 1963 avec un enfant, 1966 avec deux, et sans âge
avec trois enfants et quinze ans de services avant 2017 ; il se cumule avec l'abaissement des services
actifs, et règle aussi la durée, la décote et l'âge de la surcote. Ni la SNCF ni la RATP ne l'ont non
plus au modèle. De même le départ pour carrière longue ouvert avant 2025, qui garde les règles d'avant
la réforme (article 45, I ter) : l'agent de bureau né en janvier 1964, entré à dix-sept ans et parti à
soixante-trois, touche 39 858 € par an au modèle, et 40 830 € selon le texte. Puis la durée minimale de la pension elle-même, à la SNCF, à la RATP et aux IEG (note précédente). Avec
elle, l'année d'entrée d'un relevé : deux trimestres y font six mois aux IEG (`ieg.auReleve`), mais
douze encore aux autres régimes, où `Carriere.tranchesDeLaLigne` lit la part de l'année et non les
trimestres ; la corriger là touche aussi la limite d'âge (`suiviALaLimite`), qui prend tout relevé
pour des années pleines. Avec elle aussi, les quinze ans que demandait l'âge de soixante ans d'avant
juillet 2008 : le modèle ouvre dès cet âge le droit de l'agent né de décembre 1947 à juin 1948 qui ne
les avait pas. Enfin, la surcote des parents, 5 % au plus depuis 2025 (article 10, IV), que la SNCF,
la RATP, la CRPCEN et la Banque de France écrivent aussi, et que le modèle ne sert à aucun des cinq.
