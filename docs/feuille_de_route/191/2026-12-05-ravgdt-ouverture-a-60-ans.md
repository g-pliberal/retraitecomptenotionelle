# Les gérants de débits de tabac : l'âge d'ouverture à 60 ans, le régime unique à part

**La demande.** Question 93 du lot du 4 décembre, tranchée par les sources
(« Le texte ouvre l'allocation à 60 ans : correction, règle 1 »), avec l'âge
du régime unique de la proposition écrit à part. Sur Opus 5.5.

**Fait.** Les lignes de liquidation du fichier du régime depuis 2005 ouvrent à
60 ans (arrêté du 13 novembre 1963, article 11, « dès soixante ans révolus »),
le taux plein restant à 65. La fusion de la proposition prenait le plus grand
âge d'ouverture des régimes vivants, qui était celui-ci : `REGLE_FUSION_DEFAUT`
porte désormais `age_ouverture_au_moins: 65`, si bien que le régime unique
ouvre toujours à 65 ans, son origine notée `regle_de_fusion`. Test d'abord :
`test_l_allocation_s_ouvre_a_soixante_ans_depuis_2005`, vu rouge à 65, et
`test_le_pont_rend_le_regime_unique_de_la_bascule`, vu rouge à 64 ans.

**Ce qui bouge.** Aucune pension, dans aucun scénario : le modèle servait déjà
l'allocation avant 65 ans, avec la réduction de 23 à 6 %. Le témoin du droit
note la nouvelle origine de l'âge du régime unique.

**Laissé.** La question 138 (les points d'avant 2005) reste au choix du
propriétaire, comme la demande de cette étape le pose.
