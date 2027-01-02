# 5 ante ter. Le net et le brut : ce que la bascule suppose

Le simulateur se lit entièrement en net ou entièrement en brut, saisie comprise,
en net par défaut. Quatre réserves, dont la première commande tout le reste.

**1. Le taux de CSG d'une pension suit le revenu fiscal du foyer, présumé
quand il n'est pas dit.** L'article L. 136-8 le fait dépendre du revenu fiscal de référence du
foyer, perçu l'avant-dernière année, et en tire quatre cas pour une part de
quotient familial (montants 2026, revalorisés chaque année sur les prix) :
exonéré jusqu'à <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.bareme_csg.libelle=exonéré.revenu_fiscal_maximum)-->13 048<!--/--> €, <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.bareme_csg.libelle=taux réduit.taux*100)-->3,80<!--/--> % jusqu'à <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.bareme_csg.libelle=taux réduit.revenu_fiscal_maximum)-->17 057<!--/--> €, <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.bareme_csg.libelle=taux médian.taux*100)-->6,60<!--/--> % sous <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.bareme_csg.libelle=taux médian.revenu_fiscal_maximum)-->26 472<!--/--> €,
<!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.bareme_csg.libelle=taux plein.taux*100)-->8,30<!--/--> % dès ce seuil. Le simulateur lit ce revenu dans un champ facultatif ; sans lui,
il le présume fait des seules pensions du foyer — celle du système 1, les
pensions étrangères de qui réside en France, que le revenu fiscal compte même
quand une convention les exonère (code général des impôts, article 1417, IV,
1°, c), et les ressources du conjoint déclaré —, abattues de <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.abattement_pensions.taux*100)-->10<!--/--> %. Le foyer compte une part,
deux avec un conjoint. Au taux plein, la CSG fait <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.csg_taux_plein*100)-->8,30<!--/--> %, la CRDS
<!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.crds*100)-->0,50<!--/--> % et la CASA <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.casa*100)-->0,30<!--/--> %, soit **<!--chiffre:mesure(prelevement_pension)-->9,10<!--/--> %** ;
la CRDS suit la CSG hors de l'exonération, la CASA et la cotisation maladie
ne jouent qu'aux deux derniers taux, et l'allocataire de l'ASPA n'est prélevé
de rien. Une pension de <!--chiffre:illustration()-->660<!--/--> € par mois, seule ressource d'une personne
seule, n'est ainsi pas prélevée, comme le droit le veut.

Quatre choses restent approchées : une seule année de revenu, si bien que le
lissage par l'antépénultième année ne joue pas ; ni les demi-parts des
enfants à charge, des invalides ou des parents isolés ; les seuils de la
métropole partout ; et la majoration d'un quart de part, que la caisse
arrondit à l'euro (instruction de la DSS du 11 décembre 2025) et le dépôt
non, d'où un euro de revenu fiscal au seuil du taux réduit.

**Chaque système a son propre taux**, lu de la même façon sur la pension qu'il
verserait, et la page les dit sous la clé de lecture : une pension plus petite
passe dans une tranche plus basse, et le net y perd moins que le brut (décision
du propriétaire, 1er janvier 2027 ; jusque-là les systèmes notionnels gardaient
le taux du système 1). Le revenu fiscal que la personne dit contient sa pension
du système 1 : il suit l'écart des deux pensions. La garantie vieillesse de la
proposition n'est, comme l'ASPA, ni comptée dans ce revenu ni prélevée : une
convention, que le programme ne dit pas. La courbe de la pension année après
année suit, pour la proposition, la tranche de chaque année ; les pensions n'y
portent pas le lissage de deux ans que la loi accorde au passage du taux réduit
au taux médian. Ce que les comptes ne paieraient pas d'une pension est dit au
taux de la pension entière.

