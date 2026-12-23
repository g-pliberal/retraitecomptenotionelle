# Les 45 autres bulles dans leurs fiches

*Action 196, étape B, 7 décembre 2026.*

**Ce qui est fait.** Un script, lancé une fois, a lu `TEXTE_DES_CAISSES` et
`TEXTES_DES_CAISSES` dans `pages.js` (évalués par Node) et a écrit, à la fin
du fichier du régime que chaque bulle nommait, son bloc `caisse`, relu par
PyYAML et comparé champ à champ à l'original. Le rang est dix fois la place de
la bulle dans l'ancien ordre ; la RATP garde 255. Les deux tables quittent
`pages.js` ; `textesDesCaisses` ne lit plus que le paquet, qu'il range par
`rang` (le paquet trie ses clés).

**Les faits qui comptent.** Trente `fait` étaient des fonctions des chiffres
de la caisse. Ils deviennent des phrases où un code entre accolades
(`{part.etat}`, `{ans_de_reserves}`, `{retraites_premiere_annee}`…) nomme le
chiffre ; `CHIFFRES_DES_CAISSES` dit comment la page l'écrit, et
`faitDeLaCaisse` lève une erreur sur un code inconnu. Celui de la CAVP, qui
choisissait entre deux phrases, a deux branches,
`si_plus_de_retraites_que_de_cotisants` et `sinon`.

**Perdu au passage.** Les commentaires qui ouvraient deux groupes de bulles
dans `pages.js` (régimes fermés, caisses sans relevé de la Commission des
comptes) ; ce qu'ils disaient des champs `argent` et `cotisants_manquent` est
au schéma.

**Vérifié.** `/caisses` rendue avant et après : identique à l'octet. Le paquet
ne gagne que les 45 bulles (`bulles_des_caisses`), rien d'autre ne bouge.
Quatre tests de plus dans `tests/test_bloc_caisse.py`, trois vus rouges ;
`pytest -m "rapide or site"` vert.

**Reste.** Les codes de données (`CAISSES`, `SECTIONS`, `COMPLEMENTAIRES`…
de `caisses_du_site.py`) dans le bloc ; puis l'étape C, avec les erreurs de
classement du constat du 7 décembre (dossier du projet,
`notes/caisses-et-regimes/2026-12-07-constat.md`), dont l'action 193 a déjà
traité l'État (« géré par le SRE (DGFiP) ») et la Cnav.
