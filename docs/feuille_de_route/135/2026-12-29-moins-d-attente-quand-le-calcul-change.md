# Moins d'attente quand le calcul change

**Le 28 décembre 2026, la demande.** Le propriétaire : « Comment faire pour
accélérer ? J'ai l'impression qu'on perd un temps fou à attendre », puis « Est-ce
que l'architecture est la bonne ? ». Il accepte (« Oui ») de raccourcir la
vérification sans retirer un contrôle, et de faire repérer avant l'envoi les tests
de pages qu'un changement de calcul ou de barème peut casser.

**Où partaient les minutes.** Un envoi qui déplace des résultats mettait ce
soir-là de 24 à 35 minutes. Les mêmes calculs lourds se refaisaient deux ou trois
fois dans une course, et un échec les jetait. Une tranche de tests sur huit
tenait 15 minutes, les autres de 3 à 9. Une seconde vague suivait tout fichier
refait, fût-ce pour le poids d'un fichier imprimé sur une page.

**Le calcul et sa mémoire.** Les carrières de la grille se calculent en un tiers
de temps de moins, un coût complet en 36 secondes au lieu de 45, à résultats
identiques. La mémoire des calculs se garde après un échec, et passe d'une vague à
l'autre. `droit.json` se refait en 27 secondes au lieu de 97, `valeurs.json` en 65
au lieu de 93. Les calculs lourds de la fabrique partent ensemble, dès son début :
à mémoire vide, 337 secondes au lieu de 616.

**Une vague de moins.** Des 101 secondes vagues de décembre, une quarantaine ne
suivaient que de petits chiffres : poids de fichiers, décomptes, tableau de bord,
pages toutes faites. Chaque travail les refait d'abord (`regenerer.py --legers`,
dix secondes), et la première vague joue sur l'arbre qui se publie. La fabrique
refait-elle davantage, tout rejoue, comme avant. Et la première vague se partage à
son poids propre.

**Mesuré sur GitHub**, sur des envois qui ne déplacent aucun résultat : 11 min 20
quand tout se recalcule, 8 min 16 et 9 min 17 mémoire pleine. Un envoi qui en
déplace reste à mesurer, avec ses deux vagues.

**Avant l'envoi.** `pousser.sh` joue maintenant tous les tests courts, ceux dont
aucun cas ne passe la seconde sur GitHub, pages comprises : 15 000 cas, en trois à
quatre minutes, de front avec le filet. La liste des autres se relève à chaque
course, avec les durées (`.github/durees_suite.tsv`). Ils prennent la place de la
suite rapide, que la règle demandait pour un calcul. Des 57 envois de décembre qui
ont rougi `main` en touchant au calcul ou aux données, elle en aurait vu 34, dont 7
des 17 qui cassaient une page ; les tests courts et le filet, 43 et 12. Restent à
GitHub les tests dans un navigateur, les coûts et quelques tests longs.

Un échec n'arrête pas l'envoi quand le test compare un fichier que GitHub refait,
ou que `main` le porte déjà rouge : la session n'en répond pas. Au-delà de six
minutes, les tests courts s'arrêtent, et seul ce qu'ils ont déjà trouvé compte. Le
balayage des règles de chacun, le plus long du filet, passe de 67 à 47 secondes :
le pont garde la dernière carrière portée à un départ, et node, à qui l'on donne
plus de mémoire, la ramasse moins souvent.

**L'architecture.** Un seul calcul, une fabrique qui refait, des tests qui
contrôlent, un site qui ne change que sur une suite verte : elle est la bonne. Ce
qui coûtait, c'est de refaire le même calcul. Ne rejouer que les tests qui lisent
un fichier refait irait plus loin, mais une lecture oubliée laisserait passer un
envoi que la suite entière refuse : ce serait retirer un contrôle, ce que l'accord
exclut.

**La limite.** La mémoire se fie à l'empreinte de ce qu'un calcul lit. Qu'il lise
un fichier de plus, qu'elle ne compte pas, et une valeur ancienne reviendrait ; la
course de la nuit, sans mémoire, le verrait.
