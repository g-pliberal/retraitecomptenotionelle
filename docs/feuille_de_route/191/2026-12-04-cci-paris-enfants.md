# La CCI de Paris, quatrième étape : les enfants

**Reprise, au 4 décembre 2026.** La mère de la CCI de Paris a ses
bonifications, un an par enfant, deux pour l'enfant élevé neuf ans, et
l'agent du titre B n'a plus la majoration pour enfants. Restent deux étapes,
une session chacune, sur le dossier du projet `architecture/cci-paris/` : la
réversion (fiche `cci_paris_reversion` des versions proposées) ; puis la
rente des pensionnés de 2005 et la part de la chambre. Détail : cette note.

**Fait.** La fiche `cci_paris_enfants` (règlement de 1997, titre A, article
6 ; titre B, article 3) et le dispositif `enfants_cci_paris` des lignes du
régime d'avant 2006, que `MajorationsPourEnfants` lit enfant par enfant
(paramètre neuf `eleve_neuf_ans`), sous la priorité entre régimes. Au moteur,
`compter.titreDeLaCciParis` : le titre A par la durée de la génération, que
les bonifications réduisent d'un cinquième au plus, ou, pour la mère de trois
enfants, par la durée de son année d'effet en service effectif ; au titre B,
ni bonification (l'enfant revient au régime suivant) ni majoration
(`completer.js`) ; `departsDuReglementCciParis` en suit le titre.
`valeurParAnnee` passe de `ouvrir.js` à `compter.js`.

**Ce qui bouge.** Aucun témoin. Né en janvier 1940, dix-sept ans à la chambre
(1983 à 1999), père de trois enfants, titre B : 7 344,10 € par an deviennent
6 762,52 € (la majoration de 8,6 %, 581,58 €, tombe). Née en janvier 1940, à
la chambre de 1970 à 1999, trois enfants nés de 1965 à 1969 : 13 569,82 €
deviennent 16 302,00 € (six annuités de bonification à 2 %, majoration
comprise). Née en 1942, dix-sept ans à la chambre, deux enfants : le titre B
abattu de 8,5 % (6 711,04 €) devient le titre A, 9 101,81 €.

**Vérifié.** `tests/test_cci_paris.py`, huit cas neufs, vus rouges puis
verts ; la suite rapide, hors des pages toutes faites et du tableau de bord
que GitHub refait. Relu sur Fable 5.2 : « publiable après corrections ».
Corrigés : la mère de trois enfants au titre A par sa durée propre (née en
1953, quinze ans, partie en 1998 : elle perdait bonification et majoration) ;
les lectures déclarées dans la fiche ; l'avantage du registre.

**Lectures, pour la caisse et pour le propriétaire.** L'annuité de bonification à 2 % ;
les années qui manquent à la mère du titre B comptées sans ses bonifications
(11,25 % pour quinze ans sur vingt, et non 4 %), le titre B n'en ayant
« aucune » ; la bonification entière aux annuités, le cinquième ne bornant
que le droit ; l'enfant élevé neuf ans, celui qui a neuf ans à l'effet.

**Reste, et approché.** La bonification du père divorcé gardien, du veuf ou
du célibataire ; la bonification d'âge sur l'âge de soixante ans ; l'agent
étranger ; avant 1998, la durée de quinze ans non réduite à l'ouverture.
