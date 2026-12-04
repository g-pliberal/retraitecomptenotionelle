# Les navigants de l'aviation civile : la limite des annuités de la pension

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Quatrième règle de la
caisse des navigants que le moteur lit dans ses fiches, après la décote de
2012 (`2026-12-04-crpn-la-decote-de-2012.md`).

**Les textes, époque par époque** (fiche `crpn_pension_des_navigants`).
Avant 2012, R. 426-16-1, rédaction de 1984 : 1,85 % et 1,4 % par annuité,
« dans la limite de vingt-cinq » ; le modèle le servait déjà. Depuis 2012,
sa rédaction du décret n° 2011-1500, puis R. 6527-43 : « dans la limite d'une
durée [...] égale à la valeur "a" [...] divisée par 360 », « a » borné à
9 360 jours en 2012, 360 de plus par année d'effet, 14 400 en 2026
(R. 426-5, d) ; depuis 2027, tous les jours cotisés (R. 6527-40). Le modèle
s'arrêtait à trente à toute date.

**Ce qui est fait.** `limiteDesAnnuitesDesNavigants` (`liquider.js`) lit la
limite dans la fiche (`plafond_a_jours`, par année d'effet), pour les deux
tranches ; le taux plein de trente annuités reste le dénominateur. La limite
ne descend pas sous trente : de 2012 à 2016, rien ne bouge.

**Pourquoi pas sous trente.** La notice 3125 de la caisse écrit la pension
« Smimq × 1,85 % /12 × a × IVSC », où « a » se simplifie : toute la carrière
compte, les annuités au-delà de vingt-cinq pondérées par TV. Elle contredit
la limite littérale de R. 426-16-1 (vingt-six annuités en 2012). Les deux
lectures s'accordent à dépasser trente depuis 2017, et sur l'absence de
limite depuis 2027 ; le moteur prend la plus basse. La lecture de la caisse,
et TV, attendent le propriétaire, et le fac-similé du Journal officiel.

**Ce qui bouge.** Né le 1er février 1968, navigant de seize à cinquante-huit
ans, deux fois le salaire moyen, parti en 2026 avec quarante-deux annuités :
53 743,86 € par an au lieu de 40 307,89 € (+33 %, 160/120 au lieu de
120/120). Le même, né en 1969 et parti en 2027 : 168/120. Un témoin du
scénario 1 bouge (statut_personnel_navigant, +2 %).

**Reste.** La lecture de la caisse (« a » simplifié, TV) contre R. 426-16-1 ;
puis la liste de la reprise.
