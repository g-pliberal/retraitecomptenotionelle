# Les pensions déjà servies : la transition de la proposition, au calcul et sur la page Coût

**Fait, au 31 décembre 2026.** La proposition baissait d'un coup, en 2026,
toutes les pensions déjà servies, et les tenait ensuite sur les prix. Elle suit
maintenant les décisions du propriétaire :

- *Par cinquièmes* (87, 109, 113) : une pension prise avant 2026 passe en cinq
  ans de ce que le droit en sert à ce que le compte en aurait servi, à la baisse
  comme à la hausse. Une pension du régime général de 1 000 € que le compte
  servirait 600 € vaut 920, 840, 760, 680, puis 600 € de 2026 à 2030.
- *Chaque caisse à sa date* (37, 43, 71) : l'Agirc-Arrco garde ses pensions et
  sa valeur de service jusqu'à l'épuisement de ses réserves, en 2030, puis les
  baisse par cinquièmes jusqu'en 2034. Les pensions que l'État fixe baissent dès
  2026, même quand leur caisse reste à part.
- *La masse salariale dès l'entrée, sans limite de durée* (153) ; la règle de la
  caisse, le plus souvent les prix, tant qu'elle est à part.

La règle est écrite une fois, dans `moteur/js/revalorisation.js`, et ses choix
dans la fiche `transition_des_pensions_en_cours.yaml`. Les scénarios 1 à 5 ne
bougent pas d'un bit, ni la proposition avant 2026 : `revalorisation_stock` ne
gouverne plus que les scénarios 3 et 5, que le site ne montre pas.

## Avant et après

Le solde est celui du régime unique, comme sur la page Coût ; la garantie
vieillesse, que le budget paie, est à part.

| La proposition | avant | après |
| --- | --- | --- |
| Solde en 2026, en points de PIB | − 0,46 | − 3,35 |
| 2027 ; 2028 ; 2029 | − 0,27 ; − 0,14 ; − 0,06 | − 2,56 ; − 1,90 ; − 1,31 |
| 2030 | − 0,13 | − 0,81 |
| 2040 | − 0,32 | − 0,84 |
| 2050 | − 0,23 | − 0,50 |
| 2070 | + 1,58 | + 1,58 |
| Première année à l'équilibre pour de bon | 2055 | 2056 |
| Solde moyen, 2026-2070 | + 0,13 | − 0,30 |
| Dette en 2070, en part du PIB | réserve de 3 % | 31 % |
| Coût des 18 %, en points de PIB par an | 2,4 | 2,8 |

Le système actuel, lui, garde un solde moyen de − 1,1 point et 66 % de dette en
2070. La dette de la proposition dépasse la sienne jusqu'en 2059.

La dépense de plus : 89, 72, 57 et 42 Md€ de 2026 à 2029, 260 en tout. Des
pensions plus hautes demandent moins de garantie vieillesse : 11, 9, 8 et 6 Md€
de moins, 33 en tout. Ensuite, une vingtaine de milliards par an jusqu'en 2045 :
la masse salariale, qui monte plus vite que les prix, et, jusqu'en 2033,
l'Agirc-Arrco, qui n'a pas fini de baisser.

**Pourquoi 2026 est si creux.** Les cotisations tombent à 18 % pour tous le
premier jour (111, 139) ; les pensions, elles, n'ont fait qu'un cinquième du
chemin, et celles de l'Agirc-Arrco rien. Le régime unique emprunterait 100 Md€
en 2026, contre 5 au système actuel.

## Les mesures faites hors du modèle, retrouvées

- *Les cinquièmes seuls* : 84, 62, 40 et 20 Md€ de 2026 à 2029, 205 en tout,
  contre 91, 65, 42 et 20, soit 218, annoncés. Le modèle compte, génération par
  génération, qui était parti avant 2026 : lui seul baisse par étapes.
- *La masse salariale seule* : l'équilibre en 2056 et − 0,10 point de moyenne,
  contre 2056 et − 0,11.
- *Ce que les deux ne comptaient pas* : l'Agirc-Arrco laissée à elle-même
  jusqu'en 2030 ajoute 44 Md€ de 2026 à 2029, puis 42 de 2030 à 2033.

**Une erreur trouvée au passage**, dans la variante prospective du chiffrage
pour un projet de loi de finances, que le site ne montre que par un chiffre. Elle
laisse aux retraités leur pension d'aujourd'hui, mais sa garantie vieillesse
regardait une pension d'un cinquième plus haute. Elle regarde maintenant celle
qui est servie, et coûte 0,86 point de PIB en 2026 au lieu de 0,66.

## Sur le site

La page Coût, la cascade (une marche « Baisse par étapes »), l'accueil, la
Méthode et le simulateur disent la transition. Le grand chiffre du simulateur
reste la pension du compte, au bout des étapes, et il dit l'année où elle est
atteinte : un salarié du privé de 1 600 € nets, parti en 2017, est à 1 319 € en
2034. Deux réglages du simulateur sont partis, qui ne changeaient plus rien à
aucune page : la règle des pensions en cours et la part reprise sur la
succession. Une adresse qui les porte les garde.

## Ce que le calcul laisse de côté

- *Les pensions nouvelles d'une caisse à part* (86) et ses cotisations (40, 48)
  sont déjà au compte et à 18 %. L'Agirc-Arrco servirait donc un peu plus
  jusqu'en 2030.
- *Les réversions déjà versées* restent sur les prix (16).
- *Le fonds de 1 %* (147) : l'étape suivante.
- *La courbe de la pension d'un retraité* dans le simulateur, au lieu d'un seul
  montant : celle d'après.

*Suite, le 1er janvier 2027* : les deux sont faits. Le fonds de 1 % est au calcul
(`2026-12-31-fonds-des-mauvaises-annees.md`), et la page Simuler montre la pension de chaque
année (`2027-01-01-courbe-de-la-pension.md`).

## Ce qui revient au propriétaire

- Les cotisations baissent d'un coup, les pensions par cinquièmes. Faut-il
  étaler aussi la baisse des cotisations, pour ne pas emprunter 100 Md€ la
  première année ?
  *Suite, le 1er janvier 2027* : il a répondu par une autre règle, les recettes de
  chaque caisse au même calendrier que ses pensions (décisions 154 à 156). Elle est
  au modèle, et change les chiffres de cette note
  (`2027-01-01-recettes-au-calcul.md`).
- Les réversions déjà versées suivent-elles la masse salariale, comme les autres
  pensions en cours (153), ou restent-elles sur les prix ?
