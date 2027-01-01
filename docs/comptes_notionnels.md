# Les comptes notionnels : la théorie, ses sources, et ce que le modèle en calcule

Un compte notionnel est une façon de calculer une retraite. La Suède, l'Italie,
la Pologne, la Lettonie et la Norvège s'en servent, et le Conseil d'orientation
des retraites (COR) en a décrit la technique en 2010, à la demande du Parlement.
Ce texte la résume, dit de quelle source publique vient chaque règle, et ce que
le modèle en fait dans ses scénarios 2 à 5. Il ne recommande rien. Le scénario 1,
auquel les autres se comparent, est le droit en vigueur. Le site montre deux de
ces scénarios théoriques, le 2 et le 4, sous le nom de systèmes 2 et 3.

Chaque règle a sa fiche dans `data/reference/regles/theorie/`, qui cite ce texte
et ses sources. Les lois étrangères sont citées dans leur langue, article par
article, dans `data/reference/comptes_notionnels_etrangers.yaml`. Les pages
indiquées sont celles du [septième rapport du COR](#6-les-sources).

---

## 1. Ce que c'est

Un compte notionnel est un compte virtuel. Aucun argent n'y est placé : les
cotisations de l'année paient les retraites de l'année, comme aujourd'hui. « Le
compte ne sert que d'intermédiaire de calcul » (p. 105). Ce qui change, c'est la
façon de calculer la pension, en trois temps :

1. **accumulation** — chaque année, la cotisation retraite effectivement versée
   est inscrite au compte ;
2. **revalorisation** — le solde est revalorisé chaque année selon une règle
   collective ;
3. **liquidation** — pension = capital notionnel ÷ espérance de vie restante à
   l'âge de départ.

Le COR en donne un exemple, sans revalorisation pour rester simple (p. 109). Qui
cotise <!--chiffre:illustration()-->5 000<!--/--> € par an pendant <!--chiffre:illustration()-->40<!--/--> ans a <!--chiffre:illustration()-->200 000<!--/--> € à son compte. S'il lui reste
en moyenne <!--chiffre:illustration()-->20<!--/--> ans à vivre, sa retraite est de <!--chiffre:illustration()-->10 000<!--/--> € par an.

La technique « vise à assurer l'équilibre actuariel entre les cotisations versées
et les pensions reçues par chaque génération » (p. 105). Deux conséquences en
découlent. La pension est proportionnelle à ce qui a été cotisé. Et partir tôt
coûte deux fois — moins de cotisations accumulées, et une rente à servir plus
longtemps.

## 2. Quatre scénarios théoriques

Le modèle fait ce calcul de quatre façons, pour une même carrière.

| | Part salariale seule | Parts salariale et patronale |
|---|---|---|
| Comme si le compte avait toujours existé | scénario **2** | scénario **4** |
| À partir de la bascule, les droits acquis convertis en capital | scénario **3** | scénario **5** |

**Depuis toujours, ou à partir d'une date.** Le COR décrit ces deux façons de
passer aux comptes (p. 174 et 175). Ou bien on refait toute la carrière avec les
cotisations passées : « on fait comme si ces régimes avaient toujours existé ».
La Lettonie et la Suède ont choisi cette voie. Ou bien on garde les droits
acquis, convertis en capital : c'est celle de la Pologne. Les scénarios 2 et 4
ne décrivent donc aucun système qui ait existé en France. Ils répondent à une
question : que vaudrait ma retraite si cette règle avait toujours été la sienne ?
Les scénarios 3 et 5 font commencer la règle au 1er janvier 2026, la bascule.

**La part salariale, ou la cotisation entière.** Un système réel inscrit au
compte la cotisation entière, que l'employeur ou l'assuré la verse, comme le fait
l'exemple du COR. Les scénarios 4 et 5 sont donc ceux qui se comparent à
l'étranger. Les scénarios 2 et 3 n'inscrivent que la part salariale, celle que
l'assuré voit retenue sur sa paie ; ils mesurent ce que cette part finance, et
rien de plus. Les scénarios 4 et 5 y ajoutent la part patronale. Pour un
non-salarié, qui n'a pas d'employeur, les quatre se réduisent à deux.

**Purs, par convention.** Ces scénarios ne gardent que le calcul. Ni minimum
contributif, ni minimum garanti, ni ASPA : peu cotisé, peu de retraite. Ni
majorations enfants, ni MDA, ni bonifications, ni réversion, ni
trimestres gratuits : ce que personne n'a cotisé n'existe pas. C'est une
convention de mesure, et non un avis. Choisir quels droits garder, et qui les
paierait, serait déjà écrire une réforme. Dans ses calculs pour le COR, l'Insee
avait retiré ces droits lui aussi, « afin d'éviter d'avoir à formuler des
hypothèses sur la transposition des éléments de solidarité » (p. 221 et 222).

**Une cotisation compte quel que soit celui qui la verse.** La branche famille
cotise pour le parent qui s'arrête de travailler, le fonds de solidarité
vieillesse pour le chômeur depuis 1994 et pour le malade depuis juillet 2010,
l'assurance chômage pour les points de retraite complémentaire du chômeur. Ces
sommes sont calculées pour une personne et versées à son régime : le compte les
reçoit, au taux du régime général, sur l'assiette que la règle fixe. Les pays
cités font de même : la Suède inscrit au compte les années d'enfant, payées par
une cotisation de l'État. Avant ces dates, les trimestres étaient accordés sans
que personne ne paie, et le compte ne les connaît pas.

La technique n'interdit aucun de ces droits. « Le degré de solidarité dans un
régime de retraite relève avant tout de choix politiques et non de la technique
de calcul des retraites » (p. 145). Les pays cités ont tous une protection pour
les petites retraites, et la plupart inscrivent au compte des cotisations pour
certaines périodes sans travail.

**Ce que mesure l'écart avec le scénario 1.** L'Insee retirait ces droits des deux
côtés de la comparaison. Le modèle, lui, garde au scénario 1 le droit en vigueur
tout entier. L'écart entre lui et un scénario pur ne vient donc pas de la seule
technique : il compte aussi les droits non cotisés que le compte laisse de côté,
et, pour les scénarios 2 et 3, la part de l'employeur.

## 3. Les règles, une à une

### Ce qui entre au compte

*Fiche `compte_notionnel`.* « Les cotisations versées chaque année au nom de
l'assuré créditent son compte et augmentent son capital virtuel » (p. 105).

Le compte notionnel reçoit le taux de l'année : pour chaque année travaillée, la
cotisation que les régimes de l'assuré prélevaient alors, sur leurs assiettes et
à leurs taux. Les scénarios 2 et 4 remontent à 1941, quand la retraite des
salariés du privé est passée en répartition. Une année sans cotisation n'ajoute
rien, sauf ce qu'un tiers a versé pour l'assuré, comme l'Unédic pour la retraite
complémentaire d'un chômeur indemnisé.

Une cotisation se calcule sur la rémunération d'une personne, et se verse pour
elle à son régime. Ce qui équilibre un régime n'est la cotisation de personne, et
reste hors du compte. De ce que verse l'État employeur, les scénarios 4 et 5 ne
retiennent donc que la part que la Cour des comptes rattache à la retraite de
l'agent lui-même. Les contributions d'équilibre de la complémentaire du privé
(CEG et CET) restent dehors aussi, parce qu'elles n'ouvrent aucun point. Elles se
prélèvent pourtant sur la paie, et le COR les compte dans la cotisation d'un
salarié : c'est une convention du modèle.

La retraite additionnelle de la fonction publique (RAFP) reste hors du compte,
parce qu'elle est placée. Une réforme de la répartition ne l'atteint pas ; elle
est servie à l'identique et affichée à côté.

À partir de la bascule, chaque régime continue de prélever à ses taux, les
derniers connus et les hausses déjà fixées par un texte. Le calcul des pensions
change, non les cotisations.

### La revalorisation du compte

*Fiche `indexation_du_compte`.* L'indice « doit refléter au mieux le rendement
implicite que le régime en répartition est capable d'offrir sans remettre en
cause son équilibre financier sur le long terme (soit, en première analyse, le
PIB, la masse salariale ou, dans un contexte de stabilité de l'emploi, le salaire
moyen) » (p. 105).

Les comptes sont revalorisés, par défaut, sur la croissance de la masse
salariale, c'est-à-dire de la somme des salaires, sur laquelle les cotisations
sont prélevées. L'Insee a pris cet indice dans ses calculs pour le COR (p. 222),
et le COR dans sa maquette de 2017 ; la Pologne et la Lettonie aussi, sans
laisser le compte baisser. D'autres règles se choisissent en variante, dont le
produit intérieur brut, les prix, et la revalorisation que le régime général a
réellement pratiquée.

### La conversion en pension

*Fiche `coefficient_de_conversion`.* « Si les pensions pendant la période de
retraite sont revalorisées comme le capital virtuel, le coefficient de conversion
correspond simplement à l'inverse de l'espérance de vie à l'âge de départ à la
retraite de la génération à laquelle appartient la personne considérée » (p. 106).

Le modèle divise donc le capital par l'espérance de vie restante, à l'âge exact
du départ. Il la lit sur une table de génération, la même pour les femmes et les
hommes. Il n'y a ni décote ni surcote : le diviseur, qui diminue quand on part
plus tard, en tient lieu.

Un choix est propre au modèle, et aucun des pays cités ne l'a fait : par défaut,
l'espérance de vie est celle des personnes de même niveau de vie, et non celle de
toute la population. Une table commune à tous fait passer de l'argent de ceux qui
vivent le moins longtemps, souvent les plus modestes, à ceux qui vivent le plus
longtemps (Boado-Penas, Haberman et Naka, 2022). Le réglage se change, et la
table commune reste offerte.

### La pension, une fois servie

*Fiche `indexation_du_compte`.* Diviser par l'espérance de vie suppose que la
pension suive ensuite l'indice du compte. Si elle suit un autre indice, le
diviseur doit l'anticiper, « avec le risque cependant de se tromper » (p. 106).

Dans le modèle, la pension suit l'indice du compte pendant toute la retraite.
Elle baisse donc en euros l'année où la masse salariale recule. Aux scénarios 3
et 5, une pension déjà servie à la bascule garde la règle du droit en vigueur,
les prix.

Plusieurs pays servent au contraire un rendement d'avance : la première pension
est plus haute, et la suite monte moins vite. En Suède, l'avance est de
<!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.suede.regles.diviseur.taux_anticipe*100)-->1,6<!--/--> % par an, et les pensions suivent l'indice du compte moins
<!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.suede.regles.diviseur.taux_anticipe*100)-->1,6<!--/--> %. Le modèle n'avance rien par défaut ; un réglage le permet.

