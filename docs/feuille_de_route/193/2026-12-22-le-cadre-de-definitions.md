# Le cadre de définitions des régimes

*Action 193, 22 décembre 2026. Lot 5 de l'évaluation du dossier de GPT 6.3
Astra (https://claude.ai/artifact/WKyA8TBAkfFiD1LgPbTeY5).*

**La demande.** Gilles, le 22 décembre : « D'accord sur les quatre, on
commence ». Le lot 5 met dans la documentation sa note du 8 décembre,
corrigée et raccourcie, avec ses six décisions.

**Ce qui est fait.**
- `docs/definitions.md`, déclaré en `etat` : ce que veulent dire régime,
  caisse, cotisant et retraité, les trois règles pour diviser, la source de
  chaque nombre, les ruptures de série. `data/CLAUDE.md` et la carte du dépôt
  y renvoient.
- La note de décision 0010 : les six décisions telles qu'il les a confirmées,
  les deux premières changées, et les deux autres choix du même jour.
- `_schema.yaml` décrit `effectifs_manquent`, que le chargeur admettait et que
  le schéma taisait.
- `tests/test_definitions.py` : le schéma et le chargeur connaissent les mêmes
  champs du bloc `caisse`, et les codes et chemins que cite le document
  existent.

**Vérifié à la source** : les écarts du COR aux Comptes de la Sécurité sociale
(octobre 2025, p. 143 ; octobre 2026, p. 199), le changement de payeur de 2025
(octobre 2026, p. 216, 226 et 227), et l'origine du repère « 2,25 » retiré
(Institut des politiques publiques, p. 58).

**Ce qui ne bouge pas.** Aucune page, aucune simulation.

**Ce que le lot des chiffres observés doit savoir.**
- Les Comptes révisent leurs années passées : les cotisants libéraux de 2024
  passent de 882 980 (édition d'octobre 2025) à 869 724 (octobre 2026), ceux
  de l'État de 2 008 352 à 1 968 835. Prendre la dernière édition, et la dire.
- L'évaluation propose de garder la projection du COR pour la complémentaire
  des indépendants, faute de cotisants observés en 2024 ; la décision 1 ne
  l'admet pas en tête. La série du COR est observée jusqu'en 2023 : ce couple
  de 2023 est une issue, à vérifier.
- `docs/definitions.md` dit en tête que la page n'applique pas encore tout :
  la phrase s'ôte quand ce sera fait.
