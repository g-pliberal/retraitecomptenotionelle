# La tierce personne : la loi n° 78-2 du 2 janvier 1978 lue au fac-similé

**La demande.** Le 5 décembre, l'écart que relève
`2026-12-04-textes-deja-dans-les-fac-similes.md` : la fiche
`assurance_volontaire_tierce_personne` disait l'article 15 de la loi n° 78-2
« notice seule au JORF », alors que le fac-similé du numéro est au projet
(`JORF_19780103_2.pdf`, vues 1, 5 et 6). Lire le texte, le comparer au
modèle, corriger ce qui s'en écarte. Seul chantier sur ces deux fiches : aucun
commit ne les touche depuis le 4 décembre.

**Le texte.** L'article 15, I, récrit le second alinéa de L. 244 : la faculté
d'adhérer à l'assurance volontaire invalidité et vieillesse vaut pour qui,
sans rémunération, remplit les fonctions de tierce personne auprès d'un
conjoint ou d'un membre de sa famille infirme ou invalide « médicalement
reconnu, dans des conditions fixées par décret, être dans l'obligation
d'avoir recours […] à l'assistance constante d'une tierce personne ». Plus de
condition d'allocation. Le II étend au nouveau public les articles 2 et 3 de
la loi n° 65-883 (le rachat, et le décret d'application). Transcrit dans
`data/reference/textes/apportes/loi_1978_01_02_tierce_personne.md`, relu sur
l'image.

**Le constat : rien ne change au modèle.** Le texte ne dément pas ce que les
deux fiches disaient de seconde main (l'exposé de la Cnav, le décret
n° 80-541) : la reconnaissance médicale renvoie au décret, qui ne paraît que
le 17 juillet 1980 ; celui de 1966, avec sa condition d'allocation, n'est
abrogé qu'alors, et la fiche le tient pour appliqué jusque-là ; le rachat de
1980 ouvre, sur demande, les périodes depuis 1930. La relecture sur Fable 5.2
a vérifié la transcription mot à mot et fait nuancer ces phrases. Les deux fiches restent
`pas_encore_modelisee` : aucun assuré n'a ces trimestres au compte, avant
comme après. Elles citent désormais la loi et sa transcription ; la mention
« absent de l'index » tombe. Test : `tests/test_tierce_personne_loi_de_1978.py`.

**Reste.** Si la caisse a admis, de 1978 à 1980, l'aidant d'un infirme sans
allocation : aucune circulaire de ces années n'est lue. Sans effet tant que la
saisie n'a pas cette assurance volontaire.
