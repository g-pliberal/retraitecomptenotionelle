# Les surveillants de prison n'ont les règles de la police que depuis 1996 (action 193, 1er janvier 2027)

Le modèle servait au surveillant de prison, à toute date, ce que la loi donne au policier depuis 1957 : le départ à
cinquante ans, la limite d'âge de cinquante-cinq ans, cinq années de bonification.

**La règle.** L'article 24 de la loi n° 96-452 du 28 mai 1996 a fait l'échange. Il abaisse la limite d'âge des surveillants
« de 60 à 55 ans » (rapport du Sénat n° 204), d'un an chaque 1er janvier de 1996 à 2000. Il leur ouvre le départ sur demande à
cinq ans de cette limite, après vingt-cinq ans dans le corps. Et il leur donne un cinquième de leurs années de surveillance en
bonification : une année au plus en 1996, deux en 1997, jusqu'à cinq en 2000. Avant, le surveillant est un fonctionnaire de la
catégorie active comme un autre : il part à cinquante-cinq ans, après quinze ans de services, ou sert jusqu'à soixante, et
deux ans de plus s'il le demande (décret n° 48-1907). Le garde des Sceaux l'a expliqué deux fois au Sénat (22 février 1996,
p. 419 ; 22 octobre 1998, p. 3374), avec les deux exemples que les tests reprennent.

**Une différence qui reste.** Les années servies au-delà de la limite d'âge, pour ses enfants ou pour une carrière incomplète,
ne comptent pas dans la bonification du surveillant ; elles réduisent celle du policier. Le modèle les réduisait aux deux.

Pension annuelle au départ de surveillants payés au salaire moyen :

| Qui | Avant | Après |
|---|---:|---:|
| Né en janvier 1935, entré à 25 ans, parti à 55 ans, en février 1990 | 12 504 € | 10 718 € |
| Le même, parti à 60 ans, en février 1995 | 13 899 € | 15 783 € |
| Né en juin 1943, entré à 25 ans, parti à 54 ans, en juillet 1997 | 14 598 € | 13 310 € |
| Né en juin 1945, entré à 25 ans, parti à 54 ans, en juillet 1999 | 15 102 € | 14 658 € |
| Né en juin 1950, entré à 25 ans, parti à 50 ans, en juillet 2000 | 12 906 € | 12 906 € |
| Né en juin 1955, entré à 35 ans, parti à 57 ans, en juillet 2012 | 15 796 € | 15 498 € |
| Né en juin 1955, entré à 25 ans, parti à 58 ans, en juillet 2013 | 26 397 € | 27 111 € |

Le départ d'avant 1996 perd la bonification ; celui qui restait en poste jusqu'à soixante ans y gagne les années que le
modèle lui refusait. Depuis 2000, seul bouge le surveillant resté après sa limite d'âge.

**Qui a quitté le corps avant la loi** n'en a rien, même si sa pension commence après elle : né en janvier 1945, entré à
vingt-deux ans et passé au privé à cinquante ans, en 1995, le surveillant n'a aucune bonification en 2002, quand le modèle lui
en comptait vingt trimestres.

**La même erreur ailleurs.** Le policier avait lui aussi l'âge de cinquante ans depuis toujours : il ne l'a plus que depuis le
1er janvier 1957. Le cumul d'une pension et d'un emploi public, avant 2004, prêtait au surveillant la limite d'âge du policier :
il lit la sienne. Et la page Coût calcule son agent « super-actif » sous le statut du policier, dont les règles sont anciennes, et
non plus sous celui du surveillant : ses chiffres ne bougent pas.

**Ce qui bouge.** Deux des 1 076 cas témoins : les surveillants nés en 1925 et en 1935, +9,7 % et +10,9 %, qui servent
désormais jusqu'à soixante ans. Les 43 cas de `tests/test_surveillants_penitentiaires.py` viennent des textes et des deux exemples
du garde des Sceaux.

**Relecture.** Un second Opus 5.6 a relu la règle et le code, sur ses propres carrières et 500 autres comparées à l'état d'avant.
Il a trouvé l'agent parti avant la loi, corrigé ci-dessus avec son test. Il a fait retirer un changement de trop : la limite
d'âge des autres fonctionnaires, dans le cumul d'avant 2004, est restée ce qu'elle était. Il a montré que les deux réponses du
garde des Sceaux se contredisent sur la prolongation de deux ans après 1996 : le modèle suit la seconde, et la fiche le dit.

