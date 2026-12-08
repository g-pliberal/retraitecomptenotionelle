# Une fiche pour chaque régime : les dix-neuf derniers

*Action 193, 8 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « Pourquoi 71 régimes sans fiche ?
J'aimerais que tous les régimes soient traités de la même façon. Il faudrait
connaître le ratio cotisants/retraités. » Suite de
`2026-12-08-une-fiche-par-regime-prive.md`.

**Ce qui est fait.**
- Le personnel statutaire de la CANSSM entre dans `PROPRES`, de 2018 à 2021,
  source `cdc_rapports_statutaires_canssm` : les rapports d'activité de la
  Caisse des dépôts sur le fonds (« 72 actifs cotisaient au 31 décembre
  2021 », « 568 pensions étaient mises en paiement »). Code `CDC`.
- Les parlementaires entrent dans `PROPRES`, 2025 seul, sans cotisants,
  source `comptes_assemblees_2025` : 1 926 pensionnés de la Caisse des
  députés (rapport de la commission des comptes de l'Assemblée, exercice
  2025, p. 17) et 746 sénateurs pensionnés (Sénat, rapport r25-628). Code
  `ASSEMBLEES`. Le rapport de l'Assemblée sur 2024 ne donne pas le nombre.
- Dix-sept fiches sans effectif publié à part (`SANS_CHIFFRES`) : treize
  spéciaux (CRPN tranche 2, RAEP, ports de Strasbourg et autonomes, chemins
  de fer secondaires, ORTF, CRCGMF, SUDAC, CESE, élus locaux d'avant 1992,
  élus du Pacifique, Union française, sapeurs-pompiers volontaires) et quatre
  de non-salariés (micro-entrepreneurs, points d'avant 1973 des artisans et
  des commerçants, entrepreneurs du bâtiment).
- Rangs 376, 377, 480 à 492 (« Régimes spéciaux »), 500 à 503
  (« Indépendants et libéraux »).
- La liste repliée « Les N autres, sans fiche » disparaît quand elle est
  vide, et le chapeau dit « Tous ont leur fiche ». Test d'ordre des fiches :
  des chiffres dans l'adresse (`cancava_avant_1973`).
- Budget de lecture de `/caisses` relevé de 650 à 880 (873 lus), expliqué
  dans `tests/test_web.py`. Gilles tranche le même jour : « Pas trop de
  problème avec les mots. [...] on garde le contenu. » Pas de repli par famille.

**Exemple chiffré.** Personnel de la CANSSM, fin 2021 : 72 cotisants pour
568 pensions, un pour 7,9 ; 106 pour 588 fin 2018. Parlementaires, fin
2025 : 2 672 pensionnés pour 925 sièges ; les cotisations des députés
(5,95 M€) et de l'Assemblée (11,69 M€) couvrent 23 % des 76,83 M€ de
pensions, une subvention de 59,17 M€ le reste.

**Trouvé à côté, sans en faire une série.**
- Micro-entrepreneurs : 2,914 millions administrativement actifs fin 2024
  (Urssaf) ; leurs retraités sont ceux du régime général ou de la CNAVPL.
- Sapeurs-pompiers volontaires : participation de l'État de 17,65 M€ pour
  2024 (arrêté du 23 juillet 2024).
- Caisse de retraites du personnel de l'Assemblée : 1 445 matricules fin
  2025 (1 145 fonctionnaires, 300 ayants droit), hors fiche.

**Cherché sans résultat.** Les pensionnés et cotisants du RAEP, du CESE, de
la PFR (APFR), du port de Strasbourg (seul un ordre de grandeur des débats de
2020, non lu dans le texte), de l'ORTF et des chemins de fer secondaires au
PAP ; l'étude d'impact du projet de loi n° 2623 (janvier 2020), dont le
tableau des régimes pourrait en donner plusieurs, n'a pu être téléchargée
entière depuis le conteneur (transfert coupé à 3 Mo sur 14,5).
