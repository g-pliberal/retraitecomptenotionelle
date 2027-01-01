# Chiffrage budgétaire de la proposition, pour un projet de loi de finances

**Tous les tableaux de ce document sont écrits par
`python scripts/chiffrage_plf.py`, qui les recalcule depuis le modèle.** Ne pas
les modifier à la main : `tests/test_prose.py` refuse un document qui ne serait
plus celui que le script produit. La prose, elle, est datée du
22 septembre 2026 et relève du régime `recit` de `docs/fraicheur.md` : elle
raconte ce que ces chiffres voulaient dire ce jour-là. Elle a été corrigée le
23 septembre 2026 là où elle nommait mal ce qu'elle chiffrait — un « solde
public » qui n'était que celui de la retraite, des « prélèvements
obligatoires » qui comptaient des dépenses de l'État —, et chaque correction
le dit à sa place.

La série annuelle complète, année par année et pour les deux variantes, est
dans `docs/chiffrage_plf.csv` — séparateur `;`, virgule décimale, ouvrable
directement dans un tableur français.

## Ce que ce document chiffre

Le scénario 6 du dépôt, c'est-à-dire la proposition du Parti libéral français :
taux unique de 18 % en répartition à compter de la bascule, 5 % de
capitalisation obligatoire prélevés en plus sur la même assiette, et une
garantie vieillesse de 800 € par personne (plus 250 € d'allocation
d'isolement), individualisée, financée par l'impôt, qui remplace l'ASPA et tous
les minima de pension.

*Ajouté le 23 septembre 2026, retiré le 24.* Une **TVA à taux unique**
affectée à la retraite a fait partie de la proposition pendant un jour : les
quatre taux d'aujourd'hui cédaient la place à un seul — 21,1 %, puis 19,7 %,
puis 20 % —, et ce qu'il rapportait de plus allait à la garantie vieillesse,
puis au régime. Le Parti libéral y a renoncé : **la proposition garde les
quatre taux de TVA d'aujourd'hui, et rien de la TVA ne va aux retraites.** Les
tableaux n'en portent plus ; le mécanisme reste dans le modèle, comme
variante (`taux_tva_liberal`).

*Ajouté le 9 novembre 2026.* **Deux recettes hors du travail** entrent au
chiffrage, que le Parti libéral a décidées le 7 novembre (décisions 79 à 81
de `docs/feuille_de_route_programme.md`). La TVA reste à 20 %, et **la part
qui va déjà aux retraites leur reste** : la fraction que l'Acoss reverse à
l'Agirc-Arrco pour compenser la réduction générale des cotisations patronales,
la seule que la loi affecte aux retraites (article L. 131-8 du code de la
sécurité sociale, 9°), 0,36 point de PIB en 2026, 11 Md€ ; la proposition
retire les autres impôts affectés. Et la taxe foncière devient une **taxe sur
la valeur du terrain (LVT)** à 2 %, dont un point va aux retraites et l'autre
aux communes : 1,31 point de PIB, 40 Md€ en 2026. Les deux entrent au régime
dès la bascule, et la garantie vieillesse reste à la charge de l'impôt
général. En 2026, le solde de la variante rétroactive, garantie comprise,
passe de -2,79 à -1,12 point de PIB, et son écart au droit actuel de -2,63 à
-0,96 ; le régime seul est en excédent à partir de 2053, quand il ne l'était
qu'en 2070. La limite n° 13 dit ce que ce chiffrage de la LVT ne compte pas.

*Ajouté le même jour, le soir.* Et un **âge légal de départ de 65 ans** à
compter de la bascule : toute pension que la proposition liquide l'est à cet
âge au plus tôt, et qui serait parti avant travaille et cotise jusque-là. Il
fait cotiser davantage et servir moins de pensions : le solde moyen 2026-2070
de la variante rétroactive passe de -1,39 à -0,87 point de PIB. C'est un
plafond : il suppose, comme la page Coût par défaut, que ceux que le report
fait attendre sont en emploi (`part_reportes_en_emploi`) ; si la moitié
seulement l'étaient, ce solde serait de -1,04 point.

*Ajouté le 31 décembre 2026.* **Les pensions déjà servies baissent par
cinquièmes**, de 2026 à 2030, et de 2030 à 2034 pour celles de l'Agirc-Arrco, qui
garde sa règle tant qu'elle a des réserves ; dès que sa caisse est entrée au
compte, une pension en cours suit la masse salariale, et non plus les prix
(décisions 43, 87 et 153). La variante rétroactive les baissait d'un coup en
2026. Son solde, garantie comprise, passe de -1,70 à -4,25 points de PIB en 2026,
de -1,22 à -1,82 en 2030, et le régime seul est à l'équilibre à partir de 2056,
et non de 2055. La variante prospective, qui ne touche pas à ces pensions, ne
change que par sa garantie : elle se lisait sur une pension plus haute que celle
qui est servie, et coûte 0,86 point de PIB en 2026, non 0,66.

*Ajouté le 1er janvier 2027.* **Les recettes suivent le même calendrier que les
dépenses, caisse par caisse** (décisions 154 à 156 de
`docs/feuille_de_route_programme.md`). Une complémentaire qui a des réserves
garde ses pensions ET ses cotisations jusqu'à ce qu'elles soient vides : un
salarié du privé verse donc 25,83 % de sa paie jusqu'en 2029, et 18 % à partir
de 2030, quand l'Agirc-Arrco entre au compte. L'argent de l'État, lui, est coupé
dès 2026, la part de TVA de l'Agirc-Arrco comprise, qui n'est plus gardée. Et
les 5 % obligatoires ne se prélèvent qu'une fois la cotisation tombée à 18 %. Le
chiffrage baissait jusque-là les recettes d'un coup, et les dépenses en cinq
ans. Le solde du régime, dans la variante rétroactive, passe de -3,35 à -1,88
point de PIB en 2026 et de -1,31 à l'équilibre en 2029 ; il est moins bon
ensuite, de -0,81 à -1,21 en 2030, de -0,50 à -1,15 en 2050, parce que la TVA
n'est plus là et que les comptes ont reçu davantage jusqu'en 2029. La variante
prospective garde les 18 % dès 2026 et ne perd que la TVA : l'écart entre les
deux mêle donc, jusqu'en 2029, la rétroactivité et ce calendrier.

**Deux variantes sont chiffrées, et l'écart entre elles est le premier fait
budgétaire du dossier.**

- **Rétroactive** — la convention par défaut du dépôt, celle que le site
  affiche : toutes les pensions, y compris celles déjà liquidées, sont
  recalculées en comptes notionnels depuis 1941.
- **Prospective** — les droits acquis sont figés à la bascule, débarrassés des
  avantages non contributifs et convertis en capital ; les pensions déjà
  liquidées ne bougent pas. C'est la variante juridiquement soutenable, et
  `scripts/proposition_prospective.py` dit pourquoi. *Précisé le 23 septembre
  2026* : ce sont les pensions de DROIT DIRECT déjà liquidées qui ne bougent
  pas ; les pensions de réversion en cours de service cessent à la bascule,
  comme dans toutes les variantes notionnelles (hypothèse n° 9), et c'est
  1,45 point de PIB de dépense en moins dès 2026. La phrase le taisait.

## Conventions de lecture

- Les grandeurs sont en **points de PIB** — l'unité du COR, et la seule où
  l'année de la bascule et 2070 se comparent sans convention d'actualisation.
  Les montants entre parenthèses sont des **milliards d'euros courants**.
- **Le PIB n'est publié que jusqu'en 2025.** Au-delà, il est projeté au rythme
  nominal du COR composé avec sa trajectoire d'emploi, qui recule d'ici 2070.
  Les euros des années lointaines portent donc une hypothèse de croissance, que
  les points de PIB ne portent pas. C'est pourquoi les deux sont donnés.
- **Pensions** : la dépense de pensions du régime. Les scénarios notionnels ne
  servent aucune pension de réversion — voir l'hypothèse n° 9.
- **Garantie nette** : la garantie vieillesse, financée par l'impôt et comptée
  hors du compte des cotisants, moins ce que les successions en reprennent.
- **Solde régime** : recettes moins dépenses du régime seul.
- **TVA** (*ajouté le 23 septembre 2026, sans objet depuis le 24*) : ce que
  rapportait de plus la TVA à taux unique, quand la proposition la portait.
  Elle payait d'abord la garantie nette et entrait au régime pour le reste, si
  bien que « Solde régime » et « Solde + garantie » étaient égaux dans les
  tableaux A à D. Sans elle, le second retranche de nouveau toute la garantie.
- **Solde + garantie** : le précédent, diminué de la garantie que le
  contribuable porte. **Ce n'est pas un solde toutes administrations
  publiques**, et l'hypothèse n° 1 dit exactement pourquoi.
- **Rappel sc. 1** : le solde du système actuel, même année, même périmètre — le
  compte du COR, qui consolide dépenses et ressources de l'ensemble des régimes
  légalement obligatoires, fonds de solidarité vieillesse compris.
- **Écart** : « Solde + garantie » moins « Rappel sc. 1 ». Négatif, la
  proposition dégrade le solde de la retraite, garantie comprise, par rapport
  au droit en vigueur. *Corrigé le 23 septembre 2026* : le document l'appelait
  « écart de solde public », et ce n'en est pas un. Une part des recettes que
  la retraite perd sont des versements d'autres administrations — la
  contribution d'équilibre de l'État employeur, ses subventions, la branche
  famille —, qui sont autant de dépenses que leur payeur cesse de faire : au
  niveau des administrations publiques consolidées, ils s'annulent. Le fait
  central les isole ; le document ne chiffre pas le solde consolidé, faute de
  séparer, dans les cotisations, ce que paient les employeurs publics.
- La pondération est celle du dépôt : chaque cas type porte l'effectif de
  retraités de sa caisse dans les masses de pensions, et ses cotisants dans les
  masses de cotisations.

*Ajouté le 9 novembre 2026.* **TVA gardée et LVT** : la part de TVA qui va
déjà aux retraites, que la proposition garde, et son point de taxe sur la
valeur du terrain. Elles entrent au régime, dans « Recettes » et dans « Solde
régime » ; la garantie reste retranchée entière de « Solde + garantie ».

*Corrigé le 1er janvier 2027* : la TVA n'est plus gardée (décision 155), et la
colonne du tableau E ne porte plus que la LVT.

## Le fait central

<!-- fait_central:debut -->
| En 2026 | Points de PIB | Milliards d'euros |
|---|---:|---:|
| Recettes retirées au système de retraite | -3,27 | -100 |
| dont cotisations | +0,43 | +13 |
| dont impôts et taxes affectés | -2,14 | -66 |
| dont versements de l'État et de la branche famille | -2,08 | -64 |
| dont cotisations des chômeurs et des malades, payées par leurs assurances | +0,53 | +16 |
| Taxe sur la valeur du terrain, le point affecté à la retraite | +1,31 | +40 |
| Dépense publique retirée (pensions et garantie) | -0,04 | -1 |
| **Écart de solde de la retraite, garantie comprise, variante rétroactive** | **-1,92** | **-59** |
| **Écart de solde de la retraite, garantie comprise, variante prospective** | **-4,27** | **-131** |
<!-- fait_central:fin -->

La proposition retire à la fois des recettes et de la dépense, et **elle en
retire plus du côté des recettes**. C'est le résultat que tout le reste du
document décline : une dépense de pensions qui baisse de plus d'un tiers ne suffit pas
à compenser des prélèvements qui baissent davantage.

*Corrigé le 23 septembre 2026.* La dernière phrase est fausse, et la
décomposition des recettes, ajoutée ce jour-là au tableau, le montre : ce que
les ménages et les entreprises cessent de payer — les cotisations et les impôts
affectés — baisse MOINS que la dépense. Ce qui fait passer les recettes
retirées au-dessus de la dépense retirée, ce sont les versements de l'État et
de la branche famille, que la retraite ne reçoit plus et que leurs payeurs
gardent. Le déficit que la proposition creuse est donc celui du système de
retraite, et le solde public consolidé s'en écarte, dans le sens favorable à
la proposition, d'une somme du même ordre — moins la part du taux unique que
l'État paierait comme employeur, qui est dans les cotisations.

*Ajouté le 23 septembre 2026, avec la TVA à taux unique.* Le tableau a changé
de signe dans la variante rétroactive. La TVA apporte, à trois centièmes de
point près, ce que les impôts affectés supprimés apportaient : la proposition
ne renonce plus à cette recette, elle en **change l'assiette**, de la CSG, de
la taxe sur les salaires, du forfait social et de la C3S vers la
consommation. Ce qui reste, c'est une dépense qui baisse davantage que les
cotisations et les versements publics réunis. La variante prospective, elle,
demeure en déficit : 21,1 % ne la couvrait pas, et il lui aurait fallu 28,2 %
la première année. Avec l'âge légal de 65 ans, il lui faudrait 26,5 %, et
20 % la laisse en déficit jusqu'en 2061.

*Corrigé le 24 septembre 2026, la TVA retirée.* Le fait central retrouve son
signe : -0,91 point de PIB en 2026 dans la variante rétroactive, -4,06 dans la
prospective. L'âge légal de 65 ans, venu entre-temps, en rend une part : sans
lui, la variante rétroactive était à -1,44.

*Corrigé le 24 septembre 2026, la contribution de l'État ramenée à sa part
« retraite seule ».* Le fait central passe à -0,63 point de PIB en 2026 dans la
variante rétroactive. Jusqu'à la bascule, le compte d'un fonctionnaire d'État
ne reçoit plus le taux d'équilibre que l'État verse, mais la seule part que la
Cour des comptes rattache à sa retraite : les droits que cette variante
reprend à la bascule en sont moins gonflés, et elle sert moins de pensions. La
variante prospective, qui ne reprend aucun droit à la bascule, ne bouge pas.

## Les quatre arbitrages qui déplacent le chiffrage

Aucun de ces quatre points n'est tranché par le programme écrit. Deux d'entre
eux — les impôts affectés et la rétroactivité — valent chacun, à eux seuls,
plus que l'écart de solde que le tableau précédent affiche.

*Ajouté le 23 septembre 2026.* Une cinquième ligne dit ce que vaut la TVA à
taux unique, décidée ce jour-là : y renoncer ramène la variante rétroactive à
l'écart d'avant elle. Et le coefficient d'équilibre, calculé avec elle, dépasse
un : il ne dit plus de combien il faudrait rogner les pensions, mais de combien
l'excédent permettrait de les relever — ce que personne ne propose.
*Retirée le 24 septembre 2026, avec la TVA.* La ligne a disparu du tableau,
et le coefficient d'équilibre repasse sous un : il dit de nouveau de combien
il faudrait rogner les pensions.

<!-- arbitrages:debut -->
| Arbitrage ouvert | Ce qu'il déplace en 2026 | En milliards |
|---|---:|---:|
| Impôts et taxes affectés retirés, si l'État continue de les lever | +2,14 pt | +66 |
| Subventions d'équilibre, même question | +0,25 pt | +8 |
| Renoncer à la rétroactivité (variante prospective) | -0,45 pt | -14 |
| Renoncer au point de taxe sur la valeur du terrain | -1,31 pt | -40 |
| Appliquer le coefficient d'équilibre, non appliqué ici | 0,91 sur toutes les pensions | soit 9,0 % de moins |
<!-- arbitrages:fin -->

## Tableaux annuels

### A. Variante rétroactive — trajectoire annuelle

<!-- annuel_retroactif:debut -->
| Année | Pensions | Garantie nette | Dépense totale | Recettes | Solde régime | Solde + garantie | Rappel sc. 1 | Écart |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 | 13,19 (405) | 0,90 (28) | 14,09 (432) | 12,00 (368) | -1,19 (-36) | -2,08 (-64) | -0,16 (-5) | -1,92 |
| 2027 | 12,51 (394) | 0,92 (29) | 13,43 (423) | 12,08 (381) | -0,44 (-14) | -1,35 (-43) | -0,22 (-7) | -1,13 |
| 2028 | 11,97 (389) | 0,94 (30) | 12,90 (419) | 12,13 (394) | +0,17 (+5) | -0,77 (-25) | -0,24 (-8) | -0,53 |
| 2029 | 11,46 (384) | 0,95 (32) | 12,41 (415) | 12,14 (406) | +0,67 (+23) | -0,28 (-9) | -0,17 (-6) | -0,10 |
| 2030 | 11,03 (381) | 0,98 (34) | 12,01 (414) | 10,45 (361) | -0,58 (-20) | -1,56 (-54) | -0,20 (-7) | -1,36 |
| 2031 | 10,99 (391) | 0,94 (33) | 11,93 (424) | 10,40 (370) | -0,59 (-21) | -1,53 (-54) | -0,24 (-9) | -1,29 |
| 2032 | 11,01 (403) | 0,90 (33) | 11,91 (437) | 10,39 (381) | -0,62 (-23) | -1,52 (-56) | -0,26 (-10) | -1,26 |
| 2033 | 10,95 (413) | 0,87 (33) | 11,82 (446) | 10,39 (392) | -0,56 (-21) | -1,43 (-54) | -0,27 (-10) | -1,16 |
| 2034 | 10,93 (424) | 0,85 (33) | 11,77 (457) | 10,38 (403) | -0,54 (-21) | -1,39 (-54) | -0,34 (-13) | -1,05 |
| 2035 | 10,99 (438) | 0,81 (32) | 11,80 (471) | 10,38 (414) | -0,61 (-24) | -1,42 (-57) | -0,38 (-15) | -1,03 |
| 2036 | 11,06 (453) | 0,78 (32) | 11,83 (485) | 10,38 (425) | -0,67 (-28) | -1,45 (-59) | -0,43 (-18) | -1,02 |
| 2037 | 11,13 (468) | 0,74 (31) | 11,87 (499) | 10,39 (437) | -0,74 (-31) | -1,48 (-62) | -0,49 (-20) | -0,99 |
| 2038 | 11,17 (482) | 0,71 (31) | 11,88 (513) | 10,38 (448) | -0,78 (-34) | -1,50 (-65) | -0,53 (-23) | -0,97 |
| 2039 | 11,20 (496) | 0,68 (30) | 11,88 (526) | 10,37 (460) | -0,83 (-37) | -1,50 (-67) | -0,57 (-25) | -0,93 |
| 2040 | 11,21 (510) | 0,65 (29) | 11,86 (539) | 10,37 (472) | -0,84 (-38) | -1,49 (-68) | -0,61 (-28) | -0,88 |
<!-- annuel_retroactif:fin -->

### B. Variante rétroactive — horizon long

<!-- horizon_retroactif:debut -->
| Année | Pensions | Garantie nette | Dépense totale | Recettes | Solde régime | Solde + garantie | Rappel sc. 1 | Écart |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2045 | 11,21 (574) | 0,51 (26) | 11,72 (601) | 10,38 (532) | -0,83 (-42) | -1,34 (-69) | -0,89 (-45) | -0,46 |
| 2050 | 11,01 (628) | 0,43 (25) | 11,44 (652) | 10,38 (591) | -0,64 (-36) | -1,07 (-61) | -1,22 (-69) | +0,15 |
| 2055 | 10,61 (670) | 0,40 (25) | 11,00 (695) | 10,23 (646) | -0,38 (-24) | -0,78 (-49) | -1,54 (-97) | +0,76 |
| 2060 | 9,95 (695) | 0,40 (28) | 10,35 (723) | 10,22 (714) | +0,27 (+19) | -0,13 (-9) | -1,77 (-124) | +1,64 |
| 2065 | 9,47 (731) | 0,41 (32) | 9,88 (762) | 10,22 (789) | +0,75 (+58) | +0,34 (+27) | -2,11 (-163) | +2,45 |
| 2070 | 8,97 (762) | 0,42 (35) | 9,39 (797) | 10,23 (869) | +1,26 (+107) | +0,84 (+71) | -2,39 (-203) | +3,23 |
<!-- horizon_retroactif:fin -->

### C. Variante prospective — trajectoire annuelle

<!-- annuel_prospectif:debut -->
| Année | Pensions | Garantie nette | Dépense totale | Recettes | Solde régime | Solde + garantie | Rappel sc. 1 | Écart |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 | 13,69 (420) | 0,85 (26) | 14,54 (446) | 10,11 (310) | -3,58 (-110) | -4,43 (-136) | -0,16 (-5) | -4,27 |
| 2027 | 13,44 (424) | 0,83 (26) | 14,27 (450) | 10,17 (321) | -3,27 (-103) | -4,10 (-129) | -0,22 (-7) | -3,87 |
| 2028 | 13,28 (431) | 0,81 (26) | 14,09 (457) | 10,21 (332) | -3,07 (-100) | -3,88 (-126) | -0,24 (-8) | -3,64 |
| 2029 | 13,13 (439) | 0,79 (26) | 13,93 (466) | 10,21 (342) | -2,93 (-98) | -3,72 (-124) | -0,17 (-6) | -3,54 |
| 2030 | 13,16 (454) | 0,77 (27) | 13,93 (481) | 10,20 (352) | -2,95 (-102) | -3,72 (-129) | -0,20 (-7) | -3,53 |
| 2031 | 13,07 (465) | 0,74 (26) | 13,81 (491) | 10,15 (361) | -2,92 (-104) | -3,67 (-130) | -0,24 (-9) | -3,42 |
| 2032 | 13,09 (480) | 0,72 (26) | 13,81 (506) | 10,14 (372) | -2,95 (-108) | -3,66 (-134) | -0,26 (-10) | -3,40 |
| 2033 | 13,01 (491) | 0,69 (26) | 13,71 (517) | 10,14 (383) | -2,87 (-109) | -3,57 (-135) | -0,27 (-10) | -3,30 |
| 2034 | 12,99 (504) | 0,67 (26) | 13,66 (530) | 10,13 (393) | -2,86 (-111) | -3,53 (-137) | -0,34 (-13) | -3,19 |
| 2035 | 12,96 (517) | 0,65 (26) | 13,61 (543) | 10,13 (404) | -2,83 (-113) | -3,48 (-139) | -0,38 (-15) | -3,10 |
| 2036 | 12,95 (531) | 0,63 (26) | 13,58 (556) | 10,13 (415) | -2,82 (-116) | -3,45 (-141) | -0,43 (-18) | -3,02 |
| 2037 | 12,96 (545) | 0,60 (25) | 13,57 (570) | 10,13 (426) | -2,83 (-119) | -3,43 (-144) | -0,49 (-20) | -2,95 |
| 2038 | 12,94 (559) | 0,58 (25) | 13,52 (584) | 10,13 (437) | -2,82 (-122) | -3,40 (-147) | -0,53 (-23) | -2,87 |
| 2039 | 12,92 (573) | 0,56 (25) | 13,48 (597) | 10,12 (448) | -2,80 (-124) | -3,36 (-149) | -0,57 (-25) | -2,79 |
| 2040 | 12,88 (586) | 0,54 (24) | 13,41 (610) | 10,11 (460) | -2,76 (-126) | -3,30 (-150) | -0,61 (-28) | -2,69 |
<!-- annuel_prospectif:fin -->

### D. Variante prospective — horizon long

<!-- horizon_prospectif:debut -->
| Année | Pensions | Garantie nette | Dépense totale | Recettes | Solde régime | Solde + garantie | Rappel sc. 1 | Écart |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2045 | 12,69 (650) | 0,44 (22) | 13,12 (673) | 10,11 (518) | -2,57 (-132) | -3,01 (-154) | -0,89 (-45) | -2,12 |
| 2050 | 12,36 (704) | 0,37 (21) | 12,73 (726) | 10,10 (576) | -2,26 (-129) | -2,63 (-150) | -1,22 (-69) | -1,41 |
| 2055 | 11,82 (746) | 0,35 (22) | 12,17 (768) | 10,09 (637) | -1,73 (-109) | -2,08 (-131) | -1,54 (-97) | -0,54 |
| 2060 | 11,02 (770) | 0,35 (24) | 11,37 (795) | 10,08 (704) | -0,94 (-66) | -1,29 (-90) | -1,77 (-124) | +0,48 |
| 2065 | 10,19 (786) | 0,37 (28) | 10,56 (815) | 10,08 (778) | -0,11 (-9) | -0,48 (-37) | -2,11 (-163) | +1,62 |
| 2070 | 9,31 (790) | 0,39 (33) | 9,69 (823) | 10,08 (856) | +0,77 (+66) | +0,39 (+33) | -2,39 (-203) | +2,77 |
<!-- horizon_prospectif:fin -->

### E. Prélèvements retraite, avant et après, et ce que l'État verse à part

<!-- prelevements:debut -->
| Année | Cotisations (sc. 1) | Impôts et taxes affectés (sc. 1) | **Prélèvements sc. 1** | Cotisations (sc. 6) | Pilier obligatoire 5 % (sc. 6) | LVT (sc. 6) | **Prélèvements sc. 6** | Écart | Versé par l'État au sc. 1, hors prélèvements |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 | 9,16 (281) | 2,14 (66) | **11,30 (347)** | 9,59 (294) | 0,25 (8) | 1,31 (40) | **11,15 (342)** | -0,15 | 1,88 (58) |
| 2030 | 9,10 (314) | 2,13 (73) | **11,23 (388)** | 8,05 (278) | 1,75 (60) | 1,31 (45) | **11,10 (383)** | -0,13 | 1,87 (65) |
| 2035 | 8,93 (356) | 2,08 (83) | **11,01 (439)** | 8,00 (319) | 1,76 (70) | 1,31 (52) | **11,06 (441)** | +0,05 | 1,84 (73) |
| 2040 | 8,81 (401) | 2,06 (94) | **10,87 (495)** | 8,00 (364) | 1,76 (80) | 1,31 (59) | **11,07 (504)** | +0,20 | 1,81 (82) |
| 2050 | 8,63 (492) | 2,01 (115) | **10,64 (606)** | 8,03 (458) | 1,76 (100) | 1,31 (74) | **11,10 (632)** | +0,46 | 1,77 (101) |
| 2060 | 8,51 (595) | 1,99 (139) | **10,50 (734)** | 7,89 (552) | 1,98 (138) | 1,31 (91) | **11,17 (781)** | +0,68 | 1,75 (122) |
| 2070 | 8,47 (720) | 1,98 (168) | **10,45 (888)** | 7,90 (671) | 1,98 (168) | 1,31 (111) | **11,18 (950)** | +0,73 | 1,74 (148) |
<!-- prelevements:fin -->

*Corrigé le 23 septembre 2026.* Le tableau comptait jusque-là, parmi les
prélèvements du système actuel, la contribution d'équilibre de l'État employeur
et ses subventions d'équilibre, et affichait un écart de prélèvements de près
de trois points et demi. Ce sont des dépenses de son budget, financées par
l'impôt général, et la comptabilité nationale ne range pas la première — une
cotisation *imputée* — parmi les prélèvements obligatoires. Elles sont
désormais dans une colonne à part, hors des totaux et de l'écart.

Le pilier obligatoire n'est pas une recette publique : il constitue un capital
au nom de chacun, hors du compte de la répartition. Il figure ici parce qu'un
projet de loi de finances raisonne en taux de prélèvements obligatoires, et que
la proposition rend ces cinq points obligatoires. Les cinq points de
capitalisation **volontaire** n'y sont pas : ils ne sont pas imposés, et le
salaire net affiché par le simulateur est celui qui les laisse au salarié.

*Corrigé le 1er janvier 2027.* Les 5 % obligatoires étaient comptés sur tous les
cotisants dès 2026, pour 66 milliards d'euros. Ils ne se prélèvent que sur ceux
qui versent déjà le taux unique (décision 156) : 8 milliards en 2026, 61 en 2030.
Le tableau les prend à cette mesure, et la proposition ne prélève pas plus que
le droit actuel avant le milieu des années 2030.

### F. Agrégats sur la projection

<!-- agregats:debut -->
| Sur 2026-2070 | Rétroactive | Prospective | Système actuel |
|---|---:|---:|---:|
| Dépense de pensions cumulée, Md € constants de 2026 | 17 498 | 19 628 | 23 733 |
| Écart de dépense au système actuel | -6 236 | -4 105 | — |
| Garantie vieillesse brute cumulée | 1 555 | 1 302 | — |
| Reprises sur succession | -636 | -519 | — |
| Garantie nette cumulée | 920 | 784 | — |
| Solde moyen, points de PIB | -0,22 | -1,91 | -1,13 |
| Dette accumulée en 2070, points de PIB | +21 | +140 | +66 |
| Première année d'équilibre | 2058 | 2066 | jamais |
<!-- agregats:fin -->

La variante rétroactive ne fait pas mieux que le droit en vigueur sur la
moyenne de la projection : elle est meilleure après le milieu du siècle, pire
avant, et le stock de dette qu'elle accumule d'ici 2070 dépasse celui du
système actuel. La variante prospective en accumule plusieurs fois plus.

*Corrigé le 23 septembre 2026, avec la TVA à taux unique.* Le paragraphe
précédent décrit le chiffrage sans TVA. Avec elle, la variante rétroactive est
en excédent chaque année sauf 2044 et 2045, où il lui manque six et trois
millièmes de point de PIB — le taux exact du pic est 21,12 % —, et elle
accumule d'ici 2070 des réserves, non une dette. La variante prospective reste
en déficit jusqu'en 2061 et accumule encore une dette, moins de la moitié de
celle d'avant la TVA.

*Corrigé le 23 septembre 2026 au soir, avec l'âge légal de 65 ans et la TVA
ramenée à 19,7 %.* La variante rétroactive est à l'équilibre ou en excédent
chaque année, au plus juste en 2048, où le taux exact est de 19,69 %, et elle
aborde 2070 avec des réserves d'un tiers du PIB. La variante prospective, à qui
le taux n'est pas ajusté, reste en déficit de 2026 à 2062, et sa dette atteint
97 % du PIB en 2070, au-dessus de celle du système actuel.

*Corrigé le 24 septembre 2026, la TVA fixée à 20 %.* La variante rétroactive
est en excédent chaque année, au plus juste en 2048, où il lui reste 0,12
point de PIB, et elle aborde 2070 avec des réserves de 41 % du PIB. La
variante prospective reste en déficit de 2026 à 2061, et sa dette atteint 89 %
du PIB en 2070.

*Corrigé le 24 septembre 2026, la TVA retirée.* La variante rétroactive est en
déficit chaque année jusqu'en 2068, au plus bas en 2048, et accumule d'ici 2070
une dette de 59 % du PIB, contre 66 % pour le système actuel : l'âge légal de
65 ans la fait passer sous lui. La variante prospective ne revient jamais à
l'équilibre, et sa dette atteint 194 % du PIB.

*Corrigé le 24 septembre 2026, la contribution de l'État ramenée à sa part
« retraite seule ».* Le régime de la variante rétroactive est en léger excédent
de 2028 à 2030, en déficit de 2031 à 2065, au plus bas en 2049, et de nouveau en
excédent à partir de 2066. Son solde moyen passe de -0,87 à -0,48 point de PIB,
et la dette qu'elle accumule d'ici 2070 de 59 % à 33 % du PIB, contre 66 % pour
le système actuel. La variante prospective ne bouge pas.

*Corrigé le 24 septembre 2026, le taux propre des militaires.* Le compte d'un
militaire reçoit désormais la part « retraite » du taux que l'État verse pour
ses militaires — 126,07 % de la solde depuis 2013 —, et non celle du taux
civil. Il en reçoit un peu plus jusqu'à la bascule : le solde moyen de la
variante rétroactive passe de -0,48 à -0,49 point de PIB, et quelques cellules
des tableaux annuels bougent d'un centième. La variante prospective ne bouge
pas.

*Corrigé le 1er janvier 2027, les recettes au calendrier des caisses.* Le régime
de la variante rétroactive est à l'équilibre en 2029, en déficit de 2030 à 2062,
au plus bas en 2040, et en excédent à partir de 2063, non plus de 2056. Son
solde moyen passe de -0,30 à -0,77 point de PIB, et la dette qu'elle accumule
d'ici 2070 de 31 % à 58 % du PIB, contre 66 % pour le système actuel. La
variante prospective, sans la TVA, passe de 155 % à 177 %.

*Corrigé le 23 septembre 2026.* Les deux premières lignes cumulaient la
dépense que le modèle projette lui-même, plus haute que celle du COR de trois
points de PIB en 2070, quand les tableaux A à D, le solde moyen et la dette
portent celle du COR. L'économie en était surestimée d'environ 9 % : 9 036
milliards au lieu de 8 285 pour la variante rétroactive. Toutes les lignes
sont désormais sur la même base.

## La pondération du recensement

Elle n'intervient qu'à un endroit, et elle y vaut un cinquième du coût de la
garantie vieillesse. La garantie sert deux planchers — 800 € par personne,
1 050 € pour qui vit seul — et l'enquête sur les pensions ne dit pas avec qui
l'on vit. Le recensement le dit, lui, âge par âge et par sexe. Pesé sur les
années vécues après 65 ans, et avec la table de mortalité du **premier
vingtile** — celle des bénéficiaires, qui meurent plus tôt et pèsent donc moins
les grands âges, ceux où l'on vit seul —, il donne une proportion de femmes
ne vivant pas en couple près du double de celle des hommes, et les deux planchers se
mélangent dans cette proportion, sexe par sexe.

`docs/limites.md`, section « Le scénario 6, et ce que sa garantie ne voit pas »,
porte le tableau des trois conventions et ce que le passage de l'une à l'autre
déplace. La même pondération sert aux reprises sur succession. Les tableaux
ci-dessus sont tous pris sous cette pondération.

## Les hypothèses fragiles, par ordre d'enjeu budgétaire

### 1. Les impôts et taxes affectés sortent du système, et le programme ne dit pas ce qu'ils deviennent

**C'est le plus gros arbitrage du dossier, et il n'est pas tranché.** Le modèle
ne reconduit pas les impôts et taxes affectés — CSG vieillesse, taxe sur les
salaires, forfait social, C3S — dans les ressources du système. L'argument est
juste du point de vue du régime : un compte notionnel ne crédite que ce qui est
assis sur un revenu d'activité, et un impôt affecté n'ouvre de droit à
personne. Mais il ne dit pas si l'État **cesse de lever** ces impôts ou les
**affecte ailleurs**.

- S'il les supprime, la colonne « Solde + garantie » des tableaux A et B est la
  bonne.
- S'il les conserve pour d'autres dépenses, le solde consolidé des
  administrations publiques est meilleur de ce que le tableau des arbitrages
  chiffre, et la lecture du dossier change de signe la première année.

Même remarque, plus petite, pour les subventions d'équilibre : la fusion des
régimes supprime l'objet de la subvention — il n'y a plus de retraité sans
cotisants dès lors qu'il n'y a plus qu'un régime —, mais pas la dépense. Les
pensions de la SNCF, des mines et des marins restent servies, portées par les
cotisants du régime unifié, et le modèle le fait bien.

*Ajouté le 23 septembre 2026.* Le solde consolidé est meilleur, en outre, de
ce que l'État employeur et la branche famille cessent de verser à la retraite :
la contribution d'équilibre, qui couvre les pensions des fonctionnaires de
l'État, et l'assurance vieillesse des parents au foyer. Le fait central les
isole, avec les subventions : ce ne sont pas des impôts qu'on lève ou qu'on
abandonne, mais des dépenses que leur payeur ne fait plus. Moins, pour l'État,
sa part d'employeur du taux unique, que le modèle ne sépare pas des autres
cotisations.

Rien ne devrait être déposé avant que ce point soit écrit.

*Ajouté le 23 septembre 2026.* La TVA à taux unique ne tranche pas cette
question. Elle remplace ces impôts dans les ressources de la retraite, mais ne
dit pas si l'État cesse de les lever : s'il les lève encore, la proposition
prélève les deux, et la moitié rendue aux salaires (`restitution.py`) ne rend
qu'une partie de ce que la TVA prend.
*Sans objet depuis le 24 septembre 2026* : la proposition ne réforme plus la
TVA, et la question se pose de nouveau entière.

### 2. La variante par défaut est rétroactive, donc elle suppose une loi rétroactive

Le scénario 6 du dépôt recalcule toutes les pensions depuis 1941, **y compris
celles déjà liquidées**, et c'est de là que vient l'essentiel de l'économie de
dépense du tableau A. Les pensions liquidées sont des situations légalement
acquises : c'est la mesure la plus exposée du dossier, devant le Conseil
constitutionnel comme au Parlement. Le tableau des arbitrages chiffre ce que
coûte d'y renoncer, et les tableaux C et D donnent la trajectoire complète de la
variante prospective. Un projet de loi de finances ne peut chiffrer que la
seconde, sauf à assumer la première explicitement.

### 3. Aucune règle de pilotage n'est appliquée

Un système notionnel réel porte un coefficient d'équilibre qui multiplie toutes
les pensions par un même facteur : il vaut un quand l'année tombe juste, moins
de un quand il faut rogner. Le modèle le **calcule** — le tableau des
arbitrages le donne pour l'année de la bascule — mais ne l'**applique pas** :
les trajectoires ci-dessus sont celles d'un système qui ne se pilote pas. Le
déficit affiché et la baisse de pension qu'un pilotage imposerait sont donc
**deux lectures du même manque, et il ne faut pas les additionner**. Le facteur
étant commun à toutes les pensions, l'appliquer déplacerait les niveaux sans
toucher aux écarts entre carrières.

*Ajouté le 23 septembre 2026.* La TVA à taux unique tient lieu de ce
pilotage : elle comble le manque que le coefficient aurait rogné. Elle ne se
pilote pas pour autant — son taux est fixe, et le déficit qu'elle comble
culmine en 2044 puis se résorbe —, si bien que la variante rétroactive dégage
ensuite des excédents que rien, dans le modèle, n'emploie.
*Sans objet depuis le 24 septembre 2026* : sans TVA, le pilotage revient au
coefficient d'équilibre, que le chiffrage n'applique pas.

### 4. L'écart avec le COR à l'horizon 2070 n'est pas résolu

Le COR projette la même grandeur avec un modèle de population complet et une
méthode qui n'a rien de commun avec celle-ci, et il trouve sensiblement moins
de dépense en 2070 que le dépôt. La piste identifiée est le **taux de
remplacement**, qui ne recule pas dans le modèle alors que le COR le fait
reculer nettement : un modèle dont le taux de remplacement ne recule pas dépense
mécaniquement plus, à démographie identique. Si c'est la bonne piste, la base de
dépense du système actuel est trop haute à l'horizon, ce qui **flatte
l'économie affichée par la proposition** dans les années lointaines. Ce n'est
pas vérifié : il faudrait confronter les deux séries de pension moyenne, série
contre série, ce que le dépôt n'a pas fait. `docs/limites.md`, section « La
trajectoire projetée », tient le détail de cet écart et de son histoire.

### 5. Ni comportement, ni emploi, ni retour de croissance

Le taux de couverture et le taux d'emploi sont supposés constants : le modèle
compte des générations, non des cotisants, et suppose que la même proportion de
chacune perçoit une pension et que la carrière type ne change pas. Aucun effet
de comportement n'est modélisé — ni sur l'âge de départ, ni sur l'offre de
travail que des prélèvements plus faibles libéreraient, ni sur l'épargne. Le
PIB projeté est **unique pour les six systèmes**, ce qui rend les courbes
comparables et suppose du même coup qu'aucune réforme ne déplace son propre
dénominateur. C'est une omission qui joue dans les deux sens, et la seule
défense du chiffrage est qu'elle est symétrique.

### 6. La grille : treize carrières, plafonnées à 2,2 fois le salaire moyen

Tout l'agrégat repose sur le rapport de deux masses calculées sur treize cas
types. Quatre conséquences à connaître :

- **Toute règle qui ne mord qu'au-dessus de 2,2 fois le salaire moyen est
  invisible dans l'agrégat**, en recette comme en dépense. Le déplafonnement de
  l'assiette décidé en septembre 2026 a laissé coût, solde et coefficients
  d'équilibre identiques au centime, faute que personne dans la grille gagne
  assez pour être concerné. La recette qu'un vrai déplafonnement apporterait
  n'est donc pas dans ces tableaux, et la dépense non plus.
- **Un effectif de caisse n'est pas un effectif de personnes** : un
  polypensionné compte dans chacune des siennes, et la somme des caisses dépasse
  la ligne « tous régimes ». Le poids des régimes dont les affiliés ont
  typiquement aussi une carrière au régime général en est gonflé.
- **La Cnav est partagée également entre les quatre carrières du privé**, faute
  qu'aucune source ne dise combien de ses retraités ont été cadres.
- Les cas types comparables s'écartent de l'âge de départ réel de leur catégorie
  socioprofessionnelle, et ces écarts se compensent plutôt qu'ils ne s'annulent.
  Le contrefactuel de `scripts/cout_age_depart.py` dit que cette erreur ne
  déplace pas le résultat agrégé, mais elle est là.

### 7. La garantie repose sur une distribution de 2020 déplacée, et sur un taux de recours conventionnel

Le barème est appliqué à la distribution des pensions de l'échantillon
interrégimes de retraités de la DREES, fin 2020. La **forme** de cette
distribution est supposée inchangée sur toute la série, seulement déplacée, et
le déplacement est proportionnel et uniforme alors que la proposition ne déplace
pas toutes les carrières du même rapport. Le **taux de recours** est fixé à un
ayant droit sur deux, ce que la DREES mesure sur l'ASPA : c'est un réglage, pas
une mesure, et il commande directement le coût. Les retraités de moins de
65 ans, qui attendent la garantie, sont supposés répartis comme les autres. Les
**reprises sur succession** rattachent une pension au patrimoine de son quart
par son rang, faute que le patrimoine des retraités selon leur pension soit
publié nulle part.

### 8. Ce que la garantie remplace est une borne basse

La garantie succède à l'ASPA, au minimum contributif, au minimum garanti de la
fonction publique et à la pension majorée de référence. Le total de ces quatre
minima, que `docs/limites.md` chiffre, est lui-même une **borne basse** : deux
des quatre postes sont calculés sur la grille, qui n'est pas une population et
les sous-estime, et le quatrième n'est pas chiffré du tout. Le surcoût net pour
l'impôt — la garantie moins ce qu'elle remplace — est donc une borne haute.

**Et deux paragraphes de `docs/limites.md` portent encore les chiffres de
garantie d'avant la pondération du recensement.** Ils sont en zone `recit`,
vrais à leur date et gelés, ce qui est le régime voulu ; le contrôle de
fraîcheur passe donc, et c'est normal. Cela ne les rend pas citables dans un
document budgétaire : les valeurs à reprendre sont celles des tableaux
ci-dessus, et le tableau des trois conventions de la même section.

### 9. La suppression de la réversion n'est pas dans le programme écrit

Aucun scénario notionnel ne sert de pension de réversion : c'est le chemin de
la Suède, où un compte notionnel ne verse qu'à son titulaire, et c'est une
décision du dépôt de septembre 2026 plutôt qu'une phrase du programme. Elle est
**déduite** de la règle « aucun avantage non contributif », que la réversion
respecte mal : l'inventaire du dépôt la range parmi eux depuis toujours, et
elle est de très loin la première dépense non contributive du système. Cette
seule décision améliore le solde moyen de la proposition d'un peu plus d'un
point de PIB sur la projection, selon `docs/limites.md` : sans elle, la
variante rétroactive ferait nettement moins bien que le droit en vigueur, au
lieu de faire à peu près aussi mal. La convention italienne — le capital
du défunt se partage — reste calculable par `convention_reversion="servie"`.
C'est probablement la décision politiquement la plus lourde du dossier, et elle
mérite d'être écrite plutôt que déduite.

*Précisé le 31 décembre 2026.* Elle l'est depuis le 7 novembre (décisions 16 à
28 de `docs/feuille_de_route_programme.md`) : les réversions d'un décès d'avant
la bascule restent servies jusqu'à leur extinction, ce que la variante
rétroactive compte depuis ce jour, et un décès d'après n'en ouvre plus de
publique.

