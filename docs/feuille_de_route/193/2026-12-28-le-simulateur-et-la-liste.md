# Le simulateur et la liste des régimes disent la même chose (action 193, 28 décembre 2026)

Le propriétaire a demandé si le simulateur et la page « Les régimes de retraite » étaient cohérents. Chaque métier du
menu mène bien aux régimes que la page donne pour calculés. Quatre écarts étaient dans ce que l'un ou l'autre disait ;
ils sont corrigés, et aucun calcul ne bouge : les 1 064 simulations témoins sont identiques.

## Ce qui est corrigé

**Le simulateur prévient.** Dix régimes ouverts ne se calculent pas, et rien ne le disait à l'instant du choix : la
salariée d'un cabinet d'avocats prenait « salarié du privé » et lisait un total sans sa retraite Kerialis. Une ligne sous
le menu du métier les nomme maintenant, chacun lié à sa fiche. Elle ne paraît que pour les métiers concernés, et au
premier geste : devant l'exemple, que personne n'a choisi, elle se tait. Chaque fiche dit elle-même les métiers à avertir
(`statuts_avertis`, au bloc `caisse`), et un test refuse un régime ouvert non calculé qui n'en nomme aucun.

**Deux fiches disaient absent ce qui se calcule** : l'assurance volontaire des salariés expatriés, à la fiche du régime
général, et la réversion des veuves des ministres des cultes d'Alsace-Moselle. Là, seule la pension des orphelins manque.

**Kerialis est « pas encore calculé »**, et non plus hors champ. La loi l'impose à tout le personnel des cabinets
(n° 71-1130, article 46-1) : c'est du droit applicable. Sa fiche dit ce qu'il faut trouver pour le calculer.

**Quatre régimes passent de « calculé en entier » à « calculé en partie »** : régime général, salariés agricoles, retraite
additionnelle des fonctionnaires, électriciens et gaziers. Leur fiche citait déjà des règles absentes. Un régime n'est
« calculé en entier » que si aucune règle à lui ne manque à l'inventaire des règles, et un test le tient. La page dit la
réserve qui vaut pour tous : des droits communs à plusieurs régimes, comme les rachats de trimestres, ne sont pas comptés.

## Ce qui reste

- Calculer Kerialis : le prix et la valeur de ses points, ses taux, année par année, dans les avenants étendus de la
  convention collective des cabinets d'avocats et les rapports de la caisse ; puis un métier au menu.
- L'emploi repris après le départ n'a pas la ligne d'avertissement.
- Le régime des agents des ports autonomes est « pas encore calculé » à la liste, quand sa fiche dit qu'il n'a plus de
  carrière à simuler.

Tests : `tests/test_du_resultat_aux_fiches.py`, `tests/test_page_caisses.py`, `tests/test_ecrans.py`.
