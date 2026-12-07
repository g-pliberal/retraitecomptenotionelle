# Les erreurs de classement des caisses

*Action 196, étape C (seconde moitié), 7 décembre 2026.*

**Ce qui est corrigé**, au titre de la règle 1, d'après le constat du même
jour (`notes/caisses-et-regimes/2026-12-07-constat.md`, dossier du projet) :

- la caisse des mines est la CANSSM (décret n° 46-2769), que la Caisse des
  dépôts gère par mandat : organisme `canssm`, opérateur `caisse_des_depots` ;
  la bulle des mines dit « géré par CANSSM » ;
- l'Urssaf et la CFE quittent le référentiel : elles encaissent, aucune ne
  sert de pension. Les micro-entrepreneurs pointent vers la Cnav et la CNAVPL,
  l'assurance volontaire des expatriés vers la Cnav ;
- la CPRP SNCF s'appelle CPRPF depuis le décret n° 2024-10 du 5 janvier 2024
  (JORFTEXT000048865493) ; le code `cprp_sncf` reste ;
- la ligne `fonctionnaires_pacifique` ne nomme plus que la Nouvelle-Calédonie ;
- la ligne `asv_conventionnes` ne compte plus que les médecins ;
- chaque organisme a sa `nature` : caisse, ensemble, l'État, opérateur,
  fédération, employeur. La liste de la page devient « Tous les organismes :
  76, dont 57 caisses », avec une colonne « Nature ».

**Pas fait.** Le nom de « L'État » (le SRE) : le renommer change le sigle que
la bulle des régies lit. Le régime des statutaires de la CANSSM reste à la
Caisse des dépôts, leur employeur depuis 2005. Le versant polynésien des
fonctionnaires (CPS ?) et le RNS de la CPS restent à vérifier. La liste unique
de textes par régime (première moitié de l'étape C) n'est pas commencée.

**Vérifié.** Six tests nouveaux ou changés vus rouges ; aucun témoin de
simulation ne bouge, seul le rendu de `/caisses` change ;
`pytest -m rapide` et `-m site` verts.
