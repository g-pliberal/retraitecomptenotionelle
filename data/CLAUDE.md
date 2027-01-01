# Consignes de `data/` : les données et la certification

Claude Code les charge à la première lecture d'un fichier de `data/`, en plus
de `CLAUDE.md`. Une donnée modifiée déplace des résultats :
la session refait le paquet et les témoins, que ses tests lisent
(`python scripts/construire_donnees.py`, `python scripts/construire_temoins.py`),
et `python scripts/resumer_temoins.py` dit ce qui a bougé ; le reste de ce
qu'un script fabrique, `regenerer.py` le refait sur GitHub, après l'envoi
(`src/CLAUDE.md`). Une
règle du scénario 1 ne s'écrit qu'en suivant `docs/veille_droit.md`.

- **Les données** sont dans `data/`. Tous les régimes, calculés ou non : un
  fichier par régime dans `data/reference/regimes/`, qui porte sa ligne
  d'inventaire ; `inventaire.yaml`, qui les énumère, s'en fabrique par
  `python scripts/construire_inventaire.py`. L'histoire des règles :
  `reformes.yaml` et `pivots.yaml` ;
  `python scripts/calendrier_regimes.py --regime X` dit ce qu'une fiche ne
  coupe pas, `--carte` imprime le tableau des jeux de règles, et toute
  réforme qui touche un régime est coupée, absorbée ou déclarée
  `non_appliquee`.
- **Un régime, un effectif, un compte** : `docs/definitions.md` dit ce que
  chaque mot désigne, quelle source prendre et ce qui se divise ; le lire
  avant d'ajouter un régime, un nombre de cotisants ou de retraités, ou un
  rapport entre les deux.
- **Une donnée neuve ou corrigée** arrive avec le test qui la recoupe à sa
  source — un total publié, un exemple, une valeur lue —, écrit et vu rouge
  avant elle (le test d'abord, `CLAUDE.md`).
- **La théorie et la proposition** : leurs scénarios sont des univers de droit
  (`data/reference/univers/`), piles de couches (`data/reference/couches/`)
  posées sur le droit réel. Ce qu'une couche ajoute a sa fiche : celle d'un
  compte notionnel théorique dans `data/reference/regles/theorie/`, qui cite
  `docs/comptes_notionnels.md` et une source publique, et ne dit rien d'un
  parti. Ce qui n'est qu'à la proposition — son univers, ses couches, ses
  fiches, qui citent le README — est sous les mêmes noms dans
  `proposition/data/reference/` (`proposition/CLAUDE.md`), et rien d'ici n'en
  a besoin. Une variante s'écrit en couche, jamais dans le code, et le moteur
  refuse ce qu'il ne sait pas calculer (`noyau/calcul_notionnel.py`).
