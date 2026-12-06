# Action 194 : 741 citations des autres régimes, choisies dans l'article

Quatrième étape du sourçage du 6 décembre 2026, après les grands régimes
(`194/2026-12-06-citations-des-grands-regimes.md`) : la même méthode, passée
à toutes les fiches restantes (régimes spéciaux, libéraux, complémentaires,
outre-mer, gérants de débits de tabac, Mayotte), et aux fiches des grands
régimes que la passe précédente laissait aux chantiers d'alors, finis depuis.
Aucun autre chantier ne tournait (règle 2 du projet) ; seules sont laissées
de côté `enfants_crpcen` et `reversion_crpcen`, que gardent des branches
d'attente.

## Ce qui a été fait

Le script de passage, non versionné comme le précédent, refait à
l'identique, avec trois retouches :

- une citation entre « » que la version porte déjà (dans `article`, `change`,
  `droit` ou `hypothese`), de cinquante caractères au moins et retrouvée mot à
  mot dans l'article, est prise d'abord ;
- quand `article` nomme une subdivision (« article 38, X », « article 6,
  II »), le passage est choisi parmi les phrases qui l'ouvrent ;
- les phrases ne s'enchaînent jamais par-dessus un nota retiré, et un « L. »,
  « R. », « art. » ou un « III. » ne coupe plus la phrase.

Sont écartés, sans citation : les articles modificatifs dont LEGI ne garde
que « A abrogé les dispositions suivantes » et les annexes réduites à un
tableau (sept textes). Une relecture machine vérifie, après écriture, que
chaque citation est un passage contigu de la rédaction citée et que rien
d'autre ne change dans la fiche. Aucune date de lecture n'est ajoutée.

741 textes cités (666 articles LEGI, 75 articles JORF) dans 86 fiches. Sur
toutes les versions : citées, de 883 à 1 055 ; nommées seulement, de 321 à
145 ; tracées, de 226 à 230 ; sans texte, 107 inchangé.

## Ce que les textes disent du modèle

Aucun paramètre ne change. Les taux et les âges des passages choisis ont été
rapprochés des versions qui les citent : dix-sept passages portent un nombre
absent de la version, tous pour un autre objet du même article (les taux
2012-2013 de D. 723-2-0 pour la CNBF, chaque rédaction tenant son année ; la
majoration de 0,75 % d'avant juillet 2010 de R. 653-3 ; les taux de 2027 à
2029 de l'article 6-2 du décret n° 2017-1000 à Saint-Pierre-et-Miquelon ; les
âges des autres cas de l'article 16 de l'arrêté Ircantec). Aucune
contradiction n'est apparue.

## Ce qui reste

- Les 145 versions nommées seulement : 95 textes `JORFTEXT` dont l'index n'a
  que le sommaire (fac-similés à lire), 64 références hors identifiant
  (circulaires, statuts, règlements européens), 30 articles LEGI absents de
  l'index thématique, 17 `LEGITEXT`, 13 liens, 3 `KALITEXT`, 2 décisions.
- Les 107 versions sans texte.
- `enfants_crpcen` et `reversion_crpcen`, quand leurs branches seront tranchées.
- La lecture humaine des citations choisies, qui y ajoute la date de lecture.
