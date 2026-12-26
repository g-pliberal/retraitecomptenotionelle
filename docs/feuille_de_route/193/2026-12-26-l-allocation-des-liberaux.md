# La retraite de base des libéraux prise avant 2004 (26 décembre 2026)

**L'erreur.** Le modèle comptait cent points par trimestre, à la valeur de 2004 ramenée par les
prix, quelle que soit la date du départ. Ces points n'existent que depuis 2004. Avant, le régime
servait une allocation, et jusqu'en juin 1978 elle était la même pour tous.

**La règle, par date de départ** (fiche `cnavpl_montant_allocation`).

| Départ | Durée d'exercice | Montant |
|---|---|---|
| 1949 à avril 1956 | dix ans | moitié de l'allocation aux vieux travailleurs salariés (AVTS), au taux minimum |
| avril 1956 à juin 1978 | quinze ans | 343,20 F, 600 F en avril 1962, puis l'AVTS depuis novembre 1964 |
| juillet 1978 à 1982 | quinze ans | l'AVTS, et 1/60 du taux de la caisse par trimestre cotisé au-delà de 60 |
| 1983 à 2003 | aucune | 1/60 de l'AVTS par trimestre, 150 au plus |

Depuis 1983, qui a quinze ans d'assurance et d'exercice réunis a l'AVTS entière.

**Ce qui bouge.** Base seule, au salaire moyen, départ en juillet à 65 ans :

| Libéral né en | Avant | Après |
|---|---|---|
| 1905, à 30 ans, parti en 1970 | 703 € par an | 252 € |
| 1905, à 58 ans, parti en 1970 | 229 € | 0 € (sept ans d'exercice) |
| 1912, à 25 ans, parti en 1977 | 1 707 € | 724 € |
| 1917, à 25 ans, parti en 1982 | 3 491 € | 3 711 € |
| 1928, à 25 ans, parti en 1993 | 6 524 € | 6 102 € (160 trimestres, 150 comptés) |

Trente-six des 1 033 témoins bougent au scénario 1, tous de libéraux et d'artistes partis avant
2004 : de −9,9 % (sage-femme née en 1935) à +0,3 %. Les scénarios 2, 4 et 6 ne bougent pas.

**La relecture.** Un second Opus a relu la règle contre les textes : montants, dates, plafond et
majoration justes. Il a fait ajouter les 210 F de 1950, dater du 8 septembre 1955 la coordination
avec les artisans et les commerçants, et déclarer trois écarts. La version de 2004, ajoutée à sa
demande, mettait à zéro les pensions en points : les témoins l'ont montré, un test le garde.

**Reste.**

- Les numéros du Journal officiel qui diraient quand quinze ans ont remplacé dix : 26 avril 1956
  d'abord, puis 15 mars 1958, 5 septembre 1950 et 25 août 1961 (article 7). Et le 30 mars 1978
  (majoration), le 8 septembre 1955 (coordination), le 12 février 1961 (montant minimum).
- La « dernière activité » que l'article 7 demandait n'est pas dans le modèle.
- La majoration de juillet 1978 des pensions déjà servies : aucun texte lu ne la dit.

Tests : `tests/test_allocation_des_liberaux.py`.
