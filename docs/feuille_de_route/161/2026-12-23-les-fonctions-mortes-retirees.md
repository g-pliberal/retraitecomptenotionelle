# Les fonctions mortes retirées, et leurs tests passés sur le code du site

*23 décembre 2026.*

Accord du propriétaire : l'ancien code qui ne sert plus s'en va, avec sa
quarantaine de tests. Le relevé du 17 novembre en nommait 121 fonctions ; il a
été refait par l'arbre syntaxique, et répété tant qu'un retrait en rendait une
autre morte.

**Retiré.** Les fonctions de la liste `au_moteur` que rien ne lisait plus hors
des tests, avec leurs aides privées et leurs constantes : 55 fonctions,
plus de 700 lignes, de `config.py`, `macro.py`, `regimes.py`, `equilibre.py`,
`depenses.py`, `prelevements_historiques.py`, `contributions_equilibre.py`.

**Les tests.** La plupart ne se jetaient pas : leurs valeurs attendues viennent
des textes (le plafond du RCI, la Polynésie, la maladie des indépendants, le
SMIC des cultes, les classes de la CAVEC). Ils interrogent maintenant le code
du site, aux mêmes valeurs, par `catalogue_du_portage`, `macro_du_portage`,
`HistoireDuPortage` et `sous_le_reglage` (`tests/outils_pont.py`). Trois sont
partis : la confrontation de l'histoire des prélèvements au Python mort, le
découpage d'une tranche que le test refaisait lui-même, et un test de
`test_sre_jaune_referents.py` qu'un homonyme plus bas empêchait de jouer.

**Restent** dans `au_moteur` les fonctions qu'un code vivant lit encore
(`remuneration.py`, `chronologie.py`, `scripts/`). Hors de la liste,
`Contribution.due_pour` et `Affiliations.services_passes` n'ont plus que des
tests pour lecteurs.
