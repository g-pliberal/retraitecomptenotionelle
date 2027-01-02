# Étape 9, suite : la génération 1915, partie avant la retraite à soixante ans, et l'âge moyen du COR

**La demande.** Le 2 janvier 2027, le propriétaire ne voyait pas, au tableau du
bilan d'une vie, le passage de la retraite à soixante ans, et demandait si les
âges du COR étaient pris en compte (rapport annuel de juin 2026, figures 2.5 et
4.5).

**Pourquoi rien ne se voyait.** L'ordonnance n° 82-270 du 26 mars 1982
s'applique aux pensions prenant effet depuis le 1er avril 1983. La première
génération du tableau, 1930, part en 1990 : elle en profite déjà.

**Ce qui change.** Le tableau s'ouvre sur la génération 1915, partie en 1980. Le
salarié part à 65 ans : 25 % du salaire de référence à 60 ans, 50 % à 65 (fiche
`decote_avant_1983`). La salariée part à 63 ans, à l'âge que la loi du 12
juillet 1977 donne en 1978 à trente-sept ans et demi d'assurance (décret n°
45-0179, article 70-2, c) ; sa complémentaire est encore réduite de 8 %. Une
phrase compare cette génération à la suivante, quand l'une et l'autre partent du
régime général, l'une avant 1983 et après 60 ans, l'autre à 60 ans. Sous chaque
âge de départ, la page donne l'âge moyen que le COR publie (figure 4.5,
`data/reference/macro/age_depart_generations.csv`), observé jusqu'à la
génération 1954, projeté jusqu'à celle de 2000 ; rien sous celles qu'il ne
publie pas.

**Deux erreurs corrigées.** *Le taux plein d'une pension ramenée au maximum.*
L'estimation comparait la pension à elle-même sans minoration, après le maximum
du régime général : à 63 ans et 9 mois, 43,75 % et 50 % donnaient le même
montant plafonné, et la pension passait pour entière. Elle se compare avant le
maximum (`sansMinoration`). *Les cotisations d'avant 1941.* Aucun compte
notionnel ne les porte, et le bilan les oubliait, quand le salaire net en est
déduit et que leurs trimestres comptent : elles sont au versé (`cotisationsVersees`).
Sur les 93 statuts, sous quatre profils, neuf générations de 1910 à 2005, l'âge
ne bouge que pour les salariés nés en 1910, 1915 et 1920.

**Une ligne retirée.** Le régime des cultes valide gratuitement les années
d'avant 1979 : au ministre né en 1915, un euro cotisé en aurait rendu quarante.
Une génération dont une année payée n'a rien cotisé n'a plus de ligne
(`bilanDeVieParGeneration`) ; le tableau des cultes commence à celle de 1965, ceux
du port de Strasbourg et des cultes d'Alsace-Moselle à celle de 1930.

**La relecture.** Un second modèle a relu le changement : rien à reprendre au
calcul ; il a trouvé la ligne des cultes, la pension « entière » de la salariée,
qui n'est que celle de base, la phrase posée à tort sur l'agent de la chambre de
commerce de Paris, et un âge moyen interpolé donné pour publié.

**L'école.** Qui est né avant 1924 pouvait travailler à 13 ans (loi du 28 mars
1882, article 4) ; la loi du 9 août 1936 a porté l'âge à 14 ans.

**Ce que montre le tableau**, pour le non-cadre au salaire moyen né en 1982 et
entré à 22 ans, au niveau de vie de 2026 :

| Génération | Départ | Moyenne du COR | Travail / retraite | Retraite nette | Pour 1 € |
|---|---|---|---|---|---|
| 1915 | 65 ans | 62,8 ans | 45,8 / 15,5 ans | 423 417 € | 2,25 € |
| 1930 | 60 ans | 61,0 ans | 40,8 / 21,0 ans | 556 708 € | 2,18 € |
| 1955 | 60 ans 5 mois | 61,9 ans | 41,4 / 23,9 ans | 591 522 € | 1,35 € |
| 1990 | 64 ans 11 mois | 64,6 ans | 42,6 / 24,4 ans | 570 826 € | 1,08 € |

La génération 1915 touche un quart de moins que la suivante, et un euro cotisé
lui rend autant, parce qu'elle a cotisé un quart de moins.

**À l'âge moyen du COR**, et non au taux plein, un euro cotisé rendrait 2,05 € à la
génération 1930, 1,67 € à celle de 1940, 1,47 € à 1948, 1,25 € à 1955, 1,15 € à
1965, 1,09 € à 1975 et 1,06 € à 1990, au lieu de 2,18, 1,76, 1,51, 1,35, 1,18,
1,09 et 1,08 €.

**Confronté au COR.** La moyenne des taux de cotisation de vingt à soixante ans,
sous le plafond, lue sur le graphique 10 du document n° 10 de la séance du 15
février 2012, vaut 16,1, 18,5 et 21,2 % pour les générations 1930, 1940 et 1950 ;
la même moyenne au dépôt, 14,6, 19,0 et 22,2 %. Au taux du COR, un euro rendrait
2,0 € à la génération 1930. Les limites le disent
(`docs/limites/5-ante-ter-net-et-brut.md`, réserve 5).

**Ce qui reste.** Le départ des cas types (`ageTauxPleinDroit`, `ouvrir.js`) lit
la durée comme si elle annulait la minoration avant le 1er avril 1983 : la grille
du coût fait partir à 60 ans, à pension réduite, le salarié au salaire moyen né
de 1905 à 1920. Une source de l'âge de début avant la génération 1942. Les
arrêtés qui partageaient la cotisation d'assurances sociales de 1936 à 1967.
