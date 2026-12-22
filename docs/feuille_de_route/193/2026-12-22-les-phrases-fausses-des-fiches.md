# Les phrases fausses des fiches, corrigées contre leur source

L'évaluation du dossier de GPT (lot 2, accord de Gilles du 22 décembre 2026)
relevait sur la page « Les caisses » des phrases fausses, vieillies ou mal
affichées. Chacune a été relue dans sa source avant d'être récrite. Aucune
simulation de contrôle ne bouge : les fiches se trompaient, pas le calcul.

**Les réserves.** « Aucune réserve » s'écrivait par défaut dès que le dépôt
n'avait pas de chiffre. La phrase ne se dit plus que d'un montant publié à
zéro, celui de la CNRACL. La RAFP a ses 53,6 milliards d'euros (ERAFP, rapport
2025, p. 4), dans un groupe à part de `reserves_regimes.csv`, hors du total du
COR.

**Qui l'on compte.** Une table de `pages.js` (`MOTS_DES_EFFECTIFS`) nomme ce
que chaque source compte : bénéficiaires quand les réversions sont dedans,
pensionnés, pensions, emplois déclarés. Les conjoints survivants de l'ASV des
médecins sont à part (colonne `reversions`), et 2025 s'ajoute. Les effectifs
des dix sections de libéraux se disent « au régime de base ». La RAFP n'a plus
de rapport (`sans_rapport`) : le COR y divise des agents par des rentes et des
capitaux. Les fonctionnaires de l'État passent de 2 029 511 à 2 005 100
retraités : l'ensemble du COR, sans double compte, au lieu de la somme des
civils et des militaires.

**L'argent.** Le billet « sur 100 € » porte son année, 2023, et dit quand ses
parts ne font pas cent. SNCF, RATP, mines et ex-SEITA disent que la Cnav les
équilibre depuis 2025, et que l'État la rembourse (Commission des comptes,
octobre 2026, p. 226 et 227). Les régies d'outre-mer gardent 1 million d'euros
de l'État dans ces mêmes comptes, malgré L. 134-3.

**Les règles.** Cipav, vétérinaires, auxiliaires médicaux, RAAP au taux
aménagé, Agirc-Arrco, Mayotte (3 579), Haut-Rhin, les 24 ou 23 années des
parents, et la pension des exploitants depuis 2026. À Wallis-et-Futuna et en
Polynésie, la fiche dit que le simulateur prend dix années par approximation.

**L'enquête de la DREES.** `drees_eacr.py` lit la campagne que la DREES marque
elle-même (`PlusRécent`), non l'année écrite dans le libellé de la source.
Une seule valeur change : le FSPOEIE de 2019, de 66 616 à 66 573.

**Laissé aux lots suivants** : les rapports observés en tête de fiche (clercs,
libéraux, avocats, cultes) et la courbe des clercs, qui monte en 2024 alors que
le régime est fermé ; le titre « 89 régimes » ; les buralistes.

Tests : `tests/test_phrases_des_fiches.py`, `tests/test_cadrage_drees.py`.
