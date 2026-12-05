# La CCI de Paris, deuxième étape : les départs avant l'âge du titre

**Reprise, au 4 décembre 2026.** L'agent de la CCI de Paris part dès
cinquante-sept ans depuis le 1er juillet 1998, avec ou sans abattement ; la
mère de trois enfants, à tout âge depuis 1998 ; le titre B, à soixante ans,
jusqu'en 2002 avec quinze ans et 150 trimestres, ou sans le taux plein du
régime général avec un abattement. Restent deux étapes, une session chacune,
sur le dossier du projet `architecture/cci-paris/` : les enfants
(bonifications, majoration servie à tort au titre B) et la réversion ; puis
la rente des pensionnés de 2005 et la part de la chambre. Une erreur de
l'étape 1 est à reprendre d'abord : une pension d'effet en 2005 est liquidée
avec le régime général. Détail : cette note.

**Fait.** La fiche `cci_paris_departs_anticipes` (règlement de 1997, titre A,
article 3 ; modification de 1999), que les lignes du régime de 1998 à 2005
nomment par `regles_de_l_anticipation`, avec le texte cité ; les paramètres
du titre B dans `cci_paris_droit_a_pension` (titre B, article 2, et son
tableau de 1999). Au moteur, `ouvrir.departsDuReglementCciParis` : les voies
ouvertes avant l'âge du titre et l'abattement de la plus douce de celles que
l'âge du départ ouvre, que `liquider.js` applique au taux ; le titre A s'y
juge aussi à la durée de la génération, la ligne ne portant que celle de qui
a soixante ans l'année de la ligne. Les départs anticipés et celui des mères
supposent que la dernière année de la carrière soit à la chambre (titre A,
article 2 : la pension de l'affilié parti avant est « différée »).

**Ce qui bouge.** Aucun témoin. Né en janvier 1942, salarié de 1960 à 1974,
à la chambre de 1975 à 1998 à 80 % du plafond, parti à cinquante-sept ans :
le modèle refusait le départ et le servait à soixante, 9 896,82 € de pension
du régime spécial ; il la sert dès février 1999, abattue de 10 %,
8 907,13 €. Né en 1940, dix-sept ans à la chambre seulement : le titre B
attendait soixante-cinq ans (7 044,29 €) ; il part à soixante en février
2000, abattu de 4 % pour l'année qui manque au titre A, 6 762,52 €.

**Vérifié.** `tests/test_cci_paris.py`, dix-huit cas neufs, vus rouges puis
verts ; la suite rapide, hors des pages et du tableau de bord que GitHub
refait. Relu sur Fable 5.2 : « publiable après corrections ». Corrigés : le
titre A à la durée de la génération ; l'ancien agent, parti de la chambre
avant, privé du départ anticipé ; les approximations devenues fausses ; les
cas de test faibles (59 ans, les deux voies du titre B, 65 ans, le palier de
8,5 %, la mère sous la durée, le père).

**Lectures, pour la caisse et pour le propriétaire.** L'agent du titre B qui a le taux
plein du régime général sans quinze ans, ou après 2002, attend soixante-cinq
ans, quand celui qui ne l'a pas part à soixante : lecture littérale, la plus
lourde. La voie de 1999 sans plancher de quinze ans ni fin en 2002 ; la
« majoration de 0,25 % » lue 0,25 point par année au-delà de cinq ;
l'abattement du titre B constant de soixante à soixante-cinq ans ; « 1991 »
lu 1941 ; la durée des mères de l'année d'effet.

**Reste, et approché.** L'inapte à cinquante-cinq ans, l'invalide, la mère
d'un enfant handicapé, la cessation progressive, l'interdiction de cumul ;
tout départ avant soixante ans avant le 1er juillet 1998, hors les mères ;
l'âge d'ouverture affiché peut précéder 1998 (sans effet sur la pension).
Trouvé à la relecture, hors de l'étape : un agent passé par le privé, pension
d'effet en 2005, est liquidé avec le régime général (`groupesDeSuccession`,
`coordonner.js`, lisant `integre_dans: regime_general` dès 2005) : né en
1945, 18 762 € au lieu d'environ 10 900 € un an plus tôt.