### L'âge

*Fiche `age_de_reference`.* La pension dépend « de l'âge effectif de départ à la
retraite » (p. 106), par le diviseur et par les années cotisées. La technique ne
fixe pas d'âge, mais le COR prévient : « un âge minimum de départ à la retraite
doit être défini », pour éviter des départs trop précoces avec des pensions trop
faibles (p. 186).

Ces scénarios n'opposent aucun âge minimum : ils calculent la pension à l'âge
choisi. L'âge de référence n'y est qu'un repère. Il est de <!--chiffre:mesure(parametre?nom=age_reference_fixe)-->64<!--/--> ans à partir de
la bascule, l'âge légal du droit en vigueur ; avant elle, c'est l'âge du taux
plein le plus élevé qui ait été en vigueur jusque-là, que l'abaissement de 1982
ne fait pas redescendre. Il sert à dire de combien un départ est en avance, et à
convertir les droits acquis. Il ne retire rien lui-même à la pension.

### Les droits acquis à la bascule

*Fiche `valorisation_des_droits_acquis`, pour les scénarios 3 et 5.* La méthode
« consiste à calculer la pension acquise dans l'ancien régime à la date de
transformation et à la convertir en nombre de points ou en capital virtuel
initial » (p. 174), « en pratique en faisant l'hypothèse conventionnelle d'un
départ à la retraite à l'âge minimum » (p. 174 et 175). En Pologne, la pension acquise
en 1999 est multipliée par l'espérance de vie à <!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.pologne.regles.transition.age)-->62<!--/--> ans.