**Reste, dans la fonction publique.** Le propriétaire a demandé, le 1er janvier, que le travail sur le système actuel ne dure
pas des jours. Ces erreurs sont connues et laissées, dans l'ordre du nombre de personnes touchées, puis de la taille. Les
nombres de personnes sont des ordres de grandeur, non des mesures.

1. **La hausse des pensions du 1er janvier, servie à qui part ce jour-là.** Tous les fonctionnaires qui partent un 1er janvier
   depuis 2018, et tous ceux à venir que le simulateur fait partir ce jour-là. De trop, et pour toujours : 5,3 % en 2024, 2,2 % en
   2025, 0,9 % en 2026, 1,75 % par an ensuite. Comptée deux fois quand la pension est portée au minimum garanti, dans la fonction
   publique comme à la RATP, à la Banque de France, à l'Opéra et à la Comédie-Française. La règle est lue (instruction annuelle
   de la sécurité sociale : « liquidées avec entrée en jouissance antérieure au 1er janvier ») ; le fil des régimes spéciaux l'a
   écrite chez lui (fiche `dernier_salaire_regimes_speciaux`, `dernier_salaire.js`, `departDesRevalorisations` dans
   `liquider.js`) : reprendre sa méthode pour les fonctionnaires et le minimum garanti. Exceptions : avant 2009, et le
   1er juillet 2022. Une demi-journée.
2. **Le fonctionnaire civil mort en service.** Quelques milliers de décès par an dans les trois fonctions publiques. Si la caisse
   le tient pour invalide « à 100 % », sa pension ne descend pas sous la moitié du traitement (L. 30), et la réversion monte
   d'autant : jusqu'à moitié plus pour qui a quinze ans de services. À lire sur le site de la CNRACL, fermé jusqu'au 3 janvier ;
   rien à corriger avant.
3. **La prime de sujétions spéciales des surveillants de prison**, 28,5 % du traitement, qui entre dans leur pension depuis 1986
   par étapes jusqu'en 2000 (loi n° 85-1403, article 76, LEGIARTI000006274492 et suivants). Une vingtaine de milliers de retraités et
   autant d'agents. Qui la compte parmi ses primes, comme le fait sa fiche de paie, a une pension trop basse de 22 %. Le modèle
   sait le faire pour le policier (fiche `indemnite_sujetions_speciales_police`) : lui donner les taux du surveillant, sa retenue
   supplémentaire (1,5 point en 1986, 2 en 1991, 2,2 en 1995), et l'étalement de 1986 à 2000. Une journée.
4. **Les sapeurs-pompiers partis de mai 2005 à 2016** avec vingt-cinq à trente ans de services. Quelques centaines par an. La loi
   leur donne la bonification dès vingt-cinq ans, dont quinze dans le métier, puis relève ces durées selon l'année où elles sont
   atteintes ; le modèle en demande trente jusqu'en juin 2011, puis vingt-sept d'un coup. Né en juin 1951, entré à trente et un ans, parti en
   2008 : 13 374 € par an, au lieu de 15 946. Décret n° 2003-1306, article 15, LEGIARTI000006400877 et LEGIARTI000023414050 ; loi
   n° 2010-1330, article 38, XIX ; décret n° 2011-2103, article 6. Une demi-journée.
5. **Le personnel de la caisse des mines** n'a ni réversion, ni majoration pour enfants (L. 38 et L. 18, par renvoi de son
   statut). Quelques milliers de personnes. Avec cinq enfants : 3 183 € de majoration par an au lieu de 6 365. Une demi-journée.
6. **Les clercs de notaire morts en service** dont le mariage est récent : quelques-uns par an, et toute la réversion manque.
   L'article 113 du décret n° 90-1215 leur applique L. 39 depuis le 5 mai 2006, la fiche `reversion_crpcen` ne le dit pas. Deux heures.
7. **Les agents de la Seita morts en service de 1974 à juin 2004** : un double compte soupçonné, non mesuré. Très peu de
   personnes. Mesurer d'abord.
