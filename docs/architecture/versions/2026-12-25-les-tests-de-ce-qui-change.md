# Version du 25 décembre 2026 : les tests de ce qui vient de changer

Décision du propriétaire. Avant un envoi, une session jouait la suite rapide
et les tests de sa zone, dix à quinze minutes que GitHub rejouait aussitôt.
Elle ne joue plus que les tests de ce qui vient de changer, dont
`.claude/rules/tests.md` donne la table ; la suite entière reste à GitHub, et
le site ne change que si tout y passe. Le § 10 le dit désormais, et le § 9.1
dit que la suite rapide vise deux minutes : elle en prend un peu moins de
quatre. Rien ne change dans `tests.yml` ni dans `pousser.sh`. Détail :
`docs/feuille_de_route/163/2026-12-25-les-tests-de-ce-qui-change.md`.
