# Version du 29 décembre 2026 : les tests courts avant l'envoi

Avec l'accord du propriétaire, et sans un contrôle de moins. Quand le calcul,
les données ou le site changent, `pousser.sh` joue tous les tests courts, pages
comprises, de front avec son filet (`-m court`, `scripts/tests_courts.py`) : ils
prennent la place de la suite rapide, que la session jouait avant d'envoyer. Sur
GitHub, les petits chiffres se refont avant la première vague de tests
(`regenerer.py --legers`), et une seconde ne suit plus que des résultats ; la
mémoire des calculs survit à un échec et passe d'une vague à l'autre. Le § 10 le
dit désormais. Ne rejouer que les tests dont un fichier lu a changé n'est pas
retenu : une lecture oubliée laisserait passer un envoi que la suite entière
refuse. Détail :
`docs/feuille_de_route/135/2026-12-29-moins-d-attente-quand-le-calcul-change.md`.
