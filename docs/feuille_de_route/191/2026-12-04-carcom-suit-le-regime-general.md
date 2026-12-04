# La CARCOM suit la pension du régime général : avancée par sa carrière longue, sans table des trimestres sans elle

**La demande.** Dans la nuit du 3 au 4 décembre, deux des trois remarques
laissées par l'intégration de la CARCOM (`2026-12-03-carcom-integree.md`,
« Reste »), corrigées sous la règle 1 du projet : le texte est clair. Sur
Opus 5.5, relu deux fois sur Fable 5.2 ; aucun autre chantier sur la CARCOM ni
sur les mines.

**Les textes.** Accord Agirc-Arrco du 17 novembre 2017, article 84, 3 : la
pension sans coefficient « à l'âge auquel il a obtenu la pension d'assurance
vieillesse du régime général ou du régime des assurances sociales agricoles à
taux plein » ; article 85, 3 : la table des trimestres manquants « subordonnée
à la liquidation » de cette pension. Avant 2019, l'annexe E de 2011 à l'accord
de 1961, articles 2 bis et 4, les mêmes, « pour toute liquidation prenant
effet à compter du 1er juillet 2011 », et son article 5 : le mineur qui a la
durée, services de la CANSSM compris, sans coefficient. Dès 2004, l'accord du
13 novembre 2003 sert déjà sans abattement l'Arrco de la carrière longue.

**Fait.** Deux paramètres de la fiche `coefficients_anticipation_agirc_arrco` :
`taux_plein_anticipe_du_regime_general`, la carrière longue de 2004, le
handicap avec elle de juillet 2011 ; `table_subordonnee_a_la_pension`, de
juillet 2011. `departs.js` avance la CARCOM, et la tranche 2 qui la suit, au
départ du régime général servi avant l'âge légal, sauf demande plus tardive ;
`ouvrir.js` l'y exonère (`parLArticle84`) et ferme la table au mineur sans
pension du régime général ni agricole (`sansLaTable`, lue par
`abattementPoints`).

**Ce qui bouge.** Aucun des 966 témoins. Né en janvier 1960, à la mine de seize
à quarante ans puis salarié, parti à soixante ans par la carrière longue : sa
CARCOM part en février 2020 avec le régime général, sans coefficient, et non en
février 2022. À la mine de vingt-deux à cinquante ans puis fonctionnaire de
l'État, cent soixante trimestres, parti à soixante-deux ans en 2022 : 3 114,83
points × 1,2841 € × 0,78 = 3 119,8 € de CARCOM, et non 3 719,8 € sous la table
(0,93).

**La relecture.** La première a trouvé, et la session a corrigé, chacun par son
test : une récursion sans fin d'`ouvrir` (régime général et agricole) ; une
demande plus tardive écrasée ; la branche qui exonère, qui n'atteignait pas la
CARCOM ; la carrière longue d'avant 2011. La seconde : rien à corriger.

**Vérifié.** `tests/test_carcom.py`, dix-huit cas ; la suite rapide.

**Reste.** Depuis 2019, le mineur qui a la durée sans pension du régime
général : la lettre de l'article 84, 3 ne l'exonère plus, l'article 6 renvoie
aux « conditions déterminées avec les représentants des organismes en
cause », non lues ; le modèle garde l'article 5 de 2011 (approximation de la
fiche). L'annexe E d'avant 2011, non lue : la table reste ouverte. L'Arrco
ordinaire demandée après un régime général servi par la carrière longue est
désormais sans coefficient (article 84, 3), sans test propre ; l'inapte voit sa
CARCOM avancée à l'âge légal. Hors du diff, déjà là : l'Arrco du salarié
agricole devenu salarié, demandée après le régime général, prend 0,71 ;
l'infirmière de catégorie active partie à soixante ans, 0,64 malgré la carrière
longue. Le recruté d'après septembre 2010, troisième remarque, reste.
