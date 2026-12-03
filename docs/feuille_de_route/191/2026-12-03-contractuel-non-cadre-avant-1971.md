# Le contractuel public non cadre d'avant 1971 : l'IGRANTE seule, jusqu'à trois plafonds

**La demande.** Le 3 décembre, le reste laissé par l'intégration des
non-titulaires d'avant l'Ircantec
(`2026-12-03-non-titulaires-avant-l-ircantec.md`) : le second statut que la
décision du 1er décembre a tranché, « deux statuts » (dossier du projet
`architecture/non-titulaires-avant-ircantec/versions-proposees.yaml`, section
`decisions`). Sur Opus 5.5 ; aucun autre chantier ne touchait les fichiers
communs, `main` vert sur `e5b4773`.

**Le texte.** L'IPACTE n'affilie que l'ingénieur ou l'agent de catégorie A
(décret n° 51-1445, article 2). L'IGRANTE assied ses cotisations sur
« l'ensemble de la rémunération [...] dans la limite du triple du plafond »,
et sur la seule part sous le plafond pour qui relève de l'IPACTE (décret
n° 59-1569, article 2). Le modèle ne connaissait que le cadre.

**Fait.** Le statut `contractuel_public_non_cadre` : régime général seul de
1945 à 1959, IGRANTE sur ses deux tranches de 1960 à 1970, Ircantec depuis.
La fiche `igrante_tranche_2`, d'un à trois plafonds (`tranche_1_3_pass`),
aux taux, aux points (`points_de: igrante`, donc majorés en 1968 et 1971) et
à la liquidation de la fiche `igrante`, sur le modèle de la tranche 2 de
l'Arrco. Le portage le range parmi les contractuels de droit public (limite
d'âge, cumul) et au profil des non-titulaires. Les deux libellés disent la
distinction, qui ne joue plus depuis 1971 ; le menu du simulateur offre le
second statut sous « Fonction publique et militaires ». Les témoins balaient
le nouveau statut. Tests : `tests/test_contractuel_non_cadre_avant_1971.py`.

**Chiffre.** Le cas C de la décision, né en 1924, payé deux plafonds de 1951
à 1984, parti en février 1985 : sous le statut du cadre, 614,71 € par an
d'IGRANTE et 3 425,36 € d'IPACTE à son départ ; en non cadre, aucune
IPACTE, et 614,71 € plus 595,79 € d'IGRANTE, la tranche 2 doublant
la première. Une année 1965 à deux plafonds fait 487 points IGRANTE pour une
pension de 1985, le double d'un plafond ; à quatre plafonds, 731, le triple.

**Cliquets.** Les renvois sans texte cité passent de 238 à 240 : la tranche 2
reprend les deux renvois de la fiche `igrante` (durée requise, abattement),
sans texte comme les siens. Régimes calculés : 85 ; options du menu : 79.

**Reste.** Ceux de la fiche `igrante` : son salaire de référence propre, la
valeur du point d'avant 1971, la liquidation d'avant 1971 sous le droit propre
des deux régimes.
