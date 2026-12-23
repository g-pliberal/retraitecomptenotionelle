# La durée requise des anciens membres du CESE (action 193, 23 décembre 2026)

La relecture des sénateurs l'avait soupçonné, la mesure le confirme : les 142 à 165
trimestres de la caisse du CESE, qui ne font que mesurer ses annuités (75 % de
l'assiette à 1,82 % l'une, article 17 de son règlement), devenaient la durée du taux
plein des autres régimes d'une carrière sans régime aligné.

Né en 1970, libéral de 24 à 64 ans, au CESE de 47 à 53 ans, 160 trimestres : le modèle
lui en opposait 165, et non 172 (L. 161-17-3). Sa pension de la CNAVPL passe de 11 712 à
10 619 € par an, celle de la CIPAV de 26 095 à 23 660 €, comme s'il avait été député.
L'avocat (complémentaire de la CNBF) et l'exploitant agricole bougent de même. Un
salarié et un artisan partis à l'âge légal ne bougent pas : le régime général opposait
déjà la bonne durée. À même date de départ, la pension du CESE ne bouge que d'un arrondi
(2 € par an). Le changement joue aussi à la hausse : né en 1950 et parti en 2014, un
libéral doit 162 trimestres et non 165 (CNAVPL : 9 792 → 9 996 €).

L'effet le plus fort est sur la carrière longue, que les 165 trimestres ouvraient à tort.
Salarié né en 1964, entré à 19 ans, au CESE de 45 à 51 ans, parti à 60 ans et demi avec
166 trimestres : 45 593 → 40 029 € par an, l'Agirc-Arrco reprenant son abattement et la
pension du CESE ne s'ouvrant qu'en novembre 2026.

La fiche `cese_membres` lit désormais la durée de la génération ; les 142 à 165
trimestres ne restent que dans `duree_requise_des_annuites`.

Le renvoi ne commence qu'au 1er avril 1983, jour depuis lequel vaut le texte qu'il cite :
le premier envoi le posait dès 1957, et la propriété Z3
`renvoi.cese_membres.duree_requise_par_generation` l'a refusé. Avant, 150 trimestres,
sans changement de montant.

**À voir ailleurs.** Le moteur oppose à la CNAVPL, à la CIPAV, à la CNBF et à la MSA la
plus longue durée des régimes en annuités de la carrière, non la leur (`references`,
`moteur/js/droit/ouvrir.js`) : un libéral passé par un régime spécial dont la durée est
plus courte reste exposé au même écart. Né en 1960, à la SNCF ou à la RATP de 24 à 40
ans puis libéral, parti à 62 ans : 154 trimestres opposés à la CNAVPL et à la CIPAV, au
lieu de 167.
