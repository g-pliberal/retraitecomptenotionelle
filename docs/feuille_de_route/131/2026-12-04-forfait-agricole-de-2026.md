# La retraite forfaitaire agricole de 2026, revalorisée comme les pensions (D. 732-62)

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Un reste de la note
`2026-12-04-forfait-agricole-a-l-avts.md`.

**Lu.** D. 732-62 depuis le 1er janvier 2026 (LEGIARTI000053352584, décret
n° 2025-1410) : le montant maximal du a du 2° du I de L. 732-24 « est fixé à
3 905,37 euros annuel au 1er janvier 2025. Il est revalorisé dans les
conditions prévues à l'article L. 161-23-1 ». Au 1er janvier 2026, 1,009
(circulaire Cnav 2025/29).

**La correction.** La ligne servie de 2026 de `msa_non_salaries` porte
`pension_forfaitaire_suit: pensions` ; `pensionDesNonSalariesAgricoles` lit
`forfaitAgricoleEntier` au lieu des prix ; au-delà de la dernière
revalorisation parue, `forfaitAgricoleEntier` prend les prix projetés, comme
le minimum garanti (`regimes.js`).

**Ce qui bouge.** Le forfait entier de 2026 : 3 940,52 €, non 3 973,72 €.
Cheffe née en juin 1961, de 1981 à 2015, partie à 65 ans : 3 283,77 € sur
140/168, non 3 311,43 €. L'exemple de la MSA (`test_simulateur.py`), parti
en 2027 : 2 075,49 € sur 88/170, non 2 092,98 €.

**Reste.** La valeur du point de R. 732-66, 4,589 € au 1er janvier 2025,
« revalorisée dans les conditions prévues à l'article L. 161-23-1 », suit
encore les prix (4,669308 € en 2026, pour 4,630301 € au texte).
`forfaitALaLiquidation` n'a pas la prolongation par les prix (relecture).
