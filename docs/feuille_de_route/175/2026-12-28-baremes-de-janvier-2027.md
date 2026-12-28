# Les barèmes déjà publiés pour le 1er janvier 2027, et le SMIC du 1er décembre 2026

Le dépôt s'arrêtait au SMIC du 1er juin 2026, 12,31 € de l'heure, et prolongeait 2027
par la croissance des salaires. Les valeurs publiées au 28 décembre 2026 y sont entrées,
chacune lue au Journal officiel ou dans la circulaire de la Cnav qui l'applique.

| Grandeur | Valeur | Source |
|---|---|---|
| SMIC horaire, 1er décembre 2026 et 1er janvier 2027 | 12,51 € | décret n° 2026-1082, article 1er ; circulaire 2026/43 |
| SMIC horaire de Mayotte, 1er janvier 2027 | 10,03 € | décret n° 2026-1196, article 1er ; circulaire 2026/42 |
| Plafond de la sécurité sociale, 2027 | 48 900 € par an | arrêté du 18 novembre 2026, article 1er |
| Plafond de Mayotte, 2027 | 38 748 € par an | circulaire 2026/41 |
| Limite forfaitaire de cumul de la réversion, 2027 | 17 848,50 € par an | circulaire 2026/40 |
| Assiette du parent au foyer, 2027 | 2 080,39 € par mois | circulaire 2026/43 |
| Assiette volontaire du parent chargé de famille, 2027 | 6 343 € par trimestre | circulaire 2026/43 |
| Minimum contributif de Mayotte, simple et majoré, 2027 | 9 445,78 € et 11 289,78 € | circulaire 2026/42 |

**Un défaut corrigé avec elles.** Le SMIC d'une année entière et celui du 1er juillet ne
lisaient que le dernier relèvement de la dernière année du barème : à deux relèvements
en 2026, celui de juin disparaissait, et tous deux dès que 2027 entrait. Les deux moteurs
lisent chaque relèvement à son mois.

**Et une limite qui suivait le mauvais indice.** Après la dernière année parue, la limite
forfaitaire de cumul des réversions d'avant juillet 2004 suivait les pensions ; elle est de
73 % de leur maximum (D. 355-1), donc de 36,5 % du plafond, et le suit désormais.

**Une fausse révision évitée.** Une réversion à venir est aux montants de 2026 ; sa révision
prenait le SMIC de 2027 dès sa parution, et montait de 48 € par mois à revenus constants.
Elle garde le plafond de l'année des montants (`anneeDuPlafond`, `reversion.js`).

**Ce qui bouge.** 275 cas témoins du droit actuel sur 1 064, de −0,49 % à +2,43 % : le
plafond de 2027 est de 0,7 % sous ce que le modèle estimait (49 237 €), celui de Mayotte
au-dessus. Le salarié de Mayotte des témoins gagne 2,43 %.

**Ce qui n'est pas publié**, et qu'aucune valeur supposée ne remplace : le coefficient de
revalorisation des pensions au 1er janvier 2027, et ce qui en dépend — minimum de la
réversion, plafond de sa majoration, majoration pour enfant, ASPA, AVTS, coefficients des
salaires portés au compte. Le barème de la Cnav s'arrête au 1er janvier 2026, et la loi de
financement pour 2027 n'est pas au Journal officiel.

Tests : `tests/test_cnav_baremes.py`, `tests/test_salaire_annuel_moyen.py`,
`tests/test_cultes_smic_du_mois.py`, `tests/test_reversion.py`,
`tests/test_sections_sante.py`, `tests/js/moteur.test.js`.
