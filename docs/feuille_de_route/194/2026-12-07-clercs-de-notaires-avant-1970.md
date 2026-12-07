# Action 194 : les clercs de notaires partis avant 1970, à leurs anciennes règles

Suite de `2026-12-07-clercs-de-notaires-avant-1977.md`, qui avait lu les
fac-similés et laissé au moteur ce qu'il ne savait pas écrire. Le
propriétaire a lancé le chantier le 7 décembre 2026 (règle 1).

## Ce qui a changé

Trois lignes remplacent celle de 1937 à 1970 (`crpcen.yaml`), relues au
fac-similé :

- 1937 au 30 juin 1951, décret du 30 juin 1939, article 24 : des
  soixante-cinquièmes du salaire moyen de toute la carrière, un cent trentième
  au-delà de trente années, au plus 55 % ;
- 1er juillet 1951 au 20 novembre 1954, décret n° 51-721, article 22 (en
  vigueur le 1er juillet, article 48) : des soixantièmes, un cent vingtième
  au-delà de trente années, au plus 60 %, sur les dix dernières années, pour
  moitié au-delà de deux plafonds ;
- 21 novembre 1954 au 31 juillet 1970, décret n° 54-1140 : les dix meilleures
  années consécutives, pour moitié au-delà de trois plafonds, sans borne.

De 1939 à 1977, le salaire est « réellement perçu », sans revalorisation ;
de 1970 à 1977, les dix meilleures années consécutives (le § 4 de 1954 reste
en vigueur jusqu'au décret n° 77-44).

Le moteur reçoit trois paramètres : `trimestres_pour_moitie_au_dela` (la
seconde pente), `salaires_reellement_percus`, et le salaire de référence
`10_meilleures_annees_consecutives` ; l'écrêtement admet une borne haute
nulle. Tests : `tests/test_crpcen_avant_1970.py`, cinq cas posés à la main.
Aucun témoin ne bouge : aucun cas type n'est un clerc parti avant 1977.

Exemple : un clerc né le 15 janvier 1910, clerc de 1937 à 1969, payé
1 000 € les dix dernières années, part en février 1970 avec trente-trois
années. Le modèle lui servait 132/150 × 75 % = 66 % de ses dix meilleures
années revalorisées, soit 12 693 € ; le texte, 30/60 + 3/120 = 52,5 % de
1 000 €, 525 €.

## Ce qui reste (dit dans l'inventaire du régime)

Les coefficients de révision des salaires que le conseil d'administration
pouvait fixer (décret n° 51-721, article 22, § 5) : on ne sait s'il l'a fait,
une question pour le propriétaire ; les années arrondies à l'année entière
inférieure (article 23, § 3) ; les services d'avant le 1er juillet 1939,
comptés à 95 % pour les clercs en fonctions en 1937, ceux d'avant 1937
compris (article 45), que le modèle ne compte pas, ce qui touche aussi les
pensions d'après 1970 ; la révision des pensions déjà servies au 1er juillet
1951 (article 48) ; la liquidation anticipée de 1939, réduite au tarif de la
rente (article 26).