Dans le modèle, les droits déjà acquis sont figés — au contributif seul,
avantages non contributifs retirés — puis convertis en capital, et les règles
notionnelles s'appliquent ensuite. La conversion se fait à l'âge de référence, ou
à l'âge que l'assuré a déjà s'il l'a dépassé : ce que vaut le passé ne dépend
donc pas de la date du départ. Qui a liquidé avant la bascule garde sa pension
telle quelle.

### Ce que font les autres pays

| | Suède | Italie | Pologne | Lettonie | Norvège |
|---|---|---|---|---|---|
| Entre au compte | <!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.suede.regles.cotisation.taux*100)-->16<!--/--> % du revenu | <!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.italie.regles.cotisation.taux*100)-->33<!--/--> % du salaire | la cotisation de vieillesse | la cotisation de vieillesse | <!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.norvege.regles.cotisation.taux*100)-->18,1<!--/--> % du revenu, sous un plafond |
| Le compte suit | le revenu moyen | le PIB, en moyenne sur cinq ans | les prix et la croissance réelle des cotisations | la somme des salaires | les salaires |
| Rendement servi d'avance | <!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.suede.regles.diviseur.taux_anticipe*100)-->1,6<!--/--> % par an | <!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.italie.regles.diviseur.taux_anticipe*100)-->1,5<!--/--> % par an | aucun | aucun | <!--chiffre:valeur(data/reference/comptes_notionnels_etrangers.yaml:pays.norvege.regles.diviseur.taux_anticipe*100)-->0,75<!--/--> % par an |
| La pension servie suit | le revenu moyen, moins l'avance | les prix | les prix et un cinquième au moins de la hausse réelle du salaire moyen | les prix et la moitié au moins de la hausse réelle de la somme des salaires | la moyenne des salaires et des prix |
| Petites retraites | pension garantie | allocation sociale, hors du compte | minimum payé par l'État | minimum payé par l'État | pension garantie |

