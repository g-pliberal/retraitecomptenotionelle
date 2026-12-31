# Action 153 : la majoration pour enfants de l'Arrco, de 1999 à 2011, sans le coefficient d'anticipation

Le 31 décembre 2026. La session qui se demande si les tests figent nos erreurs
avait signalé que le modèle minorait, avant 2012, la majoration pour enfants de
l'Arrco, sur la foi d'un guide lu dans une copie de la CGT. Il fallait une source
de la caisse, et n'en corriger que ce qu'elle établit.

**La source.** Le guide réglementaire de l'Agirc et de l'Arrco, « Mise à jour
du: 10 mars 2016 », titre X, « Paiement des allocations », lu dans la capture que
Common Crawl a faite de sa page le 17 janvier 2017 ; le site de la caisse ne
répond plus. Pour les pensions prises de 1999 à 2011 :

- trois enfants élevés, 5 % des points d'après 1998, « sans tenir compte du
  coefficient d'anticipation » (X.4.2.2.2) ;
- la majoration que les anciens règlements donnaient aux points d'avant 1999,
  sans lui non plus (X.4.2.3.2), pour les seuls enfants « nés avant le 1er
  janvier 1999 » (X.4.2.3.1). Le guide ne dit pas son taux : le modèle présume
  toujours 10 à 30 %, ceux de l'accord de 2017 ;
- les enfants à charge, 5 % chacun de « l'ensemble de la carrière », sans lui, et
  « cumulable » avec la majoration des anciens règlements (X.4.2.1.3) ;
- l'Agirc, à l'inverse, tient compte du coefficient (X.4.1.2), comme pour les
  enfants à charge de 2012 à 2018 (X.3.5.2.1).

L'enfant né après la date d'effet ne compte pas : à l'Arrco dès 1999
(X.4.2.2.1), à l'Agirc depuis 2012 (X.3.1.3), au régime unifié (circulaire
2020-02-DRJ, fiche 4, II.1, lue dans la copie du GISTI). La réversion d'un décès
depuis 2019, qui reprend la majoration du défunt, n'en reprend donc rien pour lui.

**L'erreur.** Le modèle gardait le coefficient à l'Arrco avant 2012, comptait
tous les enfants, à toute date, servait la plus forte des deux majorations au
lieu de les cumuler, et ne minorait pas celle de l'Agirc pour enfants à charge.
La Carcom des mineurs, dont les points sont ceux de l'Arrco, restait à 10 % quel
que soit le nombre d'enfants, coefficient compris. Les points de l'UNIRS, d'avant
1962, n'étaient pas de la carrière. OpenFisca minore encore : la confrontation
d'octobre concordait sur l'erreur, que les deux modèles faisaient.

**Ce qui change.** Les deux fiches (`majoration_enfants_agirc_arrco`,
`majoration_enfants_a_charge_agirc_arrco`) portent la règle, que le moteur lit :
`sans_anticipation` dès 1999 ; `enfants_nes_avant` et
`enfants_nes_a_la_date_d_effet` (`enfantsDesPoints`,
`moteur/js/droit/acquerir.js`) ; `points_en_concurrence_depuis` et l'assiette de
chaque allocation pour les enfants à charge (`majorationPourEnfantsACharge`,
`completer.js`). `tests/test_majoration_enfants_arrco_1999_2011.py` pose chaque
montant à la main, des points du relevé, de la valeur publiée du point et du taux
du texte ; vingt-trois de ses vingt-sept cas échouaient sur l'ancien calcul.

**Ce qui bouge.** Majoration de la complémentaire, par an :

| Carrière au salaire moyen | Avant | Après |
|---|---:|---:|
| né en 1949, parti à 60 ans en 2009, trois enfants majeurs | 295,52 € | 378,87 € |
| le même, le troisième à charge jusqu'en juin 2016 | 295,52 € | 523,53 €, puis 378,87 € |
| le même, le troisième né en 2000 | 295,52 € | 234,22 €, puis 89,57 € |
| le même, le troisième né en 2010, après le départ | 295,52 € | 0 € |
| né en 1945, parti à 60 ans en 2005, deux enfants à charge | 331,69 € | 425,24 € |
| mineur né en 1949, parti à 60 ans en 2009, quatre enfants | 295,57 € | 523,53 € |
| cadre né en 1953, parti à 61 ans en 2014, un enfant à charge | 311,99 € | 296,37 € |

Un seul des 1 064 témoins de simulation bouge
(`enfants_un_trimestre_par_annee_d_education`) : 10 707,57 € par an au lieu de
10 662,68 €. Aucune page ne change.

**Le registre des autres modèles.** Il disait que le dépôt faisait l'erreur
d'OpenFisca sur la majoration du minimum contributif de 2004 : non, il sert le
majoré entier au prorata de la durée d'assurance, 6 706,39 € par an en juillet
2004 à qui a quinze ans de chômage. Corrigé. L'écart sur le coefficient de
l'Arrco va désormais de 1999 à 2018, et n'est plus prêté à l'Agirc.

**La relecture.** Un second Opus a relu la règle avant l'envoi, le guide
d'abord : elle est juste, citations et montants refaits. Il a trouvé l'enfant né
après le départ, que le modèle comptait, et fait préciser les fiches et les
bornes des tests.

**Reste.**

- La réversion : pour un décès d'avant 2019, le modèle ne reverse pas la
  majoration du défunt, quand la caisse la reversait, à l'Arrco en entier et sans
  son coefficient (X.4.2.2.2, b), à l'Agirc au taux de la réversion (X.4.1.2). Le
  guide suffit à l'écrire (fiche `reversion_agirc_arrco`).
- L'Arrco avant 1999 : aucun texte ne dit si la majoration se calculait avant ou
  après le coefficient. Les règlements des caisses, et l'annexe 3 du titre X,
  absente de toutes les captures cherchées, le diraient peut-être.