**La pension étrangère de qui réside en France pèse sur l'impôt de sa
pension française.** Le foyer la déclare, chaque année où elle est servie,
moins la CSG déductible au taux plein (notice 2041 GG) : imposée en France,
ou réservée par la convention fiscale à l'État qui la sert, qui accorde alors
un crédit égal à l'impôt français qui lui correspond, elle porte au même taux
moyen la pension française, qui ne supporte que sa part de l'impôt du foyer ;
la pension du départ après impôt, celle du taux de remplacement, aussi. Elle
paie elle-même la CSG, la CRDS et la CASA de la tranche du foyer, que la page
dit sous la note des pensions étrangères : le code de la sécurité sociale les
assoit sur toute pension, quelle que soit sa source, de qui est domicilié en
France et à la charge d'un régime français d'assurance maladie (L. 136-1,
L. 137-41), ce que sa pension française rend certain (règlement (CE)
n° 883/2004, art. 23). La doctrine les écarte quand la convention fiscale
exclut l'imposition de la pension par la France (BOI-RES-RSA-000219, du
11 août 2025) : le modèle ne lit pas les conventions État par État et les
prélève toujours, ce qui est juste pour les pensions légales allemandes
depuis 2016, que l'avenant du 31 mars 2015 réserve à la France, mais trop pour
une pension que sa convention réserve à l'État qui la paie, souvent celle
d'un ancien fonctionnaire de cet État. Ni l'impôt de l'État qui la sert, ni ses
cotisations sociales ne sont calculés ; la CSG déductible se retire l'année
même, et non l'année suivante où elle est payée ; une convention qui
l'exonérerait sans taux effectif n'est pas lue.

**2. La cotisation maladie des pensions est comptée au système 1, et les
autres gardent la part qui la paie.** Trois ont survécu, réduites, à la
hausse de la CSG de 1998 : <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.maladie_complementaire.taux*100)-->1<!--/--> % sur ce que servent les complémentaires de
salariés (L. 131-2, 1° ; D. 242-8), et non sur la base ; <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.maladie_regimes_speciaux.serie=maladie_sncf_sous_plafond.taux*100)-->0,70<!--/--> % de la
pension de la SNCF sous un plafond, rien au-delà (décret n° 2007-1056, art. 7,
IV) ; <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.maladie_regimes_speciaux.serie=maladie_mines.taux*100)-->0,50<!--/--> % de celle des mines et de ses avantages accessoires, sans
plafond (décret n° 46-2769, art. 91). Toutes trois épargnent la majoration pour
enfants — le texte le dit des complémentaires et des mines (art. 139 et 141),
le dépôt le présume à la SNCF — et suivent la tranche de CSG du foyer
(D. 242-9 ; R. 711-15). Le plafond de la SNCF, fixé à <!--chiffre:tenu(test_le_plafond_de_la_sncf_est_celui_du_texte_revalorise)-->5 128<!--/--> € par trimestre
au 14 novembre 2010, est réduit de moitié pour une réversion et revalorisé
« dans les mêmes conditions que les pensions » (VII). La caisse ne publie pas
le plafond revalorisé : le dépôt le calcule, <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.maladie_regimes_speciaux.serie=maladie_sncf_sous_plafond.plafond_annuel)-->25 582<!--/--> € par an en <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.maladie_regimes_speciaux.serie=maladie_sncf_sous_plafond.annee)-->2026<!--/-->, et celui
de l'année suivante attend la revalorisation de son 1er janvier. D'une
revalorisation par tranches, comme celle de 2020, il retient la tranche d'une
pension mensuelle de la taille du plafond : une lecture qu'aucune source ne
confirme, le texte revalorisant un plafond, non la pension d'un assuré. Les
autres régimes dont la maladie est lue n'en prélèvent plus, hors la CAMIEG
(ci-dessous) ; celle des pensions de la SEITA, du port de Strasbourg, des
marins, des cultes, des assemblées et du Conseil économique, social et
environnemental n'est pas lue, ni aujourd'hui ni dans l'histoire, et le dépôt
n'y prélève rien. La cotisation des complémentaires laisse l'Ircec et l'Arrco
des cultes, à relire. Les scénarios notionnels n'ont qu'un compte, sans base ni
complémentaire : chacun y applique la cotisation, quand sa tranche la prélève, à
la part que ces régimes servent au système 1. C'est une hypothèse : le compte ne
dit pas ce qui y serait complémentaire.

