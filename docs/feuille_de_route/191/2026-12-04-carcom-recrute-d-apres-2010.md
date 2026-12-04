# Les mines : le recruté d'après septembre 2010 n'a pas de services miniers

**La demande.** La troisième remarque laissée par l'intégration de la CARCOM
(`2026-12-03-carcom-integree.md`, « Reste ») : le recruté d'après le
1er septembre 2010 comptait ses années au statut `mineur` comme services
miniers. Corrigée sous la règle 1 du projet, le texte étant clair. Sur
Opus 5.5, relue sur Fable 5.2 ; aucun autre chantier sur les mines.

**Les textes.** Accord du 17 novembre 2017, article 85, 1 (annexe A de
l'accord de 1961, article 19, 4, depuis le 1er juillet 2011) : sans
coefficient dès soixante ans « les salariés, relevant du régime spécial de la
sécurité sociale dans les mines, qui ont accompli 30 ans de services miniers
validés par la CANSSM ». Le décret n° 2010-975 ferme le régime des mines aux
recrutés du 1er septembre 2010 : ils relèvent du régime général et de
l'Agirc-Arrco, la CANSSM ne valide rien pour eux.

**Fait.** `mineurDeFond` (`liquider.js`) ne compte plus que les années que le
régime des mines route à la date d'entrée au statut
(`affiliations.regimes(…, dateEntree)`, l'idiome d'`agentALaLiquidation`).
L'ancien mineur garde toutes les siennes, y compris celles d'avant 1961.

**Ce qui bouge.** Le seul recruté d'après 2010, en projection. Né en janvier
1990, à la mine de vingt-cinq à soixante-quatre ans, parti en février 2054 avec
156 trimestres sur 172 : son Agirc-Arrco prend 0,88, trois ans avant
soixante-sept (article 84, 2), comme celle du salarié non cadre, et non plus
aucun coefficient : (4 581,57 + 527,32) points × 2,330211 € = 11 904,8 €
deviennent 10 476,2 €, 1 428,6 € de moins par an.

**Vérifié.** `tests/test_carcom.py`, dix-neuf cas ; la suite rapide (8 271).
La relecture : rien à corriger ; la description de la fiche alignée.

**Reste.** Les deux points laissés par la note du 4 décembre : la table des
trimestres manquants d'avant juillet 2011 (annexe E, texte attendu) et le
mineur sans pension du régime général depuis 2019.
