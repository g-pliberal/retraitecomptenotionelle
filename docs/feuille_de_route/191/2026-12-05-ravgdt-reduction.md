# Les gérants de débits de tabac : la réduction de soixante à soixante-cinq ans

**La demande.** Troisième pièce du branchement du RAVGDT, le 5 décembre. Sur
Opus 5.5. Seul chantier sur le régime.

**Fait.** `reductionTabac` (`moteur/js/droit/liquider.js`), sous
`abattement_points: ravgdt` (fiche `ravgdt_age_et_reduction`, qui entre au
paquet) : 23, 19, 15, 11 ou 6 % selon l'année d'âge à la date d'effet,
définitive. Le fichier du régime prend une ligne de liquidation depuis le
1er janvier 2005, taux plein à 65 ans ; l'âge d'ouverture y reste à 65 ans,
car la fusion de la proposition prend le plus grand âge d'ouverture des
régimes vivants, qui est celui-ci : à 60 ans, le régime unique passerait de
65 à 64 ans (`test_le_pont_rend_le_regime_unique_de_la_bascule`). Le modèle
sert déjà l'allocation avant 65 ans ; question posée au propriétaire. Les versions de 1991 et
de 2018 portent la table au lieu d'y renvoyer. Test d'abord, un par âge de 60
à 65 ans, vus rouges.

**Hors champ.** Les dates d'effet d'avant 2005 (la réduction vaut au texte
depuis 1987) ; la cessation des fonctions, l'inaptitude sans réduction, la
date d'effet au trimestre civil.

**Ce qui bouge.** Le cas 2 du dossier, née en janvier 1963, 21 exercices à
20 000 €, partie à 63 ans : 1 792,26 € par an au lieu de 2 013,77 €. Témoins,
scénario 1 : `statut_gerant_debit_tabac_1945` (−2,15 %), `…_1955`
(−1,90 %), `…_1965` (−1,54 %), `…_ne_le_20_septembre_1968` (−1,40 %),
`statut_gerant_debit_tabac` (−1,15 %).
