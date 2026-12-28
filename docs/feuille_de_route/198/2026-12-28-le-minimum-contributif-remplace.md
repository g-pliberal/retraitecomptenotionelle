# Le minimum contributif du site est celui écrit en Catala (action 198, 28 décembre 2026)

L'ancien calcul est supprimé de `moteur/js/droit/completer.js`. La règle est dans
`catala/minimum_contributif/`, compilée dans `moteur/js/droit/minimum-compile.js` ; le
mode d'emploi est dans le `LISEZ-MOI.md` du dossier.

**Ce qui a été écrit** en plus de l'essai du matin : la pension minimum d'avant avril 1983,
les carrières à l'étranger, les artisans et commerçants d'avant 1973, la part que paie un
régime spécial, les cultes, la révision. Un second Opus 5.6, qui ne l'avait pas écrit, a relu
le tout contre les textes et trouvé trois erreurs, corrigées : la majoration de l'assuré
handicapé avant avril 2009, le III de D. 351-2-2 servi trop tôt, la date des montants des cultes. Après
sa relecture, la comparaison a fait retoucher quatre détails : les trimestres cotisés d'un régime
spécial plafonnés aux validés, la pension en points sans trimestre des artisans, la durée
totale d'une carrière à l'étranger, les trimestres ajoutés après soixante-cinq ans. Une seconde
relecture, sur ces quatre points, a trouvé deux erreurs de plus, corrigées : les trimestres ajoutés
après soixante-cinq ans manquaient à la durée totale d'une carrière à l'étranger (circulaire Cnav
n° 2004/20, § 6222), et l'arrondi entre trois régimes spéciaux n'était pas au trimestre le plus
proche. Chacun a son exemple dans `tests/`.

**La comparaison**, sur 25 000 carrières, a laissé moins de 200 écarts, tous expliqués par un texte. Contre
l'ancien calcul corrigé de ces points, il en reste un sur 9 600, expliqué.

| Ce que l'ancien calcul faisait mal | Texte | Effet |
|---|---|---|
| Une carrière à l'étranger ne comptait pas les trimestres français au-delà de la durée maximale | circulaire Cnav n° 2004/8, § 3251 ; n° 2005/36, § 331 | né en 1968, 184 trimestres français sur 196 : + 943 € par an |
| Le polypensionné parti après 65 ans perdait, dans la durée de son régime, les trimestres ajoutés | circulaire n° 2005/30, annexe | + 61 € par an sur un cas |
| Les trimestres cotisés ailleurs manquaient quand le régime avait tous les siens | circulaire n° 2005/30, § 512 et 513 | + 88 € par an sur un cas |
| Les cultes, jusqu'en janvier 2010, au barème du mois et non à celui du 1er janvier | décret n° 2006-1325, article 2, V | de − 0,2 à − 15 € par an |
| La part d'un régime spécial, en fractions de trimestre | circulaires de la coordination | 40 € par an au plus, dans les deux sens |
| La majoration de l'assuré handicapé servie en plus du minimum avant avril 2009 | L. 351-10 d'alors | servi moins |
| Les centimes : la Cnav tronque, et arrondit la part de chaque régime à quatre décimales | exemples de la Cnav | quelques centimes |

**Les tests qui restent.** `tests/js/ancien-minimum.json` garde des résultats de l'ancien
calcul, huit règles, 756 cas, et à part ceux qu'un texte corrige, avec ce texte ;
`tests/js/minimum-catala.test.js` les rejoue, avec les exemples des circulaires.
`tests/test_catala.py` arrête qui change une source sans la recompiler. Les exemples de
`catala/minimum_contributif/tests/` ne se jouent que par `faire.sh` : GitHub n'a pas le
compilateur.

**Ce que cela laisse ouvert.** Les périodes étrangères de moins d'un an, que la circulaire
n° 2005/36 néglige au prorata : la règle Catala les attend, le moteur ne les donne pas. La durée
de tous les régimes d'un polypensionné français parti après soixante-cinq ans ne compte pas les
trimestres ajoutés : les circulaires ne le disent pas, et le minimum en dépend. Le minimum propre à Mayotte ; la majoration exceptionnelle de
2023 ; les trimestres des parents au foyer dans le seuil des cultes ; les conjoints et la
tierce personne au plafond. `séquence de 1, n`, de la bibliothèque de Catala 1.3.2,
s'arrête à n − 1, contre sa documentation : à signaler à ses auteurs, si le propriétaire le veut.
