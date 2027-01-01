# Consignes de `src/` : le modèle

Claude Code les charge à la première lecture d'un fichier de `src/`, en plus
de `CLAUDE.md`. Le moteur d'une carrière fait foi dans `moteur/js/`, son
seul exemplaire depuis la suppression des règles Python (action 161) ; le
coût n'est qu'ici, et les données sont dans `data/`, qui ont leurs
consignes. Ne s'écrivent pas ici : le texte du site, qui s'écrit en
JavaScript (`moteur/CLAUDE.md`), ni une variante
de la proposition, qui s'écrit en couche (`data/CLAUDE.md`).

- **Le moteur d'une carrière n'a qu'un exemplaire, en JavaScript**
  (principe 4, notes de décision 0003 et 0005, action 161) : une règle
  nouvelle ou modifiée s'écrit dans `moteur/js/`, avec son test tiré de la
  source ; le Python ne la recopie pas, et la demande au portage par le pont
  (`pont.py`), une carrière ou un lot. Les témoins, que le portage calcule
  (`scripts/construire_temoins.py`), gardent ses nombres. Restent écrites
  des deux côtés quelques fonctions des chargeurs, que la fabrique lit en
  Python et le site en JavaScript : `scripts/jumeaux_gardees.yaml` les
  déclare, et `tests/test_jumeaux_au_bit.py` confronte leurs deux
  exemplaires au bit près ; l'une change, l'autre la suit dans le même
  commit. Un code neuf
  s'écrit une fois, dans le langage de l'endroit où il tourne : ici, ce que
  seule la fabrique calcule, comme le coût, qui ne se calcule qu'ici : le
  coût agrégé, celui des avantages, les carrières types et leurs départs,
  que `scripts/construire_donnees.py` fige sous les réglages de référence
  dans la table du paquet (`data/derive/agregats.json`), par les écrivains
  de `donnees/agregats.py`, et que lisent les accesseurs de
  `moteur/js/agregats.js`, ses seuls lecteurs : ceux du Python sont partis
  (note de décision 0005), et aucun ne s'y ajoute. Après
  elle, ou après toute modification des données, la session refait ce que
  ses tests lisent, et cela seul : le paquet
  (`python scripts/construire_donnees.py`), puis les témoins
  (`python scripts/construire_temoins.py`) ; si un test qu'elle lance réclame
  un autre fichier fabriqué, elle refait celui-là, par son script.
  `python scripts/regenerer.py`
  refait tout ce qu'un script fabrique — le paquet, les témoins, le
  chiffrage, les tableaux, le tableau de bord, les chiffres ancrés —, dans
  l'ordre (`--verifier` dit ce qui est périmé sans rien écrire) : GitHub le
  lance après chaque envoi (`CLAUDE.md`, « Les fichiers fabriqués et la suite
  complète sont à GitHub »), et une session ne le lance pas avant le sien ;
  `python scripts/resumer_temoins.py` dit ce qu'elle déplace,
  scénario par scénario, et le diff des témoins, chiffre par chiffre. Une
  étape dont rien n'a bougé ne se relance pas, et la suite ne revérifie pas
  ce qu'elle vient de fabriquer (`.cache/fabrique.json`, que
  `FABRIQUE_SANS_MEMOIRE=1` ignore) ; GitHub la passe de sa fabrique à sa
  suite après un envoi, et chaque nuit refait et revérifie tout.
- **Ce qui reste en Python** (note de décision 0006) : la fabrique des
  données — acquérir, certifier, lire le YAML, fabriquer le paquet —, ce qui
  calcule une population, un agrégat ou une étude sous les réglages de
  référence, ce qui fait tourner node, la carte des règles et ses contrats,
  les tests et l'outillage ; et, de l'ancien moteur Python, les chargeurs
  du paquet, sous `donnees/`, et les types que le pont échange
  (`types_du_pont/` : `Parametres`, `Carriere`,
  `AnneeCarriere`, `DateMois`…). Les accesseurs qui lisent le YAML pour la
  fabrique, le coût ou les études restent ici. Un calcul agrégé que le coût
  fait et que le site refait ne s'écrit qu'en JavaScript si le lecteur peut
  en changer le résultat — le coût le demande alors au pont, en une fois
  pour toutes ses années et ses cohortes —, et qu'ici sinon, son résultat
  figé au paquet, à deux conditions : le site n'affiche que ce que la
  fabrique calcule déjà, et le calcul n'appelle aucune règle du moteur. La
  note de décision 0007 range ainsi en JavaScript l'impôt sur le revenu, la
  revalorisation servie et la garantie de population ; elle dit aussi que le
  retrait d'une paire n'attend plus sa relecture.
