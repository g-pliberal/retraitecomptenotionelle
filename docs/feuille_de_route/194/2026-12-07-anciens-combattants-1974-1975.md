# Action 194 : les anciens combattants de 1974 et 1975, lus au fac-similé

Première lecture des Journaux officiels du dossier du projet que rien dans le
dépôt ne citait encore (153 numéros sur 391, ni par leur identifiant JORF, ni
par leur nom de fichier, ni par le numéro d'un de leurs décrets).

## Ce qui a été lu

- JO du 16 mai 1974 (`JORF_19740516_116.pdf`), p. 5240 à 5258 : décrets
  n° 74-426 (exploitants agricoles), 74-427 (salariés agricoles), 74-428
  (modalités agricoles), 74-432 à 74-434 (artisans, commerçants) et 74-435,
  74-436 (professions libérales). Tous écrivent les paliers de 64 à 60 ans
  selon les mois de captivité et de services de guerre, et une montée de
  63 ans en 1974, 62 en 1975, 61 en 1976.
- JO du 5 janvier 1975 (`JORF_19750105_4.pdf`), p. 285 et 286 : décrets
  n° 74-1194 (régime général, décret n° 74-54), 74-1195 (Alsace-Moselle),
  74-1196 (libéraux), 74-1197 (artisans et commerçants). Chacun remplace la
  montée par deux étapes : « Soixante-trois ans […] en 1974 ; Soixante ans
  […] en 1975 ou postérieurement ».
- JO du 13 février 1975 (`JORF_19750213_37.pdf`), p. 1860 : décret n° 75-86,
  les mêmes deux étapes aux salariés et non-salariés agricoles.

## Ce qui a changé (règle 1)

Les droits d'avant 1973 des artisans et des commerçants
(`cancava_avant_1973`, `organic_avant_1973`) gardaient la montée du décret
n° 74-434 d'origine, `{1974: 63, 1975: 62, 1976: 61, 1977: 60}`. Le décret
n° 74-1197 l'a remplacée : `{1974: 63, 1975: 60}`.

Exemple : artisan né le 15 mars 1914, à son compte depuis vingt ans,
cinquante-quatre mois de captivité. Parti à soixante ans le 1er avril 1974,
ses 791,10 points d'avant 1973 lui étaient servis le 1er janvier 1976 ; ils
le sont le 1er janvier 1975. Parti à soixante et un ans le 1er avril 1975,
ils lui étaient servis le 1er janvier 1976 ; ils le sont dès le 1er avril
1975, neuf mois plus tôt. Test :
`test_l_artisan_ancien_combattant_a_ses_droits_d_avant_1973_a_soixante_ans_des_1975`.

## Ce qui est confirmé

Le régime général (63 ans en 1974, aucun plancher ensuite) et les salariés
agricoles, les artisans et les commerçants de l'après-1972, que le modèle
sert comme le régime général : la fiche
`taux_plein_anciens_combattants_prisonniers` cite le décret n° 74-1194 et
renvoie aux autres.

## Reste

L'exploitant agricole ancien combattant (relevé du 5 décembre, B9) : les
textes sont lus, mais le modèle ne lui oppose pas les soixante-cinq ans de
l'article 1122 du code rural avant 1990 (un exploitant parti à soixante ans
en 1974, sans titre, a sa retraite à la date demandée). Corriger cet âge
d'abord, puis servir la table `{1974: 63, 1975: 60}` à `msa_non_salaries`
de 1974 à 1989 : un chantier à lui, sur le régime agricole.
