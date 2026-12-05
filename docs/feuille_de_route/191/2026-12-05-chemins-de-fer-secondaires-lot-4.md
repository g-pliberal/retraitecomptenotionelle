# Les chemins de fer secondaires, quatrième lot : la limite d'âge

**La demande.** Après les lots 1 à 3 (dernier : 384aba9), la limite d'âge selon le
texte (règle 1) ; aucun autre chantier sur ce régime. Sur Opus 5.5, relu sur Fable 5.2.
La course GitHub du lot 3 a été annulée, dépassée par l'envoi suivant ; le rouge
affiché alors venait de 7187188, pas du lot.

**Le texte.** Décret n° 54-25 du 9 janvier 1954, article 3 (JO du 10 janvier 1954,
p. 421) : admission « obligatoirement d'office » à soixante ans pour l'agent dont la
pension d'ancienneté s'ouvre à cinquante-cinq ans (quinze ans de catégorie B), à
soixante-cinq ans pour les autres. Avant, la loi de 1922 (article 12, 2°) laisse le
maintien en activité sans borne.

**Fait.** `limite_age.js` donne au régime la fiche `limite_age_chemins_fer_secondaires`
(`FICHE_DU_REGIME`), dont les limites se nomment par les classes du moteur (`active`,
`sedentaire`) ; `tables_du_droit.py` la charge. La classe ne vient pas du dernier
statut : `classeDesCheminsDeFerSecondaires` la tire des quinze ans de statut actif
réunis à soixante ans. Quatre tests, valeurs posées à la main ; le compte des fiches de
`test_facade.py` passe à seize.

**Ce qui bouge.** Né en janvier 1925, sédentaire depuis 1945, payé 20 000, 21 000 et
22 000 € de 1987 à 1989, il saisit soixante-sept ans : pension de 17 617,50 € dès
février 1992 → 16 642,97 € dès février 1990, deux ans de pension en plus. Aucun témoin
ne devrait bouger (les témoins du régime partent avant leur limite).

**La relecture** (Fable 5.2) : la classe tirée du dernier statut se trompait sur les
carrières mêlées (actif de 1930 à 1949 puis sédentaire : 65 ans au lieu de 60) ;
corrigé sous un test. Relevé, laissé : l'agent qui avait passé sa limite au
11 janvier 1954 et né du 11 au 31 janvier touche sa pension dès le 1er janvier 1954,
un mois trop tôt, comme à la SNCF et à la RATP (à corriger avec elles, chantier de ces
régimes) ; un changement de catégorie après octobre 1954 vaut au routage embauche
nouvelle, et envoie l'agent au régime général (date d'entrée par statut) ; la page dit
« votre emploi prend fin » au lieu de « admis d'office » (`FIN_A_LA_LIMITE`, zone du
site).

**Reste**, en lots : la revalorisation de la caisse jusqu'en 1992 ; la réversion ; la
part des employeurs ; les coefficients de 1984 à 1992 ; le champ de saisie de la
catégorie ; la date d'entrée commune aux deux statuts ; la pension différée de
l'article 17 à la limite d'âge de l'emploi, pratique de la caisse inconnue.
