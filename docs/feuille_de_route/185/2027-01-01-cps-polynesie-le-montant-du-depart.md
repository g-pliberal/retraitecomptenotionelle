# 185 : la caisse de Polynésie, le montant du départ selon ses textes

Suite de `2026-12-31-cafat-points-au-prix-de-l-annee.md` : la même question, posée à la
caisse voisine. Ses textes étaient lus (`191/2026-12-05-cps-polynesie-integration.md`), le
calcul n'en portait que l'âge, la durée et le taux.

- **Le salaire de référence.** Le modèle prenait les dix meilleures années, revalorisées
  comme au régime général. Le texte prend les meilleurs mois d'une fenêtre qui finit au
  départ, en francs de leur année : cinq dernières années de 1987 à 1996, puis 60 mois sur
  120, 120 sur 180 depuis avril 2014, 180 sur 240 depuis 2020.
- **Avant juillet 2019**, trente-cinq années ouvraient la pension à tout âge, et l'abattement
  ne comptait que l'âge ; le modèle retenait le plus petit d'un compte par l'âge et d'un
  compte par la durée.
- **Depuis**, le départ s'ouvre dès 57 ans, l'âge et la durée abattent ensemble, et les années
  au-delà de la durée valent de 1,84 à 2 % du salaire de référence, cinq au plus.
- **La tranche B compte sa propre durée**, celle des années payées au-dessus du plafond de la
  tranche A depuis 1968 : « remplir les conditions du départ distinctement dans chacun des
  régimes ». Le modèle lui prêtait celle de la base.
- **La durée se compte en mois** : trente-cinq années pleines sont 420 mois, non 140
  trimestres civils, qui en perdaient deux à qui commence en novembre.
- **Les années de métropole comptent** depuis 1995 (décret n° 94-1146, art. 7) : elles ouvrent
  le droit, font la durée et portent la bonification, la pension étant réduite au prorata des
  années polynésiennes ; celles des fonctionnaires, depuis juillet 2019, pour le taux seul.
- **Sous cinq années pleines**, plus de pension, mais le remboursement des cotisations à l'âge
  légal : celles du salarié, et de l'employeur à partir de trois années.
- **La réversion** d'un assuré mort avant l'âge légal garde l'abattement, depuis juillet 2019.
- **Une carrière de moins de dix, puis quinze ans** ne passe pas la moyenne des derniers
  plafonds (arrêté n° 993 CM, art. 1er et 36).

**La preuve.** Le conseil d'orientation et de suivi des retraites publie, d'après la caisse, la
pension de trente-cinq années au plafond pour onze dates, de 2011 à 2020. Le calcul les
retrouve toutes au franc près ; quatre sont au témoin des exemples officiels. Il publie aussi
l'âge du départ anticipé, 52 ans et demi fin 2012 puis 55 ans en 2017 : notre lecture de la loi
de 2012 était d'un semestre trop basse. La part de la durée n'a pas de plafond en tranche A :
la question laissée au lot de décisions en décembre est réglée par sa page 36.

**Relue deux fois par un second Opus.** La première lecture a trouvé les quatre règles de durée
ci-dessus, la seconde les années d'avant 1968, que le régime ne connaît pas, et le plafond de 10 %
d'un décès avant 57 ans : chacune a son test.

**Les plafonds d'après 2026 ne sont plus gelés.** Celui de 2027 est paru le 25 décembre, inchangé
(arrêté n° 2502 CM). Au-delà, les bornes des deux tranches gardent leur part du plafond de la
Sécurité sociale (`bornes_en_plafonds`) : sans cela, un salaire de référence en francs courants
aurait laissé la pension de 2052 au montant de 2026.

**Exemples**, au salaire moyen depuis 22 ans, pension de la caisse par an, au départ :

| Né en janvier | Départ | Tranche A | Tranche B |
|---|---|---|---|
| 1958 | 2016, 58 ans | 17 835 € au lieu de 19 801 | 2 395 € au lieu de 2 851 |
| 1958 | 2018, 60 ans | 19 078 € au lieu de 19 951 | 3 475 €, inchangée |
| 1964 | 2026, 62 ans | 19 081 € au lieu de 23 109 | 5 223 € au lieu de 6 529 |
| 1990 | 2052, 62 ans | 30 303 € au lieu de 33 221 | 21 294 € au lieu de 19 517 |

Vingt années en métropole puis vingt en Polynésie à 150 000 F par mois, parti à 62 ans en janvier
2024 : 58 411 F par mois de la caisse, au lieu de 44 196.

**Une pratique à confirmer.** Le cas n° 3 du rapport de 2021 sert une tranche B à 57 ans en 2023 à
qui n'a ni la durée de la base ni trente-trois années de tranche B. Les articles LP 2-4 et LP 2-5,
relus, ne l'ouvrent pas : la fiche les suit.

**Restent, dans l'ordre, rien n'étant commencé au code.** Gilles borne le 1er janvier 2027 le
temps du scénario 1 ; la session s'arrête ici.

1. *La hausse des pensions servies*, à qui le modèle prête celle du régime général : vingt arrêtés
   lus, coefficient par coefficient, ci-dessous. Entre eux, zéro.
2. *La tranche B* : son point, 11,81 F depuis janvier 2010, et non indexé ; ses vrais taux, 3,21 %
   en 1996, 17,43 % depuis 2016, quand la fiche met 17,43 % partout (`cps_polynesie_cotisations.csv`) ;
   puis les points de 1968 à 1995, validés sans cotisation (n° 95-180 AT, art. 7).
3. *La CAFAT avant avril 2009* : des taux de 5 % en 1961, 8,5 en 1983, 11,77 en 1987, 10,98 en
   1993, 12,63 en 1998, 13 en 1999, quand le compte notionnel met 14 % partout
   (`architecture/cafat-nouvelle-caledonie/` du dossier du projet).
4. *Mineurs* : les durées de la CAFAT se comptent encore en trimestres civils ; la réversion propre
   à la CPS n'est pas calculée ; la vue nette retient la CSG de métropole à qui réside dans un
   territoire.

| Au 1er janvier | Coefficient | Arrêté CM |
|---|---|---|
| 1997, 1998, 1999, 2000 | 1,0152 ; 1,016 ; 1,01 ; 1,01 | 1425/1996 ; 145/1998 ; 1732/1998 ; 1753/1999 |
| 2001, 2002, 2003, 2004 | 1,02 ; 1,0137 ; 1,0213 ; 1,0186 | 102/2001 ; 1733/2001 ; 1844/2002 ; 1977/2003 |
| 2005, 2006, 2007, 2008 | 1,017 ; 1,04 ; 1,0225 ; 1,0141 | 62/2005 ; 525/2006 ; 1576/2006 ; 131/2008 |
| 2009, 2010, 2013, 2018 | 1,01 ; 1,0030 ; 1,0061 ; 1,0050 | 2066/2008 ; 2580/2009 ; 1985/2012 ; 2585/2017 |
| 2022 (1er mai), 2023, 2026, 2027 | 1,02 ; 1,0200 ; 1,0140 ; 1,0100 | 614/2022 ; 2664/2022 ; 2550/2025 ; 2504/2026 |

De 1997 à 2010 leur produit est 1,2574, les « 25,7 % entre 1997 et 2009 » de l'IGAS. De 1988 à
1996, aucun arrêté : l'article 9 de 1987 suit les prix. Les versions de LexPol portent le reste :
l'article 9 de la délibération n° 87-11 AT (`texte=179835`).
