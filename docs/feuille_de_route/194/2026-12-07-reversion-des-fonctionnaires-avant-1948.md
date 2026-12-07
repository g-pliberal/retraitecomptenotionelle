# Action 194 : la réversion des fonctionnaires avant 1948, à la loi de 1924

Troisième lot des Journaux officiels du dossier que rien ne citait, ceux de
la fonction publique de l'État (libre depuis la fin du chantier sur l'âge des
femmes fonctionnaires).

## Ce qui a été lu

- JO du 15 avril 1924 (`JORF_19240415_105.pdf`, p. 3497) : la loi du 14 avril
  1924, articles 23 (réversion) et 27 (remariage). Ses articles 2 et 8 étaient
  déjà cités par deux fiches.
- JO des 21 et 22 août 1954 (`JORF_19540821_194.pdf`, `JORF_19540822_195.pdf`) :
  la codification réglementaire des pensions civiles et militaires (décrets
  n° 54-830 à 54-832). Elle tient en pièces justificatives et en tableaux des
  emplois de la catégorie B ; aucun paramètre que le modèle porte n'en dépend.

## Ce qui a changé (règle 1)

La fiche `reversion_fonction_publique` prêtait la loi de 1948 aux réversions
d'avant elle. La loi de 1924 donne aussi 50 %, mais sous la seule condition
d'un mariage de deux ans avant la cessation, ou d'un enfant issu d'un mariage
antérieur à elle : ni les six ans ni les trois ans de mariage de la loi de
1948. Le remariage n'éteint pas la pension (la veuve peut y renoncer contre
trois annuités). Une version `loi_de_1924` couvre les réversions qui prennent
effet avant le 21 septembre 1948 ; la loi de 1948 ne vaut que pour les droits
ouverts après sa promulgation (article 64, lu au fac-similé).

La relecture sur Fable a trouvé une erreur voisine : sous la loi de 1948
aussi, la veuve remariée ou en concubinage garde sa pension, « sans
augmentation de taux » (article 32, X). Le modèle l'éteignait de 1948 à
1964 ; il la garde désormais, sans la geler. Test :
`test_la_veuve_remariee_de_la_loi_de_1948_garde_sa_pension`. Exemple : veuve
d'un fonctionnaire mort en mars 1960, remariée en mai 1962 : le modèle lui
coupait sa demi-pension en juin 1962 ; elle la garde.

Exemple : un fonctionnaire parti en février 1940, marié en juin 1940, mort en
mars 1947. Sa veuve, née en 1890, recevait au modèle la moitié de sa pension
(six ans neuf mois de mariage, loi de 1948) ; sous la loi de 1924, rien. Test :
`test_la_reversion_de_la_loi_de_1924`.

## Reste

La CNRACL, créée en 1945, garde la même ligne faute de son propre texte lu.
La femme divorcée à son profit (1924, article 26 ; 1948, article 35, II)
n'est pas servie, ni le gel de la pension de la veuve remariée de 1948.
