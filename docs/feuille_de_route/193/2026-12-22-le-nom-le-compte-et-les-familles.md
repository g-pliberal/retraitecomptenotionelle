# Le nom, le compte et les familles des fiches (22 décembre 2026)

Le propriétaire a approuvé les quatre points le 22 décembre : un nom, un
compte, des familles, une adresse.

**Le nom et l'adresse.** « Les caisses » devient « Les régimes de retraite », à
`/regimes`. Rien ne renvoie de `/caisses` : le lien n'avait pas été partagé.
Chaque fiche dit qui gère le régime. Les noms techniques (`bulles_des_caisses`,
les ancres `#caisse-…`) restent. Le nom, plus long, poussait le menu sur deux
rangées au bureau : ses libellés y passent de 15 à 14 pixels.

**Le compte.** 89 fiches : 58 régimes, 15 régimes fermés qui versent leurs
dernières pensions, 16 fiches annexes (4 renvois, 9 parts de régime,
3 prestations). La note de décision 0010 porte 59 et 14, d'un critère, « plus
de cotisants », mal appliqué : la SEITA et les chemins de fer secondaires n'en
ont plus, le personnel de la CANSSM en a encore 72 (2021). La page et l'inventaire
comptaient 89 et 86 ; ils comptent désormais les mêmes lignes, celles qui ont
une fiche (`regimes_des_fiches`), chez 57 organismes et non 53.

**Les familles.** Une fiche porte un code de `FAMILLES_STATUT`, et le
chargement refuse les autres. Treize fiches changent de famille : neuf
rejoignent celle de leur statut (assemblées, CESE, élus de l'Ircantec, cultes
de l'Arrco, Carcom, cultes d'Alsace-Moselle, Français de l'étranger,
additionnel des enseignants du privé, buralistes), quatre sans statut vont aux
élus. Cinq s'en écartent, avec leur raison dans leur fichier : les quatre de
l'IRCEC, restées aux indépendants, et les fonctionnaires du Pacifique, au public.

Les simulations ne lisent pas la famille d'une fiche : aucune n'a bougé.

Tests : `tests/test_page_caisses.py`, `tests/test_bloc_caisse.py`,
`tests/test_gestionnaires.py`.
