# La surcote part de cent soixante trimestres dans cinq autres régimes (action 193, 26 décembre 2026)

Suite de `2026-12-26-la-surcote-sans-les-bonifications.md`, qui l'a fait aux électriciens et
gaziers. La surcote paie les trimestres faits au-delà de la durée requise. Les décrets de 2008
ajoutent que cette durée se compte pour cent soixante trimestres au moins, et le modèle l'ignorait :
le cheminot à qui son régime en demandait cent cinquante surcotait dès le cent cinquante et unième.
Sa surcote part maintenant du cent soixante et unième.

Pensions en euros par an, tous régimes, d'un homme né en janvier 1950, entré dans le métier à
vingt-deux ans et parti à soixante-trois, en janvier 2013, avec 164 trimestres :

| Métier | Durée requise | Surcote avant | Surcote après | Pension avant | Pension après |
|---|---|---|---|---|---|
| Agent de la SNCF, ou de la RATP | 150 | 12 trimestres | 4 trimestres | 32 003 € | 29 220 € |
| Clerc de notaire | 150 | 12 trimestres | 4 trimestres | 30 746 € | 28 072 € |
| Agent de l'Opéra de Paris | 150 | 12 trimestres | 4 trimestres | 32 319 € | 29 509 € |
| Agent de la Comédie-Française | 154 | 10 trimestres | 4 trimestres | 31 617 € | 29 509 € |

- **Qui change.** Les agents dont le droit s'est ouvert avant décembre 2012, quand leur régime
  demandait moins de cent soixante trimestres, et qui surcotent. Ils perdent dix trimestres au plus :
  le cheminot entré un an plus tard, et parti avec cent soixante trimestres tout juste, passe de
  31 307 € à 27 829 €, 11 % de moins. Le seuil ne change rien aux autres.
- **Ce qui est établi.** Le ministre du travail l'écrit pour la SNCF, en réponse à un sénateur, en
  2010 : un trimestre compte s'il est fait après le jour où l'agent a totalisé la durée requise,
  « sans que cette durée soit inférieure à 160 trimestres ».
- **Ce qui est déduit.** Les quatre autres décrets ont la même phrase, et un ancien responsable de la
  Sécurité sociale l'a lue ainsi pour tous, dans un article de 2008. La RATP et l'Opéra demandent
  bien cent soixante trimestres pour ouvrir la surcote, sans dire si les trimestres payés se comptent
  de là ou de la durée requise. La page des clercs n'est connue que par l'extrait d'un moteur de
  recherche. La Comédie-Française ne publie rien.
- **Ce qui en ferait douter.** La caisse de la SNCF, sur son site et dans une note de 2016, parle de la
  « durée nécessaire pour obtenir une pension au taux plein », sans nommer les cent soixante
  trimestres.
- **Ce que ce n'est pas.** La fonction publique et la Banque de France n'ont pas cette phrase dans
  leurs textes : leur surcote part toujours de la durée requise.

La relecture a trouvé trois erreurs plus anciennes dans le compte des trimestres de surcote. Elles
sont corrigées dans ces cinq régimes et dans celui des électriciens et gaziers :

- **le chômage de la fin de carrière.** Un trimestre de chômage compte dans la durée, sans donner de
  surcote ; le modèle le remplaçait par un trimestre travaillé avant que la durée soit atteinte. Le
  cheminot né en janvier 1950, entré en janvier 1971, au chômage en 2012 et parti en janvier 2013 a
  quatre trimestres de surcote, et non huit : 29 109 € par an au lieu de 30 495 € ;
- **deux métiers tenus la même année.** Le modèle comptait deux fois les mêmes mois. Le cheminot né en
  janvier 1950, entré en janvier 1968, commerçant aussi depuis 2005 et parti en janvier 2012 a huit
  trimestres de surcote, et non seize : sa pension de la SNCF passe de 32 980 € à 30 232 €. La même
  erreur allégeait la décote des clercs de notaire, de la Comédie-Française et des électriciens, et
  gonflait la surcote de la Banque de France. L'année du départ, elle allongeait aussi la durée des
  fonctionnaires : celui de l'État né en janvier 1955, entré en janvier 1980, commerçant aussi depuis
  2005 et parti en juillet 2018 a 154 trimestres, et non 156, et 26 785 € par an de l'État au lieu de
  27 173 €. Tout cela est corrigé ;
- **les départs du 1er janvier 2009.** Leurs derniers services sont de 2008, quand le décret
  arrondissait « à l'entier supérieur » ; le modèle arrondissait à l'entier inférieur, comme pour ceux
  de 2009. Le cheminot né en août 1948 et entré à vingt ans a deux trimestres de surcote, et non un :
  25 687 € au lieu de 25 497 €.

Fiche `surcote_regimes_speciaux`, avec les liens.

**Reste** :

- la caisse des clercs, dont le site est fermé jusqu'au 28 décembre : relire ses pages « Le montant
  de votre pension » et « La surcote » ;
- la RATP, l'Opéra et la Comédie-Française, à qui demander d'où partent les trimestres comptés, avec
  une autre question, à poser aux cinq : gardent-elles, comme la caisse des électriciens, les
  bonifications de qui surcotait déjà le 1er janvier 2017 ?
- la Banque de France, où le chômage de la fin de carrière est encore mal compté
  (`coefficientSurcoteBanqueDeFrance`) : né en janvier 1950, entré en janvier 1972, au chômage en 2012
  et parti en janvier 2013, son agent a sept trimestres de surcote au modèle, et trois à lire
  l'article 33 de son règlement ;
- deux métiers tenus la même année, que deux autres surcotes comptent encore deux fois : celle des
  contractuels publics à l'Ircantec (`fenetreIrcantec`), 11,25 % au lieu de 7,5 % à qui est né en
  janvier 1950, entré à dix-huit ans, commerçant aussi depuis 2005 et parti à soixante-trois ; et celle
  des auxiliaires médicaux (`ageDeLaDureeAtteinte`), 8,75 % au lieu de 12,5 % à qui est né en janvier
  1962, entré à dix-neuf ans, commerçant aussi depuis 2005 et parti à soixante-cinq ;
- les trimestres de 2008 dans une pension prise après janvier 2009 : le modèle ne garde que les
  trimestres entiers, comme aux fonctionnaires (`191/2026-12-02-surcote-des-fonctionnaires-en-2009.md`),
  et la lettre des décrets donnerait parfois un trimestre à 0,75 % de plus.
