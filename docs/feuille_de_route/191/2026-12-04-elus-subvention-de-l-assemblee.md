# Les régimes des élus : la subvention de l'Assemblée, le double de la retenue, portée au compte des députés

**Reprise, au 4 décembre 2026.** La part que l'Assemblée verse à la caisse
des députés est portée depuis 2018 : le taux de la fiche est trois fois la
retenue, dont le député paie le tiers. La pension ne change pas ; seul le
compte notionnel reçoit davantage. Restent deux corrections des élus, une
session chacune, préparées dans les fichiers du projet
(`architecture/regimes-des-elus/`) : l'allocation viagère du CESE pour les
mandats de moins de cinq ans, réduite de moitié depuis le 16 novembre 2015
(une règle du scénario 1, sur Opus, relue sur Fable, le test y est écrit) ;
puis la vérification de la réversion et de la majoration du CESE. Détail :
cette note.

**La demande.** Le 4 décembre, le propriétaire demande d'intégrer en priorité les
régimes préparés dans les fichiers du projet. Les corrections des élus que
la règle 1 tranche s'adoptent une à une ; les sénateurs, les fonctionnaires
parlementaires, les élus locaux et les députés européens depuis 2009
attendent une caisse ou une décision.

**Fait.** Règlement de la Caisse de pensions des députés (JO du 4 janvier
2018), article 2, 4° : « la subvention inscrite dans la Dotation égale au
double des retenues ». `assemblees_parlementaires.yaml` : de 2018 à 2020,
taux de 30,93 %, 31,74 % et 32,55 %, part salariale 1/3 ; notes, `manque`,
note du statut `parlementaire` et fiche de règle récrites. Test :
`tests/test_regimes_des_elus.py`, vu rouge (10 802 € au lieu de 32 405 €).

**Limite.** Avant 2018, le montant de la subvention n'est pas lu (les fiches
de l'Assemblée de 2009 à 2014 disent « une subvention », sans montant) : la
fiche n'y porte que la retenue, approximation écrite à la fiche de règle. Les
sénateurs, assimilés aux députés, reçoivent la même part, faute d'un
règlement du Sénat publié.

**Chiffre.** Député de 2017 à 2022, né en mars 1970 : cotisation de 2021
portée au compte, 10 802 € avant, 32 405 € après ; pension du droit actuel
inchangée (12 721 € par an de la caisse).
