# Les navigants de l'aviation civile : la décote de 2012 à 2021, celle du texte

Le 4 décembre 2026, sur Opus 5.5. Troisième règle de la caisse des navigants
que le moteur lit dans ses fiches, après le talon et la majoration temporaire
(`2026-12-04-crpn-la-majoration-temporaire.md`).

**La règle** (fiche `decote_crpn`, version `decote_age_et_duree` ;
R. 426-11, II, A du code de l'aviation civile, rédaction du 1er janvier 2012 ;
décret n° 2011-1500, article 26, II). Taux plein si l'affilié a l'âge OU les
annuités du 1°, ET si la somme de son âge et de ses annuités atteint celle du
2°. Sinon 5 % par année manquante : avant cinquante-cinq ans, le plus grand des
deux écarts au 1° ; à cinquante-cinq ans ou plus, l'écart à la somme, arrondi
au centième d'année inférieur. L'âge, les annuités et la somme de l'année
d'effet : cinquante ans et six mois, vingt-six et 76 en 2012, un semestre, une
demi-annuité et un demi-point de plus chaque année, jusqu'à cinquante-quatre
ans et six mois, trente et 80 en 2020 ; en 2021, ceux de R. 426-11 (cinquante-
cinq ans, trente, 80). Aucune décote à soixante ans (R. 426-12).

**Le code.** `anneesManquantesDesNavigants` et `decoteDesNavigants`
(`moteur/js/droit/liquider.js`), appelées par `trimestresDeDecote` pour les
deux tranches de la caisse, sur ses seules annuités (`numerateur`, nouvel
argument `trimestresPropres`, au contrat de la façade). `FichesDatees` porte
`decote_crpn` et ses lignes de l'article 26 par année d'effet
(`par_annee_d_effet`), comme pour la majoration.

**Ce qui bouge** (`tests/js/crpn-decote-2012.test.js`, attendus posés à la
main). Né le 1er février 1963, navigant de 28 à 53 ans, parti en février 2016
avec vingt-cinq annuités : 53 + 25 = 78, la somme de 2016, le taux plein ; le
modèle retirait 25 %. Sa pension de première tranche, relevée au talon, passe
de 14 481 € à 19 308 € par an (+33 %), et la majoration temporaire lui est
servie, 81 580 € jusqu'à l'âge légal. Né en 1961, parti à 51 ans en 2012 avec
29 annuités : décoté de 5 % à tort, il retrouve le taux plein et sa
majoration, 86 227 € de 2012 à 2023. Né en 1962, parti à 50 ans en 2012 avec
vingt annuités : 30 % (six annuités manquantes à vingt-six), non 50 %. À
cinquante-six ans en 2014 avec vingt annuités : 5 % (76 pour 77), non 20 %.
Né en 1969, parti à 52 ans en 2021 avec vingt-huit annuités : 15 % (trois ans
d'âge manquants), non 10 %. Un servi figé bouge (le navigant né en 1964 parti
à cinquante ans en 2014, vingt-huit annuités : le taux plein, +2 999 € par an).

**Restent.** Les écarts comptés en années, non en jours divisés par 360 ; la
borne de quarante trimestres, que le texte n'écrit pas, tant que l'ouverture
n'oppose pas ses annuités ; depuis 2022, la décote compte encore les annuités
tous régimes et non celles de la caisse. Étape suivante : la borne des trente
annuités de la pension.
