# Action 191 : l'Agirc-Arrco se demande sans la base, dix ans avant le taux plein

*Le 2 décembre 2026. Deux écarts que le troisième lot de l'étape 7 a relevés
(`2026-12-01-etape-7-rangement-complementaires-publiques.md`).*

**L'erreur.** Le moteur n'ouvrait l'Agirc-Arrco qu'avec la base, à l'âge
légal. L'accord du 17 novembre 2017, article 84, 2 (KALIARTI000036731926),
la laisse demander « au plus tôt 10 ans avant » l'âge du 1° de L. 351-8, au
coefficient de l'âge : « moins 10 ans 0,43 », « moins 9 ans 0,5 »… ; l'accord
du 18 mars 2011 disait déjà « au plus tôt, 10 ans avant l'âge », pour les
liquidations du 1er juillet 2011 au 31 décembre 2018. Et la table des
trimestres manquants, comme l'exonération au taux plein, suit la pension de
base obtenue (article 84, 3 ; article 85, 3) : partie sans elle, la
complémentaire prend le coefficient de son âge seul. L'Ircantec le faisait
déjà (`test_ircantec.py`, `SANS_LA_BASE`).

**La correction.** La fiche `coefficients_anticipation_agirc_arrco` nomme,
depuis le 1er juillet 2011, `anticipation_maximale_annees: 10` et les régimes
qu'elle anticipe ; `ouvrir.ageAuPlusTotSansLaBase` les lit, et la
complémentaire part au départ déclaré, la base à son ouverture
(`departs.js`). Partie sans le régime général ni la MSA salariés, même avec
une autre base (la CNRACL d'une aide-soignante), elle garde le coefficient de
son âge (`Ouverture.sansLaBase`, `liquider.abattementPoints`). Le RCI, qui
emprunte le barème de l'Agirc-Arrco, n'en est pas : son règlement de 2012,
article 11, ne l'ouvre qu'à l'âge de L. 161-17-2. Le coût des avantages
garde la carrière longue quand la durée requise de sa date d'effet diffère
(`DUREE_REQUISE_EST_L_AVANTAGE`).

**Ce qui bouge.** Douze témoins sur 935 au scénario 1, médiane −1,21 %, de
−4,00 % (`liquidation_62`) à +11,06 % (`liquidation_57`). Un salarié né en
1975, parti à soixante ans en 2035 (`liquidation_60`) : son Arrco part à
soixante ans au coefficient 0,64, sa base à soixante-quatre ; sa pension
passe de 26 399 à 25 992 € par an (−1,5 %).
Né le 15 janvier 1966, parti à cinquante-sept ans en février 2023 : l'Arrco
lui est servie au coefficient 0,43, le régime général à son âge légal. Au
coût des avantages, la carrière longue passe en 2024 de 1,62 à 2,25 Md€, le
total chiffré de 99,7 à 100,3 Md€. Les tests qui disaient « la base n'est
pas ouverte » au départ déclaré le disent désormais de la base seule
(`outils_pont.base_au_depart_declare`).

**Le RCI (second écart).** L'article 12 du règlement de 2012 lève
l'abattement à l'âge légal pour qui a sa base au taux plein ; le moteur lit
l'âge du 1° de L. 351-8 et la base au taux plein, et rend les mêmes résultats
dans les cas essayés : pas d'écart de comportement. Reste non modélisé l'âge
du 1° bis et du III pour le RCI depuis 2024, non chiffré.

**Reste.** L'anticipation de l'Arrco à cinquante-cinq ans, de 1996 à juin
2011, n'est pas servie : approximation déclarée de la fiche.

**Vérifié.** Cinq cas posés à la main et deux contrôles
(`test_anticipation_agirc_arrco.py`), vus rouges ; tests rapides, de zone et
du site verts ; contrôle Z3, 0 surprise ; relecture à l'aveugle au texte sur
Opus 5.5 (Fable 5.2 hors quota), qui a trouvé trois défauts, corrigés.
