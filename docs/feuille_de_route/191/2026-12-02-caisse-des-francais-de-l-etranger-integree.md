# La Caisse des Français de l'étranger entre au dépôt : quatorze fiches posées, les catégories d'avant 1969 au modèle

**La demande.** Le 2 décembre, troisième des fiches préparées hors du dépôt
que le propriétaire fait intégrer une à une, après les marins et la CAVOM : le dossier
du projet `architecture/caisse-francais-etranger/` (préparé le 24 novembre).
Sur Opus 5.5 ; aucun autre chantier ne touchait les fichiers communs (la
CAVOM venait d'être publiée, suite verte).

**Fait.** Les quatorze fiches posées sous `data/reference/regles/`, leurs
trois tables sous `data/reference/legislation/`, et les trois dates qu'elles
bornent ajoutées au vocabulaire (`demande.adhesion`, `demande.rachat`,
`affiliation_obligatoire.fin`) ; la fiche du régime récrite (textes,
manque) ; `textes.py --inscrire` (cliquet abaissé à 9 116) ; deux décrets
d'autres régimes (marins, fonctionnaires) déclarés sans effet sur la
validation des périodes d'indemnité de soins aux tuberculeux. Treize fiches
n'ont pas de code : le modèle ne porte pas encore leurs règles.

**Ce que le modèle corrige** (fiche `assurance_volontaire_categories`). La
règle des vingt-deux ans naît de l'arrêté du 9 décembre 1968 et vise l'âge
« à la date de la demande », à compter de 1969 : le modèle l'appliquait dès
1966 ; il ne l'applique plus qu'aux périodes ouvertes depuis 1969. La saisie
dit la catégorie dans l'ordre d'aujourd'hui, par sa part du plafond, et
accepte la 4e : la « 1re classe » d'avant 1969, le quart, s'y déclare (l'aide
du formulaire le dit), et l'apprenti en mobilité depuis 2021 ; de 1969 à
2020, la 4e est refusée à qui a passé vingt-deux ans. Le salaire trimestriel
s'arrondit à l'euro depuis 2014, comme au barème de la Cnav.

**Ce qui bouge.** Né le 10 février 1946, assuré en 1967 dans la classe des
trois quarts : 1 564,50 € au compte au lieu de 521,50 € (10 260 F au texte).
2026, 3e catégorie : 24 032 € au lieu de 24 030 €. Aucune pension de témoin
ne bouge au scénario 1 : un seul témoin porte l'assurance volontaire, en
3e catégorie de 2015 à 2024, et l'arrondi n'y change rien d'entier.

**Vérifié.** Tests de la zone et suite rapide verts. Vérification
indépendante sur sept cas, aux seuls barèmes de la Cnav et aux arrêtés, avec
cinq fautes volontaires toutes détectées ; Z3 prouve que les versions de
chacune des quatorze fiches couvrent chaque point de leurs dates une fois et
une seule, et trouve dans chacune une borne décalée d'un jour
(`architecture/integration-des-fiches/cfe/` du dossier du projet).
Relecture à l'aveugle sur Opus 5.5, Fable 5.2 étant à sa limite d'usage :
chiffres, parts et arrondi justes ; quatre constats corrigés — l'aide du
formulaire, qui disait la 4e « avant » le trimestre des vingt-deux ans quand
elle le comprend ; la 4e qu'un adulte pouvait déclarer de 1969 à 2020 ; la
période ouverte en 1968, que le modèle rangeait en 4e en 1969 ; trois
phrases de la fiche qui décrivaient encore l'ancien code.

**Reste.** Les règles des treize autres fiches (non-salariés hors de France,
rachats, assurance continuée, parent chargé de famille, tierce personne,
indemnité de soins aux tuberculeux), et les dix points ouverts du dossier, à
trancher chacun à l'intégration de sa fiche ; le plafond qui change au
1er juillet de 1982 à 1984, que le forfait d'une année partielle ne suit pas
(l'année entière est juste) ; le plafond du paquet, en euros arrondis avant
2002 (0,40 € l'an au plus). La fiche suivante : le régime de base des
avocats (CNBF).
