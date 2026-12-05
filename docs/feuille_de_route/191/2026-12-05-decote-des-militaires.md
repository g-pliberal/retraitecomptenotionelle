# La décote des militaires : les deux régimes du II de L. 14

Le 5 décembre 2026, sur la question Q137 du lot du 4 décembre (présomptions du
dossier déclarées, chantier à lancer), règle 1 : le moteur appliquait à tout
militaire la décote propre aux militaires (dix trimestres au plus, comptée sur
les services). Le II de L. 14 donne celle des civils au militaire dont la
limite d'âge atteint cinquante-sept ans et qui est mis à la retraite à
cinquante-deux ans ou plus (cinquante-cinq et cinquante de 2004 à juin 2011,
puis la montée par génération des décrets n° 2011-754 et 2011-2103).

**Ce qui est fait.** `liquider.decoteDesCivilsDuMilitaire` choisit le régime
par la limite du grade à la radiation (fiche `limite_age_militaires`, grade
présumé : 58 ans au non-officier, 59 à l'officier) et l'âge à la radiation,
non à l'entrée en jouissance d'une pension différée, les âges comparés au
mois ; au régime du I, l'âge d'annulation est la limite diminuée des
trimestres de la loi n° 2003-775, article 66, III, jusqu'en 2019, vingt
trimestres au plus. Les deux tables de la fiche `decote_des_militaires`
entrent au paquet (`par_generation`, `tables_de_version.par_generation`).
`droitMilitaire` rend la catégorie et la radiation. Relu sur Fable 5.2 : trois
points repris (âge de radiation, comparaison au mois, le test de la surcote
reposé à 58 ans, la limite, où le sous-officier n'a ni décote ni surcote).

**Ce qui bouge.** L'officier né en janvier 1969, entré à 22 ans, parti à 55
ans avec 152 trimestres pour 166 : treize trimestres de décote, 22 576 € par an
au lieu de 26 957 € (−16,25 %). Né en janvier 1966, entré à 34 ans, radié à sa
limite de 59 ans : aucune décote, 22 746 € au lieu de 19 903 € (+14,3 %). Aucun
des 1 011 témoins de simulation ne bouge, aucune page.

**Ce qui reste**, du dossier des pensions militaires : la saisie du grade et
des bonifications de campagne et aériennes (deux champs, la page : à ne pas
mener pendant un autre chantier des pages) ; l'ouverture de la pension à la
radiation par limite d'âge (L. 24, II) ; les bonifications (L. 12, c et d).
L'âge d'annulation que `decoteOpposable` rend au militaire reste celui des
civils sédentaires : il sert encore la condition du minimum garanti, à
vérifier à part.
