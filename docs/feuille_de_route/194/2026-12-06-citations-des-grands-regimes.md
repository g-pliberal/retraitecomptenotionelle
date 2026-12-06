# Action 194 : 636 citations des grands régimes, choisies dans l'article

Troisième étape du sourçage du 6 décembre 2026, sur les fiches du régime
général, de la MSA salariés, du RSI et de la fonction publique (État et
CNRACL), et les fiches qu'ils partagent. La première étape
(`194/2026-12-06-citations-retrouvees-dans-l-index.md`) avait cité les textes
dont la fiche reproduisait déjà un passage ; restaient ceux qui ne portaient
qu'un identifiant LEGI ou JORF. Aucun autre chantier ne tenait ces régimes
(règle 2 du projet) ; sont laissées de côté la décote et la surcote du régime
général, la pension unique de Mayotte, la limite d'âge et la bonification des
militaires, que des chantiers récents touchaient.

## Ce qui a été fait

Un script de passage, non versionné, a pris chaque texte sans citation ni
date de lecture dont l'identifiant est un article LEGI (`LEGIARTI`) ou JORF
(`JORFARTI`), lu la rédaction que cet identifiant désigne dans l'index de la
DILA, et choisi la phrase, ou les deux à quatre phrases d'affilée, qui
répondent le mieux à ce que la version dit du texte : son champ `change` s'il
en a un, sinon son contenu (mots et nombres en commun, la longueur pénalisée).
Un article de moins de six cents caractères est cité entier. Sont écartés
avant le choix : le nota que LEGI colle à l'article (« Conformément à
l'article… ces dispositions s'appliquent… », « Loi n° … art. … : », la
référence NOR d'une décision du Conseil constitutionnel), les visas, les
tableaux mis à plat ; sont écartés tout à fait les identifiants `JORFTEXT`,
dont l'index ne garde que le sommaire du texte (« Modification du code de la
sécurité sociale »), et les statuts des caisses de libéraux que la fiche
`liquidation_regime_par_regime` cite, hors du périmètre. Deux choix ont été
faits à la main : l'âge de cinquante et un ans du décret n° 2008-1509
(article 2, II) et la phrase de L. 14 sur la réversion des fonctionnaires.

Chaque citation est un passage contigu de la rédaction citée ; une relecture
machine le vérifie, après écriture, pour les 636 (aucune absente). Comme à la
première étape, aucune date de lecture n'est ajoutée : le passage est choisi
par la machine et parcouru, non lu article par article. Les entrées de
`textes` écrites sur une ligne (`- {id: …}`) sont passées en bloc pour
recevoir leur citation, sans autre changement.

Au compte de la session, sur toutes les versions de fiches : citées, de 772 à
883 ; nommées seulement, de 436 à 321 ; tracées, de 222 à 226 ; sans texte,
107 inchangé. Par régime, les versions nommées seulement passent de 129 à 46
au régime général, de 105 à 39 à la MSA salariés, de 102 à 39 au RSI, de 85 à
39 à la fonction publique de l'État et de 85 à 35 à la CNRACL.

## Ce que les textes disent du modèle

Aucun paramètre ne change. Les pourcentages et les âges des passages choisis
ont été rapprochés des versions qui les citent : les seuls absents de la
version tiennent à un autre objet du même article (les taux de 3,20 % et 4,20 %
de l'article 7 du décret n° 2007-1056, que la fiche des non-résidents lit au
IV pour la SNCF, 3,90 % et 3,20 % ; les 3,70 % des mines, eux, sont ceux du
modèle). Aucune contradiction n'est apparue ; aucune n'est exclue pour autant,
la machine ne lisant que ce que la version nomme.

## Ce qui reste

- Les 321 versions nommées seulement : textes hors de LEGI et du JORF
  (circulaires, règlements européens, statuts, arrêtés d'agrément), textes
  `JORFTEXT` dont l'index n'a que le sommaire et dont le fac-similé reste à
  lire, et les autres régimes, qu'une session suivante passera au même
  script.
- Les 107 versions sans texte.
- Une lecture humaine des citations choisies, fiche par fiche, qui y ajoute
  la date de lecture.
