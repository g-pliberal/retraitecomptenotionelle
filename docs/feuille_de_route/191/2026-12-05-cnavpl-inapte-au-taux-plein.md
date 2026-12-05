# L'inapte libéral au taux plein, au régime de base des libéraux

**La demande.** La ligne 2 de la préparation du 24 novembre 2026 (dossier de
la base des libéraux) : la CNAVPL n'était pas dans la fiche
`inaptitude_au_travail`, et l'inapte libéral subissait la décote, jusqu'à
25 %. Sur Opus 5.5, relue sur Fable 5.2 ; seul chantier sur la CNAVPL.

**Le texte.** L. 643-4, 2°, a, depuis le 1er janvier 2004 : sans coefficient
de réduction, même sans la durée, l'assuré « Reconnu[] inapte[] au travail
dans les conditions prévues à l'article L. 643-5 », à l'âge du I de L. 643-3
(l'âge légal) ; depuis le 1er septembre 2023, à l'âge du IV, « celui prévu à
l'article D. 351-1-14 » (D. 643-14), soixante-deux ans. L. 643-4 ne nomme ni
l'ex-invalide ni l'incapacité permanente.

**Fait.** La CNAVPL entre dans la fiche ; chaque version porte
`inapte_declare_seul_depuis: {cnavpl: "2004-01-01"}`, que `ageDInaptitude`
(`invalidite.js`) lit : l'inapte déclaré seul, et depuis 2004. Tests :
`tests/test_cnavpl_inaptitude.py` (né en 1958, parti à 62 ans en 2020 :
la pension du valide divisée par 0,75 ; né en 1962, parti en 2025 : par 0,8 ;
avant 2004, inchangé). `test_la_cavom_ouvre_l_inapte_a_62_ans_depuis_2025`
tenait l'ancienne erreur (la base ouverte à l'âge de la génération) : récrit.
Vingt cas témoins des servis bougent, tous des libéraux inaptes : l'officier
ministériel né en 1965, parti à 62 ans, passe de 28 684,99 € à 31 154,15 €.

**Relecture Fable.** Conforme au texte. Reprises : les rédactions de L. 643-3
et de L. 643-5 citées par version, un test de la borne de 2004. Écart noté aux
approximations, pour le lot du propriétaire : la complémentaire libérale sans
âge propre (la Cipav) s'ouvre désormais avec sa base à soixante-deux ans, au
coefficient de son âge ; ses statuts sur l'inapte ne sont pas lus.

**Reste.** L'allocation de l'inapte d'avant 2004 (L. 643-2 de 1985, l'âge par
décret, non lu) ; les statuts des complémentaires libérales sur l'inapte.
