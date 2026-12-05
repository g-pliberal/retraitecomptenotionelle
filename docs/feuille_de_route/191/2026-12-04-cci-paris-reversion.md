# La CCI de Paris, cinquième étape : la réversion

**Reprise, au 4 décembre 2026.** Le conjoint survivant d'un agent de la CCI
de Paris reçoit sa réversion du règlement de 1997, quand le modèle n'en
servait rien. Reste une étape, une session, sur le dossier du projet
`architecture/cci-paris/` : la rente des pensionnés de 2005 et la part de la
chambre (fiche `cci_paris_transfert_2006`, version `complement_de_la_chambre`),
qui partagera aussi la réversion d'après 2006 entre le régime général et la
chambre. Détail : cette note.

**Fait.** La fiche `reversion_cci_paris` (titre A, article 8 ; titre B,
article 4 ; modifications de 2000), quatre versions sur la date du décès,
et sa branche `reversionDeLaCciParis` (`moteur/js/droit/reversion.js`) :
cinq ans de mariage, sans exception pour l'enfant ; 50 % au mois qui suit le
décès ou les cinquante ans, 55 % au survivant de cinquante-cinq ans ; un point
par enfant de moins de dix-huit ans à la date d'effet, cinq au plus ; la
majoration pour enfants reversée au même taux ; le partage au prorata ; la
fin à l'union nouvelle. Elle réutilise `mariageDure`, `partDuSurvivant`,
`jusquAuRemariage` : aucun mécanisme neuf.

**Ce qui bouge.** Aucun témoin. Né en 1940, à la chambre de 25 à 60 ans, mort
en novembre 2026, veuve née en 1945 : 14 905,38 € par an (55 % de
27 100,70 €) au lieu de rien ; avec trois enfants, 16 075,06 €.

**Vérifié.** Quinze cas dans `tests/test_reversion.py`, vus rouges
(`non_portee`) ; la suite rapide et celle du site, hors des pages toutes faites
et du tableau de bord que GitHub refait. Relu sur Fable 5.2 : « publiable
après corrections », toutes faites (le pacs arrête la réversion à la date de
l'union, les approximations déclarées).

**Pour le propriétaire, au lot.** Depuis 2006, la ligne sert le règlement entier,
au nom de la compensation intégrale (CE 2008), sans savoir ce que la chambre
sert en pratique ; « majoré de 1 % par enfant » lu en points (52 % pour deux
enfants) plutôt qu'en relatif (51 %).
