# Le coût réglé sur chaque année : l'essai, avant d'y toucher (action 197, 26 décembre 2026)

**Le défaut.** La page « Coût » rapporte la dépense observée, ou projetée par le COR, au rapport
de deux masses de pensions que le modèle calcule. Pour que chaque groupe de régimes y pèse son
poids, `_poids_par_groupe` (`cout.py`) règle six coefficients sur les parts que le COR donne à ces
groupes en 2025, et les garde de 1990 à 2070. Le COR publie pourtant ces parts chaque année de 2025
à 2070, et les dépenses de chaque régime depuis 2010.

**L'essai**, sans rien publier : le même réglage, refait chaque année. De 2025 à 2070, sur la part
de chaque groupe au COR (`depense_part_pib`) ; de 2010 à 2024, sur les dépenses de chaque régime
(`comptes_regimes.csv`), mises au niveau du COR en 2025 ; avant 2010, sur les parts de 2010. La
somme des poids d'une année ne bouge pas.

| | Réglé sur 2025 | Réglé chaque année depuis 2010 |
|---|---|---|
| Dépense refaite contre dépense observée, 1990 | −6,0 % | −0,3 % |
| 2000 | −2,3 % | +2,7 % |
| 2009, la pire année | −9,7 % | −5,4 % |
| 2012 | −5,0 % | −0,9 % |
| 2020 | −0,5 % | +0,6 % |
| État, contre le COR en 2070 | +20,4 % | +4,9 % |
| CNRACL, contre le COR en 2070 | +8,4 % | +4,9 % |
| Solde moyen de la proposition, 2026-2070 | +0,28 point de PIB | +0,29 |
| Son coût en 2070 | 8,04 % du PIB | 8,03 % |
| Sa dette en 2070 | −12,1 % du PIB | −13,0 % |

Le système actuel ne bouge pas : sa dépense est celle du COR, par construction.

**Ce que ça apprend.** Le réglage annuel retrouve mieux le passé et le poids futur des
fonctionnaires ; il ne change presque rien à l'avenir de la proposition. L'incertitude qui reste
aux prévisions vient des hypothèses de population, d'emploi et de salaires, non du choix de
l'année.

**Pourquoi attendre.** Deux corrections en cours, le service national des fonctionnaires et la
surcote de cinq régimes spéciaux, déplacent les mêmes résultats. Le réglage passera après elles.

**Des mesures de plus, pour la suite :** les dépenses observées de chaque système de 1990 à 2024
(`depenses_retraite_regimes.csv`, comptes de la DREES), sans doute meilleures que le COR pour le
passé ; et la pension moyenne de 21 caisses, année par année (`pensions_moyennes.csv`), qui,
multipliée par leurs retraités, dit ce que chacune verse en droit direct. Sur 2024, la grille de
carrières du modèle sert de 21 à 66 % de trop à presque chaque régime
(`tests/test_controle_drees_panorama.py`), écart que le réglage corrige en masse et non en
pension.

**Ce qui ne tient encore qu'à une année**, relevé en passant : l'ancrage de la dépense sur 2024 ; la
part de la réversion avant 2010 ; les effectifs d'avant 2004, tenus constants ; la distribution des
pensions, celle de 2020, la seule que la DREES publie.
