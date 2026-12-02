# Les rouges du 1er et du 2 décembre dans la suite rapide et le filet

Le 2 décembre 2026, à la demande du propriétaire, après un diagnostic de la
suite (durée, utilité, justesse). Main était tombé rouge sept fois en deux
jours, une course sur trois, sur des tests de moins d'une seconde que la
suite rapide ne jouait pas : leur fichier entier est rangé « complet » ou
« controle ».

- Ces tests passent à la suite rapide par `EXCEPTIONS` (`tests/conftest.py`),
  et `GARDES_RAPIDES` (`tests/test_niveaux.py`) les y tient : la ligne
  d'inventaire de chaque avantage, les décomptes des pages, la garantie du
  panorama de la DREES, les trimestres d'enfant du coût, deux tests des
  référents.
- Le filet d'avant l'envoi (`tests/filet_avant_envoi.txt`) les joue aussi,
  avec `test_affirmations.py::test_le_controle_passe`, laissé hors de la
  suite rapide : quarante secondes de calcul, dont neuf pour un seul cas.
  Le filet entier tient en 53 secondes sur quatre cœurs.
- Les ancres de la prose qui lisent le dépôt se vérifient sans le modèle
  (`verifier_prose.ancres_muettes`, `tests/test_prose_ancres.py`), en six
  secondes, dans la suite rapide et le filet. Rejoué sur l'envoi CNBF
  d9665bc, il signale les trois ancres qui avaient fait échouer la fabrique.
- `test_le_temoin_refait_revient_a_l_octet`, une minute, quitte la suite
  rapide pour la complète.

Mesurée en local sur quatre cœurs, la suite rapide passe de 3 min 08 à
3 min 15 : la minute retirée tournait en parallèle d'autres tests, et ne
pesait pas sur la durée. Le budget de deux minutes n'est pas tenu ; ce qui la
fait durer reste à chercher.
