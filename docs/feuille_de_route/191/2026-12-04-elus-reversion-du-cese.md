# Les régimes des élus : la réversion de la caisse du CESE servie

**Reprise, au 4 décembre 2026.** Le conjoint survivant d'un ancien membre du
CESE reçoit désormais sa réversion. Deux points restent ouverts. Le premier
attend le propriétaire : le conjoint d'un membre mort pendant son mandat
(article 12 du règlement) n'est pas servi, car le plancher de « cinq années de
mandat » peut viser la pension du membre ou sa moitié. Le second est à mener :
avant 2014, l'allocation viagère des mandats courts n'est pas portée, et le
modèle les liquide en pension normale, majorée à tort. Il faut lire d'abord le
règlement de 1958, que le Conseil ne publie plus. Le détail est dans cette note.

**Le texte.** Règlement de la caisse au 1er janvier 2025 (empreinte déjà
relevée dans `cese_pension_des_membres`) et règlement du 16 novembre 2015,
tous deux sur le site du Conseil. Article 19 : 50 % de la pension ou de
l'allocation, hors majoration. Article 11 : 55 ans, et un mariage antérieur
d'un an à la liquidation ou, à défaut, de quatre ans au décès, levé par un
enfant. Article 18 : 10 % pour trois enfants. Article 19, depuis le
16 novembre 2015 : la moitié du SMIC mensuel brut au plus, majoration comprise.
Article 15 : partage au prorata des mariages.

**Fait.** Une fiche, `reversion_cese` (deux versions sur la date d'effet), et
sa branche, `reversionDuCese`, dans `moteur/js/droit/reversion.js`. Elle
réutilise la condition de mariage, l'âge et le partage des autres régimes. Le
membre mort en exercice est reconnu à sa cotisation au CESE l'année d'un décès
survenu avant son départ ; sa ligne reste « non portée ». Quinze cas dans
`tests/test_reversion.py`, vus rouges (`non_portee`). La relecture sur
Fable 5.2 a trouvé un défaut, corrigé avec son test : l'ancien membre mort
avant de liquider n'a que les quatre ans de mariage. Elle a aussi fait déclarer
cinq approximations. Corrigé au passage : la clé `code` de
`cese_pension_des_membres`, qui faisait échouer `tests/test_carte.py`.

**Chiffre.** Veuve de 66 ans d'un ancien membre mort le 15 novembre 2026, avec
12 000 € de pension par an : 6 000 € par an au lieu de rien, et 6 600 € avec
trois enfants. Pour une carrière entière au Conseil (né en 1955, membre de 40
à 67 ans), le portage sert 8 897 € pour 17 794 € de pension.

**Pour le propriétaire.** Article 12 : faut-il lire que la réversion vaut au
moins la pension entière de cinq années, ou la moitié de celle-ci ? La
relecture penche pour la pension entière.
