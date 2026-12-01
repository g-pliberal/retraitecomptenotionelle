# Action 191 : la surcote du ballet de l'Opéra, comptée depuis l'âge du texte

*Le 1er décembre 2026. Une correction que la relecture du deuxième lot de
l'étape 7 a trouvée (`2026-12-01-etape-7-rangement-regimes-speciaux-de-2008.md`).*

**L'erreur.** Le moteur comptait la surcote de l'Opéra depuis l'âge
d'ouverture de la période, quarante ans pour le ballet (`ouvrir.ageSurcote`).
L'article 14, III, du décret n° 68-382 ne compte que les trimestres « cotisés
et effectués après le 1er juillet 2008, au-delà de l'âge de 60 ans »
(LEGIARTI000018253858), puis, depuis le 13 août 2011, « au-delà de l'âge
mentionné au 5° du I de l'article 6 » (LEGIARTI000029135208,
LEGIARTI000029135161 en vigueur), soixante-deux ans, quelle que soit la
catégorie. L'article 52, III, fait évoluer les soixante ans jusqu'aux
soixante-deux « dans les conditions fixées par le 3° du I » : soixante ans
avant 1957, quatre mois de plus par génération, soixante-deux à compter de
1962 (LEGIARTI000029135174, en vigueur ; la réforme de 2023 n'y a pas
touché).

**La correction.** Une table d'âges de surcote propre au régime,
`legislation/ages_surcote_regimes.csv` (table `opera_de_paris`), que la
période nomme (`age_surcote_table`, au schéma) et que `ageSurcote` lit avant
tout autre âge. Elle vaut aussi avant le 13 août 2011 : qui est né en 1957 ou
après n'avait pas soixante ans à cette date. Le calendrier de la SNCF et de la
RATP ne convenait pas : il monte à soixante-quatre ans pour 1970.

**Ce qui bouge.** Quatre témoins sur 935, tous à l'Opéra, de −2,2 % à
−13,7 %. Un artiste né en 1965, entré à vingt et un ans, parti à
soixante-quatre : huit trimestres de surcote au lieu de dix-huit, taux de
82,5 % au lieu de 95,6 %, 3 598 € par mois au lieu de 4 170. Le cas
`opera_fevrier` de `test_duree_des_regimes_speciaux.py`, posé sur la règle
fausse, passe de 105,94 % à 89,06 % : quinze trimestres depuis soixante ans,
et non trente-trois. Aucune page ne change.

**Vérifié.** Trois cas posés à la main (`test_surcote_regimes_speciaux.py`),
vus rouges ; tests rapides et de zone verts ; relecture à l'aveugle au texte
sur Opus 5.5 (Fable 5.2 hors quota ce soir) ; contrôle Z3.

**La classe, pas le cas.** La Comédie-Française compte depuis « l'âge
mentionné au 1° de l'article 6 », son âge d'ouverture, que le moteur lit
déjà ; la CRPCEN suit le calendrier de la SNCF, que son article 84 écrit
aussi jusqu'à soixante-quatre ans. Les questions ouvertes de la fiche
`surcote_regimes_speciaux` restent les siennes.
