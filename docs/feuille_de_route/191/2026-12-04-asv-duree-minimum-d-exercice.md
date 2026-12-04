# L'ASV demande dix ans d'exercice avant le 15 février 1985, un an depuis

**La demande.** Dans la nuit du 3 au 4 décembre, les corrections que la
règle 1 du projet tranche sans le propriétaire (lot de décisions du
4 décembre, dernière partie) : « ASV : la durée minimum d'exercice de dix
ans avant 1985 », restée au « Reste » de `2026-12-03-asv-integree.md`. Sur
Opus 5.5, relue sur Fable 5.2 ; aucun autre chantier sur l'ASV.

**Lu au texte.** Décret n° 71-542, article 7 : « La durée minimum
d'exercice d'activité professionnelle mentionnée à l'article L. 682 du Code
de la sécurité sociale est fixée à dix ans » (LEGIARTI000006766682,
jusqu'au 15 février 1985), puis « à un an » (LEGIARTI000006766683 ;
R. 645-1 depuis le 21 décembre 1985). Les décrets de chaque profession y
renvoient (n° 75-891, art. 9 ; n° 84-254, art. 7 ; n° 81-1046, art. 2 et
12 pour les directeurs de laboratoire). La date d'effet décide ; le décret
n° 85-207 n'a pas de disposition transitoire.

**Fait.** Les cinq fiches de l'ASV coupées au 15 février 1985 :
`exercice_minimum_annees` à 10 avant, 1 depuis (les médecins n'avaient que
l'an, coupé au 1er janvier 1985). Un champ neuf, `exercice_compte_depuis`
(`1946-07-01`) : `anneesDExercice` (liquider.js) compte aussi l'exercice du
métier d'avant le régime. Les dispositions transitoires (n° 71-544, art. 6
et 7 ; n° 72-968, art. 7 et 8 ; n° 75-891, art. 9 ; n° 84-254, art. 7) ne
le comptent que sous des conditions d'âge et de cotisation que le modèle
ne sait pas : il compte tout depuis juillet 1946, le plus qu'elles puissent
compter. Un refus du modèle est donc un refus du texte ; un service peut
être de trop, présomption écrite dans chaque fiche.

**Ce qui bouge.** Médecin né en 1919, libéral de 60 à 65 ans, pension au
1er janvier 1984 : 0 € au lieu de 1 585,58 € par an. Auxiliaire médical
né en 1915, de 58 à 65 ans : 0 € au lieu de 202,31 € ; de 25 à 65 ans,
servi comme avant. Chirurgien-dentiste né en 1917, de 60 à 65 ans : 0 € au
lieu de 842,56 €. Médecin né le 15 février 1920, cinq ans, pension au
1er mars 1985 : servi, 1 677,97 €. Aucun des 966 témoins ne bouge.

**La relecture.** Sur Fable 5.2 : les textes confirmés pour les quatre
professions. Repris : les directeurs de laboratoire, que la session
laissait hors à tort (n° 81-1046, art. 2 et 12) ; la prose, qui prêtait à
L. 645-1 le décompte depuis 1946, quand ce sont les décrets transitoires ;
la ligne non cotisée comptée avant le régime (branche « lignes ») ; un test
de cette branche, une sage-femme, les bornes (dix ans pile, neuf ans trois
quarts, février et mars 1985).

**Vérifié.** `tests/test_sections_sante.py` (fiches, douze carrières, la
branche lignes), rouges puis verts ; la suite rapide ; les témoins. Deux
cliquets de valeurs de repli relevés par la coupure (dentistes 4 → 6,
sages-femmes 2 → 4), raison dans les fiches.

**Au propriétaire.** Coder les conditions d'âge des décrets transitoires,
ou garder la présomption ; servir, depuis mars 1985, le praticien refusé
avant (une demande nouvelle le pouvait) ; la présomption de convention
depuis 1946, quand les conventions étaient départementales avant 1960.