**Les années passées prennent la cotisation de leur date.** L'histoire des
prélèvements, que lisent les indicateurs de cycle de vie, la prend à ses textes,
lus au Journal officiel ou repris des barèmes de l'IPP, pour chaque régime de
base calculé : le régime général, la
fonction publique, les indépendants, les exploitants agricoles, les régimes
spéciaux placés sous le régime général pour la maladie — l'Opéra de Paris, la
Comédie-Française, les chemins de fer secondaires, qui ont leur propre taux
avant soixante ans —, les IEG, la SNCF, la RATP, la Banque de France, la CRPCEN
et les mines. Une série naît à son premier texte lu, et rien n'est prélevé
avant. Quatre conventions la simplifient : un taux par tranches, ou borné par
un plafond, est celui d'une pension sous le premier plafond, sauf à la SNCF
depuis 2010 ; le taux est plein, sans les exonérations des retraités non
imposables ni la réduction de l'exploitant soigné par un autre régime ; il
s'applique aux pensions dues à sa date, sauf quand le texte en dit une autre ;
un âge se compte au premier jour du mois. Les textes ne disent pas les taux que
les conseils de la SNCF, de la RATP et de la Banque de France fixaient avant
1991, où rien n'est donc prélevé, ni les plafonds de la SNCF de 1991 à 2010,
hors 1996. Aux mines, les taux d'avant 1998 épargnent la majoration pour
enfants, que le texte d'alors n'exceptait pas ; l'écart n'est pas mesuré.

**Restent hors du calcul** la cotisation supplémentaire du régime local
d'Alsace-Moselle, et la cotisation d'équilibre que le retraité des IEG qui
compte quinze ans de services paie, sur sa pension et sa réversion, au régime
complémentaire d'assurance maladie que gère la CAMIEG : deux et quart pour cent
depuis 2023 (décret n° 2020-1689 ; page « Prélèvements » de la CNIEG, lue le
5 octobre 2026). Ce n'est pas l'assurance maladie de base, mais un complément
que le statut national rend obligatoire (art. 23, § 8) : du droit, par décret,
quand la fiche de paie laisse la mutuelle d'entreprise d'un salarié, qui ne
l'est pas. Qui réside hors de France ne doit ni CSG, ni CRDS, ni CASA ; si la
France prend en charge ses soins, il doit une cotisation maladie sur la base du
régime général et sur la complémentaire, et la sienne à la SNCF et aux mines
(fiche `cotisation_maladie_des_non_residents`), mais aucune sur les majorations
pour enfants (L. 131-2, 1°) : ni sur celle du défunt qu'une réversion reprend,
ni sur celles dont le régime général majore la réversion du survivant, pour
trois enfants et pour enfant à charge. Ce qu'une révision ou la limite de cumul
retire à cette réversion, la carte de la réversion le nette encore comme si la
part de la majoration pour trois enfants payait la cotisation : le modèle ne
l'en sépare pas. Ne sont lus ni les conventions bilatérales qui rendraient la
France seule compétente hors de l'Union, ni ce que les autres régimes
prélèvent sur sa pension.