## 4. Ce que ces scénarios ne disent pas

- **Le régime n'est pas à l'équilibre chaque année.** Quand la population vieillit,
  « le seul changement de technique de calcul des pensions ne permet pas le retour
  à l'équilibre » (p. 177). Dans la maquette du COR de 2017, un régime notionnel
  revient de lui-même à l'équilibre après un ralentissement durable de la
  population, mais au bout d'une quarantaine d'années de déficits. La Suède a
  ajouté un frein automatique. Le modèle n'en a pas : il calcule le solde à part.
- **Les comptes des personnes mortes avant la retraite ne profitent à personne.**
  La Suède les partage entre les survivants de la même génération. Le modèle ne
  le fait pas, et ses pensions en sont plus basses de quelques pour cent.
- **Les générations anciennes y perdent pour une raison simple.** Elles ont
  cotisé à des taux plus faibles. Le COR en prévient : la méthode « peut conduire
  à attribuer de faibles pensions aux salariés les plus âgés » (p. 175).
- **Personne ne change de conduite.** La carrière, le salaire et l'âge du départ
  sont les mêmes dans tous les scénarios.

## 5. Comment on le vérifie

Chaque pays publie ses diviseurs et les tables de mortalité dont il les tire. Le
calcul du modèle, nourri de ces tables, retrouve ceux de la Pologne et de la
Lettonie, et chaque écart avec ceux de la Suède, de l'Italie et de la Norvège
s'explique par une convention de leur loi
(`tests/test_diviseur_exemples_officiels.py`). La règle, sa source et son code se
lisent ensemble dans sa fiche : qui trouve une erreur peut la montrer du doigt.

## 6. Les sources

- Conseil d'orientation des retraites, *Retraites : annuités, points ou comptes
  notionnels ? Options et modalités techniques*, septième rapport, 27 janvier
  2010, édition de la Direction de l'information légale et administrative
  ([texte entier](https://www.vie-publique.fr/files/rapport/pdf/104000045.pdf),
  [dossier de presse](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-1775.pdf)).
- Conseil d'orientation des retraites, *Réponse à des chocs démographiques et
  économiques dans un régime en répartition, en annuités, en points ou en comptes
  notionnels*, séance du 5 juillet 2017,
  [document n° 4](https://www.cor-retraites.fr/sites/default/files/2019-06/doc-4018.pdf),
  p. 11.
- Suède : [code de la sécurité sociale (2010:110)](https://data.riksdagen.se/dokument/sfs-2010-110.text),
  chapitres 58, 61, 62 et 67.
- Italie : [loi n° 335 du 8 août 1995, article 1](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:1995-08-08;335~art1).
- Pologne : [loi du 17 décembre 1998 sur les pensions, texte de 2025](https://api.sejm.gov.pl/eli/acts/DU/2025/1749/text.pdf),
  articles 25, 26, 87, 89 et 173.
- Lettonie : [loi sur les pensions d'État](https://likumi.lv/ta/id/38048-par-valsts-pensijam),
  articles 1, 12 et 26.
- Norvège : [loi sur l'assurance sociale, chapitre 20](https://lovdata.no/lov/1997-02-28-19/§20-5).
- M. C. Boado-Penas, S. Haberman et P. Naka,
  [*Fairness and annuity divisors for notional defined contribution pension
  schemes*](https://doi.org/10.1017/S1474747220000311), Journal of Pension
  Economics and Finance, 2022.
