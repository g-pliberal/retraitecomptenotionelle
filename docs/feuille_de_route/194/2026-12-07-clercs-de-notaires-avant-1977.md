# Action 194 : les clercs de notaires avant 1977, lus au fac-similé

Deuxième lot des Journaux officiels du dossier du projet que rien ne citait :
ceux de la caisse des clercs et employés de notaires (CRPCEN).

## Ce qui a été lu

- JO du 2 juillet 1939 (`JORF_19390702_155.pdf`) : le décret du 30 juin 1939,
  premier règlement. À soixante ans, une rente capitalisée, complétée jusqu'à
  « autant de soixante-cinquièmes du salaire annuel moyen » par année, un cent
  trentième au-delà de trente années, au plus 55 % (articles 22 à 26).
- JO du 9 juin 1951 (`JORF_19510609_135.pdf`, p. 5) : le décret n° 51-721,
  article 22. Des soixantièmes jusqu'à trente années, un cent vingtième
  au-delà, au plus 60 % ; le salaire des dix dernières années avant soixante
  ans, compté pour moitié au-delà de deux plafonds.
- JO du 19 novembre 1954 (`JORF_19541119_271.pdf`, p. 10863) : le décret
  n° 54-1140. Les « dix meilleures années consécutives », pour moitié au-delà
  de trois plafonds ; l'assuré parti avant soixante ans (cinquante-cinq pour
  une femme) garde son droit s'il a vingt-cinq années.
- JO du 28 juillet 1967, du 15 mai 1968 et du 30 août 1970 : les taux de
  cotisation (décrets n° 67-601, 68-434, 70-766), vieillesse et maladie
  ensemble.

## Ce qui a changé (règle 1)

Du 1er août 1970 au 31 janvier 1977, la pension se compte en soixantièmes,
jusqu'à 70 % (décret n° 70-654, déjà lu pour la majoration après
soixante-cinq ans). Le modèle servait les cinquantièmes jusqu'à 75 % du
décret n° 77-44 depuis 1937. La ligne du régime est coupée au 1er février 1977.

Exemple : une clerc née le 15 janvier 1915, entrée à trente ans, part à
soixante ans en février 1975 avec trente années. Le modèle lui servait
120/150 × 75 % = 60 % de son salaire de référence ; le texte, 30/60 = 50 %.
Avec quarante-deux années ou plus, 70 % au lieu de 75 %. Test :
`test_de_1970_a_1977_la_pension_se_compte_en_soixantiemes_jusqu_a_70_pour_cent`.

## Ce qui reste (dit dans l'inventaire du régime)

Avant 1970, le modèle sert encore les cinquantièmes jusqu'à 75 %. Les deux
pentes de 1951 (un soixantième puis un cent vingtième) ne s'écrivent pas dans
les paramètres du moteur ; le salaire des dix dernières années (1951) ou des
dix meilleures consécutives (1954) non plus. La borne de sept plafonds entre
le 1er août 1970 (décret n° 70-654) ; « consécutives » tombe le 1er février
1977 (décret n° 77-44, article 4, III) : de 1970 à 1977 le modèle prête les
dix meilleures non consécutives. L'assurée partie à cinquante-cinq ans avec
vingt-cinq années garde les soixantièmes jusqu'à 70 % après 1977, jusqu'au
décret n° 78-780 (non lu) : le modèle lui sert les cinquantièmes (une clerc
née en 1921 partie à cinquante-six ans en février 1977 : 72 % au modèle,
60 % au texte). Relecture sur Fable 5.2 faite.
Un chantier de moteur, à décider : il ne touche que des pensions liquidées
avant 1970.