**L'impôt de qui réside hors de France est l'impôt français seul.** La
convention fiscale de son État dit qui impose sa pension
(`CONVENTIONS_FISCALES_DES_PENSIONS`, dans `moteur/js/cycle-de-vie.js`). Le
modèle en lit six, celles des États où vivent le plus de retraités : en
Algérie, en Belgique, en Espagne, au Portugal et en Tunisie, seul l'État de
résidence impose la pension privée, et la France la pension publique — celle
du fonctionnaire, et le RAFP — ; au Maroc, l'État de résidence impose toutes
les pensions. Ce que la convention réserve à l'autre État sort de l'impôt
français, dès la première année entière de revenus qu'elle régit ; l'impôt de
cet État n'est pas calculé. Ce que la France impose, depuis les revenus de
2018, l'est comme l'article 197 A du code général des impôts le dit du
non-résident : au barème et au quotient familial, sans la réduction sous
condition de revenus ni la décote ; la retenue à la source de l'article 182 A
s'impute sur cet impôt sans le changer. Restent approchés : la nationalité,
que le modèle ne connaît pas — le retraité est tenu pour Français, quand la
plupart des conventions réservent à l'État de résidence la pension publique
de son ressortissant — ; la part publique, celle du départ, appliquée à chaque
année et à la majoration pour enfants ; l'Italie, dont la convention laisse à
la France la pension de sécurité sociale : la France y impose encore
l'Agirc-Arrco, point de doctrine à vérifier dans le BOFiP ; les années d'avant
la convention lue, et les autres États, imposés comme en France ; avant 2018,
le non-résident imposé comme le résident ; le taux minimum de l'article 197 A,
que le modèle tient écarté par l'option pour le taux moyen des revenus
mondiaux, sa pension française seule ; l'abattement des personnes âgées, que
le modèle lui accorde encore ; la CSG déductible, que le non-résident ne paie
pas.

**Le régime d'une pension suit l'entrée dans le statut.** Un statut fermé aux
nouveaux entrants — la SNCF, la RATP, la Banque de France, les IEG, la CRPCEN,
les mines — garde son régime, et la retenue de sa fiche de paie, à qui y est
entré avant la fermeture ; entré après, l'assuré relève du régime général et de
sa complémentaire, dont la pension paie le <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:pensions.maladie_complementaire.taux*100)-->1<!--/--> %. La carrière date l'entrée
dans le statut du début du premier métier qui l'exerce, ou, sur un relevé, de
la première année d'emploi qui le nomme. Le clerc de notaire et l'agent des IEG
recrutés avant le 1er septembre 2023 qui quittent le statut et y reviennent ne
gardent leur régime que si leur affiliation s'est maintenue (loi n° 2023-1250,
art. 15) : <!--chiffre:valeur(data/reference/legislation/affiliations.yaml:affiliations.agent_ieg.periodes.debut=1946.maintien)-->dix<!--/--> ans au plus après une suspension ou une rupture antérieure,
quelle qu'en soit la cause ; un mois ou un an après une rupture postérieure,
selon qu'elle vient du salarié ou de l'employeur, ou jusqu'à la reprise d'une
activité affiliée ailleurs, si elle vient avant ; pendant les congés que deux décrets énumèrent
(n° 2025-799 et 2025-761). Le modèle ne voit ni le contrat ni le congé : la
fiche `maintien_affiliation_crpcen_ieg` en déclare les présomptions. Il voit
les mois d'un autre métier, qui rompent l'affiliation si peu qu'ils soient,
mais non quelques mois sans emploi, une interruption se déclarant à l'année :
un départ et un retour qu'ils séparent seuls ne rompent rien, et une année
entière dépasse le mois comme l'an. Sur un relevé, qui ne dit que l'année, le
départ se date de la fin de sa dernière année d'emploi sous le statut, le
retour de janvier. Une année d'interruption déclarée sous le
statut le suspend, sauf le chômage et la préretraite, qui supposent le contrat
rompu : l'inactivité, les études et le service sont présumés l'un des congés
des listes, quand un congé hors liste romprait l'affiliation. Une année passée
sous un autre statut rompt toujours : la mobilité de cinq ans au plus hors des
IEG et le congé de création d'entreprise, qui maintiennent l'affiliation pendant
que l'assuré travaille ailleurs, ne se voient pas. Le maintien de <!--chiffre:valeur(data/reference/legislation/affiliations.yaml:affiliations.agent_ieg.periodes.debut=1946.maintien)-->dix<!--/--> ans
se lit à la lettre, quoi qu'il s'y passe, et une rupture postérieure survenue
pendant une suspension antérieure, que le texte ne règle pas, ne le coupe pas.
Une pension prise de septembre à décembre 2023 suit la rédaction de 2024, sans
effet à l'année. L'effet des autres présomptions n'est pas mesuré : aucune
carrière des témoins ne revient au statut.

