# Action 194 : la femme divorcée à son profit partage la réversion du fonctionnaire

Règle 1, sur Opus 5.5, relue sur Fable 5.2. Après le gel de la veuve
remariée (3bf5fba), seul chantier alors sur la réversion de la fonction publique.

**Fait.** Avant 1980, le modèle donnait toute la réversion du fonctionnaire à
la veuve. Lus aux fac-similés : loi du 14 avril 1924, article 26 (divorce
postérieur à la loi, prononcé au profit de la femme : partage par moitié) ;
loi n° 48-1450, article 35 (au profit exclusif, non remariée avant le décès :
prorata des mariages) ; code de 1964, L. 44 et L. 45 (parts égales). La
relecture a trouvé la loi adoptée le 21 décembre 1966 (Sénat, texte définitif
n° 92) : prorata, la veuve gardant au moins la moitié ; version `partage_1967`,
supposée, présumée en vigueur au 1er janvier 1967. Nouveaux paramètres lus par
`admisAilleurs` et `partDuSurvivant` : `ex_conjoints_a_leur_profit`,
`ex_conjoints_divorces_depuis`, `part_minimale_du_survivant`. Le FSPOEIE
d'avant 1979 lit aussi le champ.

**Saisie.** `ex1_profit` (oui, non, vide) ; la chronologie le porte en
`fin.au_profit_exclusif_de` de l'union. Vide : présumé à son profit, comme le
FSPOEIE le faisait déjà.

**Ce qui bouge.** Fonctionnaire mort en mars 1960, pension de 30 000 F, veuve
épousée en décembre 1952, ex-épouse (1925-1950) divorcée à son profit, non
remariée : la veuve reçoit 87/387 de 15 000, soit 3 372, au lieu de 15 000.
Aucun cas témoin ne bouge. Tests :
`test_la_divorcee_a_son_profit_partage_la_reversion_du_fonctionnaire`,
`test_la_saisie_dit_en_faveur_de_qui_le_divorce_a_ete_prononce`.

**Reste.** Lire la loi de décembre 1966 au JO (numéro et date), la loi
n° 75-617 (articles 13 et 14, 1976) et la loi n° 78-753 (L. 44 et L. 45 au
18 juillet 1978), que `partage_1967` ignore. Ni l'accroissement de la part au
décès de l'une, ni la condition de mariage de la divorcée, ni la CNRACL à
part. La carte de résultat ne dit pas encore la présomption.
