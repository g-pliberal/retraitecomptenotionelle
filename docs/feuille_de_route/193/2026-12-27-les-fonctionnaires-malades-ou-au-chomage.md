# Le fonctionnaire malade avant son départ, ou au chômage après (action 193, 27 décembre 2026)

Deux défauts vus en corrigeant la durée minimale des régimes spéciaux
(`2026-12-27-la-pension-de-coordination.md`), à l'État, à la CNRACL, chez les ouvriers de l'État, les
militaires et, pour le chômage, à la SEITA. Pensions en euros par an, tous régimes, nées en
janvier 1960, prises à 64 ans, au salaire moyen :

| Carrière | Avant | Après |
|---|---|---|
| Au privé de 1980 à 2006, à l'hôpital de 2007 à 2009, malade jusqu'à la fin de 2011, puis au privé | 30 045 € | 30 766 € |
| À l'hôpital de 1980 à 1989, deux ans de chômage, au privé de 1992 à 1999 | 7 724 € | 8 332 € |
| Au privé de 1978 à 1981, à l'hôpital jusqu'en 2001, deux ans de chômage, puis au privé | 29 832 € | 30 860 € |
| À l'hôpital de 1982 à 2001, deux ans de chômage, puis au privé pour la première fois | 26 367 € | 23 883 € |
| À l'État depuis 1982, sauf cinq ans de chômage, de 2000 à 2004 | 34 153 € | 28 672 € |
| Artisan de 1978 à 1981, à l'hôpital jusqu'en 2001, deux ans de chômage, puis artisan | 29 278 € | 30 306 € |
| Artisan de 1982 à 2009, puis trois ans de chômage validés par le régime général | 13 566 € | 14 591 € |

- **Le congé qui finit la carrière retarde la radiation.** La durée qui ouvre la pension, quinze ans puis
  deux, se lit au jour où l'agent quitte les cadres (décret n° 2003-1306, article 7). Seules la retraite, la
  démission, le licenciement et la révocation l'en font sortir (code général de la fonction publique,
  L. 550-1), non un congé de maladie, de maternité ou parental. Le modèle lisait le dernier jour
  travaillé, et opposait quinze ans à qui n'en devait que deux. Élever un enfant garde dans les cadres
  jusqu'à ses huit ans, douze depuis mai 2020 (code des pensions, R. 9 ; décret n° 2020-529), que le modèle
  compte par enfant (fiche `disponibilite_pour_elever_un_enfant`).
- **Le régime des fonctionnaires ne valide aucun chômage ; le régime général le valide à qui a cotisé chez
  lui avant**, « si minime soit-il » (circulaire Cnav n° 2017-1, fiche 3.2). L'agent parti sans pension y est
  rétabli pour tout son service : il remplit la condition. Le pensionné doit y avoir travaillé avant
  d'être fonctionnaire. À défaut, ses années de chômage ne comptent nulle part, pas même dans la durée qui
  éteint la décote : c'est pourquoi deux pensions baissent dans le tableau.
- **S'être installé à son compte entre les deux** faisait perdre la condition. Plus depuis le 1er
  novembre 2019 : la dernière activité « salariée » décide (code de la sécurité sociale, D. 173-21-3-1),
  et avoir été artisan ou commerçant suffit même (guide de la DGAFP sur le chômage, édition 2021,
  fiche 8).
- **Tout se lit avant le début du chômage**, au mois : cinq mois au privé l'année où l'hôpital embauche
  suffisent, l'emploi qui suit le chômage ne compte pas.
- **Ce chômage entre dans la retraite unique des régimes alignés**, « l'ensemble des périodes d'assurance
  retenues » dans l'un d'eux (L. 173-1-2, I, 2°). Le modèle ne réunissait que ceux où l'assuré avait
  cotisé : l'artisan et le salarié agricole jamais salariés du privé perdaient leur chômage, même sans
  avoir été fonctionnaires (dernière ligne du tableau).
- **Elle prend aussi le salaire que la CNAF cotise pour le parent au foyer** (même article, 3°), quand la
  caisse des indépendants la calcule. Le modèle n'en gardait que les trimestres, ou rien : trois enfants, au
  foyer de 1985 à 2004, artisane de 2005 à 2015 à 25 000 € par an, partie à 67 ans, 5 709 € avant,
  12 593 € après ; la même, salariée du privé en 1984, 16 338 € avant, 13 438 € après.
- **Aucun point de complémentaire** ne va à ce chômage : l'Ircantec veut qu'il soit indemnisé au titre d'un
  emploi de son champ, l'Agirc-Arrco que l'employeur public ait passé convention.
- **La page de résultats** nomme les années de chômage que nul régime ne compte, dit pourquoi, et qu'un
  emploi du privé oublié, même court, pourrait les rendre.
- **Un second Opus 5.6 a relu quatre fois** : il a trouvé le mois d'entrée, l'activité libérale ou agricole
  intercalée, la disponibilité sans fin, et les deux défauts de la retraite unique, corrigés avec leurs tests.
- **Le code** : `moteur/js/droit/coordonner.js` (`rangerLeChomage`, `dansLesCadres`) ; la fiche
  `chomage_apres_un_regime_special` porte les deux règles, d'avant et depuis novembre 2019, et ses
  approximations.

**Reste** :

- la même règle pour les agents de la SNCF, de la RATP, de la Banque de France et des autres régimes qui ne
  valident pas le chômage : il compte encore dans leur pension. Seuls le valident les mines, les marins,
  les clercs de notaire, la Comédie-Française et l'Opéra (circulaire n° 2017-1) et, depuis le 3 décembre
  2020, les IEG (annexe 3 de leur statut, article 5, II). Leur code s'ajoute à la fiche
  (`sans_chomage`), une fois lu ce que chaque règlement en dit ;
- l'assurance vieillesse des parents au foyer : seule, elle n'ouvre aucune pension du régime général ; saisie
  sous un autre statut que le privé, elle reste à la caisse de ce statut ; et la part du minimum de la salariée
  agricole l'ignore (`porteAvpf`, `moteur/js/droit/liquider.js`) ;
- la maladie ou la maternité d'après le départ, sans emploi repris : le modèle la compte encore en services ;
- le chômeur de plus de cinquante-cinq ans dont l'allocation s'arrête : le régime général lui valide jusqu'à
  cinq ans sans allocation, s'il a vingt ans de cotisations (circulaire n° 2017-1, fiche 3.3, point 2) ; le
  modèle, six trimestres (fiche `chomage_non_indemnise`), au privé comme ici ;
- la lettre de la Cnav du 8 janvier 1991 et ses circulaires n° 2015-34, 2020-18 et 2020-25, connues par des
  extraits : à relire quand sa base rouvrira.