**Au propriétaire, quatre points**, que le dépôt laisse ouverts sans rien en
appliquer. *La CAMIEG* : la pension nette d'un retraité des IEG perd-elle sa
cotisation d'équilibre, comme celle d'un agent de la SNCF perd la sienne ?
*L'écrêtement du minimum de pension de la SNCF* (décret n° 2008-639, art. 15,
IV) : depuis le 22 octobre 2023, le texte borne le total des pensions de droit
direct au montant d'un décret de L. 17 du code des pensions civiles, qui n'a
jamais paru, « ou, si celui-ci est plus élevé, [au] montant du minimum » ;
faute du décret, le modèle n'écrête rien, quand l'autre lecture borne ce total
au minimum lui-même et réduit le minimum de qui touche une autre pension —
question à poser à la caisse. *L'ASPA de l'article 23* du même décret, qui porte
la réversion du survivant seul de cinquante-cinq à soixante-quatre ans au
montant de l'allocation de solidarité aux personnes âgées : la caisse la dit
« sous conditions de ressources », que ni elle ni le texte ne détaillent, et le
modèle ne la porte pas ; restent à choisir la lecture des ressources —
différentielle, comme l'allocation, ou le plancher entier sous le plafond, à
moins de la demander à la caisse — et la ligne qui la montrerait, qui ne dit
qu'un montant à sa date d'effet. *Des textes au fac-similé du Journal officiel*,
que l'index de la DILA ne garde qu'en notice, à lire depuis un poste : les
décrets annuels de la protection sociale des exploitants de 1980 à 1989 et de
1993, les arrêtés des mines du 27 octobre 1972 et du 30 juin 1987, la
cotisation des chemins de fer secondaires de 1952 à 1954, la réduction du taux
maladie du décret n° 67-803 de 1968 à 1977, les arrêtés qui partageaient entre
ses risques, de 1945 à 1967, la cotisation d'assurances sociales, les barèmes A
du décret n° 82-1105
de 1988 à 1991 et les décrets de 1987 sur la valeur du point, qui diraient le
seuil de la contribution de solidarité ; la liste entière est dans les notes de
l'étape 9 de l'action 138.

**3. La rente du pilier capitalisé suit le barème des pensions**, et c'est une
convention : le dépôt la traite en rente viagère à titre GRATUIT, ce qu'elle est
quand la cotisation qui l'a constituée a été prélevée à la source et déduite —
le cas d'une cotisation obligatoire. Une rente à titre onéreux relèverait des
prélèvements sur revenus du patrimoine, à <!--chiffre:illustration()-->17,2<!--/--> % sur une fraction du montant qui
dépend de l'âge. La proposition ne tranche pas.

**3 bis. Le taux de remplacement suit le mode, et il MONTE en net.** Le modèle
le calcule brut sur brut. En mode net, le site le convertit — pension nette
rapportée au dernier revenu net —, sans quoi il serait le seul chiffre de la
page à parler l'autre langue. Le taux net dépasse alors le taux brut de
plusieurs points. Ce n'est pas
un artefact, c'est un fait du système français — une pension est prélevée de
<!--chiffre:mesure(prelevement_pension)-->9,1<!--/--> %, un salaire d'une vingtaine de points — et il est rarement montré. La
conversion emprunte le rapport net/brut de la DERNIÈRE fiche de paie de la
carrière, celle de l'année du départ, qui est l'année du dénominateur ; pour un
statut sans fiche de paie, le taux reste brut faute de pouvoir le netter
honnêtement.

**4. Ce qui reste brut, et le restera.** Un CAPITAL notionnel et une ASSIETTE de
cotisation n'ont pas de net : on ne « nette » pas un capital. Les tableaux de
détail — décomposition par régime, capital, cotisations versées, contribution de
l'employeur — restent donc en brut dans les deux modes, et c'est leur seule
lecture possible. La bascule ne gouverne que ce qu'on TOUCHE : le salaire et la
pension.

