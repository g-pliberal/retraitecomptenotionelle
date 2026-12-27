# Le plafond du minimum contributif compte toutes les pensions (action 193, 27 décembre 2026)

Suite de `2026-12-27-les-services-des-theatres-et-des-mines.md`, qui laissait ce plafond en reste.

**La règle.** Depuis 2012, le minimum contributif ne se verse en entier que si le total des pensions d'une personne
reste sous un plafond (article L. 173-2 du code de la sécurité sociale : 1 177,44 € par mois en 2019). Au-delà, il
baisse d'autant. Le modèle calculait mal ce total, de trois façons :

- **Le minimum garanti de la fonction publique y manquait.** L'article dit : « portées le cas échéant au minimum de
  pension ». Le modèle y mettait la pension d'avant ce minimum, comme pour la SNCF.
- **La majoration pour enfants y manquait.** La Cour de cassation l'y fait entrer (2e chambre civile, 30 novembre
  2023, n° 21-20.287).
- **La surcote y était.** L'article R. 173-7 l'écarte, à la seule condition qu'elle paie des trimestres cotisés après
  l'âge légal et au-delà de la durée requise au régime général. Celle qu'un électricien ou un musicien de l'Opéra gagne
  plus tôt y compte donc, et l'Ircantec, qui en a deux, n'en retire que celle de la durée cotisée.

Montants bruts par an, à la date du départ, toutes pensions comprises. Toutes ont commencé à vingt ans dans le privé, à
30 % du salaire moyen :

| Qui | Avant | Après |
|---|---|---|
| Femme née en janvier 1957, vingt-six ans dans le privé puis seize dans la fonction publique, au même niveau de salaire, partie en janvier 2019 | 14 596 € | 14 129 € |
| La même, mère de trois enfants | 15 667 € | 14 129 € |
| Aide-soignante née en janvier 1957, à l'hôpital depuis ses quarante-quatre ans à 40 % du salaire moyen, partie en janvier 2019 | 16 491 € | 14 129 € |
| Femme née en janvier 1953, fonctionnaire de l'État à partir de quarante-cinq ans à 60 % du salaire moyen, partie à soixante-cinq ans | 15 084 € | 16 163 € |
| Avocate née en janvier 1953, au barreau à partir de quarante-cinq ans à 40 % du salaire moyen, partie à soixante-cinq ans | 15 322 € | 15 877 € |
| Femme née en janvier 1969, fonctionnaire de l'État à partir de quarante-cinq ans à 60 % du salaire moyen, mère de deux enfants, partie à soixante-quatre ans, en 2033 | 21 634 € | 20 824 € |

- **Ce qui se règle d'un coup.** La majoration pour enfants est de 10 % de la pension, minimum compris : elle baisse
  quand il baisse. Le modèle mesure ce que le minimum et ses 10 % prennent dans le total, et n'en sert que la part qui
  l'amène juste au plafond.
- **Ce qui vient après.** La pension provisoire d'une retraite progressive et l'allocation garantie à l'ancien invalide
  ne se comparent qu'à la pension déjà portée à ce minimum. Quand elles l'emportent, ce sont elles que le total compte,
  la première sans sa propre surcote, et le minimum d'un autre régime baisse d'autant. Les minima des exploitants
  agricoles que ce même total limite se calculent aussi après lui ; le complément de leur retraite complémentaire, qui
  n'avait pas cette limite de 2015 à 2021, y compte.
- **Les pensions prises plus tôt** comptent de même, sans leur surcote et avec leur majoration pour enfants.
- **La majoration de septembre 2023** (jusqu'à 100 € par mois sur les petites pensions) a le même total. Il écartait
  la surcote de la seule pension relevée ; il écarte maintenant celle de toutes.
- **La révision** d'un minimum quand une pension étrangère commence plus tard retire aussi la majoration pour enfants
  qu'il portait. Elle ne retire rien à une pension qu'un des deux planchers ci-dessus a remplacée.
- **Ce qui est notre lecture.** La surcote des parents compte dans le total : elle paie des trimestres d'avant l'âge
  légal, que l'article n'écarte pas. Il en va de même de celle d'un régime spécial avant cet âge, de ce qu'une
  complémentaire ajoute pour le seul temps écoulé, et des 10 % que la majoration pour enfants prend sur la surcote
  écartée. Une petite pension versée en une fois n'y compte pas : ce n'est pas un montant mensuel. Enfin, la caisse que
  la Cour a approuvée retirait le dépassement après « un abattement de 10 % », quand le calcul juste le divise par
  1,10 : l'écart est d'un centième du dépassement, 15 € par an pour 1 500 €.

Contrôle : 7 500 carrières tirées au hasard, de une à trois professions, avec des retraites progressives, des invalides
et des pensions prises en plusieurs fois. 458 bougent, de − 3 121 € à + 2 047 €. Dans les 919 où le plafond joue et dont
le départ est unique, le total recompté à part tombe au plafond quand le minimum est réduit, dessous quand il est entier,
dessus quand il est nul. Il en va de même de 3 000 autres, de personnes à qui deux régimes doivent ce minimum et qui ont
pris une retraite progressive ou touché une pension d'invalidité.

Fiches `minimum_contributif`, `majoration_exceptionnelle_2023` et `minimum_contributif_international`, corrigées.
Tests : `tests/test_plafond_du_minimum_contributif.py`.

**Reste** :

- la base de législation de la Cnav, fermée jusqu'au 28 décembre : ce qu'elle fait de la surcote des parents dans ce
  total, et la façon dont elle retire le dépassement à qui a trois enfants ;
- les 5 % par année qu'un clerc de notaire gagne après soixante-cinq ans, et ce que les complémentaires des notaires et
  des agents d'assurance ajoutent pour des trimestres cotisés : le modèle les compte en entier dans le total, alors que
  la lettre en écarterait la part cotisée au-delà de la durée requise ;
- une pension française qui commence après le minimum contributif ne le fait pas encore réviser (R. 173-8), ni une
  pension étrangère quand les pensions françaises ont commencé à des dates différentes ;
- cette révision peut encore faire passer une pension sous la pension provisoire d'une retraite progressive, quand le
  minimum contributif seul l'avait portée au-dessus ;
- la prestation complémentaire de la chambre de commerce de Paris ne compte pas dans le total ;
- au personnel de la caisse des mines, les autres règles des fonctionnaires que son statut emporte : c'est l'étape
  suivante.
