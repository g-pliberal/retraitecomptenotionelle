# L'ASV : la pension en cours de service suit la grille de chaque exercice

**La demande.** Q150 du lot du 4 décembre (dossier du projet
`architecture/lot-du-4-decembre-par-les-sources/`) : la pension déjà servie
suit-elle la grille plutôt que les prix ? Restée au « Reste » de
`2026-12-03-asv-integree.md`. Règle 2 vérifiée : le fil ASV n'a fait que
déclarer Q6, Q7, Q8 et Q149 (8f9682e). Sur Opus 5.5, relue sur Fable 5.2.

**Lu au texte.** L. 645-5 : la valeur des points d'avant 2006 « peut varier
selon l'année durant laquelle les points ont été acquis et selon l'année de
liquidation » ; chaque décret la fixe « pour l'exercice ». Décret
n° 2008-1044, art. 5 (auxiliaires) ; n° 2007-458, art. 3 (dentistes) ;
n° 2007-597, art. 3, cinq rédactions (laboratoires). Pour une pension
liquidée avant la réforme (2008, 2007, 2007), la valeur du I : 2,42 € depuis
2011, 27,50 € depuis 2010, 0,96 € du second semestre 2007 à 2010 puis
revalorisés. Aucun exemple publié ; calculs posés à la main.

**Fait.** `valeurDeLExercice` (liquider.js) : la valeur moyenne d'un point à
un jour, selon la version de la fiche en vigueur ce jour et la date
d'effet ; `PensionServie.coefficient` mène la pension par le rapport de
cette valeur à l'échéance et au départ (règle « point »). La pension porte
ses points par année (`points_de_la_grille`). Deux paramètres neufs par
version : `liquidees_avant`, `tranches_des_liquidees_avant`.

**Ce qui bouge.** Chirurgien-dentiste parti en 2000 (240,4 points) : servi
7 329,75 € en 2003 (200 F, gelé) au lieu de 7 770,64 € ; 6 611 € depuis
2010. Auxiliaire partie début 2009 : 3 359,40 € au second semestre 2009
au lieu de 3 647,60 € revalorisés ; 2 611,40 € gelés depuis 2011 pour ses
points d'avant 2006. Biologiste parti en 2005 : 3 013 × 0,96 € = 2 892,48 €
de 2007 à 2010. Aucune pension au départ ne bouge ; 12 témoins sur 1 011
bougent, par leurs montants servis.

**La relecture.** Sur Fable 5.2 : grilles justes au texte, valeur par
valeur. Repris : la classe lue à la date d'effet de la pension datée, non au
départ déclaré ; une garde sans fiche ; quatre tests de plus ; les
fiches disent ce qu'elles écrivent à chaque échéance. Déclarés : l'exercice
2021 des laboratoires, présumé gelé quand la lettre le revalorise ; la
valeur des points neufs des dentistes, 22,04 € en 2009 contre 22,51 €.

**Reste.** La sage-femme : pension liquidée depuis 2012 gelée à 6,10 €, et
celle d'avant revalorisée par L. 161-23-1 jusqu'en 2025 seulement ;
l'exercice 2021 des laboratoires ; les séries AMV, C et KB d'avant les
réformes.
