# Les gérants de débits de tabac : les points depuis l'exercice 2005, au texte

**La demande.** Deuxième pièce du branchement du RAVGDT au moteur, le
5 décembre : les points sur les remises, non plus sur la cotisation. Sur
Opus 5.5. Seul chantier sur le régime ; aucun autre ne déplace ses témoins.

**Fait.** `pointsTabac` (`moteur/js/droit/acquerir.js`), sous
`bareme_points: ravgdt_remises_corrigees`, porté par les lignes de
cotisation du fichier du régime depuis 2005 : les remises de l'exercice aux
tranches de l'article 15 (8 100, 16 100 et 38 800 €), divisées par cent fois
la valeur d'achat de l'exercice (3,59 € pour 2005 à 4,94 € pour 2025, lue
dans les versions de `ravgdt_allocation_viagere`, qui entre au paquet) ;
au-delà de 2025, la dernière valeur suit les prix. La valeur de service vient
du bloc `servi` du fichier du régime, datée au 1er juillet (1,99 € en 2006,
2,42 € en 2025, 2,44 € depuis le 1er juillet 2026, puis les prix). La
version `points_tabac_a_valeur_d_achat` part de l'exercice 2005, comme
l'article 15 le dit. Test d'abord, vu rouge à 4 513,14 € pour 2 013,77 €.

**Hors champ.** Les points d'avant 2005, en attente du choix du
propriétaire, restent au rendement de la cotisation (0,49). La rente ou le
capital, la réduction, la réversion : pièces suivantes.

**Cliquets.** Les six versions de la fiche, d'ancien format, entrent au
paquet sans trace de lecture : le cliquet des versions lues sans trace monte
de 148 à 154, hausse voulue, dite à la fiche. Chacune dit ce qui a été
cherché comme exemple, si bien que celui des versions sans preuves ne bouge
pas. Le régime rejoint les coupures au jour (`test_coupures_au_mois.py`).

**Ce qui bouge.** Le cas 1 du dossier, 21 exercices à 20 000 € de 2005 à
2025, née en janvier 1961, partie à 65 ans : 832,14 points, 2 013,77 € par
an, contre 4 513,14 € après la pièce 1 et 5 024,46 € avant. Témoins,
scénario 1 : `statut_gerant_debit_tabac` (−17,35 %), `…_ne_le_20_septembre_1968`
(−15,01 %), `…_1965` (−13,47 %), `…_1955` (−8,92 %), `…_1945` (−2,95 %) ;
le scénario 2 ne bouge pas, les autres comme le 1 ou un peu moins.
