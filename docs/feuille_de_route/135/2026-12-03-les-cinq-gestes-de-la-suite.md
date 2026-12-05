# Les cinq gestes de la suite, décidés le 3 décembre

Le 3 décembre 2026, le propriétaire a accordé les gestes 4 à 8 du diagnostic de la
suite du 2 décembre (note `2026-12-02-les-rouges-du-jour-dans-la-suite-rapide.md`).

- **Geste 5, les témoins en parallèle.** `construire_temoins.py` lance les
  témoins des valeurs et du droit, qui relancent des tests chacun dans son
  processus, pendant que le pont calcule le reste : 4 min 14 → 2 min 24 en
  local, à l'octet près. Le pont ouvert n'est pas partagé entre fils.
- **Geste 4, la suite ne refait pas ce que sa fabrique vient de faire.** La
  fabrique de la course passe `.cache/fabrique.json` à ses tranches ; les
  quatre tests qui refabriquent (témoins du portage, chiffres ancrés, témoin
  refait à l'octet, paquet) se sautent après un envoi. Chaque nuit, à 2 h
  UTC, une course sans cette mémoire (`FABRIQUE_SANS_MEMOIRE`) revérifie tout.
- **Geste 6, le verdict dit ce qui a bougé.** `resumer_temoins.py --verdict`
  écrit au verdict combien de témoins bougent depuis les derniers fichiers
  publiés, et la plus grande pension qui bouge, en euros avant et après.
- **Geste 7, les cliquets du droit daté n'échouent plus quand ils
  baissent.** La fabrique les abaisse (`abaisser_cliquets.py`, étape
  `cliquets` de `regenerer.py`, par `COMPTES`) ; une hausse reste à la main.
- **Geste 8, en partie.** Le détecteur des décomptes ne sonne plus sur un
  multiplicateur (« cinq fois la référence »). Le seuil de la garantie face
  à l'Aspa (`test_controle_drees_panorama.py`) n'est PAS élargi : la
  fourchette « de 5 à 8 fois » vient du modèle, non de la DREES, et
  l'élargir ôterait un contrôle sur un montant que rien d'autre ne tient.

Mesures sur GitHub. Avant : médiane de 23 min sur les 30 courses du 2 et du
3 décembre, fabrique de 10 à 13 min, tranche la plus lente de 11 à 13. Après,
course de a1bd120, sans mémoire des calculs : fabrique 9,4 min, tranches de
5,6 à 10,3, publication comprise environ 21 min. La tranche la plus lente
porte maintenant `test_ecrans.py` (quatre tests de plus de 2 min 30 chacun),
que les poids des tranches, remesurés par cette course, répartiront.
