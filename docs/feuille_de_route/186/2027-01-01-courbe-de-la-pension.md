# La courbe de la pension, au simulateur

**Fait, au 1er janvier 2027.** Le propriétaire, le 31 décembre 2026 : « plutôt facile
à montrer sur une courbe mais dur à montrer quelque chose d'aussi compliqué dans le
simulateur car les gens ne retiennent qu'un chiffre ». Depuis que la proposition va
au compte par étapes, son grand chiffre est celui de l'arrivée : ni ce qu'un
retraité touchera en 2026, ni ce que les salaires y ajouteront ensuite.

La page Simuler montre maintenant la pension de chaque année, jusqu'à 95 ans, sous
le système actuel et sous la proposition, et dit l'écart au bout des étapes puis à
90 ans, ou l'année où la proposition passe au-dessus.

- *Pour qui passe par étapes* — les retraités, et qui part avant que toutes ses
  caisses ne soient au compte depuis cinq ans —, la courbe est ouverte, juste sous le
  résumé. Le résumé dit aussi de quelle année sont les salaires de son grand chiffre.
- *Pour les autres*, le montant unique est juste dès le départ : la courbe attend dans
  un dépliant, avant celui du cumul.

## Ce que lit un retraité

Salarié du privé à 1,2 fois le salaire moyen, parti en avril 2017, nets par mois, en
euros de 2026 :

| | Avant | Maintenant |
| --- | --- | --- |
| Système actuel | 2 250 € | 2 250 € chaque année |
| La proposition | 1 613 € | 2 149 € en 2026, 1 813 € en 2030, 1 763 € en 2034, 1 915 € en 2045, à 90 ans |
| L'écart | 637 € | 101 € en 2026, 487 € en 2034, 335 € à 90 ans |

Une petite pension lit l'inverse : partie à 63 ans avec moins de 400 € par mois, elle
touche la garantie de 1 050 € à 65 ans, quand l'ASPA la porte à 1 044 €.

## Ce que le calcul fait

- *Le système actuel* (`cheminDuSystemeActuel`, `moteur/js/cycle-de-vie.js`) : la
  pension affichée, menée par les prix (article L. 161-23-1), et l'ASPA les années où
  le foyer y a droit, à partir de 65 ans. Il suit le droit, et verse ce qu'il promet :
  la bulle de la courbe dit que ses recettes n'y suffisent pas.
- *La proposition* (`cheminDeLaProposition`, `moteur/js/revalorisation.js`) : celle que
  le coût emploie déjà, étapes, garantie et fonds de 1 % compris. L'épargne volontaire
  n'y est pas. La rente des 5 % obligatoires est fixe en euros.
- Les montants du résumé sont des points de la courbe, et un test le tient.

Le cumul, lui, garde des pensions au pouvoir d'achat constant pour les quatre
systèmes ; il disait que « le moteur ne simulait aucune revalorisation » après le
départ, ce qui n'est plus vrai, et renvoie maintenant à la courbe.

## Corrigé en passant

- *La Banque de France* garde ses pensions, sa caisse ayant 13,4 Md€ de réserves
  (décision 69). Le résumé disait celle de ses retraités « recalculée sur ce qui a été
  cotisé », « par étapes », pour arriver au même montant, 3 385 €, et qu'il y manquait
  388 € par mois. Il dit maintenant qu'elle ne change pas, et ne lui compte plus le
  manque du système.
- *Un maître du privé* lisait que sa complémentaire restait à part : c'est sa retraite
  additionnelle. L'Agirc-Arrco, sa complémentaire, entre au compte en 2030.

Le résumé et la courbe de 176 pages, un retraité et un actif par statut, comparés avant
et après : seuls ces deux cas changent.

## Ce qui reste possible

Refaire le cumul sur ces pensions de chaque année. Il compte aujourd'hui trop peu la
proposition : à 90 ans, 4 % de moins pour une carrière au salaire moyen partie en 2040,
14 % pour le retraité ci-dessus, et la page le dit. Les systèmes 2 et 3, dont la
pension suit aussi les salaires, en bougeraient avec elle : ils sont théoriques, et
leur calcul est en cours de relecture.

*Suite du 1er janvier 2027.* La suite de GitHub a vu rouge sur la courbe : un retraité
qui saisit sa pension lisait la courbe avant le revenu que cette pension suppose, la
réponse à sa question. Ce revenu passe maintenant juste sous le résumé, la courbe après.
