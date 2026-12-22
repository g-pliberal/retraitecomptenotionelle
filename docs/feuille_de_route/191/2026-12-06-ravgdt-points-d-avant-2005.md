# 191 : buralistes, les points d'avant 2005 à la forme de 2005 (Q138)

Le barème d'avant l'exercice 2005 n'est pas lisible : les tranches de remises
de l'article 15 de l'arrêté du 13 novembre 1963 manquent à l'index, et aucun
exemple chiffré n'est publié. Le lot du 4 décembre 2026, tranché par les
sources, retient la forme de 2005 : ces exercices se comptent comme l'article
14 le fait depuis 2005, tranches (8 100, 16 100, 38 800 €) et valeur d'achat
(3,59 €) ramenées à l'exercice par les prix, fiabilité moyenne.

- Fiche `ravgdt_allocation_viagere` : les deux versions d'avant 2005 portent
  `forme_empruntee_a_l_exercice: 2005` ; approximation et historique récrits.
- Moteur : `pointsTabac` (`moteur/js/droit/acquerir.js`) emprunte la version
  de l'exercice nommé et ramène tranches et valeur d'achat par
  `coefficientPrix`.
- Régime : les lignes de cotisation de 1963 à 2005 portent `bareme_points`.

Exemple (tests/test_ravgdt.py) : née en janvier 1961, dix exercices de 1995 à
2004 à 20 000 € de remises, partie à 65 ans en 2026 : rente entière de
1 103,62 € par an au lieu de 3 015,43 € au rendement de la cotisation, servie
aux 10/15 de l'article 16, 735,74 € au lieu de 2 010,29 €.

Témoins : les sept statut_gerant_debit_tabac baissent, de −4 % à −22 % au
scénario 1 (les générations les plus anciennes, aux carrières d'avant 2005,
le plus). La pratique de la caisse reste à confirmer (question posée à la
Caisse des dépôts).

**Corrigé le 22 décembre 2026** : les tranches d'avant 2005 étaient au dépôt, et le modèle les
lit désormais (`2026-12-22-ravgdt-les-vraies-tranches.md`).
