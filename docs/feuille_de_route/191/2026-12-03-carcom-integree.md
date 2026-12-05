# La complémentaire des ouvriers mineurs (CARCOM) entre au modèle, servie à son âge

**La demande.** Le 3 décembre, huitième des fiches préparées hors du dépôt que
le propriétaire fait intégrer une à une, après l'ancienne CCI de Roubaix : la
complémentaire des mines (dossier du projet
`architecture/complementaires-des-mines/`, préparé le 24 novembre, relu le 29).
Décision A prise par le propriétaire le 29 novembre ; B et C appliquées telles
que proposées, « sauf avis contraire ». Sur Opus 5.5, relu sur Fable 5.2 ;
aucun autre chantier ne touchait les fichiers communs, `main` vert sur
`2d67a3e`.

**Fait.** La fiche `carcom` (ouvriers des Charbonnages, protocole UNIRS de
1960 non publié) : points de l'Arrco puis de l'Agirc-Arrco, ses lignes de
liquidation et de cotisation reprises de l'Arrco et de l'Agirc-Arrco, coupées
comme elles (1er avril 1983, 1er janvier 2011), plus le 1er juillet 2011.
Le statut `mineur` entré avant septembre 2010 la cotise depuis 1961, avec la
tranche 2 de l'Arrco jusqu'en 2018. Décision A : `carcom` entre dans
`SANS_LEUR_BASE` (`commun.js`) ; elle part à son âge, soixante ans, et non avec
la pension des mines à cinquante ou cinquante-cinq ; depuis le 1er juillet 2011
à soixante ans pour trente ans de services miniers (`age_ouverture_services`),
l'âge légal de la génération sinon. La fiche des coefficients de l'Agirc-Arrco
prend le motif `mineur_de_fond` (accord de 1961, annexe A, art. 19, 4 ; accord
de 2017, art. 85, 1) : sans coefficient dès soixante ans pour trente ans de
services, comptés dans les statuts que le régime des mines route
(`mineurDeFond`, `liquider.js`). Décision B : l'allocation de l'ANGDM entre le
départ et soixante ans reste hors du modèle. Décision C : les employés et
agents de maîtrise prennent la complémentaire des ouvriers.

**Ce qui bouge.** Les sept témoins du statut `mineur`, de +37 % à +43 % au
scénario 1. Né en janvier 1960, à la mine de seize à cinquante-cinq ans : les
mines, 17 043,43 €, au 1er février 2015, rien d'autre avant ; la CARCOM au
1er février 2020, 4 319,87 points × 1,2714 = 5 492,29 €, plus 14,24 € de
tranche 2. Le même parti à soixante ans : 6 325,75 € de CARCOM, sans le
coefficient de 0,64 de l'âge. Né en 1945, parti à cinquante-cinq ans en 2000 :
3 752,53 € de CARCOM en 2005, sous 0,96, un an lui manquant de la durée du
régime général.

**La relecture.** Sur Fable 5.2, elle a trouvé, et la session a corrigé, chacun
par son test : la durée du taux plein que la CARCOM opposait, celle des mines
(cent vingt trimestres), quand sa ligne lit celle du régime général
(`ouvrir.js`) ; la tranche 2 de l'Arrco, qui devançait la CARCOM au départ,
sous coefficient, entre cinquante-sept et soixante ans (`departs.js`) ; la
CARCOM absente des listes qui nomment l'Arrco (majoration pour enfants, 1 %
maladie, versement unique, contributions d'équilibre, réversion, cumul) ; les
points de l'Agirc d'avant 2019, exonérés depuis 2019 avec le reste de la
complémentaire.

**Vérifié.** `tests/test_carcom.py`, douze cas, rouges puis verts ; la suite
rapide, les tests des données et du site. Deux cliquets relevés, à décider par
le propriétaire comme ceux de la CCI : les valeurs de repli, de 387 à 400, et
les renvois sans texte, de 233 à 237 (les âges et durées par génération que la
fiche reprend de l'Arrco).

**Reste.** Trois remarques de la relecture, étroites, laissées : la carrière
longue ou le handicap au régime général n'avancent pas la CARCOM du mineur
devenu salarié (article 84, 3) ; depuis 2011, sans pension du régime général, la
table des trimestres manquants lui reste ouverte, quand l'article 85, 3 la
subordonne à cette pension ; le recruté d'après septembre 2010 compte ses
années au statut comme services miniers (effet en projection, après 2040).
Le protocole de 1960 et son avenant de 1967 (taux, part de
l'ouvrier, services d'avant 1961, âge avant 2011) ; la condition des quinze ans
au fond, tenue pour remplie ; l'Agirc du mineur cadre qui a la durée (annexe V
de 1947) ; le coefficient de solidarité de 2019 à 2023, que la ligne reprend de
l'Agirc-Arrco ; la ligne « de 55 à 60 ans » de la page, qui montre la seule
pension des mines ; la CAREM et la CARIM, au dossier, non posées.
