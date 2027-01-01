# Les sommes des libéraux, la remise de 1991 à 1995 et les taux qui manquaient

Suite de `2027-01-01-les-taux-reellement-verses.md` : les deux points qu'elle laissait,
et ce qu'une relecture de tous les textes a trouvé de faux dans la table.

## Les libéraux versaient une somme, non un taux

Jusqu'en 2003, chaque section de la caisse des professions libérales appelait la même
somme à tous les siens : 7 448 F au médecin en 1984, qu'il gagne un salaire moyen ou cinq.
Le modèle prêtait à tous 8,5 % du revenu jusqu'à cinq plafonds. La table
`legislation/forfaits_verses.csv` porte la somme de chaque profession et de chaque année :
les décrets annuels de 1984 à 2003, et pour le médecin la série que sa caisse publie depuis
1949, l'ASV comprise. Le peintre et le compositeur, libéraux jusqu'en 1976, versaient 970 F
et 1 668 F en 1975 (rapport du Sénat n° 111, 1975-1976). Le 1,4 % du revenu dû depuis 1993
reste à la fiche `cnavpl`.

Scénario 4, carrière de 27 à 66 ans, pension nette par mois en euros constants.

| Profession, revenu en salaires moyens | Né en 1935 | Né en 1950 | Né en 1965 |
|---|---:|---:|---:|
| Médecin, 3 | 2 966 → 1 700 € | 3 250 → 2 593 € | 3 871 → 3 695 € |
| Dentiste, 2,5 | 2 510 → 1 522 € | 2 808 → 2 332 € | 3 141 → 3 037 € |
| Pharmacien, 2,5 | 2 806 → 1 783 € | 2 159 → 1 654 € | 2 262 → 2 140 € |
| Notaire, 4 | 5 377 → 3 682 € | 4 708 → 3 812 € | 4 633 → 4 376 € |
| Kinésithérapeute, 1,2 | 881 → 520 € | 912 → 759 € | 1 169 → 1 127 € |
| Architecte, 3 | 2 315 → 1 083 € | 2 600 → 1 964 € | 3 113 → 2 930 € |
| Architecte, 0,6 | 514 → 588 € | 590 → 775 € | 802 → 919 € |
| Sage-femme, 0,8 | 607 → 498 € | 727 → 776 € | 996 → 1 060 € |

Né en 1985, aucun ne bouge. Le libéral aisé perd ce qu'il n'avait pas versé ; le modeste
gagne, la somme étant la même pour lui.

## La remise de 42 F par mois

De février 1991 à août 1995, chaque assuré déduisait 42 F par mois de sa cotisation (loi
n° 91-73, article 28), à proportion de son temps de travail. `legislation/remise_forfaitaire.csv`
nomme les 21 régimes qui l'appliquaient, d'après le texte de chacun. Une carrière pleine y
perd 2 310 F, soit 2 à 4 € de pension par mois.

## Ce que la relecture a corrigé

Les 3 210 articles de l'index LEGI qui fixent un taux de cotisation vieillesse ont été
confrontés à la table datée du matin. Trois de ses dates étaient fausses : le décret
n° 91-159 change les taux des clercs de notaire, de leurs études et des collectivités
locales le 1er février 1991, non le 1er juillet. Et des taux manquaient :

- la Banque de France, où la fiche portait 7,85 % depuis 1930 : ce taux date de février
  1991 ; il était de 7 % en 1984, 7,7 % en août 1986, 7,9 % en juillet 1987, 8,9 % en 1989,
  et de 6 % avant 1984, par déduction ;
- la contribution de l'Opéra (depuis 1982) et de la Comédie-Française (depuis 1984), 7,20 %
  puis 8,80 % en février 1991, quand le compte leur prêtait la part d'un employeur privé ;
- les marches de 1986, 1987 et 1991 du personnel des caisses minières et du port de
  Strasbourg, les mêmes que celles de l'État.

| Statut, au salaire moyen de 21 à 64 ans | Né en 1935 | Né en 1950 | Né en 1965 |
|---|---:|---:|---:|
| Personnel de l'Opéra, scénario 4 | 972 → 904 € | 1 149 → 1 073 € | 1 244 → 1 201 € |
| Comédie-Française, scénario 4 | 972 → 917 € | 1 149 → 1 087 € | 1 244 → 1 201 € |
| Agent de la Banque de France, scénario 2 | 535 → 450 € | 544 → 505 € | 600 → 599 € |

Le système actuel ne bouge sur aucun des 1 076 témoins.

## Ce qui est estimé, et ce qui reste

- Les sommes des professions autres que le médecin avant 1984, et celles de 1989 et de
  1996 : la somme du médecin, au rapport des années lues voisines ; celles des artistes,
  au rapport de 1975.
- Les réductions accordées « sur demande » au libéral de revenu modeste ne sont pas
  appliquées, ni les dispenses des premières années d'exercice, que fixent des statuts de
  section non lus.
- La CARMF publie 8,3 % pour la première tranche de 2004, l'article D. 642-3 dit 8,6 % : le
  compte suit l'article.
- Le régime général avant 1966, et l'Arrco au-delà du taux obligatoire (action 182,
  étapes 3 et 6).
