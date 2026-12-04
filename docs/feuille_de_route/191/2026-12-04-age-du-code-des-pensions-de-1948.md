# L'âge de la pension d'ancienneté au code de 1948 : la catégorie B sans vingt-cinq ans, et les mères

Le 4 décembre 2026, sur Opus 5.5, à la suite de
`2026-11-22-code-des-pensions-de-1948.md`, qui laissait ces deux points.
Corrigé au texte, sans demander, selon la règle du propriétaire.

**Le texte** (loi n° 48-1450 du 20 septembre 1948, transcrite dans
`data/reference/textes/apportes/`) : la pension d'ancienneté demande soixante
ans et trente ans de services ; « il suffit de cinquante-cinq ans d'âge et de
vingt-cinq années de services » à qui a quinze ans dans la partie active ou la
catégorie B (art. 6, I) ; sinon, la pension proportionnelle, à la limite d'âge
ou à soixante ans (art. 6, III, 3°). « L'âge exigé pour le droit à la pension
d'ancienneté est réduit [...] pour les femmes fonctionnaires, d'un an pour
chacun des enfants qu'elles ont eus » (art. 7, 3°), qui ont aussi une année de
bonification par enfant, bornée au cinquième de la durée (art. 8, III).

**Ce que faisait le modèle** : l'agent de la catégorie B partait à
cinquante-cinq ans sans condition de durée ; aucune mère n'avait l'âge réduit.

**Ce qui change** : `ageDuCodeDe1948` (`moteur/js/droit/ouvrir.js`), lu
quand la version du décompte à la date d'effet réduit les services, et le
paramètre `par_enfant_des_femmes_annees` de la version
`loi_du_20_septembre_1948` de `decompte_des_services_fonction_publique`.
Tests : cinq cas de plus dans `tests/test_pensions_de_l_etat_de_1948.py`.

**Exemples.** Un agent de la catégorie B né en 1907, vingt ans de services
actifs, parti en janvier 1962 à cinquante-cinq ans : touchait 10 385 € par an
dès 55 ans ; sa pension proportionnelle ne s'ouvre plus qu'à 60 ans. Une mère
de deux enfants née en 1905, trente et un ans de services sédentaires, partie
à cinquante-huit ans en janvier 1963 : n'avait rien avant 60 ans ; elle touche
13 494 € par an dès 58 ans (33 ans aux cinq sixièmes, 110/150).

**Lectures**, comme la version : les services comptés à la durée sont ceux de
tout régime des pensions civiles, collectivités comprises (art. 8, I, 5°),
pris à l'année du relevé ; l'âge réduit ne descend sous aucun plancher, le
texte n'en mettant pas. La rédaction de 1948 vaut jusqu'au code de 1964 :
ses retouches de 1949 à 1964, codification de 1951 comprise, ne sont pas lues.

**Relu** sur Fable 5.2. Un écart, laissé : l'âge compte les services des
collectivités (art. 8, I, 5°), `servicesDuCodeDe1948` (`compter.js`) ne compte
que ceux des membres de la pension de l'État ; une mère qui n'a ses trente ans
qu'avec eux s'ouvre donc à l'âge réduit, mais sa pension est liquidée
proportionnelle. L'âge suit le texte, c'est la liquidation qui est à aligner.
Le super-actif garde l'âge de sa dérogation, cinquante ans, que la loi de 1948
ne connaît pas : antérieur à cette étape.

**Reste** : la pension proportionnelle des mères à quinze ans (art. 6, III,
4°, et 24), que la fiche des parents de trois enfants ouvre déjà à trois
enfants, et qui avancerait l'âge de la mère partie sans ses trente ans ;
l'écart des collectivités et le super-actif, ci-dessus ; la limite d'âge des emplois actifs, à laquelle la proportionnelle
s'ouvre aussi ; la pension liquidée proportionnelle quand la durée est là mais
l'âge réduit pas encore atteint ; les réductions d'âge hors d'Europe et des
services aériens (art. 7, 1° et 2°).

## Suite, le même jour : le droit compte les services des collectivités

Le droit à la pension d'ancienneté se mesure aux services de l'article 8,
collectivités comprises (8, I, 5°), même quand la pension de l'État ne les
liquide pas (11, I) : `servicesDuDroitDe1948` (`ouvrir.js`), que
`servicesDuCodeDe1948` (`compter.js`) lit pour dire ancienneté ou
proportionnelle ; le montant reste calculé sur ce que la pension liquide. Les
ouvriers de l'État, que l'article 8 ne nomme pas, n'y comptent plus. Relu sur
Fable 5.2.

**Exemple.** Une mère de trois enfants née en 1904, neuf ans dans une
collectivité de 1934 à 1942, puis vingt à l'État, partie en janvier 1963 :
vingt-neuf ans et trois de bonification, l'ancienneté. Liquidée
proportionnelle, 9 323 € par an ; d'ancienneté, majorée de 10 %, 10 255 €.

**Au propriétaire** : l'État ne liquide pas les services des collectivités
d'avant la caisse de 1945, que le modèle ne route à aucune caisse ; l'article
11 n'écarte que ceux des collectivités « dont les agents ne sont pas
affiliés » à la caisse, ce qui ne se lit pas à la date. Pratique inconnue.
Restent aussi le seuil de dix-huit ans et les services militaires (8, I, 1° et
4°), que le droit ne compte pas encore.
