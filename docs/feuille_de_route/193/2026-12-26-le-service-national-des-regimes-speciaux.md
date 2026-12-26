# Le service national dans les autres régimes spéciaux (action 193, 26 décembre 2026)

Suite de `2026-12-26-le-service-national.md`. « En cas d'affiliation ultérieure à un régime
spécial, dès lors qu'une pension peut être liquidée au titre dudit régime, c'est à ce dernier
qu'il incombe » de compter l'année d'appel (lettre ministérielle du 3 mai 2002) ; le modèle la
laissait au régime général. Hommes nés en 1962, partis à 64 ans, toutes pensions, en euros par
an :

| Carrière | Avant | Après |
|---|---|---|
| Salarié en 1982, appelé en 1984, à la SNCF de 1990 à 2025 | 39 576 € | 40 274 € |
| Le même, clerc de notaire | 36 549 € | 37 163 € |
| Le même, agent des industries électriques et gazières | 40 211 € | 40 927 € |
| Le même, mineur de 2000 à 2025 | 29 182 € | 29 387 € |
| Mineur de 2000 à 2025, sans appel, malade en 2005 | 28 667 € | 29 239 € |
| Appelé en 1983, à la Comédie-Française de 1984 à 1997, puis salarié | 32 341 € | 32 514 € |

- **Onze régimes prennent l'année**, chacun à ses conditions et depuis sa date (fiche
  `service_national_regimes_speciaux`) : IEG, mines, SEITA, marins, Opéra,
  Comédie-Française, personnel de la CANSSM, clercs, SNCF, RATP, Banque de France. Les chemins
  de fer secondaires ne prennent que celle de l'agent déjà au réseau.
- **Un seul la compte** : l'État ou la CNRACL d'abord, puis le régime où l'agent servait à
  l'appel, puis le premier d'après. Elle reste au régime général quand la pension spéciale
  est déjà au maximum.
- **Elle n'ouvre le droit que là où le règlement le dit** : ni à la SNCF, ni à la RATP, ni à la
  SEITA ; à l'Opéra, au seul agent parti avant juillet 2008.
- **Les mines** perdaient aussi les années de maladie, d'accident, d'invalidité et de chômage :
  elles comptent pour le montant, et pour les trente ans qui ouvrent la pension à cinquante ans
  (fiche `periodes_assimilees_mines` ; l'article 166 d'origine est lu au Journal officiel du
  3 décembre 1946).
- **La limite d'âge des IEG** d'avant le 28 novembre 2007 compte l'appel dans ses vingt-cinq
  ans de services.

Trois relectures par un second modèle ont signalé vingt écarts, dix-neuf confirmés dans les
textes et corrigés. Sur sept mille carrières tirées au hasard, aucun régime spécial ne perd
d'année ni n'en compte une deux fois. Aucun témoin ne bouge. Tests :
`tests/test_service_national_regimes_speciaux.py`.

**Reste** :

- relire à la Cnav la fiche 3.16 de la circulaire 2017-1 et la lettre du 16 mars 2004, dont le
  site était encore en maintenance ;
- lire les règlements de la SNCF et de la RATP d'avant 2008, de la Banque de France d'avant
  2007, et du port de Strasbourg ;
- l'année d'appel de l'artisan et du commerçant d'avant 1973, dont la pension se compte en
  points : le modèle ne la compte nulle part ;
- l'année où la limite d'âge arrête un agent garde ses quatre trimestres, quel que soit le
  mois : vu en passant, d'avant ce changement.