### 10. Le pilier capitalisé ne porte aucun aléa de marché

Les versements obligatoires du tableau E sont placés sur des titres sans risque
aux taux à terme de la courbe, servis en rente viagère selon la table de
mortalité du modèle, sous les frais du marché de 2025. Aucune variance de
rendement n'est modélisée : la rente affichée est une espérance servie comme
une certitude. `docs/limites.md`, section « Le pilier capitalisé : ce que sa
rente suppose », tient les réserves une à une.

### 11. Ce qui reste ouvert au registre de veille

`data/reference/legislation/veille.yaml` porte encore un **manque** — la table
de durée requise propre aux IEG — et un **à vérifier** : que les articles
`L. 161-17-2` et `L. 161-17-3` n'aient pas de version postérieure au 31 décembre
2025, à contrôler à chaque session par `python scripts/veille_droit.py`.

### 12. La TVA à taux unique est chiffrée en statique

*Ajoutée le 23 septembre 2026, et placée en dernier pour ne pas renuméroter
les autres, que le document cite par leur numéro.* Par son enjeu, elle serait
la première : 2,17 points de PIB, plus qu'aucune autre.
*Ajoutée le 23 septembre 2026, et placée en dernier pour ne pas renuméroter
les autres, que le document cite par leur numéro.* Par son enjeu, elle serait
la première : 2,17 points de PIB, plus qu'aucune autre. *Sans objet depuis le
24 septembre 2026, où la proposition a renoncé à la TVA à taux unique ; elle
reste pour la variante qui la porterait.*

