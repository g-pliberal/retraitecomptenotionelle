# La pension militaire liquidée dès la radiation par limite d'âge

Le 5 décembre 2026, suite de la décote des militaires (79e36c2), règle 1 :
L. 24, II, liquide la pension du militaire « radié des cadres par limite
d'âge » sans la durée de services (1° pour l'officier, 2° pour le
non-officier ; avant 1982, la « jouissance immédiate » de l'officier radié
par limite d'âge, et de tout non-officier). Le moteur ne l'ouvrait dès la
radiation qu'avec dix-sept ou vingt-sept ans de services ; sinon, l'âge de
L. 25, ou l'âge légal sous quinze ans.

**Ce qui est fait.** `ouvrir.radieParLimiteDAge` : la radiation que
`limite_age.radiation` impose ; les services militaires, toutes catégories,
qui s'achèvent à la limite du dernier grade (fiche `limite_age_militaires`,
grade présumé) ou après, au mois ; ou qu'un autre métier suit l'année de la
limite, la radiation présumée à la limite. `droitMilitaire` l'ouvre alors
dès la radiation, quand elle vient avant l'âge de L. 25. Le droit à pension
(L. 6) reste filtré par le routage. Relu sur Fable 5.2 : trois points repris
(métier qui suit, sous-officier devenu officier, la doc) ; un, au
propriétaire (ci-dessous). Au passage, le test de 79e36c2 déclare le jour de
naissance : la garde des présomptions le faisait tomber (e0e0462).

**Ce qui bouge.** Le non-officier né le 15 janvier 1968, engagé en 2014 à
46 ans, radié à 58 ans avec douze ans de services : 9 034 € par an dès
février 2026 (75 % × 48/170), au lieu d'attendre l'âge légal, novembre 2031.
Aucun des 1 011 témoins de simulation ne bouge : sous les limites présumées
(58 et 59 ans), seul l'engagé depuis 2014 sans quinze ans est concerné.

**Au propriétaire.** Radié à sa limite après l'âge de L. 25, le militaire
garde l'année de cet âge pour sa durée requise ; celle de la radiation
donnerait, à l'officier né en 1966 radié à 59 ans, 170 trimestres au lieu
de 167 (22 345 € au lieu de 22 746 €, −1,8 %). Pratique de la caisse
inconnue.

**Ce qui reste** : la saisie du grade (cas C, le sergent radié à 47 ans) et
de la radiation par limite de durée ; les bonifications (L. 12, c et d).
