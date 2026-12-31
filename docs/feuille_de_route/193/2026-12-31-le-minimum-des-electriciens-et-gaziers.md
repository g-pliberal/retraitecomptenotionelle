# Le minimum de pension des électriciens et gaziers (action 193, 31 décembre 2026)

La fiche `minimum_pension_ieg` disait la règle absente depuis octobre. Le modèle servait donc trop peu aux petites
pensions de la branche, et aux survivants de ses agents qui ont peu d'autres ressources.

**La règle.** Depuis juillet 2008, une pension de la branche ne peut descendre sous 800, 900 ou 1 000 € par mois pour
quinze, trente ou trente-cinq ans de services. Revalorisés comme les pensions, ces montants sont en 2026 de
1 010,74 €, 1 137,10 € et 1 263,44 €. Le survivant d'un agent a le même minimum. Il reçoit en plus de sa moitié 4 % de
la pension de l'agent. Tout cela vaut tant que les ressources de l'année d'avant ne passent pas 25 001,60 € pour une
personne seule, 40 002,56 € pour un couple, plafonds de 2026. La caisse revoit donc ces droits chaque année, et le
modèle aussi (annexe 3 au statut national, articles 19, II, et 23).

Pension de la branche, en euros bruts par mois :

| Cas | En | Avant | Après |
|---|---|---|---|
| Dix-sept ans de services, parti en février 2015, comme dans l'exemple de la caisse | 2015 | 508 € | 856 € |
| Le même | 2026 | 601 € | 1 011 € |
| Dix-sept ans de services, parti en février 2005, avant la règle | 2026 | 570 € | 1 011 € |
| Trente et un ans à petit salaire, parti en février 2022 | 2022 | 940 € | 999 € |
| Seize ans, puis le privé, parti en février 2024 | 2024 | 484 € | 980 € |
| La veuve du premier, mort en mars 2026 | 2026 | 300 € | 1 011 € |
| La veuve d'un agent de carrière entière, sans autre ressource | 2026 | 1 313 € | 1 418 € |

- **Peu d'agents, beaucoup de survivants.** Au 1er janvier 2026, le minimum porte 97 pensions d'agents sur 136 001, et
  1 012 réversions sur 38 310 ; les 4 % vont à 6 169 réversions (annuaire statistique de la caisse, page 20).
- **Les 4 % peuvent se perdre.** La veuve d'un agent de carrière entière qui a elle-même 1 200 € de retraite les reçoit
  en 2026, année du décès, et les perd en 2027, quand sa réversion entre dans ses ressources.
- **Les ressources comptées** sont les salaires, les pensions, la fraction servie d'une retraite progressive, les
  réversions, et ce que la saisie déclare du conjoint. Un salaire repris après le départ suspend le minimum un an plus
  tard, et la page de résultats le dit.
- **La réversion se calcule sur la pension de l'agent sans son minimum** : le survivant a le sien, sur ses propres
  ressources.
- **Les garanties des autres régimes comptent désormais ce minimum** : le minimum contributif et les deux garanties des
  exploitants agricoles, dont le plafond regarde toutes les pensions, cèdent d'autant. Une retraitée née en 1950,
  seize ans dans la branche puis au privé, à petits salaires, gagne 588 € par mois de minimum de pension et perd 279 €
  de minimum contributif.
- **La hausse d'avril 2009 était fausse pour cinq régimes spéciaux.** Un arrêté du 30 avril 2009 leur a donné 0,4 %,
  et non le 1 % des autres : les industries électriques et gazières, la SNCF, la RATP, l'Opéra et la
  Comédie-Française. Leurs pensions d'avant avril 2009 baissent de 0,6 % : 1 503 € par mois en 2026 au lieu de 1 512
  pour un agent de la SNCF parti en février 2008.

Contrôles : les deux exemples que la caisse publie tombent juste au centime, l'assuré de dix-sept ans de services dont
les 500 € sont portés à 1 001,73 €, le minimum de 2025, et la réversion de 540 € portée à 1 010,74 €, celui de 2026
(`cnieg_minimum_de_pension` et `cnieg_minimum_de_pension_de_la_reversion`).
Un second Claude a refait la règle d'après les textes sur 1 129 carrières de la branche et 700 réversions, puis sur
425 carrières d'autres régimes, où seule la hausse de 2009 bouge ; les huit défauts qu'il a trouvés sont corrigés, un
test chacun.

Le code est dans `moteur/js/droit/minimum_ieg.js` et `moteur/js/droit/reversion.js` (`echeancesDesIeg`) ; la règle,
dans la fiche `minimum_pension_ieg`.

**Reste** :

- l'autre garantie de l'article 19, qui a maintenant sa fiche, `assiette_minimale_ieg` : à taux plein, la pension se
  calcule sur un salaire au moins égal à celui d'un coefficient du statut. Elle porte 4 655 pensions d'agents et 5 134
  réversions, bien plus que le minimum. Il y faut le salaire national de base de chaque année, dont on n'a que 2019,
  2020 et la hausse de 2026 ;
- les allocations de chômage, d'invalidité ou de préretraite de l'année d'avant, et les revenus du patrimoine, que la
  caisse compte dans les ressources et que le modèle ne compte pas ;
- ce que la caisse fait quand les ressources changent en cours d'année : le modèle attend le 1er janvier ;
- le survivant d'un agent dont le décès est à venir : le modèle garde le plafond de l'année courante, comme pour les
  réversions des autres régimes.
