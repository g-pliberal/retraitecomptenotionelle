# La complémentaire des agents généraux d'assurance (CAVAMAC) : le fichier de régime entre au modèle

**La demande.** Le 4 décembre, le propriétaire fait intégrer les fiches préparées hors
du dépôt ; pour la CAVAMAC (dossier du projet
`architecture/cavamac-complementaire/`, préparé le 24 novembre), le fichier de
régime seul, sans attendre le choix du propriétaire sur D1 à D4. Sur Opus 5.5,
relu sur Fable 5.2 ; aucun autre chantier sur ce régime ni ses cas témoins.

**Fait.** `cavamac_complementaire.yaml` remplacé par la fiche proposée : le
décret n° 67-1169 du 22 décembre 1967 (et non un « décret n° 68-1101 ») ; les
taux d'appel lus au décret (127,5 % en 2001, 142,9 % de 2004 à 2017, 129,5 %
de 2018 à 2021, 121,6 % depuis 2022) ; l'assiette des commissions de l'année
précédente ; la première année, depuis 2012, sur le plafond de la sécurité
sociale ; la ligne du règlement de 2026 au 18 juillet. `taux_calcul_points`
et `servi` y sont, inertes : le moteur ne les lit pas sur ce chemin.

**Un défaut du moteur, corrigé.** `assietteDeLExercice` (`acquerir.js`)
reprenait le revenu brut de l'année d'avant, sans le facteur des commissions
(2,387) : le compte versait 60 000 × part × taux au lieu des commissions ;
dans les points, le facteur multipliait aussi le forfait du début. Le facteur
s'applique désormais au revenu lu, jamais au plafond. Seule la CAVAMAC porte
facteur et décalage ensemble. Test : `tests/test_cavamac_au_texte.py`.

**Ce qui bouge.** De -4 % à -6 % de pension. Né le 1er janvier 1959, agent
de 25 à 67 ans au double du salaire moyen : 26 967,92 € par an deviennent
25 579,04 € (effet 2026) ; né en 1945, parti à 65 ans en 2010 : 13 367,37 €
deviennent 12 548,21 €. Avant 2012, la première année ne cotise plus : elle
n'a pas d'année précédente, comme le texte le veut. Les montants des cas de
`test_sections_liberales.py` refaits, leurs coefficients inchangés.
`reformes.yaml` déclare que la réforme du 1er janvier 2024 ne coupe pas la
cotisation ; borne des valeurs de repli relevée de 6 à 7 (la ligne de 2026).

**La relecture** a trouvé, et la session corrigé : la réforme de 2024 non
déclarée, une citation fausse dans le test, D4 présenté comme du texte, la
raison du cliquet absente de la fiche. Reste, déclaré au `manque` : la
cotisation de l'année de cessation, « due intégralement jusqu'au 31 décembre »
(statuts de 2011, article 6), proratisée au modèle.

**Reste à ouvrir.** Les choix D1 à D4 au propriétaire (le taux d'appel qui
n'ouvre pas de droit, D1, est le plus lourd : de -7,7 % à +17,6 %) ; puis le
moteur : le taux d'appel, le capital unique sous 1 500 points, la longue
carrière hors de l'ouverture de la base, le cumul de 2016, l'année de
cessation. Les fiches de `versions-proposees.yaml` attendent la même étape.
