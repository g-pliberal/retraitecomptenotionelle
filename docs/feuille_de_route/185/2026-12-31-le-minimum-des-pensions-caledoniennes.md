# 185 : fonctionnaires de Nouvelle-Calédonie, le minimum de pension et le point d'indice

Écart 21 de l'action, suite de
`2026-12-31-la-retenue-des-pensions-caledoniennes.md` : deux règles de la caisse
locale de retraites que le modèle ne calculait pas.

- **Le minimum.** Une pension complète ne descend pas sous 80 % du traitement de
  l'indice 230, indemnité de résidence de 73 % comprise : 1 506,57 € bruts par
  mois depuis juillet 2023, les 179 782 francs que la caisse publie. Pour une
  pension prise depuis mars 2014, il est entier dès trente-trois annuités et
  demie, et de 3 % par annuité en deçà : 903,94 € après vingt ans. Avant, entier
  dès vingt-cinq, 4 % en deçà. Ce que la caisse retient de toutes ses pensions
  s'y arrête, au départ comme chaque année.
- **L'ordre des seuils.** La loi du pays n° 2014-5 les écrit à l'envers, le
  minimum entier aux carrières courtes. La caisse, sur sa page, les applique
  dans l'ordre : le modèle la suit. Reste à savoir si la loi a été corrigée depuis.
- **Avant juillet 2003**, l'indice minimum n'est pas connu : le modèle ne sert
  aucun minimum, et la page le dit à qui est parti alors.
- **Le point d'indice.** Ces pensions montaient comme celles du régime général.
  Elles suivent désormais le point des fonctionnaires calédoniens, qui n'a gagné
  que 1 % depuis février 2017, en juillet 2023. Il est relevé de 2010 à 2026 au
  simulateur de salaire de la direction des ressources humaines ; avant, c'est
  celui de l'État, à chacun de ses relèvements (`point_indice_releves.csv`,
  prolongé de 2004 à 2023, chaque valeur lue dans LEGI). Le dernier traitement
  est mené à la valeur du jour du départ.

**Exemples.** Né en janvier 1958, au salaire moyen, parti en janvier 2018 à
60 ans : 2 482,34 € bruts par mois en 2026, au lieu de 2 872,59. Né en janvier
1964, à deux cinquièmes du salaire moyen toute sa carrière, parti en janvier
2026 à 62 ans : 1 506,57 € au lieu de 1 250,78.

**Ce qui bouge.** Sur 1 064 carrières témoins, celles du statut
`fonctionnaire_pacifique` : la pension d'aujourd'hui des quatre parties de 1989 à
2019 perd de 13 à 26 %, et la pension au départ de trois d'entre elles de 0,3 à
1,2 %. Toutes sont au salaire moyen, carrière entière : aucune n'est au minimum.

**La relecture** par un second Opus 5.6, en trois passes, a refait les montants à
la main et n'a vu bouger aucun autre régime. Elle a apporté le point du jour du
départ, le minimum de qui a servi jusqu'à 65 ans sans avoir quinze ans de
services, la réserve de la page et plusieurs lectures à déclarer dans les fiches.

**Reste.** Juridoc et le site de la caisse ne répondaient pas : la page de la
caisse n'est lue que par les extraits d'un moteur de recherche, et le code, par
la lecture du 24 novembre. À relire : Lp. 221-2 et Lp. 232-3, et l'indice minimum
d'avant 2017, supposé de 218 jusqu'en 2005 et de 230 depuis 2006. Le modèle ne
calcule pour cette caisse ni la réversion, ni l'invalidité, ni la majoration pour
enfants, et sert encore une pension sous quinze ans de services, où la caisse
rembourse les cotisations. Le reste de l'écart 21 demeure. Fiches
`clr_nouvelle_caledonie_minimum_de_pension` et
`clr_nouvelle_caledonie_revalorisation_des_pensions`.
