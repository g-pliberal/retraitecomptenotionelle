# Les réserves de chaque caisse, de fin 2012 à fin 2025

Le 6 décembre 2026, le propriétaire veut les réserves de chaque caisse dans le
temps. Chaque rapport annuel du COR, de juin 2014 à juin 2025, donne le
tableau des réserves des régimes en répartition à la fin d'une année ; ils
sont saisis dans `data/reference/regimes/reserves_regimes_historique.csv`
(source `cor_reserves_regimes_historique`), fin 2025 restant dans
`reserves_regimes.csv`, que la projection des complémentaires lit seule.

**Sur la page.** Les neuf fiches dont le COR compte les réserves (Agirc-Arrco,
CNRACL, Ircantec, RCI, CNAVPL et CNBF base et complémentaire ensemble, Banque
de France, CRPCEN) tracent leur courbe sous « D'où vient son argent ». Le
paquet porte `caisses.<caisse>.historique_reserves`.

**À savoir.** Fin 2018 manque partout (aucun rapport) ; fin 2019, l'Agirc-Arrco
seule (diaporama de novembre 2020) ; fin 2020, la Banque de France manque.
Valeur comptable jusqu'en 2017, de marché depuis 2020 : le saut de la Banque
de France (5,7 à 15,4 Md€) en vient. La complémentaire des libéraux de 2012
et 2013 comprend sans doute la CAVP (fiabilité moyenne). La fonction publique
d'État, au tableau en 2015 et 2016, n'a pas de courbe sur sa fiche.

**Les tests** (`test_page_caisses.py`), vus rouges : les lignes de chaque année
somment au « Total des réserves » de son rapport ; la série de l'Agirc-Arrco
recoupée à 2012, 2019 et 2025 ; une courbe sur chaque fiche à réserves, et sur
elles seules.
