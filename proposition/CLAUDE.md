# Consignes de `proposition/` : ce qui est au parti

Claude Code les charge à la première lecture d'un fichier de ce dossier, en plus de
`CLAUDE.md`. `proposition/LISEZ-MOI.md` dit ce qu'il porte, et ce qui est à la
proposition et reste ailleurs.

- **Le dossier répète l'arborescence du dépôt** : ce qui n'est qu'à la proposition y a le
  chemin qu'il aurait à la racine, et n'est jamais aux deux endroits. Une note, une
  archive ou un journal qui cite l'ancien chemin ne se récrit pas.
- **Ce qui y entre** : rien de ce dont un scénario 1 à 5 a besoin n'est ici, et rien de ce
  qui n'est qu'au parti — une couche, une fiche, une variante, une étude, une
  présentation — ne s'écrit ailleurs (`tests/test_dossier_de_la_proposition.py`).
- **Une fiche, une couche, un univers** s'écrivent comme les autres : lire d'abord
  `data/CLAUDE.md`. Une fiche d'ici cite le README ; un motif de couche, le README ou
  `docs/comptes_notionnels.md`. Après l'avoir changée, refaire le paquet et les témoins,
  et lire ce qui a bougé.
- **Un document** suit la règle de la prose (`.claude/rules/prose.md`), et son régime est
  déclaré avec les autres, dans `data/reference/prose/zones.yaml`.
- **Une étude** se lance depuis la racine du dépôt ; son test est dans `tests/`.
