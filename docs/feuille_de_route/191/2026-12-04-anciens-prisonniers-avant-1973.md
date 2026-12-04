# Les droits d'avant 1973 de l'ancien prisonnier de guerre, de 1974 à juin 1984

**Le 4 décembre 2026, ce qui est fait.** L'artisan ou le commerçant ancien
prisonnier de guerre ou ancien combattant reçoit ses droits d'avant 1973 à
l'âge du palier de sa captivité, entre soixante et soixante-quatre ans, au
lieu d'attendre soixante-cinq ans ou le 1er juillet 1984. Second volet de
l'écart A7 (`2026-12-04-inapte-avant-1984.md`).

1. *Le droit.* Décret n° 74-434 du 15 mai 1974, JO du 16 mai 1974, p. 5257
   (fac-similés du projet) : article 2, I, les avantages des décrets
   n° 74-432 et 74-433 (article 2-1 des décrets n° 64-993 et 66-247) sont
   alloués à soixante-quatre ans pour six à dix-sept mois de captivité et de
   services militaires en temps de guerre, soixante-trois de dix-huit à
   vingt-neuf, soixante-deux de trente à quarante et un, soixante et un de
   quarante-deux à cinquante-trois, soixante au-delà, ou à l'évadé ou au
   rapatrié pour maladie ; II, pas avant soixante-trois ans en 1974,
   soixante-deux en 1975, soixante et un en 1976 ; article 4, pour les
   avantages prenant effet depuis le 1er janvier 1974.
2. *Le code.* Champ `age_ouverture_des_anciens_combattants` (schéma,
   chargeur, paquet), une table de l'année d'effet à l'âge plancher, sur la
   ligne de 1973 à juin 1984 de `cancava_avant_1973.yaml` et
   `organic_avant_1973.yaml` ; `ageDeLAncienCombattant` (ouvrir.js) prend les
   paliers de la fiche `taux_plein_anciens_combattants_prisonniers`, les
   mêmes que ceux du décret, sans son plancher de 1974, et cherche le premier
   mois où l'âge du palier et celui de l'année de ce mois sont atteints :
   l'année est celle de l'entrée en jouissance, non celle du départ (né en
   mars 1912, cinquante-quatre mois, parti en avril 1974 : le 1er janvier
   1975, à soixante-deux ans).
3. *L'exemple.* L'artisan né en mars 1915, à son compte depuis 1950, trente
   mois de captivité, parti à soixante-deux ans en avril 1977 : 1 891,08 € par
   an de droits d'avant 1973 dès avril 1977, au lieu d'avril 1980 ; le
   commerçant, 1 443,20 €. Test : `tests/test_invalidite.py`.
4. *La relecture* (Fable 5.2, high) : paliers et planchers fidèles ;
   l'année d'effet, d'abord lue au départ, corrigée. *Laissé.* L'évadé et le rapatrié pour maladie, que la saisie ne distingue
   pas, reçoivent l'âge du palier de leurs mois ; le transitoire de l'article
   5 (demande déposée dans les six mois).
