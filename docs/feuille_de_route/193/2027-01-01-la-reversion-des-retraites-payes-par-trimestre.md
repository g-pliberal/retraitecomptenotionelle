# La réversion des retraités payés par trimestre (action 193, 1er janvier 2027)

Suite de `2027-01-01-le-depart-au-1er-janvier-dans-les-regimes-speciaux.md`.

**L'erreur.** Quand un retraité meurt, sa veuve ou son veuf reçoit une part de sa pension : la réversion. Le modèle la faisait
toujours commencer le mois qui suit la mort. Or deux caisses payaient les pensions par trimestre, d'avance : celle des électriciens et
gaziers jusqu'en mars 2013, celle de la SNCF jusqu'en décembre 2015. Le trimestre entamé restait acquis à la famille, et la réversion
ne commençait qu'au trimestre suivant.

**Ce que disent les textes.**

- *Électriciens et gaziers* : « soit le premier jour du mois suivant le décès pour les agents en activité, soit le premier jour du
  trimestre suivant le décès » pour qui touchait déjà une pension de vieillesse ou d'invalidité (annexe 3 au statut, article 22, de
  2008 à 2013). Avant 2008, les pensions étaient déjà « payées par trimestre d'avance » et « acquises aux ayants droit en cas de décès
  du pensionné en cours de trimestre » (article 7).
- *SNCF* : la réversion commence « au terme de la période déjà rémunérée par la pension du retraité », elle-même payée « d'avance, par
  quarts » (décret n° 2008-639, articles 22 et 24). Depuis le 1er janvier 2016, les pensions sont payées au mois.
- Aucun autre régime du modèle ne payait d'avance : l'Opéra, la Comédie-Française et les clercs de notaires payaient « à terme échu ».

**Ce qui change.** L'électricien retraité mort le 10 août 2010 : sa veuve a la réversion au 1er octobre, et non au 1er septembre. Le
cheminot retraité mort le 10 octobre 2015 : au 1er janvier 2016, et non au 1er novembre 2015. L'agent mort en activité n'avait rien
reçu d'avance : sa réversion commence toujours le mois suivant. Le montant ne change pas, sauf chez les cheminots au minimum : la
réversion d'un retraité mort en avril ou en mai 2009 prend le taux de juillet, 52,7 % du minimum de pension, et non 51,3 %.

**Trois autres corrections, chez les électriciens et gaziers.**

- Les règles sont celles du jour de la mort. Mort en juin 2008, le retraité laissait une réversion à sa veuve sans durée de mariage
  exigée ; le modèle lui opposait les deux ans que demande le texte de juillet 2008.
- Avant juillet 2008, la veuve qui se remariait perdait la réversion. Le modèle la lui laissait.
- Avant juillet 2008, seules les veuves y avaient droit. Le texte de 2008 l'ouvre aux veufs des agentes mortes avant, « s'ils en font
  la demande ». Le modèle la leur donnait dès la mort ; il la donne maintenant à partir du 1er juillet 2008.

Le code est dans `moteur/js/droit/reversion.js` (`ouvertureEtVersion`) ; les règles, dans les fiches `reversion_ieg` et
`reversion_sncf` ; les tests, dans `tests/test_reversion.py`.

**NE PAS ENVOYER TEL QUEL.** Ce travail est arrêté le 1er janvier 2027, à la demande du propriétaire. Une relecture l'a trouvé
incomplet. Ses tests passent (`tests/test_reversion.py`), mais il reste, avant l'envoi :

- *Le veuf d'une électricienne ou d'une gazière avant juillet 2008* avait déjà la réversion, à soixante ans (Sénat, avis n° 387 de
  2003-2004, et rapport n° 314 de 2006-2007, annexe 1, tableau III) : https://www.senat.fr/rap/a03-387/a03-3878.html et
  https://www.senat.fr/rap/r06-314/r06-31427.html. `veuf_depuis` est donc faux tel qu'il est écrit.
- *Le partage avec l'ex-conjoint* existait avant 2008 (code de la sécurité sociale, L. 711-11, LEGIARTI000006743996 ; loi du 17 juillet
  1978, article 42), et le remariage suspendait le droit, sans le faire perdre. Deux ans de mariage étaient déjà demandés à qui avait
  épousé un retraité.
- *La SNCF avant juillet 2008* : veuve à cinquante-cinq ans, veuf à soixante ans avec un plafond de 2 358,23 € par trimestre, six ans
  de mariage, trois avec un enfant (décret n° 2008-47, article 1er, 12° ; rapport n° 314, tableau II).
- *La SNCF, autres points* : `pensionnePar` oublie les pensions de réforme (décret n° 2008-639, articles 2 et 24). Un trimestre est payé
  au départ même (article 25) : parti le 1er mai 2012 et mort le 20 mai, l'agent laisse une réversion au 1er août. Le taux du minimum
  change aussi pour les décès d'avril et mai 2008 et 2010.
- *Le régime général* compte au survivant la réversion de ces deux caisses avant qu'elle ne commence (`reversion.js`, `autresBases` et
  `reversionsDeBase`).
- *L'Agirc et l'Arrco* payaient aussi par trimestre d'avance, jusqu'en décembre 2013 (guide réglementaire de mai 2008, titre VIII ; au
  mois depuis le 1er janvier 2014, JORFARTI000027546074 et 084). Cadre parti en avril 2000, mort le 10 avril 2010 : réversion au
  1er juillet, et non au 1er mai, soit 2 355 € de trop dans le modèle.
- *Dans les fiches* : les approximations ne citent pas la version `trimestre_2010` ; « à un autre ayant droit » n'est pas déclaré.
- *Dans les tests*, rien ne tient le départ le jour même du décès (`<` ou `<=`), l'invalidité d'un autre régime, la version lue au
  jour du décès, ni les quatre puis trois ans de mariage de `trimestre_2010`.
- *Question* : la réversion qui commence le jour d'une hausse des pensions reçoit-elle cette hausse ?
