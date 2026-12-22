# Action 194 : le contrôle Z3 repart, le barème des buralistes déclaré

**La panne.** « Propriétés du droit (Z3) » était rouge depuis le 6 décembre
2026 : un de ses tests échouait, et l'étape du contrôle se sautait. Un seul
renvoi en cause sur tous ceux des régimes, le barème en points des gérants de
débits de tabac. Il cite son texte « depuis le 1er janvier 2005 », et les
lignes de cotisation de 1963 à 2005 le portent aussi.

**Ce que c'est.** Une approximation voulue et déjà déclarée au régime
(question Q138, `191/2026-12-06-ravgdt-points-d-avant-2005.md`) : les tranches
de remises d'avant 2005 ne sont pas dans l'index, ces exercices se comptent
donc à la forme de 2005. La citation est juste, le contrôle ne connaissait pas
l'approximation. Elle entre aux cas attendus
(`tests/cliquets_de_justesse/proprietes_attendues.yaml`), en écart connu,
jusqu'au 31 décembre 2004. Aucune pension ne bouge.

**Pourquoi personne ne l'a vu.** La suite complète n'installe pas Z3 et saute
ce test. Qui ajoute à un régime un renvoi cité (`textes`) lance
`pip install -e '.[dev,z3]'` puis `python -m pytest tests/test_proprietes_z3.py`.

**Reste.** Deux propriétés de la pension sont « indécises » : Z3 ne répond pas
dans ses dix minutes (`pension.un_mois_de_plus_depuis_2004` et
`pension.partir_plus_tard_en_travaillant`). C'était déjà le cas à la dernière
course verte, le 6 décembre. Elles portent la course à une vingtaine de
minutes et restent un avertissement : ni faute trouvée, ni preuve.

**Corrigé le 22 décembre 2026** : les tranches d'avant 2005 étaient au dépôt, et le modèle les
lit désormais (`191/2026-12-22-ravgdt-les-vraies-tranches.md`).
