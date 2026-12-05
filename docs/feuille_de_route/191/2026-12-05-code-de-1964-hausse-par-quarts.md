# Le code des pensions de 1964 : sa hausse accordée par quarts (article 5)

**Reprise, au 5 décembre 2026.** Les articles 5, 7 et 9 de la loi
n° 64-1339 sont servis. Restent, une session chacune, dans cet ordre :
l'article 6, la pension sans quinze ans de services de l'agent en fonctions
au 1er décembre 1964 qui atteint soixante ans ; l'article 4, la hausse par
quarts des pensions liquidées avant le code, que le modèle ne sert pas (il
sous-paie ces pensions) ; la pension militaire de la loi de 1948 (art. 9 et
24, II, à transcrire). L'article 8, faute de saisie, reste une limite. Les
écarts sont aux approximations de la fiche
`decompte_des_services_fonction_publique`. Détail : cette note, et celle du
même jour sur le code de 1964.

**La demande.** Suite de `2026-12-05-code-des-pensions-de-1964.md` : l'article
5, signalé comme surpayant toute pension de l'État ouverte de décembre 1964 à
novembre 1967. Aucun chantier en cours ne touchait la fonction publique de
l'État. Mené sur Opus 5.5, relu sur Fable 5.2.

**Le texte.** Art. 5 : pour les droits ouverts « entre le 1er décembre 1964
et le 30 novembre 1967 », le titre III du livre Ier du code (la liquidation)
s'applique « aux dates et dans les conditions » de l'art. 4, I, deuxième
alinéa : « L'accroissement du pourcentage des émoluments de base qui
résultera de cette nouvelle liquidation sera accordé [...] D'un quart à
compter du 1er décembre 1964 ; De la moitié à compter du 1er décembre 1965 ;
Des trois quarts à compter du 1er décembre 1966 ; De la totalité à compter
du 1er décembre 1967. »

**Corrigé (règle 1).** Le pourcentage est celui du code de 1948 (services
sédentaires aux cinq sixièmes, proportionnelle bornée à vingt-cinq annuités),
plus la part du jour de l'accroissement ; la pension porte ses paliers, que
la revalorisation sert à chaque 1er décembre. Paramètre
`liquidation_par_quarts` de la version `code_de_1964_regime_transitoire` ;
`liquidationParQuarts` (`liquider.js`), `paliersALEcheance`
(`revalorisation.js`), champ `paliers` du type `PensionRegime`.
*Exemple* : trente ans de services sédentaires, parti en janvier 1965 à
soixante ans, traitement de référence 20 798 € : le modèle liquidait
120/150, 12 479 € ; il liquide 105/150, 10 919 €, puis 11 439 € au 1er
décembre 1965, 11 959 € en 1966, 12 479 € en 1967 (euros de 1965, avant
revalorisation). Vingt ans, en décembre 1964 : 69,5 trimestres et non 80.

**Ce qui bouge.** Aucun témoin de simulation (comparés avant et après sur le
même `main`) ; le coût agrégé des années 1964 à 1967, que les pages du coût,
des avantages et des caisses montrent, et sept empreintes du témoin des
valeurs. Tests : `tests/test_code_des_pensions_de_1964.py` (huit cas
nouveaux), un attendu de `tests/test_pensions_de_l_etat_de_1948.py`.

**Relecture sur Fable 5.2.** Aucun bloquant. Corrigé : les paliers ajoutent
l'accroissement à la pension liquidée, rente d'invalidité comprise, au lieu
de la multiplier. Consignés aux approximations : la majoration pour enfants
ne suit pas les paliers ; le pourcentage de 1948 compte les bonifications du
jour ; la réversion part de la pension sans ses paliers ; la radiation lue à
la date d'effet. Tests suggérés, non écrits : invalidité, minimum garanti,
catégorie B.
