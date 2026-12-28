# Les médecins : leur minoration tient à l'âge, et l'inapte ou l'ancien combattant ne la porte pas (action 193, 28 décembre 2026)

Suite de `2026-12-28-sans-reduction-avocats-et-liberaux-depuis-2004.md`, dont cette note reprend les restes.

**La règle.** La caisse des médecins (CARMF) sert deux retraites en plus de la base : la complémentaire et la prestation des
médecins conventionnés (ASV). Avant 2017, elle les dit entières « à partir de 65 ans quelle que soit la durée d'assurance » ; plus
tôt, « une minoration définitive de 5 % par année d'anticipation », que ne portent ni l'inapte, ni l'ancien combattant, ni le
grand invalide de guerre (diaporamas de la caisse, mars 2008 et assemblée générale de 2015). Depuis 2017, les mêmes ont 13 % de
plus dès soixante-deux ans (arrêtés des 1er et 21 décembre 2016, puis règlement de 2026, article 2), comme, à la complémentaire,
le médecin que la caisse pensionne pour invalidité (statuts, article 31 ; règlement, article 4), s'il n'a repris aucune profession
de santé (règlement invalidité-décès, article 2).

**Ce que le modèle faisait.** À l'ASV d'avant 2017 et à la complémentaire d'avant 2000, il servait la règle du régime de base : la
durée d'assurance annulait la minoration, et une carrière courte la portait jusqu'à l'âge du taux plein de cette base. Et il ne
dispensait personne, ni avant ni depuis 2017.

**La réversion.** Celle d'un médecin parti avant 2017 « n'est pas minorée par le coefficient qui a pu être appliqué » à sa
retraite ; celle d'un médecin parti depuis porte sa majoration à 15 % au moins (règlements de 2026, articles 16 et 6 ; rapport du
directeur de la caisse pour 2016). Le modèle reversait la pension telle que servie. Le minimum de 15 % se lit à la date de la
retraite de médecin, et non à celle d'une première pension prise ailleurs. La page dit maintenant, sous la pension du défunt, ce que
la réversion y ajoute.

**Ce qui bouge**, en euros bruts par an au départ, pour des hommes toujours au double du salaire moyen :

| | avant | après |
|---|---:|---:|
| parti à 64 ans en avril 2013 avec sa durée, entré à 22 ans, ASV | 15 202,94 | 14 442,79 |
| parti à 62 ans en septembre 2013, entré à 30 ans, ASV | 9 633,45 | 9 925,37 |
| parti à 62 ans en avril 2016, entré à 30 ans, ASV | 9 008,41 | 10 042,16 |
| le même, inapte, complémentaire | 11 158,57 | 13 127,73 |
| le même, inapte, ASV | 9 008,41 | 11 814,31 |
| inapte, 62 ans, avril 2018, complémentaire | 11 292,98 | 12 761,07 |
| le même, ASV | 10 364,21 | 11 711,56 |
| parti à 62 ans en avril 1990 avec sa durée, entré à 23 ans, complémentaire | 11 929,20 | 10 673,50 |
| vingt-sept mois en Algérie, 63 ans, avril 2003, complémentaire | 10 833,41 | 12 037,12 |
| interné enfant, 60 ans, avril 2003, complémentaire | 8 213,88 | 10 951,84 |
| pensionné pour invalidité par la caisse, 62 ans, avril 2018, complémentaire | 9 163,15 | 10 354,36 |

Et la réversion du conjoint, pour un décès le 10 septembre 2026 :

| | avant | après |
|---|---:|---:|
| médecin parti à 62 ans en juin 2014, entré à 30 ans, complémentaire | 6 647,04 | 7 820,04 |
| le même, ASV | 4 955,73 | 6 099,37 |
| médecin parti à 63 ans en juin 2020, entré à 30 ans, complémentaire | 8 134,99 | 9 017,10 |
| le même, ASV | 5 833,93 | 6 466,53 |

Six exemples que la caisse publie de 2015 à 2024 (la minoration à 62 ans, l'inapte avant et depuis 2017, le départ à 63 ans) entrent
dans `tests/temoins/exemples_officiels.yaml` ; le modèle les rend tous.

**Ce qui reste, lu au passage.** Les quatre premiers points sont chiffrés à la fiche `carmf_asv_minoration_enfants`.

- Ce que deviennent les 13 % de l'inapte parti après soixante-deux ans, quand la majoration de son âge les dépasse, le texte ne le
  dit pas : le modèle sert le plus fort des deux.
- L'ancien combattant doit remplir « les conditions de durée d'âge et de durée de service prévues par la loi n° 73-1051 » : le modèle
  y lit les âges que le code donne à cette loi à la date du départ, reculés depuis le 8 juillet 2024, et non ceux des décrets de 1974.
- De 1981 à décembre 1984, le médecin pouvait prendre ces deux retraites dès soixante ans, sans sa base, que la loi ne servait
  qu'à soixante-cinq ; le modèle, qui les ouvre avec elle, le fait attendre.
- Depuis le 29 février 2024, l'ancien combattant, le déporté et l'invalide de la caisse partent à soixante-deux ans ; le modèle, qui
  n'y sert que l'inapte, leur fait attendre l'âge légal de leur génération. L'ancien combattant libéral ou avocat de trente mois
  attend de même sa base (L. 643-3 et L. 653-2, IV ; D. 351-2).
- La caisse dit ses retraites dues au trimestre civil dès 2008 : l'action 192, étape 3, portera cette date avec celle de la base.
- La réversion des médecins morts avant le 18 juillet 2026 n'est pas servie, faute du texte des statuts ; la caisse publie pourtant
  sa règle, soixante ans, 60 % de la complémentaire et la moitié de l'ASV (« La CARMF en 2024 », p. 68).
- Les années passées à l'allocation d'invalidité de la caisse donnent des points d'ASV à qui était conventionné (règlement de l'ASV,
  article 4) ; le modèle n'en compte aucun.
- Les autres complémentaires de libéraux réduisent encore l'inapte, l'ancien combattant ou l'invalide que leurs statuts
  dispensent : Carpimko, Cipav, vétérinaires, experts-comptables, pharmaciens, notaires. Textes lus.
- Le départ anticipé des avocats et des libéraux handicapés (L. 653-2 et L. 643-3, III ; D. 653-5 et D. 643-12), et le taux plein à
  soixante-cinq ans des parents de trois enfants et des assurés handicapés à moitié (R. 653-2, R. 643-7), ne sont pas servis.
