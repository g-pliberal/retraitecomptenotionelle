# Mayotte : les pensions servies revalorisées aux arrêtés de 2004 à 2012

**La demande.** Suite de l'étape du plafond et des coefficients : règle 1,
sans décision du propriétaire. Sur Opus 5.5 ; aucun autre chantier sur
Mayotte.

**Les textes.** Les neuf arrêtés de l'article 13 de l'ordonnance
n° 2002-411, relus au Journal officiel : « les pensions de vieillesse
liquidées avec entrée en jouissance antérieure au [1er avril 2012] sont
revalorisées à cette date d'un coefficient égal à [1,021] ». Article 13,
rédaction du 19 décembre 2012 : L. 161-23-1.

**Fait.** `PensionServie._mayotte` (`moteur/js/revalorisation.js`) : de 2004
au 1er avril 2012, les arrêtés au lieu des lignes du régime général,
chacun pour une pension entrée en jouissance avant sa date ; fiabilité
haute. Avant et après, le régime général.

**Ce qui bouge.** La pension de 2000 liquidée à nouveau en 2003 : × 1,43975
de 2003 à 2012, non × 1,164. Témoins : trois salariés de Mayotte, la
pension d'aujourd'hui du scénario 1 (1935 : 4 373,92 € → 5 410,85 €).

**La relecture** (Fable 5.2) : rien de grave ; la fiabilité, corrigée ; un
test de borne ajouté (février 2012). Signalé, hors étape : les lignes du
régime général retenues depuis le 1er janvier de l'année d'effet, déjà
reçues par la colonne du mois (effet de juin 2009 au régime général, et à
Mayotte en avril 2013 : 1,013 deux fois).

**Vérifié.** `tests/test_mayotte.py` (130), la suite rapide (hors fichiers
fabriqués périmés), `-m site`, le filet.

**Reste.** Les coefficients des salaires depuis 2013 (article 7 de 2012
renvoie à un article 13 muet) ; les pensions servies de 1987 à 2003.
