# La CCI de Paris, troisième étape : la pension de 2005 liquidée par le seul régime spécial

**Reprise, au 4 décembre 2026.** L'erreur de l'étape 1 est corrigée : une
pension d'effet en 2005 n'est plus liquidée avec le régime général. Restent
deux étapes, une session chacune, sur le dossier du projet
`architecture/cci-paris/` : les enfants (bonifications, majoration servie à
tort au titre B) et la réversion ; puis la rente des pensionnés de 2005 et la
part de la chambre. Détail : cette note, et
`2026-12-04-cci-paris-departs-anticipes.md`.

**Fait.** Le fichier du régime portait `fermeture: 2005`. Le schéma la dit
« année de fermeture aux nouveaux entrants », et `teteDeSuccession`
(`coordonner.js`) suit `integre_dans: regime_general` dès cette année-là : une
pension prise en 2005 par un agent passé par le privé formait un seul groupe,
liquidé au régime spécial sur toute la carrière. Le régime vit jusqu'au 31
décembre 2005 (loi n° 2005-882, art. 70, I) : `fermeture: 2006`, comme la
Cancava ; l'inventaire suit.

**Ce qui bouge.** Aucun témoin (les cas de la chambre partent après 2006).
Né en janvier 1945, salarié de 1963 à 1974, à la chambre de 1975 à 2004 à 80 %
du plafond, parti en février 2005 : 19 096,23 € de pension du régime spécial
(160/160, « 2 caisses liquidées ensemble ») deviennent 13 987,99 € (117,2/160)
et 2 573,86 € de régime général (48/154) ; l'Arrco, 860,21 €, ne bouge pas.

**Vérifié.** `tests/test_cci_paris.py`, un cas neuf, vu rouge puis vert ; le
filet de `pousser.sh` ; la suite rapide, hors des pages, du tableau de bord et
du jumeau du pont, rouges avant ce changement. Relu sur Fable 5.2 :
« publiable ».
