# Mayotte : les conditions d'ouverture du décret de 1987

**La demande.** Suite de Mayotte, règle 1, sans décision du propriétaire.
Sur Opus 5.5 ; aucun autre chantier sur Mayotte.

**Le texte.** Décret n° 87-175, articles 2 et 27 (LEGIARTI000006770150,
LEGIARTI000006770180) : pension d'ancienneté à cinquante-cinq ans avec
120 trimestres, proportionnelle à soixante avec 20 ; sous 20, « à l'issue de
la période transitoire prévue à l'article 26 », remboursement de la part
salariale. Article 26 : un système provisoire, par arrêté préfectoral, pour
les cinq premières années (1987 à 1991). Article 4 : rien avant 1987, donc
120 trimestres hors de portée avant 2003 (76 au plus).

**Fait.** La période de 1987 de `cssm_mayotte` coupée : 1987-1991 et
1992-2002, toutes deux à soixante ans ; la seconde porte le champ neuf
`assurance_minimum_trimestres: 20` (schéma, `regimes.py`, paquet), que
`liquider.js` lit en tête des régimes en annuités : pension de 0 €, « non
attribuée ».

**Ce qui bouge.** Né en 1940, 32 trimestres, parti à cinquante-cinq ans en
1995 : départ non ouvert (âge opposable 60), non 789,44 € servis ; née en
1936, 16 trimestres, partie en 1996 : 0 €, non 407,32 €. Témoins : les
salariés de Mayotte de 1925 et 1935, partis à soixante-quatre ans,
n'affichent que l'âge d'ouverture, 60 au lieu de 55 ; aucun montant.

**La relecture** (Fable 5.2) : rien de grave ; libellé du détail, prose et
commentaires précisés. Non vérifié : que la majoration de durée servie à
Mayotte avant 2003 soit la bonification de l'article 5 (un an par enfant).

**Vérifié.** `tests/test_mayotte.py` (137), confrontations légères, suite
rapide : seul le rouge de `main` (`test_justesse`, tableau de bord).

**Reste.** Le système provisoire (arrêté non lu), le remboursement, l'inapte
(articles 6 et 27), le minimum de 22,5 % du SMIG ; la majoration pour
enfants sans texte ; la contribution d'équilibre Agirc-Arrco.
