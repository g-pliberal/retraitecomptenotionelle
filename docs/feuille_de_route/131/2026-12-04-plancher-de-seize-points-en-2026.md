# Le plancher de seize points de R. 732-73, gardé aux pensions agricoles de 2026

Le 4 décembre 2026, sur Opus 5.5, relu sur Fable 5.2. Un reste de la note
`2026-12-04-annuites-agricoles-d-avant-1981.md`, que sa relecture avait noté
à la fiche `points_agricoles_au_revenu_cadastral`.

**Lu.** R. 732-66 depuis 2026 (LEGIARTI000053336689, puis
LEGIARTI000054059787, décret n° 2026-346) : la part du b du 2° de L. 732-24
lit les points « attribués à l'assuré en matière de retraite proportionnelle
en application des articles R. 732-69 à R. 732-77 [...] dans leur rédaction
antérieure au décret n° 2025-1409 ». R. 732-73 (LEGIARTI000006597482) est
dans l'intervalle : seize points au moins « pour le calcul des retraites
proportionnelles prenant effet postérieurement au 31 décembre 1993 ». La
relecture a lu en plus l'article 6 du décret n° 2025-1409
(JORFARTI000053227599) : la section 3, dans sa rédaction antérieure, continue
de s'appliquer aux pensions de 2026 et 2027, dont le calcul provisoire lit
les points de 2016 à 2025. Là où le décret veut un renvoi étroit, il l'écrit
(D. 732-76 nouveau : « R. 732-69 à R. 732-71 ») : le texte tranche.

**La correction.** `acquerir.pointsMsaRetenus` servait le plancher aux
pensions de 1994 à 2025 ; il le sert depuis 1994, sans fin. Il porte les
points de 1981 à 2015 du chef, ceux du collaborateur et de l'aide familial,
et les annuités de chef d'avant 1981 (`annuitesDuChefDAvant1981`).

**Ce qui bouge.** Chef de 1981 à 1989 à 6 000 F par an (quinze points au
barème), né le 15 janvier 1962, parti à 64 ans le 1er février 2026 : 144
points au lieu de 135, et 1 226,77 € au lieu de 1 195,07 € (+ 2,7 %). Le chef
de 1968 à 1980 parti en 2028 : la moyenne P de la majoration de R. 732-67
passe de 24 à 25 points. Le collaborateur de 2016 à 2025 parti en 2026 :
seize points par an au calcul provisoire, et non quinze.

**Les tests.** Deux nouveaux dans `test_points_agricoles_de_1981.py` (la
pension de 2026, valeur posée à la main ; le collaborateur de 2016 à 2025) ;
repris : `test_facade.py`, `test_simulateur.py` (15 → 16 en 2026),
`test_points_agricoles_d_avant_1981.py` (P = 25, renommé « pension de
2028 ») ; le cliquet des constantes datées d'`acquerir.js` (une ligne
`2026` de moins) ; le témoin des sorties refait (une entrée).

**Reste**, relevé par la relecture : la valeur du point de 2026 se revalorise
au coefficient de prix du modèle (4,669308 €), quand R. 732-66 renvoie à
L. 161-23-1 (+ 0,9 % au 1er janvier 2026, à vérifier) ; aucun exemple de la
caisse ne teste le plancher.