**5. Le bilan sur la vie entière est celui d'une carrière type.** La section «
Tout ce qu'on gagne sur une vie » de la page Simuler, comme
`scripts/cycle_de_vie.py --bilan-vie`, additionne sous le seul système 1 les
salaires nets et la retraite nette espérée, chaque année comptée en part du
salaire moyen de son époque. Ce que rend un euro cotisé s'y lit de deux façons :
dans cette unité, celle du COR et de l'Insee, la hausse des salaires n'est pas
un gain ; en euros constants, elle en est un, et l'écart entre les générations
est plus grand. Ce que ces sommes supposent. La CSG des pensions est au taux
plein : une petite pension, qui en est exonérée en tout ou partie, y paraît plus
faible qu'en haut de la page, et la section le dit. L'impôt est celui d'une
personne seule. La survie est celle de la génération et du sexe, sans égard au
revenu ni au métier. L'État employeur ne compte que pour la part de sa
contribution que la Cour des comptes rattache à la retraite de l'agent, mesurée
une année et gardée en proportion les autres. Ni les autres charges de
l'employeur, ni les impôts affectés aux retraites, ni le déficit n'y comptent.
Avant octobre 1967, la vieillesse n'avait pas de taux à elle dans la cotisation
d'assurances sociales : sa part et celle de la maladie sont une estimation, dont
les lignes des générations 1915 et 1930 dépendent le plus. Les autres
générations reprennent le même métier à la même part du salaire moyen, quand les
métiers et leurs salaires ont changé. Sur la page, chacune commence à l'âge de
son époque : celui de la première année de quatre trimestres, que la DREES
mesure en moyenne, pour les hommes et pour les femmes ; la carrière saisie garde
dans toutes son écart à la moyenne de sa génération. Trois conventions y sont.
La DREES ne mesure ni avant la génération 1942 ni après celle de 1990 : la plus
proche en tient lieu, et l'âge prêté aux générations 1915, 1930, 1940 et 2005
est une hypothèse. L'écart est le même pour tous les métiers, quand
l'allongement des études n'a pas retardé également l'entrée dans chacun.
Personne ne commence avant la fin de l'école obligatoire de sa génération. Le
script, lui, garde à chaque cas type son âge de début, et l'âge où la grille du
coût le fait partir : soixante ans, à pension réduite, pour le salarié au
salaire moyen né en 1915, quand la page attend la pension de base entière. Sur
la page, toutes les générations partent au taux plein de leur droit, et la
carrière saisie à l'âge saisi. Un parcours qui porte des faits datés (un relevé,
une interruption, une naissance, un séjour à l'étranger, une pension demandée à
sa date) ne se rejoue pas pour une autre génération : la section ne montre alors
que son propre bilan. Un statut sans fiche de paie, comme celui de l'exploitant
agricole, n'a ni salaire net ni bilan. Une génération n'a pas de ligne si elle
avait commencé avant que son statut existe, comme les contrôleurs aériens entrés
avant 1990 ; si une de ses années payées n'a rien cotisé, comme celles des
ministres du culte d'avant 1979, que leur régime valide gratuitement ; ou si
plus d'un dixième de ses cotisations venait d'un forfait que le dépôt n'a lu que
bien plus tard et ramène par les prix : les plus anciennes des pharmaciens, des
biologistes, des avocats et des chirurgiens-dentistes. Aucune source publiée ne
donne un tel total par génération : seules ses composantes sont confrontées, les
cotisations et la durée de retraite au COR, le salaire net à la loi et à
l'Insee, et le rendement des cotisations au COR depuis la génération 1940, la
plus ancienne qu'il publie (`tests/test_cycle_de_vie_references.py`).

