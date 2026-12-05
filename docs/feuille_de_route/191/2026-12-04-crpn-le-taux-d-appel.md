# Les navigants de l'aviation civile : la cotisation appelée exercice par exercice

Le 4 décembre 2026, sur Opus 5.5. Sixième règle de la caisse des navigants
que le modèle suit, après l'ouverture du droit
(`2026-12-04-crpn-l-ouverture-du-droit.md`).

**Le texte** (fiche `crpn_cotisation`). R. 426-6 et R. 426-7 du code de
l'aviation civile, rédaction de 2012, puis D. 6527-12 et D. 6527-13 du code
des transports : 7,668 % pour l'affilié, 13,632 % pour l'employeur.
R. 426-8 les appelle à 101 % en 2012, un point de plus par exercice jusqu'à
105 % en 2016, puis selon le fonds sans dépasser 110 % ; « 110 % en 2023
contre 109,5 % en 2022 » (rapport de gestion de l'exercice 2023) ; 111 % à
compter de 2024 (rédaction du décret n° 2021-570, puis D. 6527-15). Chaque
part appelée est arrondie au centième (R. 426-8 ; la caisse le fait encore
en 2026). La fiche de régime portait 21,832 % de 2012 à 2015 et 22,365 % de
2016 à 2025.

**Ce qui est fait.** `crpnpac.yaml` et `crpnpac_tranche_2.yaml` portent une
période par exercice de 2012 à 2015, puis 2022 et 2023, et 2024 : 21,51 %,
21,72 %, 21,94 %, 22,15 %, 22,36 % de 2016 à 2021 (105 %), 23,33 %, 23,43 %,
23,64 % ; la part salariale est celle des deux parts arrondies.
`tests/test_crpn_taux_d_appel.py` tient chaque exercice de 2012 à 2027.

**Ce qui bouge.** Un navigant payé 60 000 € en 2024 cotisait 13 419 € au
modèle, 14 184 € au texte (+765 €, +5,7 %) ; en 2022, 13 998 € au lieu de
13 419 €. Le scénario 1 ne bouge pas : la cotisation n'alimente que les
comptes. Quatre témoins de simulation, les navigants, bougent aux scénarios
2, 4 et 6, de +0,30 % à +0,35 % ; né en 1965, scénario 2 : 24 636,69 € par
an au lieu de 24 550,73 €.

**Reste.** Les taux d'appel de 2017 à 2021, que le conseil a fixés entre
105 % et 110 % et que rien de ce qui a été lu ne publie ; une hausse d'un
point au plus par an et les 109,5 % de 2022 en demandent au moins 108,5 %
en 2021, et 105,5 % dès 2018 : la fiche les garde à 105 %, en attendant
les rapports de gestion de 2016 à 2022 ; l'appel d'avant 2012, qui suit la valeur N du fonds.

**Le 5 décembre 2026, les minimums de 2018 à 2021** (lot du 4 décembre,
question 46, tranchée par les sources). R. 426-8 ne relève le taux que d'un
demi-point, plus un demi-point au choix du conseil, d'une année sur l'autre,
et ne le baisse pas : les 109,5 % de 2022 supposent au moins 105,5 % en 2018,
106,5 % en 2019, 107,5 % en 2020 et 108,5 % en 2021, soit 22,47 %, 22,69 %,
22,89 % et 23,11 %, que les fiches de régime portent, déclarés approchés. À
60 000 € en 2021 : 13 866 € de cotisation au lieu de 13 416 €. Les taux réels
sont demandés à la caisse par lettre.
