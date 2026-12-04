# Le forfait agricole de 1981 à 1985, entier à vingt-cinq années d'activité

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Un reste de la note
`2026-12-04-conjoint-agricole-sans-autre-pension.md`.

**Lu.** Code rural (ancien), article 1121, rédaction du 5 juillet 1980 au
8 janvier 1986 (LEGIARTI000006581008) : la retraite forfaitaire, « dont le
montant maximal, attribué pour vingt-cinq années d'activité au moins, est
égal à celui que fixe l'article 1116 » ; en deçà, « calculé
proportionnellement à cette durée ». Les membres de la famille l'ont « dans
les mêmes conditions » (1122-1, LEGIARTI000006581028). Loi n° 80-502,
article 18, VII : la proratisation vaut pour qui a cotisé avant la loi.
Décret n° 80-808, article 18 : il s'applique au 1er janvier 1981 ; ses
articles 1er à 3 de 1981 ne sont pas à l'index.

**La correction.** `regimes/msa_non_salaries.yaml` : la période de 1974 à
1985 se coupe au 1er janvier 1981 ; de 1981 à 1985,
`duree_proratisation_trimestres: 100` (au lieu de 150). Le moteur n'a pas
changé, il lit déjà ce champ pour la transition de 1986 à 1989.

**La relecture** (Fable 5.2) : la citation « dans les mêmes conditions » est
au 1122-1, non au 1122 ; le 1er janvier 1981 est une convention, la loi
étant en vigueur le 5 juillet 1980 ; aucun autre usage de la durée de
proratisation ne prend le 100 à tort.

**Ce qui bouge.** Cheffe de 1963 à 1982, partie à 65 ans en 1983 : 80/150
du forfait, 838,90 €, deviennent 80/100, 1 258,35 €. Conjointe de 1952 à
1982 sans autre pension, même départ : 1 300,29 € deviennent 1 572,93 €.
Aucun témoin de simulation ne bouge ; le coût agrégé et les pages /cout et
/avantages, si.

**Reste.** Les pensions du 5 juillet au 31 décembre 1980 (convention, au
propriétaire). Avant 1980, la règle de la loi de 1952 modifiée en 1955 n'est
pas lue ; le VII de la loi n° 80-502 laisse penser qu'il n'y avait pas de
proratisation, la loi de 1952 servant l'allocation à quinze années de chef.
Le montant entier du forfait : l'article le fixe à l'allocation de l'article
1116 (l'AVTS, 1 791,28 € en 1983 au CSV du minimum vieillesse), le modèle
prend 3 628,98 € de 2023 ramenés aux prix, 1 572,93 € en 1983.
