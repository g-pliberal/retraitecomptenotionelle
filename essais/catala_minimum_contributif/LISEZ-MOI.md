# Le minimum contributif écrit en Catala : l'essai du 28 décembre 2026

La règle du minimum contributif, écrite en Catala 1.3.2 (le langage de l'Inria pour
la loi) d'après les textes seuls, sans lire le moteur, puis comparée à lui. Le site ne
s'en sert pas : la branche attend la décision du propriétaire, continuer ou s'arrêter.

- `src/minimum_contributif.catala_fr` : le droit depuis le 1er avril 1983 au régime
  général, chaque article cité au-dessus du calcul qui l'applique.
- `src/cumul_avant_2004.catala_fr` : la limite du cumul des minimums de plusieurs
  régimes, du 1er décembre 1984 au 31 décembre 2003.
- `src/baremes.catala_fr` : les montants, que `outils/bareme.py` écrit depuis les barèmes
  de la Cnav.
- `tests/` : les exemples publiés par la Cnav et par la circulaire ministérielle
  n° 84/22, tous retrouvés.
- `js/` : la même règle compilée en JavaScript (`faire.sh`), appelée comme le site
  l'appellerait (`essai.mjs`).
- `comparaison/` : les tirages au hasard contre le moteur, formule seule
  (`fonctions.mjs`) puis carrières entières (`carrieres.mjs`, `garanti.mjs`).

## Refaire l'essai

    apt-get install opam && opam init --bare --disable-sandboxing
    opam switch create catala ocaml-system.4.14.1
    opam install catala.1.3.2 js_of_ocaml-compiler zarith_stubs_js
    clerk test tests/                      # les exemples publiés
    bash js/faire.sh && node js/essai.mjs  # la voie JavaScript
    node comparaison/fonctions.mjs <dépôt> 60000

Les carrières entières se jouent sur une copie du moteur où `instrumenter.py` pose un
journal :

    mkdir comparaison/moteur && cp -r <dépôt>/moteur/js <dépôt>/moteur/donnees.json comparaison/moteur/
    python3 comparaison/instrumenter.py comparaison/moteur
    NAISSANCES=1940-1964 node comparaison/carrieres.mjs 1500 1 toutes
    NAISSANCES=1925-1943 node comparaison/garanti.mjs 1500 41 fonction

La règle n'a pas été retouchée depuis la lecture du moteur : l'histoire de l'essai, ses
écarts et leur sort sont dans la note de feuille de route de l'action 137.
