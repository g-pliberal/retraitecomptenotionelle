# Le bloc `caisse` et la RATP en pilote

*Action 196, étape A, 7 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « ce ne serait pas logique de tout
regrouper dans la même fiche entre les deux pages ? » L'étude du même jour
relève trois copies de ce que le dépôt dit d'un régime : les règles et la
ligne d'inventaire dans son fichier, la bulle dans `pages.js`. Elles
divergent : 27 bulles sur 44 ne citent aucun texte de la ligne d'inventaire
de leur régime, et 41 lignes de bulles recopient un montant que la fiche
porte aussi. Gilles choisit de fusionner.

**Ce qui est fait.** Un bloc `caisse`, facultatif, dans chaque fichier de
régime : `ident` (l'adresse de la fiche sur la page), `rang`, `famille`,
`court`, `nom`, `pour`, `mode`, `droits`, `calcul`, `decide`, `fait`,
`textes`, et les champs que quelques bulles portent (`gere_par`, `argent`,
`reserves`, `cotisants_manquent`). Le chargeur (`fichiers_de_regimes`)
refuse un champ inconnu, comme pour `inventaire`. `caisses_du_site.bulles`
les lit, rangés par `rang`, et le paquet les porte sous
`bulles_des_caisses`. La page range ensemble ces bulles et celles que
`pages.js` porte encore, numérotées de dix en dix dans leur ordre : la RATP,
au rang 255, tombe entre la SNCF (250) et la CNIEG (260). La bulle de la RATP
quitte `pages.js` pour `ratp.yaml`, mot pour mot.

**Vérifié.** La page « Les caisses », rendue avant et après, est identique à
l'octet. Le paquet du simulateur écrit chaque régime champ par champ
(`construire_donnees.py`, `_regimes`) : le bloc n'y entre pas. Six tests,
dans `tests/test_bloc_caisse.py`, vus rouges à l'import.

**Pour l'étape B.** Un script déplace les bulles restantes en gardant leur
ordre (leur rang est 10 × leur place) ; un `fait` qui calcule à partir des
chiffres reste une fonction de `pages.js`, que le bloc nommera. Après B,
`textesDesCaisses` ne lit plus que le paquet.
