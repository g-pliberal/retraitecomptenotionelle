# La page supprimée qui revenait

**Le défaut.** Le 22 décembre 2026, une session supprimait
`caisses/index.html` pendant que GitHub la refaisait. Au rebasage,
`scripts/pousser.sh` gardait la version de `main` de tout fichier fabriqué en
conflit, y compris de celui que la session supprimait : la page est revenue
sur le site, avec son titre faux.

**La correction.** Un fichier fabriqué que le commit rejoué supprime reste
supprimé. On le sait en comparant le commit à son parent, et non aux étages du
conflit : quand `main` a déplacé la page, git pose le conflit sur la nouvelle
adresse, que la session n'a jamais supprimée, et qui doit rester.

**Vérifié.** Deux tests dans `tests/test_pousser.py`, la suppression (vue rouge
d'abord) et la page déplacée. Le cas du 22 décembre, rejoué sur les commits de
ce jour-là : l'ancien script rend la page, le nouveau non.

**L'accord.** Le propriétaire, le 23 décembre 2026, à la question de corriger
`pousser.sh` : « Faisons tout ça ».
