# La CCI de Paris : la prestation transitoire, jusqu'au taux plein

**Reprise, au 5 décembre 2026.** Étape 2 de la part de la chambre (note
`2026-12-05-cci-paris-part-de-la-chambre.md`) : la prestation transitoire de
l'article 10 est servie, à qui part dans les conditions de l'article 11, E, 1.
Restent, une étape par session : les autres voies de l'article 11 (A, les
conditions du RSAV réunies au 31 décembre 2005 ; B, C, D ; E, 2 ; leurs
abattements), qui étendent la garde
`liquidation.auxConditionsDeLaPrestationTransitoire` ; la revalorisation au
départ (9, B) et l'indexation sur le point ; la garantie de l'annexe II (9, D) ;
la réversion. Commencer par `tests/test_cci_paris.py`, section « la prestation
transitoire », et la deuxième approximation de la version `adossement` de la
fiche `cci_paris_transfert_2006`.

**Ce qui est fait.** Article 10 : jusqu'au taux plein, la chambre sert la
pension du RSAV ; au taux plein, le maintien est recalculé pour que le droit
commun de la carrière à la chambre, plus lui, l'égale. L'agent ne liquide donc
pas un droit commun décoté. Le modèle, qui sert un montant par an, ajoute à la
prestation complémentaire l'écart entre le droit commun liquidé sans décote ni
coefficient (`liquiderChaqueRegime` neutralisant `decote_surcote`) et celui
qui est servi, quand le régime général est décoté. Article 2 : la prestation
n'est due qu'aux départs « dans les conditions prévues ci-après » ; seul le E, 1
est porté, en paramètres de la fiche (soixante ans, vingt ans de chambre
jusqu'en 2014, 146 à 164 trimestres de 2006 à 2015 ; « 2016 : Conditions
CNAV »). La fiche entre aux fiches datées du moteur ; ses textes reçoivent leur
date de lecture et ses versions ce qui a été cherché comme exemple.

**Ce qui bouge.** Né en janvier 1946, à la chambre de 1969 à 2005, 148
trimestres, parti à soixante ans en février 2006 : 14 457,75 € par an avant,
17 561,85 € depuis (6 551,03 € de la chambre au lieu de 3 446,93 €), à 1 % au-dessus
de la pension du RSAV au 31 décembre 2005. Le voisin de 1971, 140 trimestres,
n'est pas au E : 11 622,09 €, inchangé.

**Vérifié.** Quatre tests neufs et deux récrits, vus rouges puis verts. Relu sur
Fable 5.2 : « publiable après corrections » ; faites : la garde de l'article 11
(la première version servait tout agent décoté), la fiche et les commentaires,
les approximations écrites. Non faite : `_a_taux_plein` relit le taux du détail
rendu, comme `_reconstituees_a_taux_plein` ; le total, lui, est posé sur la
pension du RSAV.
