# Les navigants de l'aviation civile : le talon branché, les exemples de la caisse à l'oracle, les réformes déclarées

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Première règle de la
caisse des navigants que le moteur lit dans sa fiche, après l'intégration des
sept fiches (`2026-11-24-crpn-les-fiches-du-regime.md`).

**Le talon** (fiche `crpn_talon`, R. 426-16-3 puis R. 6527-47). Avec
vingt-cinq annuités cotisées ou rachetées, la pension de la caisse, ses deux
tranches réunies et avant décote, ne peut être inférieure à 2 % du plafond
annuel par annuité de 2012 à 2018, puis à 795 € par annuité revalorisés. Le
moteur (`talonDesNavigants`, `releverAuTalon` dans
`moteur/js/droit/liquider.js`) relève la première tranche de ce qui manque,
puis la décote s'applique ; les annuités sont celles d'avant la limite de la
pension, le texte du talon n'en écrivant aucune. La cascade des avantages le
retire avec les autres avantages non contributifs ; l'inventaire a sa ligne,
`talon_des_navigants`, intégrée et pas encore mesurée.

Les valeurs par jour cotisé : 0,1854 € en 2021 (SNPNC, 27 mai 2021), 0,20946 €
en 2024 (SNPNC et UNSA), 0,21184 € en 2025 (webinaire de la caisse du 21 mars
2025, page 42), 0,21364 € en 2026 (barèmes de la caisse). 2020 prend la valeur
de 2021 ; 2022 et 2023 sont estimées par progression géométrique (0,19310 et
0,20111 €), et la pension relevée ces années-là, comme au-delà de 2026, est
marquée estimée.

**Ce qui bouge.** Né le 10 février 1971, trente annuités à 0,8 fois le salaire
moyen, parti le 1er mars 2026 : 17 499,84 € par an de la caisse avant,
27 687,74 € après (+58 %). Quatre témoins de simulation montent au
scénario 1, leur pension totale : le navigant par défaut (+15,50 %), né le
20 septembre 1968 (+27,30 %), en 1965 (+30,49 %), en 1955 (+39,40 %, de
43 736,88 € à 60 967,18 €). Ils comptent plus de trente annuités, que le
talon compte toutes (43 pour celui de 1955), quand la pension, à tort,
s'arrête encore à trente : c'est la règle suivante de la liste.

**L'oracle.** La grandeur `taux_des_regimes` (le taux de la formule affichée,
décote faite) ; les deux exemples de la page « La décote » de la caisse, que le
modèle reproduisait déjà (44,4 % et 30,525 %) ; deux exemples du talon, 2025 et
2026, rouges avant la règle. `tests/test_crpn_talon.py` tient la décote après le
talon et les annuités au-delà de trente.

**Les réformes** déclarées dans `reformes.yaml` : 1984, 1995, 2005, 2018, 2021,
2023 (doublement de la majoration, 22 novembre), 2024 (appel à 111 %) et 2027
(jours cotisés), chacune rattachée aux fiches dont une version commence à sa
date ; le talon de 2018 est porté au 1er janvier 2019 (cliquet du droit daté).
Le fichier de régime ne coupe qu'en 1995 : les autres disent, dans
`non_appliquee`, que la fiche porte la version et que le moteur la branchera.

**La relecture sur Fable 5.2** a trouvé, corrigé avant l'envoi : le talon
borné à trente annuités (il lisait la durée plafonnée de la pension) ;
l'intitulé du décret n° 2021-570 et l'identifiant de la réforme de 2024 ; la
fiche, dont l'effet et les sources dataient d'avant le branchement ; les
années au-delà de 2026 non marquées estimées.
