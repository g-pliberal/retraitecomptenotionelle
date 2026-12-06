# Action 194 : la réversion des fonctionnaires d'avant 1964, à la loi de 1948

L'étape précédente (`194/2026-12-06-textes-des-regles-presumees.md`) avait
noté deux écarts possibles entre le modèle et la loi n° 48-1450 du
20 septembre 1948 : la condition de mariage de la réversion, et l'âge des
femmes. Le texte a été relu au fac-similé du Journal officiel du
21 septembre 1948, puis comparé au code des pensions de 1964, lu au
fac-similé du 30 décembre 1964.

## La réversion : corrigée (règle 1)

L'article 32, III, de la loi de 1948 demande que le mariage ait été contracté
deux ans au moins avant la cessation d'activité du mari, « sauf si un ou
plusieurs enfants sont issus du mariage antérieur à ladite cessation »
(« antérieur » s'accorde au mariage : l'enfant peut naître après).
L'article 36, I, ajoute, pour la pension d'ancienneté : six ans de mariage,
avant ou après la cessation, la jouissance différée aux cinquante-cinq ans de
la veuve ; trois ans seulement s'il en est issu un enfant, la jouissance
immédiate. Le code de 1964 (L. 39) ramène ces durées à quatre ans, et à
l'enfant seul. Le modèle prêtait la règle de 1964 à toute réversion d'avant
1980.

La fiche `reversion_fonction_publique` remplace sa version `avant_1980` par
`loi_de_1948` et `code_de_1964`. Le code de 1964 vaut pour les décès depuis le
1er décembre 1964 (loi n° 64-1339, articles 1er et 2) ; la réversion prenant
effet le mois qui suit le décès, la borne est au 1er janvier 1965. Trois
paramètres nouveaux (`mariage_avec_enfant_annees`,
`age_si_seule_la_duree_du_mariage`, `enfant_si_mariage_avant_cessation`) sont
lus par `effetDuMariage` (`moteur/js/droit/reversion.js`), qui remplace
`mariageSuffit` et rend la date de jouissance. La version de 1948 reste
présumée pour les pensions d'avant elle (loi du 14 avril 1924 non relue).
L'allocation annuelle que la loi n° 64-1339 (article 11, 2°) donne aux veuves
d'avant 1964 sans droit est inscrite aux approximations.

Exemple chiffré (test `test_la_condition_de_mariage_de_la_loi_de_1948`) :
un fonctionnaire né en 1895, parti en février 1955 avec 30 000 € de pension,
marié en juin 1955, mort en mars 1960, sans enfant. Avant : la veuve recevait
15 000 € par an (quatre ans de mariage suffisaient). Après : rien. Marié en
juin 1953, sa veuve née en 1910 reçoit 15 000 €, mais à ses cinquante-cinq
ans, en février 1965, et non en avril 1960. Aucun témoin ne bouge : aucun cas
témoin ne meurt avant 1965.

## L'âge des femmes : un écart réel, laissé à l'étape suivante

La loi de 1948, article 7, 3°, réduit l'âge exigé pour la pension
d'ancienneté « pour les femmes fonctionnaires, d'un an pour chacun des
enfants qu'elles ont eus » ; l'article 8, III, 2°, leur donne en plus une
bonification de service d'un an par enfant, qui, avec celle de la loi du
30 juin 1930, ne peut réduire de plus d'un cinquième la durée exigée. Le
code de 1964 garde la réduction d'âge à titre transitoire (loi n° 64-1339,
article 7) « jusqu'à la date d'expiration de la troisième année à compter de
la date de la promulgation de la présente loi », soit le 26 décembre 1967.

Le modèle ne porte pas cette réduction : la fiche `age_legal_par_generation`
donne soixante ans à toute pension d'avant 1985, et
`enfants_fonction_publique` (version `l12b_avant_1964`) ne porte que la
bonification, sans le plafond d'un cinquième. La corriger touche
l'ouverture du droit (`moteur/js/droit/ouvrir.js`), un autre domaine que la
réversion : c'est l'étape suivante, à mener sur Opus et à relire sur Fable,
comme toute règle du scénario 1.

## Relecture

Relue sur Fable 5.2 avant l'envoi. La relecture a trouvé l'article 36, que la
première lecture avait manqué, la borne d'un mois trop tôt et l'allocation
de 1964 : les trois sont repris ci-dessus.
