# Action 194 : l'âge des femmes fonctionnaires d'avant 1968, déjà au texte

Le 7 décembre 2026, sur Opus 5.5. La note
`194/2026-12-06-loi-de-1948-reversion.md` laissait à une étape suivante la
réduction d'âge des mères, en écrivant que le modèle ne la portait pas. C'est
inexact : deux étapes de l'action 191 l'avaient déjà mise au texte, et les
tests qui le disent passent. Aucune règle ni aucun paramètre ne change ici.

**Loi n° 48-1450 du 20 septembre 1948** (pensions prenant effet du
21 septembre 1948 au 30 novembre 1964). « L'âge exigé pour le droit à la
pension d'ancienneté est réduit [...] pour les femmes fonctionnaires, d'un an
pour chacun des enfants qu'elles ont eus » (art. 7, 3°), avec la
bonification d'un an par enfant, bornée au cinquième de la durée (art. 8,
III). Porté le 4 décembre : `ageDuCodeDe1948` (`moteur/js/droit/ouvrir.js`),
paramètre `par_enfant_des_femmes_annees` de la version
`loi_du_20_septembre_1948` de `decompte_des_services_fonction_publique`. Note :
`191/2026-12-04-age-du-code-des-pensions-de-1948.md`.

**Loi n° 64-1339 du 26 décembre 1964, article 7** (pensions prenant effet du
1er décembre 1964 au 26 décembre 1967). « À titre transitoire et jusqu'à la
date d'expiration de la troisième année à compter de la date de la
promulgation de la présente loi, l'âge exigé pour l'entrée en jouissance
d'une pension civile est réduit pour les femmes fonctionnaires d'un an pour
chacun des enfants qu'elles ont eus. » Porté le 5 décembre :
`ageDesMeresDe1964`, paramètre `age_reduit_des_meres` de la version
`code_de_1964_regime_transitoire`. Note :
`191/2026-12-05-code-des-pensions-de-1964.md`.

**Vérifié** : `tests/test_pensions_de_l_etat_de_1948.py` et
`tests/test_code_des_pensions_de_1964.py`, 55 tests verts. Exemples qu'ils
tiennent : une mère de deux enfants née en 1905, trente et un ans de services
sédentaires, partie en janvier 1963, entre en jouissance à cinquante-huit ans
(13 494 € par an, au lieu de rien avant soixante ans) ; née en 1908, partie en
janvier 1966, de même à cinquante-huit ans ; née en 1910, partie en janvier
1968, soixante ans, la troisième année étant expirée.

**Reste**, inchangé : ce que la note du 4 décembre laisse (pension
proportionnelle des mères à quinze ans, limite d'âge des emplois actifs,
réductions hors d'Europe et aériennes), et la loi du 14 avril 1924 pour les
pensions d'avant 1948, non relue.