Les assiettes sont celles du modèle de la TVA théorique de la DG Trésor
(Trésor-Éco n° 371, septembre 2025), qui publie ce que rapporterait en 2025 un
point de plus sur chaque taux ; le dépôt en retient le rendement **net**, qui
retire la TVA que les administrations paient sur leurs propres achats. Le taux
moyen des quatre taux sur cette assiette est de 15,46 %, et chaque point de
taux unique au-delà rapporte 0,38 point de PIB. `src/retraite_notionnelle/donnees/tva.py`
tient le calcul. Ce qu'il ne compte pas :

- **aucun effet de volume** : le Trésor le dit de ses propres chiffres, « hors
  effets induits sur les comportements de consommation » ;
- **une répercussion intégrale et symétrique** dans les prix, alors que les
  baisses de TVA passent moins dans les prix que les hausses ;
- **aucun effet de prix sur les dépenses indexées** : à 20 %, l'alimentation
  prend 13,7 %, les médicaments remboursables 17,5 %, et toute pension ou
  prestation qui suit l'indice des prix suivrait ;
- **une assiette tenue à sa part de PIB de 2025**, 38,4 %, comme la
  consommation qui la fait ;
- **les arrondis du Trésor**, au dixième de milliard par taux, qui laissent le
  taux moyen entre 15,3 et 15,6 %.

