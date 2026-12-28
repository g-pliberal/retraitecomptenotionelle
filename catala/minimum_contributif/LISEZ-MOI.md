# Le minimum contributif, écrit en Catala

La règle que le site applique est ici, en Catala 1.3.2, le langage de l'Inria où
chaque calcul s'écrit sous l'article de loi qu'il applique. `js/faire.sh` la compile
dans `moteur/js/droit/minimum-compile.js`, que `moteur/js/droit/minimum.js` seul
appelle (action 198 de la feuille de route).

| Module de `src/` | Ce qu'il écrit |
|---|---|
| `minimum_contributif` | le droit depuis le 1er avril 1983, et le plafond de toutes les pensions depuis 2012 |
| `minimum_avant_1983` | la pension minimum d'avant le 1er avril 1983 |
| `cumul_avant_2004` | la limite du cumul des minimums de plusieurs régimes, de décembre 1984 à 2003 |
| `artisans_avant_1973` | la borne des artisans et commerçants qui ont des périodes d'avant 1973 |
| `minimum_international` | la pension proratisée avec des périodes à l'étranger |
| `regimes_speciaux` | les trimestres qu'un régime spécial paie au titre de la coordination |
| `cultes` | la fraction d'avant 1998 de la pension des cultes |
| `revision` | le minimum révisé quand une autre pension s'ajoute |
| `baremes` | les montants de la Cnav, pour les exemples ; le site donne les siens, ceux des fiches |

`tests/` rejoue les exemples publiés par la Cnav et par les circulaires. Ce que chaque
module n'écrit pas, ou lit d'un texte discutable, est dit en tête du module.

## Changer la règle

1. Écrire l'exemple dans `tests/`, le voir échouer, puis changer `src/`.
2. `bash catala/minimum_contributif/js/faire.sh` : joue les exemples et compile.
3. `node --test tests/js/minimum-catala.test.js` : les résultats de l'ancien calcul,
   gardés dans `tests/js/ancien-minimum.json`, avec les corrections et leur texte.
4. Commiter les sources et le fichier compilé ensemble : `tests/test_catala.py` refuse
   l'un sans l'autre.

## Installer le compilateur

    apt-get install opam && opam init --bare --disable-sandboxing
    opam switch create catala ocaml-system.4.14.1
    opam install catala.1.3.2 js_of_ocaml-compiler zarith_stubs_js

`séquence de 1, n` de la bibliothèque de Catala 1.3.2 s'arrête à n − 1, contre ce que dit
sa documentation : les modules écrivent n + 1, et un exemple échouerait si cela changeait.
