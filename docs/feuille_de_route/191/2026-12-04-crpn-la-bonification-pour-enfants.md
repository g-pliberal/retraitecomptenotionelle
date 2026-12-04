# Les navigants de l'aviation civile : la bonification pour trois enfants

Le 4 décembre 2026, sur Opus 5.5. Septième règle de la caisse des navigants
que le modèle suit, après le taux d'appel (`2026-12-04-crpn-le-taux-d-appel.md`).

**Le texte** (fiche `crpn_bonification_enfants`). R. 426-16-1 du code de
l'aviation civile, rédaction de 1984 : pour trois enfants, la part de la
pension de la première tranche majorée de 2,5 %. Depuis 2005 : la pension
majorée de 0,12 % du plafond mensuel par annuité validée, vingt-cinq au plus ;
depuis 2013, les enfants élevés neuf ans comptent ; depuis le 1er novembre
2023 (R. 6527-45), les annuités « à titre onéreux » et le plafond de la date
d'effet. Barèmes 2026 de la caisse : 120,15 € par mois pour 9 000 jours,
soit 4 005 € × 0,12 % × 25, vérifié.

**Ce qui est fait.** `bonificationDesNavigants` et `bonifierPourEnfants`
(`moteur/js/droit/liquider.js`) majorent la pension de la première tranche,
après le talon, pour le nombre d'enfants de la carrière : depuis 2005, les
annuités cotisées ou rachetées, la décote faite, comme la notice 3125 de la
caisse (« - décote éventuelle ») ; de 1984 à 2004, 2,5 % de la pension servie.
Retirée quand les avantages non contributifs sont neutralisés ; à
l'inventaire, la fiche rejoint la ligne `majoration_enfants`, que les comptes
publiés chiffrent. `tests/js/crpn-bonification-enfants.test.js` tient treize
cas posés à la main, la décote et le talon compris.

**Ce qui bouge.** Né le 10 février 1971, trente annuités à 0,8 fois le
salaire moyen, trois enfants, parti le 1er mars 2026 : 29 129,54 € par an de
la caisse au lieu de 27 687,74 € (+1 441,80 €). Né en 1950, parti à cinquante
ans en 2000 : 9 991,97 € au lieu de 9 748,27 € (+2,5 %). Aucun témoin de
simulation ne bouge : aucun navigant témoin n'a trois enfants. La page des
caisses perd la bonification de ce qui manque.

**La relecture sur Fable 5.2** a trouvé, corrigé avant l'envoi : l'article
cité, R. 426-16-1 avant le 1er novembre 2023 ; les approximations, que la
fiche approchée doit dire ; un test de la décote, qui jouait à facteur un.
Elle a relevé ce qui reste : dans la décomposition contributive, la
bonification, comme le talon, compte contributive, ou à la majoration de durée
quand une mère la porte ; la réversion de la bonification (`a_relire`).

**Reste.** Le plafond « en vigueur » de 2005 au 31 octobre 2023, qui fait
suivre au plafond la bonification servie, quand le modèle la revalorise
comme la pension ; l'enfant élevé, que le modèle ne distingue pas de l'enfant
eu avant 2013 ; la part de 1984, avant ou après la limite de vingt-cinq
annuités (`a_relire`). La règle suivante : la limite de la première tranche.
