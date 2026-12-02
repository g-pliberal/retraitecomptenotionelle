# La surcote des fonctionnaires au 1er janvier 2009 : la coupure d'avril ne vaut pas pour le taux

**La demande.** Le point d'arrêt de l'étape 7
(`2026-12-02-etape-7-renvois-lourds-lot-5.md`) laissait deux corrections
claires. Le propriétaire les a lancées le 2 décembre 2026, si elles sont
attestées et vérifiées.

**La surcote de 2009, relue au Journal officiel.** La note du lot 4 lisait
que la loi n° 2008-1330, article 89, III, applique ses « trimestres entiers
cotisés » et son 1,25 % aux pensions du 1er avril 2009. Le texte publié
(JORFARTI000019943457) dit autre chose : « Le I et le 1° du II sont
applicables aux pensions prenant effet à compter du 1er avril 2009. Les 2° et
3° du II sont applicables aux trimestres d'assurance cotisés et effectués à
compter du 1er janvier 2009. » Le 1° remplace « de service » par
« d'assurance » ; le 2° pose les trimestres entiers ; le 3°, le 1,25 %. Le
décret n° 2008-1497, articles 7 et 9, dit de même pour la CNRACL et les
ouvriers de l'État. La méprise vient de la note de la version consolidée de
L. 14 (LEGIARTI000019959691), qui mêle les deux phrases. Le taux du modèle,
coupé au 1er janvier 2009, était donc juste : la correction annoncée n'est pas
attestée, et n'est pas faite.

**Ce que le texte corrige vraiment.** Les trimestres effectués avant 2009
gardent l'ancien alinéa, « arrondi à l'entier supérieur ». Le moteur ne
l'appliquait qu'aux pensions prenant effet avant 2009. Une pension du
1er janvier 2009 a ses derniers services en décembre 2008 : son trimestre
entamé compte désormais. `coefficientSurcoteDatee` lit le dernier mois de
services, et non la date d'effet. Test : `tests/test_cnracl.py`, vu rouge.
Un fonctionnaire de l'État né le 1er février 1948, entré à vingt ans, part
le 1er janvier 2009 : onze mois de surcote, quatre trimestres et non trois.
Taux 77,25 % au lieu de 76,69 % ; sur 37 035,10 € de traitement, 28 609,61 €
par an au lieu de 28 401,29 € (+208,32 €). Aucun témoin ne bouge.

**Laissé au propriétaire.** Le texte ne range pas les trimestres à cheval
sur 2008 et 2009 : le reste de décembre et janvier d'une pension du
1er février 2009, laissé aux trimestres entiers, et le trimestre entier de
novembre à janvier, pris à 1,25 %. Le 1° du II n'est pas modélisé : avant
avril 2009, la surcote ne comptait que des trimestres « de services », et
non « cotisés » ; le moteur compte les trimestres cotisés de tout régime.
Sans effet pour une carrière d'un seul régime.

**L'Agirc-Arrco de 1983** était déjà corrigée
(`2026-12-02-agirc-arrco-au-1er-avril-1983.md`) ; la note du lot 5 l'ignorait.
Une réécriture indépendante la confirme (432 cas, aucun écart).

**Contrôles.** Réécriture Python depuis les textes : 10 070 départs de 2007 à
2010 ; la faute plantée (l'ancienne coupure) est vue sur 162 cas, tous du
1er janvier 2009. Les 438 écarts restants sont les mêmes avant et après : la
condition de durée « supérieure » et l'arrondi de la durée, que la
réécriture omet (points 3 et 4 du lot 5). Tests rapides verts ; Z3 sans
surprise (123 s) ; relu à l'aveugle sur Opus 5.5, Fable 5.2 ayant atteint sa
limite d'usage.
