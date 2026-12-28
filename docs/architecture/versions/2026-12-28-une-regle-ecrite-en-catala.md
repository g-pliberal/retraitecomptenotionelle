# Version du 28 décembre 2026 : une règle du moteur écrite en Catala

Décision du propriétaire : les règles du scénario 1 s'écrivent en Catala au
fur et à mesure qu'on les reprend. Le minimum contributif est la première. Sa
source est `catala/minimum_contributif/`, que `js/faire.sh` compile dans
`moteur/js/droit/minimum-compile.js`, commité, parce que GitHub n'a pas le
compilateur ; `tests/test_catala.py` refuse un fichier compilé dont les
sources ont changé. `moteur/js/droit/minimum.js` l'appelle, et le moteur
garde ce qui n'est pas la règle : compter les trimestres, lire les barèmes,
partager entre les régimes. Le fichier compilé ajoute 60 Ko, compressé, à ce
que le simulateur charge. Détail :
`docs/feuille_de_route/198/2026-12-28-le-minimum-contributif-remplace.md`.
