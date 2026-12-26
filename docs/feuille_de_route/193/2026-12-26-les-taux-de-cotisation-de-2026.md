# Les taux de cotisation de 2026 : justes, et bien calculés (26 décembre 2026)

Le propriétaire a reçu deux tableaux des cotisations de retraite d'un salarié du privé, et
demandé s'ils sont justes, et si nous les modélisons bien. Oui aux deux. En vérifiant, deux
erreurs ont paru dans la page « Droits non cotisés ».

**Les tableaux, contre les textes.** Le régime général : article D. 242-4 du code de la
sécurité sociale, rédaction du 1er janvier 2026 (LEGIARTI000053302465). L'Agirc-Arrco : accord
du 17 novembre 2017, articles 32 et 34 à 38, lus dans la base KALI.

| Part du salaire | Salarié | Employeur | Total |
|---|---|---|---|
| Jusqu'au plafond | 11,31 % | 16,67 % | 27,98 % |
| De un à huit plafonds | 10,26 % | 16,89 % | 27,15 % |
| Au-delà | 0,40 % | 2,11 % | 2,51 % |

Qui gagne plus que le plafond paie en outre 0,35 % sur la première part, dès le premier euro.

**Le simulateur.** La fiche de paie retient ces taux. Les points de l'Agirc-Arrco ne s'achètent
qu'avec 6,20 et 17 % du salaire. La pension de base ne monte plus au-dessus du plafond. Les
comptes notionnels qui portent les deux parts, celle du salarié et celle de l'employeur, en
portent tout sauf les deux contributions d'équilibre, que le propriétaire a écartées le
2 octobre 2026 : 24,10 des 27,15 points, entre un et huit plafonds.

**Ce que la page disait de faux.** Aucun calcul ne bouge.

- *La tranche 2* y versait 24,29 %, dont 30,0 % sans droits. La contribution d'équilibre
  technique y manquait, que paie quiconque dépasse le plafond : c'est 24,64 %, et 31,0 %. Un
  test confronte maintenant ces taux à ceux de la fiche de paie.
- *Le taux d'appel* n'y prélevait sans contrepartie que depuis 1992 et 1995, les années où il
  atteint 125 %. C'est depuis qu'il passe 100 % : 1971 à l'Arrco, 1979 à l'Agirc.
- *La complémentaire* n'y entrait qu'en proportion « faute d'une assiette publiée par
  tranche ». Nous avons cette assiette depuis novembre 2026 : la raison est retirée.

**Reste.**

- *Le montant de la complémentaire*, que la page pourrait donner : environ 34 Md€ prélevés sans
  droits en 2024 (appel 16,1, contribution générale 16,9, technique 1,1), contre 17,6 au régime
  général. Proposé au propriétaire.
- *Les taux de 2027* : aucun texte au 26 décembre 2026. Ceux de 2026 sont venus par un décret du
  31 décembre 2025 (n° 2025-1446). À relire début janvier.

Tests : `tests/test_frontiere_contributive.py`, `tests/test_web_revues.py`,
`tests/test_affirmations.py`.
