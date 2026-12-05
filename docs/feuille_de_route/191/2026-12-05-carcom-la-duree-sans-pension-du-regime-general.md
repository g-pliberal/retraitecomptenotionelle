# Depuis 2019, la durée n'exonère plus le mineur sans pension du régime général

**La demande.** Le lot du 4 décembre, Q55 (qui remplace Q9), tranché par les
sources : suivre la lettre de l'article 84, 3 de l'accord du 17 novembre 2017,
seul texte publié, et demander à la caisse les conditions de l'article 6.
Règle 1 du projet. Sur Opus 5.5, relu sur Fable 5.2 ; aucun autre chantier sur
la CARCOM ni sur les mines.

**Le texte.** Article 84, 3 : sans coefficient avant l'âge du 1° de L. 351-8
« à l'âge auquel il a obtenu la pension d'assurance vieillesse du régime
général ou du régime des assurances sociales agricoles à taux plein ».
L'article 5 de l'annexe E de 2011, qui exonérait le mineur ayant la durée,
services de la CANSSM compris, n'a pas de pendant dans l'accord de 2017.

**Fait.** `duree_subordonnee_a_la_pension` dans les versions `regime_unifie`
et `avenant_15` de la fiche `coefficients_anticipation_agirc_arrco` ;
`ouvrir.js` en tire `sansLaDuree`, que `abattementPoints` lit. Les deux
ensembles (`sansLaTable` aussi) ne visent plus que les régimes de l'accord et
la CARCOM : le RCI, qui emprunte le barème, suit son règlement.

**Ce qui bouge.** Né en janvier 1958, à la mine de vingt à quarante-cinq ans,
puis fonctionnaire de l'État, parti à soixante-deux ans en février 2020 avec
cent soixante-huit trimestres : 2 529,09 points × 1,2714 € = 3 215,49 € de
CARCOM sans coefficient, désormais × 0,78 = 2 508,08 €. Né en 1953, parti en
2015 : inchangé (annexe E, article 5). Le mineur de fond de trente ans de
services reste exonéré dès soixante ans (article 85, 1) : effet attendu nul
sur les témoins.

**La relecture.** Elle a trouvé, et la session a corrigé, chacun par son test :
le contrat de la façade d'`abattement_points` ; le RCI, le NRIC et le RCO des
artisans du mineur devenu indépendant, que la condition attrapait (le même
débordement de `sansLaTable` corrigé avec).

**Reste, déclaré à l'écart de la fiche.** L'inapte, le handicapé et la
catégorie de L. 351-8 lus au régime des salariés restent exonérés sans pension
du régime général ; l'ancien indépendant dont la pension garde le code `rsi`
est tenu pour sans pension du régime général, alors que celui-ci sert les
indépendants depuis 2020. L'annexe E d'avant 2011 : un document à trouver
(accord de 1961 à jour avant juillet 2011, ou circulaire de 2011).
