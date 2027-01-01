# Étape 4 : les deux éditions du site se fabriquent côte à côte

Une association ou un journal peut désormais ouvrir un simulateur sans parti : huit pages
dans `neutre/`, qui s'ouvrent sur le simulateur et comparent trois systèmes, le système
actuel et les deux comptes théoriques. Rien n'y mène encore depuis le site du parti, et ses
pages demandent à ne pas être référencées : son nom, son adresse et qui la tient se décident
à l'étape 6.

## Ce qui change

- `construire_pages.py` écrit les deux éditions des mêmes sources, chacune dans son
  processus node. Dans `pages.js`, un passage qui ne vaut que pour une édition le dit là où
  il est, par `surLaProposition(pour le parti, pour la neutre)`.
- L'édition neutre reçoit le paquet de données sans la proposition (`paquetDeLEdition`) :
  son moteur ne la calcule pas, et ne peut donc pas la montrer.
- Ses couleurs et sa police sont dans `moteur/theme-neutre.css`, qui ne redéfinit que les
  variables de la feuille de style.
- « Les risques » dit les mêmes faits sans plaider. La part des recettes que le coût des
  systèmes théoriques retient ne dépend plus de la proposition (`agregats.py`).

## Ce qui était faux, et se corrige aussi chez le parti

- « Les plus pauvres y perdent le plus » : l'étude citée mesure le contraire, un rendement
  de 1,53 % pour les moins diplômés et de 0,98 % pour les plus diplômés. Le titre dit
  désormais ce que le paragraphe montre : ils touchent leur pension moins longtemps.
- « Le coût du travail le plus élevé de l'OCDE » : la page elle-même donne la France
  troisième sur trente-huit.
- « Aucune juridiction française n'a jamais reconnu un tel droit » : le Conseil d'État voit
  un bien protégé dans un supplément de pension déjà accordé, sans droit au maintien des
  règles (28 juillet 2011, n° 327174, lu sur la décision).
- Le libellé « Triple lock inversé (règle demandée) » datait du premier cahier des charges ;
  la proposition suit la masse salariale. Il dit ce que la règle retient, le plus bas des
  trois taux.

## Ce qui a été vérifié

- Aucun mot du parti dans les huit pages neutres ni dans les résultats de six carrières
  (`tests/test_editions.py`), et chaque phrase forte a son entrée au catalogue des
  affirmations.
- Les scénarios 1 à 5 sont les mêmes dans les deux éditions sur les 1 076 carrières
  témoins, à l'égalité stricte ; la suite en rejoue une part
  (`tests/js/proposition-branchee.test.js`).
- Les pages du parti ne bougent que par les quatre corrections ci-dessus.
- Dans un vrai navigateur, au téléphone et au bureau, rien ne déborde et les trois systèmes
  se lisent d'un seul regard (`tests/test_ecrans.py`).

## Ce qui reste

1. Le second accord du propriétaire, avant que l'édition neutre ait un nom, un tenant, une
   licence et une adresse (étapes 5 et 6).
2. L'adresse du dépôt, dans le pied, et `docs/limites.md`, que les pages neutres citent,
   parlent encore du parti.
3. Le bloc de données brutes des résultats garde les champs vides du pilier capitalisé et
   de la garantie vieillesse : ils partent avec l'étape 5.
