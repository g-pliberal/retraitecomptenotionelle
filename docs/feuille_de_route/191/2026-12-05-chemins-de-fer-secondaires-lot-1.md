# Les chemins de fer secondaires, premier lot : routage, catégories, salaire moyen

**La demande.** Intégrer le régime de la loi du 22 juillet 1922 préparé dans
`architecture/chemins-de-fer-secondaires/` des fichiers du projet (règle 1, sans
décision du propriétaire) ; aucun autre chantier sur ce régime. Sur Opus 5.5.

**Le texte.** Décret n° 54-953, article 4 : seuls les embauchés d'après le
1er octobre 1954 vont au régime général ; les autres restent à la caisse. Loi de
1922, articles 3, 12 et 13 (rédactions de 1943) : un an de stage ; catégorie A à
soixante ans, au soixantième ; catégorie B à cinquante-cinq ans après quinze ans
actifs, au cinquantième ; le salaire moyen des trois dernières années, affecté
depuis 1954 des coefficients des arrêtés de révision (arrêté du 11 avril 1957,
article 3, et suivants).

**Fait.** Deux statuts, `agent_chemins_fer_secondaires` (A) et
`agent_chemins_fer_secondaires_actif` (B, classement `chemins_fer_secondaires_actif`) ;
le fichier du régime, les huit fiches, les 77 transcriptions et les tables posés ;
`annees_de_stage` (chargeur, paquet, liquidation) ; `N_dernieres_annees` lu sur les
trente-six derniers mois de service, une année incomplète pour ses mois, avec les
coefficients de la version (`coefficients_des_salaires`, tiré du CSV par
`tables_du_droit.py`) ; avant 1954, les salaires nominaux ; depuis 1984, sans table
lue, ceux du régime général. Le régime sort du régime fusionné
(`regimes_exclus` de `fusion.js`) : fermé en 1954, il n'a plus de cotisant, et ses
180 trimestres et ses trois dernières années seraient devenus la règle fusionnée.
C'est le choix le plus simple et réversible : une ligne. Les tests voisins qui
faisaient partir l'agent à cinquante-cinq ans prennent le statut actif.

**Ce qui bouge.** Sédentaire né en janvier 1930, agent de 1950 à 1989 (20 000 € en
1989, 4 % de moins chaque année avant), parti à soixante ans en février 1990 :
12 888 € par an du seul régime, au lieu de 28 014 € de cinq régimes (13 597 € du
régime pour ses années 1950 à 1954, et le régime général, l'UNIRS et
l'Arrco pour 1955-1989).

**La relecture** (Fable 5.2) : un défaut, corrigé sous un test (une année
incomplète comptait pour une année entière). Réserves déclarées dans les fiches :
le mois de l'année de la date d'effet hors de la moyenne ; la borne au mois du
décret n° 54-953 (l'embauché du 1er octobre 1954 passe au régime général).

**Reste**, en lots : l'écrêtement et le minimum de l'article 17 bis ; la majoration
pour enfants au père comme à la mère ; la limite d'âge ; la revalorisation de la
caisse jusqu'en 1992 ; la réversion ; la part des employeurs
(`verifier_donnees.py --appliquer`) ; les coefficients de 1984 à 1992 dans l'index
LEGI ; le champ de saisie de la catégorie, au chantier des pages.
