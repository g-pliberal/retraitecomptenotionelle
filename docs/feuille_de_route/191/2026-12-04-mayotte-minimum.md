# Mayotte : le minimum de pension de la caisse, de 2003 à aujourd'hui

**La demande.** Étape 1 du dossier `architecture/salaries-de-mayotte/` des
fichiers du projet, après la formule de 1987 : règle 1, sans décision du
propriétaire. Sur Opus 5.5, relu sur Fable 5.2 ; aucun autre chantier sur
Mayotte.

**Les textes.** Ordonnance n° 2002-411, article 14 ; décret n° 2003-589,
article 15 : de 2003 à 2018, 50 % du Smig mensuel de Mayotte, au taux plein,
au prorata de la durée comme la Cnav le calcule ; depuis 2019, le montant
minimal, au prorata sous le tiers de la durée requise, puis 60 % plus 20 %
(jusqu'à la moitié) ou 40 % (jusqu'à 70 %) du montant proratisé, et du
montant majoré à 70 % et au-delà.

**Fait.** `legislation/mayotte_minimum.csv`, montants datés, au paquet
(`minimum_de_mayotte`) ; `minimumDeMayotte` (liquider.js), l'éligibilité au
taux plein, et la pension portée au minimum à l'étape qui complète, avantage
`minimum_de_mayotte` à l'inventaire ; la liquidation à nouveau de 2003 y est
portée aussi. La période de 2018 de `cssm_mayotte` se scinde au 1er janvier
2019.

**Ce qui bouge.** Exemples de la Cnav : 3 393,00 € en 2013 (50 trimestres sur
104) ; en 2021, 5 271,84 €, 6 645,96 € et 8 109,24 €. Parti en 2000 avec
3 000 € par an de 1987 à 1999 : 2 488,10 € servis en 2003, non 1 534,16 €.
Témoin : l'indépendant de Mayotte né en 1965, +12,2 % au scénario 1
(6 777,52 €, non 6 039,40 €).

**La relecture.** Fable n'a trouvé aucun défaut de la règle ; ajoutés à sa
demande, les tests des bornes des paliers, et à la fiche, trois écarts
déclarés (palier majoré à la durée d'assurance, réversion sur la pension
relevée, ordre avec l'écrêtement du minimum contributif).

**Vérifié.** `tests/test_mayotte.py`, cinquante-deux cas ; la suite rapide,
hors `test_justesse` déjà rouge sur `main` (tableau de bord périmé).

**Reste.** Le plafond des retraites depuis 2024 (sans texte trouvé) ; la
durée des polypensionnés ; le nombre d'années de 2006 à 2027 (étape 2) ; le
plafond d'avant 2005 et les coefficients (étape 3) ; les conditions
d'ouverture de 1987 ; le minimum de 1987, qui attend le Smig d'avant 2002.
