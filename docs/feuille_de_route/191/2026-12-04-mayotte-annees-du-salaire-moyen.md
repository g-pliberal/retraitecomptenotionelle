# Mayotte : les années du salaire annuel moyen, de 2006 à 2027

**La demande.** Étape 2 du dossier `architecture/salaries-de-mayotte/` des
fichiers du projet, après le minimum : règle 1, sans décision du
propriétaire. Sur Opus 5.5 ; aucun autre chantier sur Mayotte.

**Le texte.** Décret n° 2003-589, article 7, II (LEGIARTI000006781026,
LEGIARTI000026514457) : cinq années de 2003 à 2005, « augmenté d'un an tous
les deux ans jusqu'en 2009 puis d'une année par an » : 6 en 2006 et 2007,
7 en 2008 et 2009, 8 en 2010, 15 en 2017. Rédaction du 1er janvier 2018
(LEGIARTI000033155445), pensions de 2018 à 2027 : 16 années avant 1957, une
de plus par génération, 24 pour 1964, 25 dès 1965 (I). Le modèle en prenait
vingt-cinq dès 2006.

**Fait.** `nombre_de_meilleures_annees` sur les périodes de 2006 à 2017 ;
champ neuf `nombre_de_meilleures_annees_par_generation` (schéma, chargeur,
paquet, `nombreDAnneesRetenues`) sur celles de 2018 à 2027 ; la période de
septembre 2026 coupée au 1er janvier 2028, où la table cesse (vingt-cinq
années). L'écart déclaré de la fiche `mayotte_pension_de_base` est retiré.

**Ce qui bouge.** Née en janvier 1954, 4 000 € par an de 1990 à 2004,
9 000 € de 2005 à 2013, partie à soixante ans en février 2014 : douze
années, non toute la carrière, 2 691,03 € par an au lieu de 2 127,60 €
(+26,5 %). Les pensions portées au minimum de Mayotte ne bougent pas.
Témoins : les deux salariés de Mayotte, +15,9 % (1955) et +20,2 % (1945)
aux scénarios 1, 3 et 5.

**La relecture** (Fable 5.2) : aucun défaut. Une autre lecture du « tous
les deux ans » ferait monter en 2007 et 2009 (5 en 2006, 6 en 2008) : la
lecture tenue raccorde aux seize années de 2018, l'exemple Cnav de 2013 (11)
ne tranche pas ; question au propriétaire. Dès 2028, vingt-cinq années pour
toute génération : interprétation, le I ne nommant que 1965.

**Vérifié.** `tests/test_mayotte.py`, 115 cas ; la suite rapide, le filet,
`-m site`.

**Reste.** Le plafond de la caisse avant 2005 et les coefficients de 2004
à 2012 (étape 3) ; les conditions de départ de 1987 ; la majoration pour
enfants sans texte ; la réversion sur la pension recalculée en 2003.
