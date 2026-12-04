# Les prestations temporaires dites au simulateur : l'allocation des contrôleurs aériens et l'avantage des maîtres du privé

**La demande.** Le 4 décembre, dans la nuit des chantiers lourds acceptés
par Gilles : le moteur servait l'allocation temporaire complémentaire des
ICNA (`2026-12-04-icna-allocation-servie.md`) et l'avantage temporaire du
RETREP (`2026-12-04-retrep-au-moteur.md`), mais la page n'en disait rien.
Aucune autre session ne touchait les pages ; les deux chantiers du moteur
étaient clos.

**Fait.** `moteur/js/pages.js`, `prestationsTemporaires` : une note par
prestation temporaire du système 1, sous les montants, après la retraite
progressive, par son code. L'allocation des ICNA dit ses dates, ses périodes
de taux (150, 118 puis 64 % de l'indemnité d'un premier contrôleur) et leurs
mensualités, puis son total, en euros de chaque année ; l'avantage du RETREP,
ses dates, sa mensualité, sa minoration et son total. Toutes deux disent que
le montant du système 1 ne les compte pas. Un code inconnu reçoit une note
générique. Trois tests dans `tests/test_web.py`, vus rouges.

**Chiffre.** Né en avril 1966, ICNA de 30 à 52 ans : « du 1er mai 2018 au
1er mai 2031 », 1 778 € par mois les deux premières années, 238 560 € en
tout, où la page ne disait rien. Née en 1949, maîtresse du privé partie à
60 ans : 1 281 € par mois, minoré de 4,5 %, jusqu'au 1er mai 2013. Aucun
témoin ne bouge.

**Reste.** La place de ces prestations dans les montants perçus sur la vie.
