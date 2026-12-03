# Les non-titulaires d'avant l'Ircantec : les points de l'IPACTE et de l'IGRANTE à leur taux, majorés à leur date

**La demande.** Le 3 décembre, la fiche préparée suivante du recensement du
2 décembre : les non-titulaires de l'État avant l'Ircantec (dossier du projet
`architecture/non-titulaires-avant-ircantec/`, fac-similés lus le
29 novembre). Sur Opus 5.5, relu sur Fable 5.2 ; aucun autre chantier ne
touchait les fichiers communs, `main` vert sur `55fba2e`.

**Où en était le dépôt.** La correction n° 8 des fac-similés (1er décembre)
avait ouvert l'IPACTE en 1949 et lu sa table de 1951 et ses majorations pour
enfants, mais comptait chaque année au taux d'une pension prise depuis 1968,
12,6 % majorations comprises, et déclarait l'écart pour les pensions prises
plus tôt. L'IGRANTE restait à 2,1 %, sans majoration.

**Fait.** Données seules, le moteur sachant déjà changer l'échelle des points
(`ConversionsPoints.echelle`). Les majorations d'un huitième (1960) et de
40 % (1968) de l'IPACTE, de 40 % (1968) et de 3,5 % (1971) de l'IGRANTE
deviennent des lignes sans successeur de `regimes/conversions_points.csv` : la
pension les reçoit si elle prend effet depuis leur date, la pension servie à
leur date aussi. L'IPACTE compte ses points à 8 %, 9 % dès 1960, 12,5 % dès
1968, sur 4,75 plafonds dès 1961, et paie 8 %, 2 %, 4 %, 4,5 % puis 6,7 % ;
l'IGRANTE paie 2,5 % et compte 2,5 %, puis 3,5 % dès 1968. Les salaires de
référence sont au franc de l'arrêté (`scripts/fetch/openfisca_points.py`, ses
compléments ; `valeurs_point.csv`). Quatorze transcriptions entrent aux
textes apportés.

**La relecture.** Sur Fable 5.2 : taux, parts appelées, dates et salaires de
référence conformes aux transcriptions ; les bornes du 1er janvier 1960 et
1968 et les pensions servies tiennent. Corrigés : trois phrases des fiches de
règles restées à l'ancien modèle, la source des quatre lignes d'échelle, et
deux tests de plus, les bornes et la pension servie. Réserves : l'appel
entier de l'IGRANTE de 1960 à 1967 et la moitié appelée de l'IPACTE de 1960
à 1962 se déduisent des textes de 1959 et de 1968 ; la majoration de 1971
n'est lue qu'à l'article 1er de l'arrêté du 10 mars 1971.

**Chiffre.** Une année 1955 à 1,5 plafond : 288,24 points IPACTE dans une
pension de 1965, 403,54 dans une de 1985 (le modèle en donnait 403,54 aux
deux). Une année 1965 à 0,8 plafond : 134,51 points IGRANTE dans une pension
de 1967, 194,90 en 1985 (188,6 et 188,6 avant). Trois témoins sur 952
bougent : les contractuels publics nés en 1925, 1935 et 1945, de +0,07 % à
+0,22 % au scénario 1.

**Reste.** Le second statut, contractuel non cadre, IGRANTE seule jusqu'à
trois plafonds (décision du 1er décembre) : envoi suivant. La liquidation
d'avant 1971 sous le droit propre des deux régimes (ajournement, versement
unique sous 500 points, dix ans de services) : retouche du moteur. La valeur
du point d'avant 1971 et les salaires de référence propres de l'IGRANTE :
à lire ; la valeur de service de l'IGRANTE en 1960, 0,175 NF selon l'article
24 de l'arrêté du 17 février 1960 (non transcrit), quand le dépôt lui prête
celle de l'IPACTE.