La directive européenne sur la TVA le permet : elle exige un taux normal d'au
moins 15 % et laisse les taux réduits facultatifs.

### 13. La taxe sur la valeur du terrain est chiffrée sans abattement, sur un rendement supposé

*Ajoutée le 9 novembre 2026, avec la part de TVA gardée et le point de LVT.*
Par son enjeu, elle passe toutes les autres : 1,31 point de PIB chaque année.

L'assiette est celle des terrains bâtis des ménages et des sociétés fin 2025,
6 091 Md€ (Insee, patrimoine national, données provisoires de juillet 2026).
La taxe se capitalise dans le prix du terrain, qui contient déjà la taxe
foncière d'aujourd'hui — 42,9 Md€ en 2024, 0,32 % de l'immobilier privé : à
2 %, le prix baisse de 36 % et la taxe rapporte 78 Md€, dont la moitié aux
retraites. `src/retraite_notionnelle/donnees/lvt.py` tient le calcul, et
l'étude est `docs/feuille_de_route/186/2026-11-07-recettes-tva-lvt.md`. Ce
qu'il ne compte pas :

- **le rendement locatif du terrain n'est pas mesuré** : le chiffrage le prend
  à 3 %, l'étude de 2,5 à 4 %, et le point des retraites vaut alors de 1,2 à
  1,4 point de PIB ;
