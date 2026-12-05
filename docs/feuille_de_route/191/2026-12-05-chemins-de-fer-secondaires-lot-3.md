# Les chemins de fer secondaires, troisième lot : la majoration pour enfants

**La demande.** Après les lots 1 (a5aae1e) et 2 (37ffc39, d8306b8), la majoration
pour enfants selon le texte (règle 1, sans décision du propriétaire) ; aucun autre
chantier sur ce régime. Sur Opus 5.5, relu sur Fable 5.2.

**Le texte.** Loi du 22 juillet 1922, article 12, 4° : depuis 1943 (ordonnance du
2 décembre 1944), « la pension d'ancienneté » de tout agent qui a élevé trois enfants
jusqu'à seize ans est majorée de 10 %, 5 % par enfant au-delà, sans porter la pension
« au delà du dernier salaire d'activité soumis à retenue » ; depuis le 24 mars 1957,
aussi la pension de réforme après vingt-cinq ou trente ans (loi n° 57-354) ; le
décret n° 70-126 majore « quelle que soit la nature de la pension », mais pour les
seuls agents « qui quittent le service après le 30 septembre 1968 ».

**Constat.** Le barème de 10 % était déjà servi au père comme à la mère par le
fichier du régime (lot 1), et la mère ne recevait plus de bonification. Restaient
faux : la retraite proportionnelle de l'agent parti avant octobre 1968, majorée ; le
plafond au dernier salaire, absent.

**Fait.** `liquider.pensionDe1922` relève les années de service dans les statuts du
régime (celles d'avant 1930 comprises, stage ôté), la catégorie B, le dernier jour de
service et le dernier salaire, porté par le coefficient de l'arrêté de l'entrée en
jouissance ; `liquider.majorationDe1922` lit la version de la fiche
`enfants_chemins_fer_secondaires` aux deux dates (que `FichesDatees` charge
désormais) et refuse ou borne la part ; `completer.js` l'appelle. Le régime quitte
`enfants_fonction_publique` et `priorite_majorations_enfants`. Huit tests, valeurs
posées à la main.

**Ce qui bouge.** Né en 1905, sédentaire de 1945 à 1964, parti à soixante ans,
trois enfants : retraite proportionnelle majorée de 34,52 € → 0. Né en 1915, parti
en 1975 à 4 000, 4 000 et 3 000 € : majoration de 277,77 € → 222,33 € (pension
majorée bornée aux 3 000 € de 1974). Aucun témoin ne bouge.

**La relecture** (Fable 5.2), quatre points corrigés sous trois tests : les services
d'avant 1930, que le routage ne porte pas, refusaient l'ancienneté ; le dernier
salaire, nominal, effaçait la majoration d'une pension différée ; la dernière année
incomplète mettait la cessation au 31 décembre ; deux valeurs attendues venaient du
moteur.

**Reste**, en lots : la limite d'âge ; la revalorisation de la caisse jusqu'en 1992 ;
la réversion ; la part des employeurs ; les coefficients de 1984 à 1992 ; le champ de
saisie de la catégorie. Approximations de la fiche : la majoration des pensions
liquidées avant 1943 depuis 1948, l'effet du décret de 1970 avant mars 1970, la
pension différée de trente ans majorée sous les règles de 1943 et 1957.
