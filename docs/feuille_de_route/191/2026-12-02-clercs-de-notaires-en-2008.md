# Les clercs de notaires en 2008 : la ligne du nouveau règlement s'ouvre au 1er juillet

**La demande.** Le point 7 du compte de l'étape 7 (« ce qu'il reste à
trancher », 2 décembre) : la ligne de liquidation de la CRPCEN qui porte la
réforme de 2008 s'ouvrait au 1er janvier 2008, quand le décret n° 2008-147
« entre en vigueur au 1er juillet 2008 à l'exception du c du 1° de
l'article 1er » (article 2, JORFARTI000018126264). Le texte est clair ; la
correction est tranchée par la règle 1 du propriétaire. Le 2 décembre, sur
Opus 5.5. Aucun autre chantier ne touchait les fichiers communs.

**Lu au texte.** L'index LEGI arrête l'ancien article 85 du décret
n° 90-1215 (LEGIARTI000006775248) au 30 juin 2008 et ouvre le 1er juillet
les articles 85 (la durée, LEGIARTI000018129115), 85-1 (la décote et la
surcote, LEGIARTI000018129112) et 85-2 (leurs calendriers,
LEGIARTI000018129109). L'âge de l'article 84 (le c du 1°) vaut depuis le
18 février (LEGIARTI000018129122).

**Fait.** L'ancienne ligne court jusqu'au 30 juin 2008, la nouvelle s'ouvre
le 1er juillet et cite ses trois renvois, la durée à l'article 85, la décote
et la surcote à l'article 85-1, comme la SNCF et la RATP citent leurs
articles 12 et 13. Le test des renvois rangés
(`tests/test_renvois_dates_au_jour.py`) le dit, vu rouge d'abord ; le
compteur des renvois sans texte passe de 233 à 230 ; la CRPCEN rejoint les
régimes qu'un texte coupe en cours d'année (`test_coupures_au_mois.py`).

**Aucun résultat ne bouge.** 2 478 cas sondés (générations 1946 à 1953,
quatre mois de naissance, deux sexes, sept âges d'entrée, départs de
janvier à juin 2008) rendent le même détail avant et après ; les 935
témoins de simulation et les 86 rendus de page aussi. Le calendrier de la
durée (150 trimestres avant juillet 2008), la décote (opposable depuis le
1er juillet 2010) et la surcote (trimestres effectués après le 1er juillet
2008) portaient déjà leurs dates. Exemple : une clerc née en janvier 1948,
entrée à 38 ans, partie en mars 2008, a 88 trimestres sur 150 requis, au
taux de 75 % sans décote : 31 162,86 € × 75 % × 88/150 = 13 711,66 € par
an, avant comme après.

**Vérifié.** Relecture à l'aveugle sur Opus 5.5 dans un contexte neuf (la
relecture sur Fable 5.2 a buté sur la limite d'usage du modèle) : date et
citations justes ; elle a fait récrire une phrase de la note, qui donnait
l'âge du c du 1° dès le 1er janvier, quand il ne vaut que du 18 février.
Vérification indépendante, un oracle Python écrit du texte, mois par mois
de 2007 à 2009 : aucun écart ; la faute volontaire (coupure au 1er janvier)
est prise sur six mois ; l'oracle rougit sur l'ancienne fiche. Z3 : aucune
surprise, les trois renvois prouvés à une seule ligne chaque jour.

**Trouvé, laissé.** L'ancien article 85 majorait de 5 % par année entière
cotisée après soixante-cinq ans, jusqu'au 30 juin 2008 ; l'ancienne ligne
ne la porte pas. Défaut antérieur, hors de cette correction. Du 1er janvier
au 17 février 2008, l'ancien article 84 n'ouvrait cinquante-cinq ans qu'à
l'assurée : l'approximation nommée de la fiche demeure.
