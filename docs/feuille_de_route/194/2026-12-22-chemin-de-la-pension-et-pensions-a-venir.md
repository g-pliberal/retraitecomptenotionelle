# Le chemin de la pension : une pension à venir ne fait plus lire une baisse

**Le défaut.** Sur la page Simuler, « Votre pension, de votre départ à
aujourd'hui » comparait deux totaux qui ne comptaient pas les mêmes pensions :
celui du départ les prenait toutes, celui d'aujourd'hui les seules déjà
servies. Qui attendait encore une pension lisait une baisse qu'il n'avait pas
subie. Le montant du système 1, en haut de la page, n'en dépendait pas.

**La correction**, dans `moteur/js/pages.js` (`departDesPensionsServies`) : le
total du départ ne garde que les pensions servies aujourd'hui, et leur part de
la majoration pour enfants. Une phrase dit que les autres s'ajouteront à leur
date. Qui ne touche encore rien le lit, au lieu d'une baisse de 100 %.

**Ce qui bouge**, montants bruts mensuels, l'écart étant celui de la pension
servie aux prix :

| Cas | Total au départ, avant | Après | Écart, avant | Après |
|---|---|---|---|---|
| navigant né en 1965, parti à 60 ans | 17 991,55 € | 11 707,73 € | -35,5 % | -0,8 % |
| mineur né en 1968, parti à 56 ans | 2 099,78 € | 1 589,32 € | -24,0 % | +0,4 % |

**Au même tableau**, une pension commencée à une autre date que le départ
s'écrivait sous « Au départ, en euros de » l'année du départ, alors que son
montant est celui de sa date : la complémentaire du mineur parti en 2015,
commencée en 2020. Sa ligne le dit désormais.

Aucune simulation ne change ; trois pages témoins, dont une portait l'erreur
(-27,7 %, devenu +3,6 %).