**Ses âges de départ ne sont pas les âges moyens.** Ils sont ceux d'une carrière
sans interruption, arrêtée dès que la pension de base est entière : la
complémentaire de la salariée née en 1915, partie avant soixante-cinq ans, est
encore réduite. L'âge moyen d'une génération, que les carrières incomplètes
retardent et que les retraites anticipées avancent, est à côté, tel que le COR
le publie (rapport annuel de juin 2026, figure 4.5). Partir à cet âge-là
rapprocherait les générations : celles de 1930 à 1965, qui partent ici plus tôt
que leur moyenne, y perdraient quelques centimes par euro cotisé (mesuré dans
`docs/feuille_de_route/138/2027-01-02-etape-9-la-generation-1915-et-l-age-moyen-du-cor.md`).

**Ses deux lignes les plus anciennes sont les moins sûres.** Rien d'extérieur ne
les tient en entier. Le COR trouve à la génération 1930 des cotisations plus
fortes : sous le plafond, la moyenne des taux de ses vingt à ses soixante ans
(document n° 10 de la séance du 15 février 2012, graphique 10) dépasse d'un
dixième celle du dépôt, et un euro cotisé y rendrait un dixième de moins. Il ne
dit ni quelle part il donne à la vieillesse avant octobre 1967, ni s'il compte
une retraite complémentaire avant qu'elle existe. Celle de 1915 doit davantage
encore à des hypothèses : elle commence à l'âge de celle de 1942, les années de
guerre y comptent comme travaillées, et ses cotisations d'avant 1945 sont la
moitié de celles d'assurances sociales, le partage de la loi du 5 avril 1928,
que le dépôt garde après 1936 faute d'avoir lu les arrêtés annuels.

**Et un mot sur la saisie.** En mode net, le nombre tapé est un net mensuel que
le modèle convertit en brut en résolvant la fiche de paie du statut — ce n'est
pas une estimation, c'est l'inverse exact du calcul qui produit le net. Chaque
ligne remonte par la fiche de sa dernière année, sous l'entrée dans le statut
et les retours que la réserve 2 décrit, avec deux approximations. Sur un relevé,
la saisie ne voit pas le retour que seule la projection jusqu'au départ ferait,
après une interruption déclarée au-delà de sa dernière année : l'activité après
le départ remonte alors par la fiche d'avant. Une ligne qu'une interruption
déclarée coupe d'un retour remonte tout entière par la fiche de sa dernière
année : une ligne n'a qu'un revenu. Les
statuts que le modèle ne sait pas décrire — exploitant agricole, élu,
collectivités d'outre-mer — font exception : leur montant est lu tel quel, et le
formulaire l'affiche plutôt que de le taire.

**Et le format de l'estimation officielle.** Le net est le défaut depuis le
5 novembre 2026 ; le brut, la langue de « Mon estimation retraite », celle des
chiffres que chacun connaît déjà, reste à un clic. Sous les quatre montants,
dans les deux modes, la page montre le système 1 comme cette estimation le
chiffre — le brut de chaque étage aux âges
de sa synthèse, au plus tôt, au taux plein et au taux plein automatique, ceux de
chaque régime quand la carrière en mêle plusieurs (article D. 161-2-1-7 du code
de la sécurité sociale), le net en second — et l'écart au total que le lecteur
recopie de la sienne. Quatre réserves. Un âge déjà passé n'y est pas, ni un
départ avant quarante ans. Le net y est celui de la
bascule, avec les réserves 1 et 2 : le net
aux prélèvements officiels est l'étape 2 de l'action 138. Les revenus à venir
suivent le salaire moyen du modèle, quand l'estimation officielle leur prête
« une évolution régulière », un peu plus rapide (action 142, étape 2) : à
carrière égale, une part de l'écart en vient. Et les âges sont ceux que le
droit oppose à la carrière SAISIE : une carrière reconstituée par ses métiers
n'a pas tout à fait les trimestres de la vraie, et un relevé déposé se
prolonge jusqu'au départ à partir du revenu de sa dernière année (§ 5, « Les
carrières réelles »), quand
l'estimation officielle part de celui qu'elle prête à la situation actuelle.
Le minimum vieillesse n'y entre pas, que l'estimation ne compte pas non plus.
