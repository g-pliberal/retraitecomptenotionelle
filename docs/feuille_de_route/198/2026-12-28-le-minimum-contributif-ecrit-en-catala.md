# Le minimum contributif écrit en Catala, et ce que l'essai a trouvé (action 198, 28 décembre 2026)

La règle a été écrite une seconde fois, en Catala, d'après les textes seuls, sans lire notre calcul ;
contrôlée sur les exemples publiés ; puis comparée au moteur sur des dizaines de milliers de carrières
tirées au hasard. Les deux versions divergeaient en cinq endroits, et le moteur avait tort aux cinq. Un
relecteur qui n'avait écrit ni l'une ni l'autre a trouvé quatre erreurs de plus, dont une que les deux
partageaient. Toutes sont corrigées. Le site calcule encore avec notre version.

**Ce qui était faux.**

1. *Les minimums de plusieurs régimes, de décembre 1984 à 2003* (L. 173-2 d'alors, R. 173-6 à
   R. 173-14). Le total des pensions portées à un minimum ne passait pas le plus élevé des minimums
   entiers. Le moteur n'y comptait ni le minimum garanti des fonctionnaires, ni les pensions déjà
   servies, et partageait mal entre trois régimes. La fiche disait n'avoir trouvé aucun exemple
   publié : la circulaire ministérielle n° 84/22 en chiffre dix, tous rejoués maintenant.
2. *Le minimum garanti des fonctionnaires d'avant 2004.* C'est le traitement d'un indice, que le
   décret n° 85-1148 porte de 194 à 216 selon la date (article 7, second alinéa) : le moteur prenait 216
   à toutes. La RATP, l'Opéra, la Comédie-Française et les ouvriers de l'État suivent.
3. *Les parents au foyer, depuis septembre 2023.* Les trimestres que la CAF valide entrent dans la
   majoration du minimum. Le moteur en ôtait ceux que l'assuré cotisait la même année dans un autre
   régime : c'est la règle du seuil de 120 trimestres, non celle du calcul.
4. *Deux barèmes de décembre 2026* manquaient : le plafond du 1er décembre, 1 468 € par mois, et les
   minimums du 1er janvier 2027, 9 445,78 € et 11 289,78 € par an.

**Ce que la relecture a ajouté.**

- *L'erreur commune aux deux versions*, que la comparaison ne pouvait pas voir : dès qu'une pension
  était servie, plus aucune de celles qui partaient ensuite ne gardait son minimum entier, quand
  R. 173-14 cherche le régime qui le garde parmi toutes.
- Avant 2004, le minimum garanti se lit au point du mois de la pension, et non à celui de janvier ; en
  1994, au point plus élevé des petits traitements. L'indice 196 vaut dès janvier 1985.
- La rente du fonctionnaire invalide d'avant 2004 s'arrête à dix fois l'indice 100, et non à dix fois
  son triple. Cela ne touche que des traitements de plus de 75 000 € par an.

**Avant et après**, en euros par an, au départ.

| Carrière | Avant | Après |
|---|---:|---:|
| 22 ans à l'État et 51 trimestres au privé, parti en juillet 2002, les deux pensions | 11 994,06 | 11 259,73 |
| 30 ans à l'État à petit traitement, parti en juillet 1995 | 10 346,94 | 9 792,41 |
| Au foyer et exploitant agricole de 1998 à 2003, parti en juillet 2026, régime général | 7 669,70 | 7 924,32 |
| 8 ans à l'Opéra, partie en janvier 1992 | 3 098,80 | 2 897,95 |

Neuf des 1 064 simulations témoins bougent, toutes des cultes, de 0,2 % : leur pension est le minimum
même, dont le montant de 2027 est publié. Dans le tableau des avantages, la ligne du minimum garanti
passe en 2024 de 6,6 à 0,3 million d'euros. Elle était déjà bien trop basse, faute d'un fonctionnaire
au minimum parmi les cas types (note du 27 décembre de l'action 197).

**La dernière comparaison**, sur 11 500 carrières, laisse cinq écarts, tous expliqués : deux viennent
de la part que la SNCF paie au titre de la coordination, que la version Catala n'écrit pas ; un, de la
pension de l'ancien invalide portée à l'allocation aux vieux travailleurs (L. 341-15), qui est une
autre règle ; deux, de l'outil de comparaison, qui se trompait de dernier régime à durées égales.

**Ce que la méthode voit, et ce qu'elle ne voit pas.** Ce n'est pas le langage qui a trouvé ces
erreurs, mais de relire la loi sans regarder le code, de rejouer les exemples publiés et de comparer.
Une loi mal lue se trompe en Catala comme en JavaScript. La version Catala d'une règle se relit donc
contre les textes, par un autre que son auteur, avant de remplacer la nôtre.

**Ce que cela laisse ouvert.**

- Ce que la version Catala n'écrit pas encore : les pensions d'avant le 1er avril 1983, celles qui
  comptent des périodes à l'étranger, les artisans et commerçants d'avant 1973, la part payée par un
  régime spécial, la fraction d'avant 1998 des cultes.
- L'indice du minimum garanti d'avant 1983, estimé, et le décret de février 1986 qui récrit l'article 7,
  à lire au Journal officiel.
- Le plafond du salaire des marins suit le même article 7, et garde l'indice 150 jusqu'au 7 février
  1986 : la même question de date s'y pose.
- Le SMIC de décembre 2026 et les autres barèmes de janvier 2027 : le SMIC, le plafond de la sécurité
  sociale, la revalorisation des pensions.