- **aucun abattement** sur la résidence principale, **aucun plafonnement** au
  revenu — que le Conseil constitutionnel exigerait d'un impôt annuel sur un
  patrimoine (décision 2012-654 DC) —, aucune exonération, et un recouvrement
  complet : le Parti libéral a remis l'abattement et le plafonnement à plus
  tard, et tous deux baisseraient le produit ;
- **une capitalisation complète et immédiate**, que l'étude publiée sur le
  Danemark trouve, et qu'un document de travail de 2024 conteste ;
- **une entrée en vigueur dès la bascule** (décision 81), quand la France n'a
  pas la valeur du terrain de chaque parcelle et que le Danemark a mis plus de
  dix ans à refaire les siennes ;
- **un produit tenu à sa part de PIB de 2025**, quand le prix des terrains a
  baissé de 11 % de 2022 à 2024 ;
- **ce que la baisse des prix fait ailleurs** : aux droits de mutation des
  départements, et aux communes, qui recevraient 39 Md€ au lieu de 42,9.

La part de TVA gardée, 0,36 point de PIB en 2026 et 0,34 ensuite, est la
compensation de la réduction générale à l'Agirc-Arrco : aucune source ne
publie ce que la caisse reçoit seule, et le dépôt la déduit de ce que la
réduction efface hors des régimes de base, publié de 2024 à 2027 (Commission
des comptes de la sécurité sociale, octobre 2026 ;
`src/retraite_notionnelle/donnees/compensation_agirc_arrco.py`). Au-delà de
2027, elle garde sa part de PIB. **Elle s'ajoute aux 18 %**, que le chiffrage
prélève sur toute l'assiette comme si l'État compensait tous les allègements
(décision 96) : le Parti libéral l'a tranché le 9 novembre 2026 (décision
105). L'État verse donc la cotisation que les allègements effacent, et la
TVA de l'Agirc-Arrco en plus ; comptée dans ce versement, elle laisserait le
solde moins bon de 0,36 point.

*Sans objet depuis le 1er janvier 2027* : la décision 155 coupe cette TVA dès
2026, et l'Agirc-Arrco vit de ses cotisations et de ses réserves jusqu'à son
entrée au compte, en 2030.

Et une borne qui vaut pour tout le document : **le contrefactuel ne peut jamais
valoir mieux qu'« estimé ».** La dépense observée est certifiée, recontrôlée
contre l'API de son producteur ; le rapport de masses qui la corrige ne l'est
pas et ne peut pas l'être, aucune institution ne publiant ce qu'un système qui
n'a pas existé aurait coûté.

## Reproduire ces chiffres

```bash
pip install -e '.[dev]'
python scripts/chiffrage_plf.py             # réécrit ce document et la série
python scripts/chiffrage_plf.py --verifier  # échoue s'ils sont périmés
python scripts/proposition_prospective.py   # les deux variantes, années clés
python -m pytest tests/test_cout.py         # ce qui tient les agrégats
```
