# Étape 9, suite : chaque génération du bilan d'une vie commence à l'âge de son époque

**La demande.** Le 2 janvier 2027, le propriétaire s'étonnait que la génération
1955 rende si peu de plus que celle de 2005 par euro cotisé, et demandait si les
âges de départ du tableau étaient les bons.

**Ce qui trompait.** Les âges de départ étaient ceux du droit, mais pour un même
début, celui que le lecteur saisit. Entré à 22 ans, l'homme né en 1955 ne réunit
ses 166 trimestres qu'à 63 ans et 5 mois, quand le COR donne à sa génération un
départ à 61,9 ans en moyenne, et à celle de 2000 un départ à 64,6 ans (rapport de
juin 2026, figure 4.5). Le tableau effaçait l'essentiel de l'écart entre elles.

**La règle.** Chaque génération commence plus tôt ou plus tard que le lecteur, de
l'écart entre les âges moyens de la première année de quatre trimestres de sa
génération et de la sienne (`Contexte.debutDansLaGeneration`). Ses métiers et ses
périodes sans emploi suivent, et durent autant. Une colonne « Début » le montre.

**Ce qui est prouvé.** Ces âges moyens, pour les hommes et les femmes des
générations 1942 à 1990, une sur deux : la DREES, « Les retraités et les
retraites », édition 2026, fiche 12 (`durees_validees_actifs.csv`). La fin de
l'école obligatoire, qu'aucun début ne précède : 14 ans (loi du 9 août 1936), 16
ans pour qui a six ans à partir du 1er janvier 1959 (ordonnance n° 59-45 du 6
janvier 1959, article 1er).

**Ce qui est une convention.** L'âge des générations 1930, 1940 et 2005, que la
DREES ne mesure pas : celui de 1942 et celui de 1990. Le même écart pour tous les
métiers. Le script `cycle_de_vie.py --bilan-vie` garde à chaque cas type son
début, comme le COR.

**Ce qui bouge.** Le tableau et le graphique de la page Simuler seuls : ni une
pension, ni la carrière du lecteur. Pour l'homme non cadre au salaire moyen né en
1982 et entré à 22 ans, un euro cotisé rend, au niveau de vie de 2026 :

| Génération | Début | Départ | Avant, début à 22 ans | Maintenant |
|---|---|---|---|---|
| 1940 | 19 ans 4 mois | 60 ans | 1,67 € | 1,76 € |
| 1955 | 19 ans 1 mois | 60 ans 5 mois | 1,18 € | 1,35 € |
| 1965 | 20 ans 4 mois | 62 ans 9 mois | 1,10 € | 1,18 € |
| 2005 | 22 ans 5 mois | 64 ans 11 mois | 1,10 € | 1,10 € |

De 1955 à 2005, la baisse passe de 7 % à 19 %.

**Au passage.** Dans les chiffres dépliés des graphiques, l'unité était échappée
deux fois : les pages Simuler et Régimes affichaient « milliers d&#x27;euros ».
`gabarit.js` n'échappe plus ce que `tableau` échappe déjà, et
`test_aucune_page_n_echappe_deux_fois_un_caractere` relit chaque page.

**Ce qui reste.** Une source de l'âge de début avant la génération 1942. Le départ
du tableau reste celui d'une carrière sans interruption, et non l'âge moyen
observé.
