# La fiche de paie de l'avocat suit le forfait gradué de la CNBF

**La demande.** Q65 du lot du 4 décembre : le compte et les droits lisent le
forfait de la CNBF gradué selon l'ancienneté et remis d'un quart l'année
d'un accouchement (`forfaitDeLExercice`, `droit/acquerir.js`) ; la fiche de
paie prenait le forfait de croisière dès la première année, sans remise.
Écart au texte, corrigé sans accord préalable (règle 1). Aucun autre
chantier ouvert ce jour sur la CNBF (règle 2) : la note du matin sur les
décrets de 1962 à 1976 est close.

**Le texte.** L. 652-7 (forfait selon l'ancienneté, le dernier rang dès
65 ans) et L. 652-8 (« exonérées du paiement du quart […] les femmes ayant
accouché durant l'année ») ; barème de `regimes/cnbf.yaml`.

**Fait.** `partDuSalarie` (`remuneration.js`), que passent la fiche de la
bascule (`remunerationDeLaCarriere`) et celle du net année par année
(`netAnnualise`, `cycle-de-vie.js`), porte en `forfait` celui de
`forfaitDeLExercice` pour sa ligne ; `blocDroitEnVigueur` le prend au lieu
du forfait de croisière. Sans carrière, rien ne change, ni le jumeau Python,
qui n'a pas la part affiliée non plus.

**Ce qui bouge.** Avocat en première année en 2026, 40 000 € de revenu :
net de 26 561,49 € porté à 28 186,49 €, soit 1 625 € (1 988 − 363). En 2025,
la deuxième année retient 354 € de plus que la première (705 − 351) ;
l'avocate qui accouche en 2025 garde 176,25 € (705 × 0,25). Aucune pension
ne bouge : le compte lisait déjà ce forfait.

**Vérifié.** `tests/js/forfait-gradue-de-la-cnbf-sur-la-fiche.test.js`,
trois cas vus rouges (0 € d'écart) puis verts ; `pytest -m rapide`,
`-m site` (avant le branchement du net), les tests des libéraux, des
avocats, du cycle de vie et du portage JavaScript verts.
