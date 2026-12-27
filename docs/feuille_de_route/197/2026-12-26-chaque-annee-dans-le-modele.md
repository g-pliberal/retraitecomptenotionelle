# Le coût réglé sur chaque année : dans le modèle (action 197, 26 décembre 2026)

L'essai du même jour est entré dans le modèle, et la pension des fonctionnaires avec lui. La page
« Coût » ne s'accroche plus à l'année 2025 : chaque année y a son réglage, au passé comme à
l'horizon.

**1. Le poids de chaque groupe de régimes** (`cout._poids_par_groupe`). Chaque année, les poids des
cas types se règlent pour que les six groupes — régime général et alignés, autres non-salariés,
complémentaires, État, CNRACL, régimes spéciaux — pèsent ce qu'ils coûtent cette année-là. De 1990
à 2024, leur dépense évolue comme dans les comptes de la DREES (`depenses_retraite_regimes.csv`),
que l'essai jugeait meilleurs que les comptes du COR, et qui remontent vingt ans plus haut ; à
partir de 2025, elle est celle que le COR projette. Le niveau de 2025 est celui du COR des deux
côtés. Hors de ces années, le réglage de la plus proche.

**2. Le traitement des fonctionnaires, année par année et caisse par caisse**
(`DonneesMacro.traitement_indiciaire_relatif`). La pension d'un fonctionnaire se calcule sur son
traitement, qui décroche du salaire moyen. Le modèle lisait ce décrochage sur une figure du COR, de
2019 à 2024, les trois versants réunis, et le tenait constant avant. Il le mesure maintenant chaque
année de 2000 à 2025, à part pour les civils de l'État, les militaires et la CNRACL : l'indice moyen
des pensions mises en paiement dans l'année, fois la valeur du point, rapporté au salaire moyen.

- *L'indice* : les séries longues de la DGAFP de 2000 à 2015 (figure 5.3-2), le jaune pensions
  annexé au PLF 2027 ensuite (tableau B-14). Les deux se recoupent de 2016 à 2020.
- *Une rupture que personne n'annonce dans les séries* : depuis 2013, l'indice de l'État laisse de
  côté les pensions portées au minimum garanti (jaune, tableau 97, note 1). Pris tel quel, il
  montait le traitement des militaires d'un dixième en un an ; un test de vraisemblance l'a vu. Le
  modèle remet ces pensions, par leur part de l'année (tableau B-21) et leur indice de 2025
  (tableau 83). La preuve : de 2010 à 2012, l'indice des civils se publie des deux façons, et le
  calcul mène de l'une à l'autre à 0,2 % près.
- *Avant 2000, l'année 2000 est reconduite.* Le jaune donne l'indice de 1992, sans en dire le champ.
  Essayé : la pension moyenne des civils de l'État croîtrait de 1,0 % de 2010 à 2024, prix déduits,
  quand la DREES la voit reculer de 1,9 %, comme le modèle qui reconduit 2000.

**Ce que ça déplace**, avant et après :

| | Avant | Après |
|---|---|---|
| Dépense refaite contre dépense observée, 2009, la pire année depuis 2000 | −9,7 % | −6,3 % |
| 2000 | −2,4 % | +0,2 % |
| 1990 | −6,0 % | −9,7 % |
| Pension moyenne par retraité contre celle de la DREES, 2004-2024 | de −4,7 à +0,6 % | de −0,7 à +1,9 % |
| Dépense de l'État en 2070, contre le COR | +20,4 % | +3,6 % |
| CNRACL | +8,3 % | +3,6 % |
| Régimes spéciaux | −6,2 % | +3,4 % |
| Masse du système actuel en 2070, contre le COR | +4,6 % | +3,6 % |
| Solde moyen de la proposition, 2026-2070 | +0,29 point de PIB | +0,23 |
| Sa dette en 2070 | −13 % du PIB | −8 % |
| La même, si l'écart au COR était propre au système actuel | +1,5 % | +1,2 % |
| Bénéficiaires de sa garantie vieillesse en 2030 | 8,87 millions | 8,92 |