- **Les temps tiennent à des mémoires** qu'il ne faut pas contourner :
  `charger_yaml`, qui rend une copie et relit le fichier dont un octet
  change ; `charger_serie_annuelle` et la table des quotients de mortalité,
  indexées sur la date et la taille du fichier, partagées et jamais
  modifiées ; le temps d'un calcul, les chargeurs marqués
  `une_fois_par_instantane` ne regardent le disque qu'une fois
  (`chargement.instantane`), un `stat` coûtant cher sous Windows ; les lois
  de mortalité calibrées, gardées dans
  `data/derive/calibrations_mortalite.json` et reprises seulement si
  l'empreinte de leurs entrées est celle du jour ; le coût agrégé, ses
  variantes et le coût des avantages, que `memoire.py` garde dans le
  `.cache/calculs/` du dépôt principal, commun à tous ses worktrees, sous
  l'empreinte du modèle — `src/` et `data/`, et le portage par lequel le coût
  simule sa grille, `moteur/js` hors des pages et la fabrique du paquet du
  jour, hors de ce qu'aucun calcul ne lit (`HORS_DU_MODELE`, que
  `scripts/lectures_du_modele.py` relève) — et,
  pour un calcul écrit dans un script ou un test, de son code, un seul
  processus faisant chaque calcul pendant que les autres l'attendent
  (`CALCULS_SANS_MEMOIRE=1` s'en passe) et ne sert que sur le modèle intact :
  qui en remplace une fonction du coût ou d'une étude s'ouvre sous
  `memoire.modele_modifie()`, et `monkeypatch` la fait taire ; une fonction
  du moteur, que le portage ne voit pas, ne se remplace pas : sa variante
  s'écrit en données (note de décision 0006). `SerieAnnuelle` et
  `Carriere` sont immuables après leur constructeur : un champ réassigné
  après coup casserait leurs mémoires sans bruit.

## Liste de contrôle

- **Un changement du moteur d'une carrière** : le test d'abord, vu rouge —
  l'exemple publié de la règle, s'il existe
  (`tests/temoins/exemples_officiels.yaml`), sinon un cas posé à la main
  depuis le texte —, sur le portage : un essai de `tests/js/`, ou un test qui
  le fait tourner par le pont ; le JavaScript, jusqu'au vert ;
  `python scripts/construire_temoins.py`, qui fait calculer les témoins au
  portage ; un nombre nouveau du résultat (`dictionnaire()`) déclare son
  type dans la table de `pont.py` (`ENTIERS_DU_RESULTAT`,
  `FLOTTANTS_DU_RESULTAT`). Ce que seule la fabrique calcule — le coût, les
  carrières types — s'écrit en Python seul, son test d'abord. Puis le
  paquet et les témoins, une fois chacun (`python scripts/construire_donnees.py`,
  `python scripts/construire_temoins.py`), et
  `python scripts/resumer_temoins.py`,
  pour voir ce qu'il déplace ; les tests de la règle et les confrontations
  légères, puis le commit : `pousser.sh` joue tous les tests courts, pages
  comprises (`.claude/rules/tests.md`). Le reste de la fabrique — l'accueil,
  le chiffrage, les tableaux, les pages, le tableau de bord, les chiffres
  ancrés — est à GitHub : `regenerer.py` ne se lance pas avant l'envoi.
  Les confrontations légères, une demi-minute sans mémoire :
  `python -m pytest tests/test_oracle*.py tests/test_trajectoire.py
  tests/test_destinie.py tests/test_estimation_officielle.py
  tests/test_verification.py` ; elles ont rougi `main` quatre fois du 6 au
  17 octobre 2026, et encore depuis (action 163, garde 4).
  L'estimation officielle et Destinie 2 y éprouvent le portage
  (`pont.scenario_actuel`), et chaque cas qu'il sert se confronte, au bit
  près, au témoin des servis (`servi_et_fige`, `tests/outils_pont.py`), qu'un
  changement voulu refait par `construire_temoins.py --servis` ; les
  exemples d'OpenFisca et des caisses passent au pont, fonction par fonction,
  par `pont.droit` (action 161). Le
  coût et ses confrontations (`test_cout.py`, `test_facteurs_depense.py`,
  `test_affirmations.py` : huit minutes sans mémoire) restent à GitHub, sauf
  pour qui change la grille ou ses poids : il les joue, avec ses contrôles
  contre la DREES, une minute, `test_controle_drees_panorama.py`,
  `test_controle_ancetre.py` et `test_controle_eacr.py`.
- **Une règle nouvelle du scénario 1** apporte un chiffre qui ne vient pas de
  nous, ou dit qu'elle n'en a pas (choix du propriétaire, 1er janvier 2027,
  action 194) : un exemple officiel que sa version cite, ou un test étiqueté
  `exterieure` (`.claude/rules/tests.md`) ; sinon, `exemples: aucun trouvé`
  et, dans `exemples_cherches`, où il a été cherché, et quand.
- **Une fonction écrite des deux côtés** (`scripts/jumeaux_gardees.yaml`) :
  la liste nomme, pour chacune, le fichier Python qui la lit et le test qui
  confronte ses deux exemplaires (`tests/test_jumeaux_au_bit.py`) ; une
  fonction de plus écrite des deux côtés s'y déclare, avec son lecteur et son
  test, et celle que plus rien ne lit en Python part, avec son entrée
  (`tests/test_jumeaux.py`, `jumeaux.ecarts_de_la_liste`).
- **Un défaut corrigé dans une règle** : la classe, pas le cas. Avant le
  commit, chercher la même erreur dans les autres régimes et les autres
  générations, et la corriger avec lui ou l'inscrire à la feuille de route
  (action 163, étape 4).
