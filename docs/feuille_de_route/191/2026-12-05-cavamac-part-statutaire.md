# La CAVAMAC : seule la part statutaire ouvre des droits, et l'année de cessation est due entière avant 2011 aussi

**La demande.** Le moteur de la CAVAMAC, après son fichier de régime
(`2026-12-04-cavamac-integree.md`), avec les recommandations du lot du
4 décembre retenues le 5 décembre, déclarées, et posées à la caisse (dossier du
projet `architecture/lot-du-4-decembre-par-les-sources/LISEZ-MOI.md`) : Q17
(D1), Q106 ; Q20 (D4), tranchée par le décret du 5 novembre 1870 pour la date
d'entrée en vigueur. Sur Opus 5.5, relu sur Fable 5.2 ; aucun autre chantier
sur la CAVAMAC (le fil du cumul s'est retiré).

**D1, le texte.** « La majoration de cotisation afférente à la fraction du taux
d'appel excédant 100 p. 100 n'ouvre pas de droit supplémentaire » (décret
n° 92-1372, article 1er, redit à chaque taux d'appel) ; « CA désigne le montant
de la cotisation génératrice de droits » (statuts de 2011, article 10 ;
règlement de 2026, article 1er). Rendement technique de la caisse : 0,3829 /
7,597 en 2023, 0,3994 / 7,9246 en 2024, 0,4123 / 8,1806 en 2026, 5,04 %.

**Fait.** Champ de cotisation `droits_au_taux_de_calcul` (schéma, lecteur,
axes, paquet) : sur le chemin des cotisations portées au rendement
(`acquerir.js`), la cotisation est réduite à la part `taux_calcul_points`. La
CAVAMAC seule le porte ; le compte notionnel garde toute la cotisation versée.
`rendements_points.csv` : 5,04 % sur toute la carrière, estimé avant 2023.
Q106 : `cotisation_entiere_l_annee_de_cessation` à 1968 sur les lignes d'avant
juillet 2011. Tests : `test_cavamac_au_texte.py`.

**Ce qui bouge.** Hausse, d'autant plus forte que la carrière cotisait à
l'appel de 100 % : né le 1er janvier 1951, agent dès 22 ans au double du
salaire moyen, parti à 60 ans et 6 mois en 2011 : 8 846,80 € par an deviennent
11 039,78 € (+24,8 %) ; né en 1965, parti à 62 ans et 9 mois en 2027 :
18 972,85 € deviennent 18 111,88 € (-4,5 %). Montants des cas de
`test_sections_liberales.py` refaits, coefficients inchangés.

**La relecture** a demandé, et la session fait : l'inventaire, le document des
régimes et les témoins refaits ; la prose de Q17, Q20 et Q106 dite
« recommandation retenue », non « tranchée » ; une citation rétablie ;
l'en-tête du CSV. Laissé : aucun test de pension tiré d'un exemple publié de
la caisse ; la même classe de défaut est possible dans toute section au
rendement dont le taux d'appel a changé (la CAVP, 105,4 % en 2026).

**Reste.** D3 (capital unique), D2 (longue carrière jusqu'à 64 ans), Q25
(cumul de 2016) : notes suivantes du même jour.
