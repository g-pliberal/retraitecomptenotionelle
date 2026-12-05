# Les cent points du trimestre d'un accouchement, au régime de base des libéraux

**La demande.** Intégrer la ligne 1 de la préparation du 24 novembre 2026
(dossier de la base des libéraux, fac-similés et index du projet) : L. 643-1,
troisième alinéa, et D. 643-1. Absente de `main` au 4 décembre. Sur Opus 5.5,
relue sur Fable 5.2 ; seul chantier sur la CNAVPL.

**Le texte.** Cent points par trimestre civil où survient un accouchement, au
cours d'une année civile d'affiliation, depuis le 1er janvier 2004 ; depuis le
décret n° 2012-138 (1er mars 2012), sans porter les points de l'année au-delà
de 550, puis de 582 pour les années courant depuis 2025 (décret n° 2024-688).

**Fait.** Fiche `cnavpl_points_d_accouchement`, quatre versions sur la date
d'effet, lue par `FichesDatees` ; `pointsDAccouchement` (`acquerir.js`)
crédite la CNAVPL l'année de l'accouchement, au moindre de cent points par
trimestre et du plafond moins les points de la cotisation. Test :
`tests/test_cnavpl_points_d_accouchement.py`, cas A à E posés à la main.
Exemple : une libérale à un demi-plafond en 2016, l'année de sa naissance,
passe de 265 à 365 points, 65,99 € par an à la valeur du point de 2026 ; au
plafond, de 530 à 550. Un seul témoin bouge (un cumul tiré au hasard).

**Lecture retenue, à confirmer** (`a_relire` de la fiche) : le plafond de 2012
suit la date d'effet de la pension, non la date de l'accouchement. L'écart ne
touche que la mère au-delà de 85 % du plafond l'année d'une naissance d'avant
mars 2012 : à deux plafonds en 2010, 72,3 points au lieu de 100.

**Relecture Fable.** Conforme au texte ; trois remarques reprises : la date
du 1er mars 2012 dite comme une lecture, l'écrasement des naissances
présumées dans un trimestre et les points non arrondis à la décimale, notés
aux approximations.

**Reste.** La ligne 2 (le taux plein de l'inapte libéral), puis les textes
des renvois de `cnavpl.yaml` ; le droit d'option attend.
