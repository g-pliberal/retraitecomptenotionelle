# La valeur du point agricole de 2026, revalorisée comme les pensions (R. 732-66)

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Un reste de la note
`2026-12-04-forfait-agricole-de-2026.md`.

**Lu.** R. 732-66 depuis le 9 mai 2026 (LEGIARTI000054059787, décret
n° 2026-346 ; de même la rédaction du 1er janvier 2026) : « La valeur
annuelle du point est fixée à 4,589 euros au 1er janvier 2025. Elle est
revalorisée dans les conditions prévues à l'article L. 161-23-1 ». La
rédaction de 2017 à 2025 ne fixe pas la valeur : les périodes d'avant 2026
gardent les prix.

**La correction.** Un champ `valeur_point_suit: pensions` (schéma, chargeur,
axes, paquet), posé sur la seule ligne servie de 2026 de `msa_non_salaries` ;
`valeurPointFiche` le lit par `commeLesPensions`, tirée de
`forfaitAgricoleEntier` : les coefficients de L. 161-23-1 depuis le millésime,
puis les prix au-delà de la dernière revalorisation parue.

**Ce qui bouge.** Le point de 2026 : 4,630301 €, non 4,669308 € (− 0,8 %).
Chef de 1981 à 1989, 144 points, né en 1962, parti à 64 ans en février
2026 : 1 216,52 € par an, non 1 220,76 €. Le maximum M de R. 732-70, qui
convertit les cotisations des années depuis 2026 en points, baisse d'autant.

**Reste** (relecture) : `valeurPointFiche` ne lit que l'année, non le mois ;
sans effet tant que les revalorisations tombent au 1er janvier.
