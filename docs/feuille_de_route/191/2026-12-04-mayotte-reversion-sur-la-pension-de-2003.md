# Mayotte : la réversion lit la pension liquidée à nouveau en 2003

**La demande.** Suite des pensions servies : règle 1, sans décision du
propriétaire. Sur Opus 5.5 ; aucun autre chantier sur Mayotte.

**Le texte.** Décret n° 2003-589, article 17 (LEGIARTI000006781037) : « 54 %
de la pension principale dont bénéficiait ou eût bénéficié l'assuré décédé ».
Pour un décès à compter de 2003, c'est la pension liquidée à nouveau
(ordonnance n° 2002-411, article 21).

**Fait.** `_pensionsAuDeces` (`moteur/js/echeancier.js`) : la base de la
réversion compte `a_nouveau`. Avant 2003, rien ne change.

**Ce qui bouge.** Né en 1940, parti en 2000, mort en octobre 2008 : base de
1 793,49 € avant, 3 731,95 € après. La réversion de Mayotte n'ayant aucune
fiche, la ligne reste `non_portee`, sans montant : aucun témoin ne bouge.

**La relecture** (Fable 5.2) : rien de grave ; la prose et la docstring
citent le texte lu. Latent : avec un conjoint à charge, la majoration serait
ôtée deux fois, mais elle ne va qu'au régime général.

**Vérifié.** `tests/test_mayotte.py` (132), la réversion (480), la suite
rapide : les 15 rouges de `main`, rien de plus.

**Reste.** Porter la réversion de Mayotte elle-même (voir le journal de
veille du jour) : un chantier de plusieurs étapes.
