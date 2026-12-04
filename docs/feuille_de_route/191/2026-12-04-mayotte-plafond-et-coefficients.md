# Mayotte : le plafond de la caisse avant 2005, et les coefficients de 2004 à 2012

**La demande.** Étape 3 du dossier `architecture/salaries-de-mayotte/` des
fichiers du projet, après les années du salaire moyen : règle 1, sans
décision du propriétaire. Sur Opus 5.5 ; aucun autre chantier sur Mayotte.

**Les textes.** Le plafond : décret n° 87-175, articles 9 et 21 (arrêtés
préfectoraux, non lus) ; décret n° 2003-589, article 21 (« 825 EUR par
mois », JORFARTI000002051609). Les coefficients : ordonnance n° 2002-411,
article 13, et ses neuf arrêtés, relus au Journal officiel (1,037 en 2004
à 1,021 au 1er avril 2012 : × 1,43975) ; « ce coefficient majore également
les cotisations et salaires [...] des pensions [...] dont l'entrée en
jouissance est postérieure à cette date ».

**Fait.** `legislation/mayotte_plafond_avant_2005.csv` (1987 : 5 472 € ;
1988-1996 lus sur le tracé de la note de la caisse de 2021, `estimee` ;
1997-2002 : 8 232 € ; 2003 : 9 900 € ; 2004 : 10 422 €), réuni au barème de
la Cnav par `charger_plafond_de_mayotte` ; il borne le salaire moyen et les
cotisations. `legislation/mayotte_revalorisation.csv`, au paquet
(`revalorisation_de_mayotte`), lu par `coefficientRevalorisationDeMayotte` :
régime général jusqu'en 2003, arrêtés de Mayotte, puis régime général après
le 1er avril 2012, sans recompter celui-ci.

**Ce qui bouge.** 8 000 € en 2003, pension du 1er juin 2012 : 11 518,00 € au
salaire moyen, non 9 256,00 €. 12 000 € par an de 1995 à 2011, même départ :
2 300,98 € par an, non 2 494,10 € (le plafond l'emporte). Témoins : les sept
salariés de Mayotte, de −7 % à −69 % (salaire moyen national, très au-dessus
du plafond de la caisse avant 2005).

**La relecture** (Fable 5.2) : un défaut grave, corrigé (le coefficient
d'avril 2012 compté deux fois depuis 2013, +2,1 %) ; l'année d'un arrêté
d'avril reçoit désormais son coefficient, comme le barème de la Cnav ; le
plafond de 2004 passe `moyenne` ; écarts récrits.

**Vérifié.** `tests/test_mayotte.py` (127), la suite rapide (hors
`test_pages_en_dossier`, déjà rouge), le filet, `-m site`.

**Reste.** Les pensions servies aux coefficients de Mayotte de 2004 à 2012
(écart déclaré) ; les conditions de départ de 1987 ; la majoration pour
enfants sans texte ; la réversion sur la pension de 2003 ; le texte qui
revalorise les salaires depuis 2013 (article 7, rédaction de 2012).
