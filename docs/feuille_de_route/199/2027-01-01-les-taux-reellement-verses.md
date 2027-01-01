# Les taux réellement versés, au jour de chaque changement

Le 1er janvier 2027, le propriétaire demande de différencier les régimes « sur leurs
spécificités », puis : « Il faut vraiment prendre en compte ce qui a été réellement
cotisé et ne pas sous-estimer ou surestimer », et « avoir ces informations en détails
pour tous les régimes avec les dates précises de modification ». C'est aussi l'action
182, renvoyée le 24 novembre 2026 après la note 0009.

## Ce qui change

Le compte notionnel lit une table datée, `data/reference/legislation/taux_verses.csv` :
276 lignes, 20 régimes, chacune avec son texte. Une année qu'un texte coupe reçoit la
moyenne de ses douze mois. La table se tait partout où la fiche dit le taux de toute
l'année. Le scénario 1 ne la lit pas ; la fiche de paie la lit, parce qu'elle prélève ce
que le compte reçoit. Elle évite les trois lots prévus en novembre : ni le découpage des
fiches ni la règle du 1er janvier ne bougent.

Elle porte aussi les taux qu'aucune fiche n'avait :

- la contribution de l'armateur, celle de l'étude de notaire, et les 1,60 % que
  l'exploitant minier doit sur tout le salaire depuis février 1991. Le compte prêtait au
  marin et au clerc la part patronale d'un salarié du privé ;
- les onze taux de la caisse de Nouvelle-Calédonie d'avant avril 2009, quand le compte
  portait 14 % depuis 1958 ;
- les taux du collaborateur d'exploitant agricole, sur son forfait, et l'assurance
  vieillesse individuelle des agriculteurs, due sur 800 SMIC horaires au moins.

Trois taux étaient faux dans les fiches. Celle des exploitants agricoles portait 8,5 %
jusqu'en 2002, puis 17,37 %, qu'aucun texte ne fixe : elle porte depuis 1993 la somme des
cotisations des décrets, 14,97 % cette année-là et 17,11 % de 2017 à 2025, la part due
sur tout le revenu à part. Celle des clercs de notaire donnait 11,3 % en 1988 au lieu de
10,9 %, la maladie du régime général ayant monté en juillet 1987.

## Avant et après

Scénario 4, au salaire moyen de 21 à 64 ans, pension nette par mois en euros constants.

| Statut | Né en 1950 | Né en 1965 | Né en 1985 |
|---|---:|---:|---:|
| Salarié non cadre | 1 394 → 1 396 € | 1 609 → 1 611 € | 1 663 € |
| Fonctionnaire de l'État | 1 741 → 1 743 € | 2 394 → 2 395 € | 2 098 € |
| Fonctionnaire territorial | 1 831 → 1 819 € | 2 168 € | 1 948 € |
| Exploitant agricole | 811 → 902 € | 1 130 → 1 215 € | 1 544 → 1 523 € |
| Collaborateur d'exploitant | 549 → 89 € | 513 → 277 € | 1 124 → 1 127 € |
| Marin | 1 389 → 1 938 € | 1 612 → 2 024 € | 1 664 → 1 815 € |
| Mineur | 1 461 → 1 518 € | 1 569 → 1 659 € | 1 606 → 1 652 € |
| Clerc de notaire | 1 373 → 1 209 € | 1 614 → 1 618 € | 1 668 → 1 737 € |
| Salarié de Nouvelle-Calédonie | 1 156 → 892 € | 1 377 → 1 309 € | 1 565 → 1 561 € |
| Salarié de Polynésie | 557 → 523 € | 976 → 952 € | 1 461 → 1 459 € |

Le système actuel ne bouge sur aucun des 1 076 témoins, ni les scénarios 3 et 5. Le
scénario 2, qui ne compte que la part de l'assuré, ne bouge que là où c'est elle qui
était fausse : l'agriculteur, son collaborateur, le clerc de notaire né avant 1965, les
salariés du Pacifique. Le solde moyen de la proposition de 2026 à 2070 passe de −0,70 à
−0,71 % du PIB.

Le collaborateur né en 1950 tombe à 89 € parce qu'il ne versait avant 1994 que
l'assurance vieillesse individuelle, quelques centaines de francs par an. Le système
actuel lui donne pour ces années une retraite forfaitaire sans rapport avec ce versement.

## Ce qui est estimé

- Les clercs de notaire d'avant 1984 : leur cotisation payait aussi la maladie, et la
  vieillesse garde la proportion de 1984.
- L'assurance vieillesse individuelle d'avant 1993 : une somme fixée selon le revenu
  cadastral, que le modèle n'a pas. Le taux de 1993 sur 800 SMIC donne 497 F en 1983 et
  704 F en 1989, dans la fourchette des décrets.
- La cotisation complémentaire des exploitants, jusqu'en 2013, est au taux moyen, chaque
  département fixant le sien à 5 % près.
- L'exploitant garde 8,5 % de son revenu avant 1993, faute de revenu cadastral.

## Ce qui reste

1. La remise forfaitaire de 42 F par mois sur la cotisation de chaque assuré, de février
   1991 à la mi-1995 (loi n° 91-73, article 28).
2. Les professions libérales d'avant 2004 : une somme fixe par profession, et non un taux.
   Le modèle leur prête 8,5 % du revenu jusqu'à cinq plafonds. Les sommes de 1984 à 2003
   sont lues, sauf cinq années.
3. Le régime général avant 1966, et l'Arrco au-delà du taux obligatoire (action 182,
   étapes 3 et 6).