Le système actuel ne bouge pas : sa dépense est celle du COR. L'écart entre les deux lectures de la
dette de la proposition, qui dit ce que la prévision a d'incertain par la faute de la grille, passe
de quatorze à neuf points de PIB. 1990 recule : le réglage de l'essai y gardait la dépense de 2010.

Aucune des 1 035 simulations témoins ne bouge : le simulateur ne prend pas ces conventions. Seule
la ligne « vraiment payé » y change, qui lit le coefficient d'équilibre du système : celui de la
proposition perd un point au plus bas, 0,96 en 2026 au lieu de 0,97.

**Les contrôles, sur des chiffres qui n'entrent pas dans le calcul.** La pension moyenne que la
DREES relève à chaque caisse (`pensions_moyennes.csv`) : le modèle sert aux civils de l'État et aux
militaires la leur à 3 % près, chaque année de 2010 à 2024, quand il était un huitième à un
cinquième trop bas en 2010. Celle de la Cnav a pris la bonne pente : +9,4 % de 2004 à 2018, prix
déduits, +9,8 % dans le modèle, contre +15,7 % quand tout pesait comme en 2025. Le jaune : les
pensions en cours en 2016, de 10 à 16 % trop basses, sont à 3,5 % près (tableau A-4). Cinq
confrontations au panorama de la DREES ont rougi `main` à l'envoi, que ni les tests rapides ni le
filet ne jouent : remesurées le 27 décembre. L'une disait la pension de l'État civil de 5 % trop
basse en 2024 ; elle est la publiée, à 1 % près.

**Trois phrases du site** que ces chiffres rendaient fausses ont été corrigées, leur test d'abord :
la page « Coût » disait les poids réglés sur 2025 ; elle disait « de 2026 à 2032 » d'années qui ne se
suivent pas ; et le simulateur, « n'en paient que 100 % » quand il manque 6 € par mois.

**Ce que l'action laisse ouvert**, relevé en route :

- La pension que la grille sert à un retraité de la CNRACL reste de 21 à 24 % sous la vraie, toutes
  les années : la pente est bonne, le niveau non. Le cas type sédentaire en est la cause. Aux
  départs de 2025 (jaune, tableau B-5, avantage principal), l'agent actif de la grille est à 3 % du
  vrai, 1 530 € contre 1 578 ; le sédentaire est à 1 110 €, quand ceux qu'il représente en touchent
  1 325 en moyenne. Il a pourtant leurs services et leur indice moyens. La piste : un seul agent ne
  rend pas leur diversité. Plus d'un quart de ces pensions sont portées au minimum garanti, plus
  d'un quart ont une surcote, de 154 à 213 € par mois, et les services vont de 90 trimestres aux
  sédentaires ordinaires à 116 aux carrières longues. Des retraités nés en 1953, 22 % ont le minimum
  garanti à la CNRACL (panorama de 2026, fiche 8, tableau 2) ; aucun dans la grille.
- Quatre pensions moyennes n'ont pas la pente de la DREES, prix déduits : la complémentaire des
  indépendants (−6 % de 2013 à 2024, +49 % dans le modèle), celle des exploitants agricoles (+72 %
  de 2014 à 2024, +10 %), leur retraite de base (+5 % de 2004 à 2024, +14 %) et la SNCF (+16 %,
  +2 %).
- La part de la réversion avant 2010 et les effectifs des caisses avant 2004 restent ceux de la
  première année publiée ; la distribution des pensions est celle de 2020, la seule que la DREES
  publie ; et la dépense reste ancrée sur 2024.
- La DREES publie aussi la pension moyenne par âge, caisse par caisse : elle dirait ce que la grille
  sert de trop aux générations anciennes.
