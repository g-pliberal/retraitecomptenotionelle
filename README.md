# Retraite à comptes notionnels — modèle français rétroactif

**Ce dépôt répond à une question : que verserait la retraite française si elle
avait toujours été calculée en comptes notionnels, c'est-à-dire au franc le
franc des cotisations réellement versées ?**

Un compte notionnel est un compte virtuel — aucun capital n'est placé, la
répartition reste la répartition. Ce qui change, c'est le calcul du droit :

1. **accumulation** — chaque année, la cotisation retraite effectivement versée
   est inscrite au compte ;
2. **revalorisation** — le solde est revalorisé chaque année selon une règle
   collective ;
3. **liquidation** — `pension = capital notionnel ÷ espérance de vie restante`
   à l'âge de départ.

Il n'y a donc ni minimum, ni majoration, ni trimestre gratuit : ce qui n'a pas
été cotisé n'existe pas, et partir tôt coûte deux fois — moins de cotisations
accumulées, et une rente à servir plus longtemps.

Le modèle calcule **six scénarios pour une même carrière**, afin qu'ils soient
comparables :

| | Scénario | Ce qu'il mesure |
|---|---|---|
| **1** | Système actuel | Le droit en vigueur, minima et majorations compris. C'est la référence. Le total affiché est celui de la **répartition seule** : ce qui relève de la capitalisation (RAFP) est servi à part, à l'identique dans les six scénarios. |
| **2** | Notionnel **rétroactif** depuis 1941 | Contrefactuel : toute la carrière recalculée sur les seules cotisations, comme si la règle avait toujours existé. |
| **3** | Notionnel **à compter de 2026** | Réforme prospective : les droits déjà acquis sont figés — au contributif seul, avantages non contributifs retirés — puis convertis en capital, et les règles notionnelles s'appliquent ensuite. Qui a liquidé avant la bascule garde sa pension telle quelle : c'est ce qui distingue ce scénario du **2**. |
| **4** | Le scénario **2**, part patronale comprise | Le même compte rétroactif, la cotisation de l'employeur en plus : celle de la fiche pour le privé, celle réellement versée — jusqu'à <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82,28<!--/--> % du traitement en 2026 — pour le public. |
| **5** | Le scénario **3**, part patronale comprise | Le même compte prospectif, droits acquis conservés, avec la même part patronale en plus. |
| **6** | La **proposition libérale** : le scénario **4**, puis, une fois les caisses de chacun entrées au compte, <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % pour tous en répartition, <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> + <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->5<!--/--> % capitalisés, et une garantie vieillesse | Le même compte rétroactif, cotisation entière aux taux réels jusqu'à la bascule, puis un **taux unique de <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %** — salariale et patronale additionnées, le même pour tous les statuts —, dès 2026 pour qui n'a pas de complémentaire à part, à l'entrée de sa complémentaire au compte pour les autres, en 2030 dans le privé. Par-dessus, six ajouts. Une **cotisation capitalisée de <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> %**, prélevée sur la même assiette **en plus** de la répartition, placée sur des titres sans risque à des maturités qui raccourcissent à l'approche du départ, servie en rente viagère selon la table du modèle, et **transmissible** aux héritiers tant qu'elle n'est pas liquidée : elle est tenue dans un compartiment distinct, jamais confondue avec la pension notionnelle. Puis **<!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->5<!--/--> % de capitalisation volontaire** : <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> + <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> font <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total&systeme=proposition)-->23<!--/--> quand le système actuel prélève <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total)-->28<!--/-->, et le modèle suppose les cinq points rendus remis au même compte, pour que les deux systèmes se comparent **à effort égal**. Et une **garantie vieillesse** qui remplace l'ASPA : <!--chiffre:mesure(parametre?nom=garantie_vieillesse_mensuelle)-->800<!--/--> € par mois par personne, plus <!--chiffre:mesure(parametre?nom=allocation_isolement_mensuelle)-->250<!--/--> € d'allocation d'isolement pour qui vit seul, individualisée (la pension du conjoint ne compte pas) et financée par l'impôt. Et un **âge légal de départ de <!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans** à compter de 2026 : qui serait parti plus tôt sous le droit en vigueur part à cet âge, et travaille jusque-là. Les pensions déjà servies, elles, n'y passent que **par cinquièmes**, et chaque caisse **à sa date**, quand elle n'a plus de réserves. Et un **fonds des mauvaises années** met de côté <!--chiffre:mesure(parametre?nom=taux_fonds_mauvaises_annees)-->1<!--/--> % de chaque pension qui suit la masse salariale, pour la tenir l'année où celle-ci recule. |

Les comptes sont revalorisés, par défaut, sur la croissance de la **masse
salariale** — l'assiette des cotisations, donc le rendement qu'un système en
répartition peut servir sans changer son taux de cotisation. Huit autres règles
sont disponibles, dont le **triple lock inversé** qui a donné son cahier des
charges à ce dépôt : `indexation=triple_lock_inverse`. Le choix pèse lourd,
et le simulateur affiche d'office ce qu'il déplace.

Les scénarios **2 et 3 ne portent au compte que la part salariale** — ce que
l'assuré a supporté lui-même, la même grandeur pour tous les statuts. Les
scénarios **4 et 5 y ajoutent la part patronale**. Pour un non-salarié, qui n'a
pas d'employeur, les quatre se réduisent à deux. Ces quatre scénarios sont
théoriques, et n'ont rien de la proposition : leur texte et leurs sources
publiques sont dans [`docs/comptes_notionnels.md`](docs/comptes_notionnels.md).

Un agent de conduite de la SNCF né en 1955, parti à cinquante ans, avant la
bascule, le montre ; le lien ouvre sa carrière dans le simulateur du site.

<!-- exemple_sncf:debut -->
[Ouvrir cette carrière dans le simulateur du site](https://g-pliberal.github.io/retraitecomptenotionelle/simuler/#naissance=1955&sexe=H&statut=agent_sncf_conduite&debut=20&liquidation=50&unite_revenu=moyen&salaire=1.1&profil=ascendant&montants=brut)

```
Agent de conduite SNCF né en 1955, parti à 50 ans (15 ans avant l'âge de référence)

Scénario                                                          Courants   Constants   Mensuel    Écart
--------------------------------------------------------------------------------------------------------
1. Système actuel                                                  23,133€     32,388€    2,699€     réf.
2. Notionnel rétroactif, part salariale                             2,129€      2,981€      248€   -90.8%
3. Notionnel dès 2026, part salariale                              23,133€     32,388€    2,699€    +0.0%
4. Notionnel rétroactif, salariale + patronale                      7,874€     11,024€      919€   -66.0%
5. Notionnel dès 2026, salariale + patronale                       23,133€     32,388€    2,699€    +0.0%
6. Notionnel rétroactif, taux unique de 18 %, garantie vieillesse      7,874€     11,024€      919€   -66.0%
```
<!-- exemple_sncf:fin -->

> Les scénarios 4 et 5 sont les scénarios 2 et 3, à une différence près et une
> seule : **ce qui alimente le compte**. Même carrière, même indexation, même
> liquidation, mêmes droits acquis figés à la bascule. L'écart entre 2 et 4
> mesure donc exactement une chose — ce que verse l'employeur.
>
> Les scénarios 3 et 5 sont ici identiques au système actuel parce que cet agent
> a liquidé en 2005, avant la bascule : ses droits sont intégralement acquis. Le
> scénario 6 est identique au scénario 4 pour la même raison : aucune de ses
> années n'est cotisée à <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %, et à <!--chiffre:mesure(constante?de=mesures_prose&nom=EXEMPLES.sncf.depart)-->50<!--/--> ans la garantie vieillesse n'est pas
> ouverte.

> **Le scénario 6 est la proposition du Parti libéral français**, et il se lit
> contre le scénario 4 : même compte rétroactif, cotisation salariale et
> patronale confondues, même indexation, même liquidation. Sept choses
> changent. Le taux — <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % pour tous, là où le
> scénario 4 porte les taux réellement en vigueur de chaque régime, et de celui
> de l'État la seule part « retraite » ; ce qui a été cotisé avant sous le
> système actuel reste porté au compte comme au scénario 4,
> et qui a liquidé avant 2026 n'a aucune année à <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %. Pour les années d'après, les
> statuts qui cotisaient plus descendent, ceux qui cotisaient moins remontent.
> Il vaut dès 2026 pour la fonction publique, les agriculteurs et les régimes
> spéciaux ; une complémentaire qui a des réserves garde ses cotisations jusqu'à
> son entrée au compte, et un salarié du privé verse d'ici là <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total&systeme=avant_l_entree)-->25,83<!--/--> %, ce qu'il
> paie aujourd'hui moins la CEG.
> Un plancher — la seule
> ligne des scénarios notionnels qui ne vienne pas d'une cotisation —, servi à
> partir de <!--chiffre:mesure(constante?de=moteur/js/regimes.js&nom=MinimumVieillesse.AGE_OUVERTURE)-->65<!--/--> ans comme l'ASPA, mais **individualisé** : à <!--chiffre:illustration()-->300<!--/--> € et <!--chiffre:illustration()-->1 500<!--/--> €
> dans un couple, l'ASPA ne sert rien, la garantie sert <!--chiffre:mesure(garantie_complement?pension=300)-->500<!--/--> € au premier. La
> page de simulation détaille la garantie étape par étape, et la page Coût
> compte à part ce que l'impôt en finance.
>
> Et un **pilier capitalisé** : <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> % de la même assiette, prélevés en plus des
> <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %, dès que la cotisation y descend : en 2026 pour un fonctionnaire, en 2030
> pour un salarié du privé. Ils ne passent pas par le compte notionnel ; ils
> constituent un capital, placé sur des titres sans risque et logé dans
> l'enveloppe du PER. Le total imposé reste inférieur à celui d'aujourd'hui :
> <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> + <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> = <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total&systeme=proposition)-->23<!--/--> %, contre <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total)-->28<!--/--> % pour un salarié du privé. Le modèle le tient dans
> un compartiment à part, et les six sorties — tableau, page, JSON — affichent
> toujours des lignes nommées plutôt qu'une somme. Ce qui les sépare n'est pas
> un détail de présentation : une pension de répartition s'éteint avec son
> titulaire, un capital se transmet.
>
> **Qui porte ces <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total&systeme=proposition)-->23<!--/--> points, et c'est ce qui décide du salaire net.** La
> proposition les annonce « salariale et patronale additionnées » sans dire qui
> paie quoi, et le partage n'est pas neutre : la CSG est assise sur le brut,
> que le partage déplace, et l'allègement sur les bas salaires n'efface que des
> cotisations patronales. Le choix retenu est de **laisser la part patronale où
> elle est** — <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=employeur)-->16,67<!--/--> points, ce qu'un employeur du privé verse aujourd'hui — et
> de faire porter toute la baisse par la part salariale, qui tombe de <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=salarie)-->11,31<!--/--> à
> **<!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=salarie&systeme=proposition)-->6,33<!--/-->**. C'est le seul partage dont la baisse arrive sur la fiche
> dès que le taux descend, sans supposer qu'un employeur rende son économie, et
> le seul qui rende quelque chose au voisinage du SMIC : +<!--chiffre:mesure(gain_net?exemple=salaire_moyen&en=mensuel)-->206<!--/--> € par mois au
> salaire moyen, +<!--chiffre:mesure(gain_net?exemple=smic&en=mensuel)-->80<!--/--> € au SMIC, à coût du travail inchangé — et davantage le
> premier mois, avant que le brut ne s'ajuste. Le prix à payer est que le
> salaire **brut** ne monte pas, donc ni les droits qui en dépendent, ni le
> crédit au compte notionnel ; le partage inverse le ferait monter,
> mais des années plus tard et amputé du quart par la CSG et les autres
> branches. `part_salariale_taux_unique` le rend réglable, et
> `proposition/scripts/partage_taux_unique.py` chiffre les quatre partages possibles aux
> deux horizons.
>
> Restent **cinq points rendus**, et c'est la question que tout le monde pose
> ensuite : et si on les remettait au même endroit ? Le modèle suppose que oui
> — une **capitalisation volontaire de <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->5<!--/--> %**, sur la même assiette, aux mêmes
> conditions —, et l'effort revient alors à <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total&systeme=proposition)-->23<!--/--> + <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->5<!--/--> points, ce que
> le système actuel prélève déjà (<!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total)-->28<!--/-->). Ce n'est
> pas une prévision de comportement mais une convention de comparaison : sans
> elle, le site opposerait deux systèmes qui ne coûtent pas le même prix.
> Elle est volontaire, donc **elle n'est pas sur la fiche de paie** : le
> salaire net affiché est le net plein, celui que laissent les <!--chiffre:mesure(fiche?exemple=salaire_moyen&quoi=total&systeme=proposition)-->23<!--/--> points
> imposés, et les cinq points rendus sont écrits sous lui comme un placement
> pris sur ce net, **entièrement à la charge de l'assuré** — aucun employeur
> ne cofinance une épargne qu'on décide seul —, avec ce qui lui reste s'il le
> fait. La rente qu'elle sert est nommée à part partout où le total paraît :
> sur le simulateur, ce total est annoncé « retraite **jusqu'à** », et la
> ligne sous lui écrit le plancher qu'on touche sans rien ajouter, pour que
> qui ne la verserait pas n'ait rien à retrancher lui-même.
> `capitalisation_volontaire=False` la retire, et la proposition redevient
> <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> + <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/-->.
>
> Enfin, un **âge légal de départ de <!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans**, à compter de 2026. Qui serait
> parti plus tôt sous le droit en vigueur — à l'âge légal du régime général,
> ou bien plus tôt dans un régime spécial ou une catégorie active — part à cet
> âge sous la proposition, et **travaille jusque-là**, dans la situation de sa
> dernière année. Dans un compte notionnel, ce n'est pas une pension mensuelle
> plus faible, c'est l'inverse : des cotisations en plus et un diviseur plus
> petit la relèvent. Ce qui se perd, ce sont les années de pension d'avant
> l'âge légal, et c'est le solde qui y gagne des deux côtés — moins de
> pensions servies, plus de cotisations encaissées. Qui partait à cet âge ou
> après n'y gagne rien : le compte n'a ni décote ni surcote à relever.
> L'inapte, l'ex-invalide et le fonctionnaire radié pour invalidité, que le
> droit en vigueur pensionne à soixante-deux ans ou dès sa radiation, n'y font
> pas exception : leur compte se liquide à <!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans, comme celui de tous, et
> l'assurance invalidité, hors du système de retraite, les couvre jusque-là.
> Le modèle prolonge leur dernière année comme celle des autres : l'invalidité,
> qui ne cotise pas, ou l'emploi de l'inapte qui travaillait encore. Les
> scénarios 2 à 5 gardent les âges du droit en vigueur, parce qu'ils mesurent
> ce que change le compte à carrière égale ; `age_legal_liberal=None` retire
> la mesure.
>
> Et une **transition**, caisse par caisse. En 2026, la retraite de base devient
> le compte, et l'État cesse de combler les régimes : il cotise comme tout
> employeur. Les pensions de base déjà servies passent par cinquièmes, de 2026 à
> 2030, de ce que le retraité touche en 2026 à ce que son compte lui aurait
> servi ; celles que le compte relève montent de même. Une complémentaire qui a
> des réserves garde ses cotisations et ses pensions jusqu'à ce qu'elles
> s'épuisent ; elle entre alors au compte : on y cotise au taux unique, et ses
> pensions y passent par cinquièmes sur les cinq ans qui suivent. L'Agirc-Arrco
> entre en 2030, ses pensions y sont en 2034 ; les avocats entrent en 2042, les
> contractuels publics en 2055, les indépendants, les libéraux et les navigants
> après 2070. Qui part à la retraite avant l'entrée de sa complémentaire touche sa
> pension de base du compte, et l'autre de sa caisse, à ses règles. Dès que sa
> caisse est entrée au compte, une pension suit la masse salariale ; tant qu'elle
> reste à part, elle garde sa règle d'aujourd'hui, le plus souvent les prix.
>
> Et un **fonds des mauvaises années**, que les retraités paient eux-mêmes. Dès
> 2026, il reçoit <!--chiffre:mesure(parametre?nom=taux_fonds_mauvaises_annees)-->1<!--/--> % de chaque pension que la masse salariale revalorise, celles
> d'aujourd'hui et celles à venir, et il est placé au même taux. L'année où la
> masse salariale recule et ferait baisser les pensions en euros, il comble la
> baisse avec ce qu'il a, et rien d'autre ; quand il est vide, la baisse est
> durable, et elle s'applique. La garantie vieillesse complète la pension qui
> reste après cette retenue : son plancher est entier.

> **Le scénario 2 n'est pas une proposition de réforme**, et l'écart qu'il
> affiche ne mesure pas l'effet des comptes notionnels : il ne porte au compte
> que la part salariale, quand un système notionnel réel serait alimenté par la
> cotisation entière. C'est le scénario 4 qui la porte. La règle d'indexation
> ne creuse pas cet écart, celle du modèle le réduit : voir
> [« Ce qui entre au compte, puis la règle qui le revalorise »](#1-ce-qui-entre-au-compte-puis-la-règle-qui-le-revalorise)
> plus bas. Le modèle permet de séparer ces effets ; c'est même son principal
> résultat.

---

## Ouvrir le simulateur

### 👉 [g-pliberal.github.io/retraitecomptenotionelle](https://g-pliberal.github.io/retraitecomptenotionelle/)

Le site du Parti libéral français le sert aussi, sous
[partiliberalfrancais.fr/retraite/](https://partiliberalfrancais.fr/retraite/) :
la même page, copiée telle quelle. Ce que ce site doit savoir du simulateur —
peu de chose — est dans `proposition/docs/integration-partiliberalfrancais.md`.

Le dossier `neutre/` en porte une seconde édition, sans le parti ni sa proposition : le
système actuel et les deux comptes théoriques, pour qui voudrait reprendre l'outil. Elle
attend son nom et son porteur ; aucun lien n'y mène encore.

Rien à installer, rien à lancer : une adresse à ouvrir. Le modèle et ses données
de référence s'exécutent **dans votre navigateur**. Aucune donnée saisie ne
quitte votre machine, puisqu'il n'y a pas de serveur de calcul. Lire une page transfère son
texte et de quoi l'animer : <!--chiffre:poids_comprime(moteur/style.css + moteur/js/routeur.js + moteur/js/adresses.js + moteur/js/cles.js + moteur/js/edition.js + moteur/js/gabarit.js + moteur/js/format.js + moteur/js/calendrier.js + index.html)-->175<!--/--> Ko compressés
(<!--chiffre:poids(moteur/style.css + moteur/js/routeur.js + moteur/js/adresses.js + moteur/js/cles.js + moteur/js/edition.js + moteur/js/gabarit.js + moteur/js/format.js + moteur/js/calendrier.js + index.html)-->568<!--/--> Ko bruts) pour l'accueil. Le premier calcul y ajoute
le moteur, <!--chiffre:poids_comprime(moteur/js/*.js + moteur/js/droit/*.js - moteur/js/routeur.js - moteur/js/adresses.js - moteur/js/cles.js - moteur/js/edition.js - moteur/js/gabarit.js - moteur/js/format.js - moteur/js/calendrier.js - moteur/js/lecture-pdf.js - moteur/js/releve-lu.js)-->1435<!--/--> Ko compressés, et le paquet
de données, <!--chiffre:poids_comprime(moteur/donnees.json)-->907<!--/--> Ko compressés (<!--chiffre:poids(moteur/donnees.json)-->5 915<!--/--> Ko bruts) ; le tout prend quelques dixièmes
de seconde, et les chargements suivants sont immédiats.

Neuf pages, en deux voix. Celles de l'électeur d'abord : **Programme**,
l'accueil — la proposition du Parti libéral français pour les retraites, ce
qu'elle change terme à terme, et les questions qu'un électeur pose, chacune
repliée sur sa réponse courte et sur ce qui la développe ; **Simuler** (une carrière — en un ou plusieurs
métiers, ou bien **lue sur votre relevé** année par année —, résumée en trois
phrases avant les quatre montants, avec le détail du calcul et la
décomposition de l'écart règle par règle), **Coût** (ce qui rentre, ce qui sort
et ce qui manque — trois chiffres, deux graphiques qui se lisent au survol, et
deux schémas de Sankey qui disent qui paie quoi, aujourd'hui et avec la
proposition ; chaque carte se télécharge en image), **Pourquoi changer** (votre
retraite sera-t-elle payée, et ce que la recherche universitaire en sait),
**Partager** et **Le saviez-vous ?** (douze règles du système actuel, une
carte chacune, avec le texte officiel qui la fonde). Puis, derrière l'étiquette « Pour vérifier » — un bouton, sur
un téléphone —, celles qui prouvent : **Carrières types** (la grille
13 carrières × 7 générations), **Droits non cotisés** et **Méthode et
sources** (comment le calcul se fait, et l'état de fiabilité des séries). Le
cumul versé, qui avait sa page, est un dépliant des résultats ; les anciennes
adresses `#/trajectoire` et `#/donnees` mènent à ce qui les a remplacées.
Chacune est bâtie de la même façon : ce qui répond à la question en
tête de page, et tout ce qui la justifie dans des sections repliées qui se
parcourent comme un sommaire. Le site ne porte aucune mention légale : il est
encarté dans partiliberalfrancais.fr, qui l'édite et l'héberge, et qui porte donc
l'identification de l'éditeur, la politique de données personnelles et la
déclaration d'accessibilité. Ce que le dépôt ne peut pas déléguer — la licence
du code, celle des infographies, l'obligation de citer le producteur d'une
série — se lit sous **Méthode et sources**, section « Licences et
réutilisation ».

Chaque page a son adresse, un dossier du site — `simuler/`, `cout/`,
`methode/`… — ; la simulation vit sous `simuler/`, et son adresse contient tous
ses paramètres, derrière le `#`, que le navigateur ne transmet à aucun serveur :
elle peut être citée ou partagée telle quelle. Les adresses d'avant, la page
derrière le `#` (`#/simuler?…`), mènent aux nouvelles. Chaque résultat est
consultable en JSON au bas de la page.

<details>
<summary>Comment la page fonctionne, et comment on sait qu'elle dit vrai</summary>

Chaque page est écrite toute faite, et ne charge qu'au premier calcul
`moteur/js/`, le moteur qui calcule, en JavaScript et sans aucune bibliothèque,
ce qui dépend de ce que le lecteur saisit — sa carrière, ses droits et sa
pension —, et `moteur/donnees.json`
(<!--chiffre:poids(moteur/donnees.json)-->5 915<!--/--> Ko — les séries, les
tables de mortalité observées de 1899 à 2024, la pyramide des âges de 1962 à
2070, les <!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire?couverture=modelise|partiel)-->90<!--/--> fiches de régime, et ce que le Python a calculé une fois pour toutes
sous les réglages de référence : le coût et les carrières types, que les pages
qui agrègent lisent sans rien recalculer). Le site est servi depuis la racine
du dépôt, telle quelle, et `.nojekyll` demande que les fichiers le soient sans
transformation ; GitHub Pages n'en publie que l'arbre d'un commit que la suite
complète a passé, que `tests.yml` déploie (action 163). Rien
n'est chargé depuis un CDN ou un service tiers, ce qu'un test vérifie : le site
fonctionne derrière un réseau fermé, et survivra à la disparition de n'importe
quel hébergeur.

Le site a d'abord exécuté le Python lui-même, par [Pyodide](https://pyodide.org).
C'était le choix le plus sûr — un seul code — mais il faisait télécharger
13,5 Mo d'interpréteur pour faire tourner 263 Ko de modèle, soit cinquante fois le
poids de ce qu'on voulait exécuter.

Le risque d'un portage, c'est qu'il déplace un chiffre sans que rien n'échoue.
Il est traité de front : **le JavaScript de `moteur/js/` fait foi**, et
`scripts/construire_temoins.py` fige depuis lui
<!--chiffre:entrees(tests/temoins/simulations.json:)-->1076<!--/--> simulations complètes, et depuis le site
<!--chiffre:entrees(tests/temoins/pages.json:)-->88<!--/--> rendus de page, dans `tests/temoins/`.
Le moteur Python, qui garde ses jumeaux jusqu'à leur retrait, refait chaque
simulation et doit la retrouver au bit près (`tests/test_pont.py`) ;
`node --test` rejoue les simulations côté JavaScript et les compare valeur par valeur —
<!--chiffre:portage(valeurs)-->204 002<!--/--> nombres,
dont <!--chiffre:portage(identiques)-->100,0<!--/--> % identiques
au bit près, l'écart relatif maximal étant de <!--chiffre:portage(pire)-->0,0<!--/--> · 10⁻¹⁵ (un *ulp*, la précision d'un flottant, vaut 2 · 10⁻¹⁶). Les
deux moteurs ne diffèrent plus d'un *ulp* : le JavaScript calcule
l'exponentielle, le logarithme et la puissance comme la libm de Linux, dont
le Python tient les siennes (`moteur/js/libm.js`), et non comme chaque
navigateur calcule les siennes. Les pages, elles, ne s'écrivent
qu'une fois, en JavaScript, et sont figées en témoins. Leur formatage à la
française reproduit jusqu'à l'arrondi au pair de Python, pour que le site écrive
les nombres comme la prose qui le cite, faute de quoi un
« <!--chiffre:illustration()-->−12,5<!--/--> % » deviendrait
« <!--chiffre:illustration()-->−13<!--/--> % » sur la page et « <!--chiffre:illustration()-->−12<!--/--> % » dans la prose.

Des cas figés ne prouvent que ce qu'on a pensé à figer. Un second contrôle tire
donc des carrières au hasard — graine fixe, donc reproductible —, les calcule en
Python et les fait recalculer par le site : mêmes chiffres exigés, à 10⁻⁹ près.

`pytest` lance cette comparaison, il n'y a donc qu'une commande à retenir. Le
paquet de données que charge le site est produit depuis `data/` par
`python scripts/construire_donnees.py`, et le test `test_le_paquet_est_a_jour`
échoue s'il a été oublié ; la feuille de style, `moteur/style.css`, est sa
propre source, écrite une fois, comme le texte des pages.

</details>

## Ouvrir le site en local

Le site est un ensemble de fichiers statiques, servis depuis la racine du dépôt.
N'importe quel serveur de fichiers suffit — il n'y a pas de serveur de calcul,
et rien à construire au préalable :

```bash
python -m http.server 8000        # puis http://127.0.0.1:8000
```

## En Python, hors du site

Le site expose le modèle en dix pages. Pour l'interroger autrement — un
calcul par lots, une variante de paramètres, un chiffre à vérifier à la main —
le modèle s'appelle aussi en Python : le coût s'y calcule, et le moteur d'une
carrière y garde un jumeau, tenu au bit près sur celui du site, qui fait foi.
La seule dépendance est PyYAML.

```bash
pip install -e .
```

```python
from retraite_notionnelle import Parametres
from retraite_notionnelle.castypes import calculer_cas_types
from retraite_notionnelle.simulateur import Simulateur

simulateur = Simulateur(Parametres())

# Simuler une carrière : cinq informations suffisent
carriere = simulateur.carriere_simple(
    annee_naissance=1960, sexe="H", affiliation="salarie_prive_non_cadre",
    age_debut=20, age_liquidation=62,
)
print(simulateur.simuler(carriere).tableau())

# Au mois près — la date de liquidation commande les mois cotisés de l'année
# du départ, les trimestres qu'ils valident et le diviseur actuariel. Le jour
# de naissance fixe le départ : le premier du mois qui suit l'anniversaire,
# sauf pour qui est né un 1er ; sans lui, l'assuré est présumé né le 15
simulateur.carriere_simple(
    annee_naissance=1961, mois_naissance=9, jour_naissance=20, sexe="H",
    affiliation="salarie_prive_non_cadre",
    age_debut=20 + 6 / 12, age_liquidation=64 + 7 / 12,
)

# Plusieurs métiers dans une vie : chacun court jusqu'au début du suivant,
# le dernier jusqu'à la liquidation
from retraite_notionnelle.carriere import Metier

print(simulateur.simuler(simulateur.carriere_parcours(
    annee_naissance=1975, sexe="H", age_liquidation=64,
    metiers=[
        Metier("salarie_prive_non_cadre", age_debut=21, niveau_salaire=0.9),
        Metier("contractuel_public", age_debut=34, niveau_salaire=0.8),
        Metier("artisan", age_debut=47, niveau_salaire=1.5),
    ],
)).tableau())

# Le chemin le plus exact : le relevé de carrière, année par année. Rien n'y est
# reconstitué — ni le revenu, en euros de chaque année, ni les trimestres validés.
# C'est ce que le champ « Relevé de carrière » du simulateur reçoit.
from retraite_notionnelle.carriere import LigneRelevee

print(simulateur.simuler(simulateur.carriere_releve(
    annee_naissance=1960, sexe="H", age_liquidation=62,
    releve=[
        LigneRelevee(annee=annee, affiliation="salarie_prive_non_cadre",
                     revenu=20000.0 + 500 * (annee - 1985), trimestres=4)
        for annee in range(1985, 2022)
    ],
)).tableau())

# Le cas général : grille cas type × génération
print(calculer_cas_types(simulateur).tableau())

# Les statuts et les régimes du catalogue
for regime in simulateur.catalogue:
    print(f"{regime.code:<26} {regime.famille:<22} {regime.nom}")
```

Le tableau de bord des données — l'état de fiabilité de chaque série, à lire en
premier — est la page **Données** du site. En Python,
`journal_certification(Parametres().racine_donnees)` produit la même matière.

## En bibliothèque

```python
from retraite_notionnelle import Parametres
from retraite_notionnelle.simulateur import Simulateur

simulateur = Simulateur(Parametres())
carriere = simulateur.carriere_simple(
    annee_naissance=1975, mois_naissance=4, sexe="F",
    affiliation="fonctionnaire_etat",
    age_debut=23, age_liquidation=64 + 7 / 12, part_primes=0.20,
)
print(simulateur.simuler(carriere).tableau())
```

---

## Ce que le modèle fait

| Exigence | Réalisation |
|---|---|
| Comptes notionnels rétroactifs depuis l'origine de la répartition | Origine 1941 (AVTS), paramétrable à 1945 |
| Chaque réforme laisse une trace dans chaque fiche | Un calendrier central des réformes (`data/reference/legislation/reformes.yaml`, <!--chiffre:entrees(data/reference/legislation/reformes.yaml:reformes)-->141<!--/--> entrées de 1945 à 2026) et, par régime, les articles de code ou de décret qui portent ses paramètres (`regimes/pivots.yaml`) ; `scripts/calendrier_regimes.py` lit leurs versions dans l'index LEGI et les confronte aux périodes des fiches, et un test impose que toute réforme touchant un régime soit coupée, absorbée par un drapeau par génération, ou déclarée non appliquée avec sa raison |
| Tous les régimes, actuels **et** disparus | <!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire?couverture=modelise|partiel)-->90<!--/--> régimes calculés : AGIRC, ARRCO, CANCAVA, ORGANIC, RSI, mines, SEITA, chemins de fer secondaires… — et un [inventaire](docs/regimes.md) de **<!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire)-->140<!--/--> lignes** — tous les régimes obligatoires ayant existé depuis 1930, calculés ou non —, ancré sur `R. 711-1`, qui dit ce qui manque à chacun et pourquoi ; un test le tient aligné sur le catalogue, et ses tableaux sont produits par script |
| Départ trop tôt = pension réduite | Âge de référence à **<!--chiffre:mesure(parametre?nom=age_reference_fixe)-->64<!--/--> ans** — l'âge légal du droit en vigueur — à partir de la bascule ; avant elle, un **cliquet** que l'abaissement de 1982 ne fait pas redescendre |
| Régimes à départ précoce traités au même étalon | L'agent de conduite de l'exemple, parti à <!--chiffre:mesure(constante?de=mesures_prose&nom=EXEMPLES.sncf.depart)-->50<!--/--> ans en 2005, compte <!--chiffre:mesure(avance?exemple=sncf)-->15<!--/--> ans d'anticipation ; après la bascule, un départ de l'Opéra à <!--chiffre:illustration()-->40<!--/--> ans se mesure à un âge de référence de <!--chiffre:mesure(parametre?nom=age_reference_fixe)-->64<!--/--> ans |
| Indexation par triple lock inversé, depuis l'origine | `min(inflation, salaire moyen, productivité réelle)`, appliqué aux comptes en constitution, puis à la pension servie, dont le diviseur suppose qu'elle suive le compte ; les pensions en cours à la bascule gardent les prix dans les scénarios 3 et 5, et leur règle dans le 6 jusqu'à ce que leur caisse entre au compte |
| Six résultats comparables | Système actuel / notionnel rétroactif / notionnel prospectif sur la part salariale, puis les deux mêmes comptes notionnels part patronale comprise, puis la proposition libérale — le compte rétroactif à <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % pour tous, avec une garantie vieillesse individualisée financée par l'impôt |
| Cas particulier **et** cas général | Simulation individuelle + grille <!--chiffre:mesure(grille?quoi=cas_types)-->13<!--/--> cas types × <!--chiffre:mesure(grille?quoi=generations_cas_types)-->7<!--/--> générations ; la page Coût en croise <!--chiffre:mesure(grille?quoi=generations)-->29<!--/--> |
| Fusion des régimes au cas le plus défavorable, dans la proposition seule | Âge <!--chiffre:mesure(fusion?champ=age_ouverture)-->65<!--/-->/<!--chiffre:mesure(fusion?champ=age_taux_plein)-->67<!--/-->, <!--chiffre:mesure(fusion?champ=duree_requise_trimestres)-->172<!--/--> trimestres, carrière entière, assiette déplafonnée, zéro avantage |
| Droits acquis respectés à la bascule | Conversion à l'âge de référence par défaut — le seul endroit où l'âge de départ pèse sur les droits d'avant la bascule, donc ce qui empêche de gagner à partir tôt. La référence étant désormais <!--chiffre:mesure(parametre?nom=age_reference_fixe)-->64<!--/--> ans, un départ à cet âge ne perd plus rien et seul un départ plus précoce paie ; l'âge de départ effectif reste offert en variante, et la cascade de calcul est affichée. Une période que personne n'a cotisée ne compte pas dans ces droits ; une pension déjà servie par un régime quand un autre se liquide après la bascule n'y entre pas non plus, et reste servie telle quelle |
| Statuts comparables au même étalon | Les fiches publiques ne portent que la retenue de l'agent ; elle est alignée sur l'effort contributif total du privé, sans quoi on compare un demi-effort à un effort entier |
| Part salariale et part patronale distinguées, pour tous | `part_salariale` dans chaque fiche de salariés — <!--chiffre:valeur(data/reference/regimes/regime_general.yaml:cotisation.du=2023-01-01.part_salariale*100)-->44,66<!--/--> % au régime général depuis 2023, <!--chiffre:valeur(data/reference/regimes/agirc_arrco.yaml:cotisation.du=2024-01-01;assiette=tranche_1.part_salariale*100)-->40<!--/--> % à l'Agirc-Arrco, au centième de point près —, et `sans_employeur` sur les statuts qui cotisent seuls |
| Part employeur du public, quand elle est publiée | <!--chiffre:distinctes(data/reference/legislation/contribution_employeur_public.csv:regime)-->11<!--/--> régimes : taux implicite de l'État 1995-2005, taux appelé par le CAS « Pensions » 2006-2026, CNRACL depuis 1948, SNCF 1992-2018, RATP 2007-2025, IEG 2005-2020, mines depuis 1984, Opéra de Paris et Comédie-Française depuis 1992, FSPOEIE depuis 1983 — portés au compte par les scénarios 4 et 5, celui de l'État pour la seule part que la Cour des comptes rattache à la retraite, et le modèle dit sur combien d'années il a dû s'en passer |
| Capitalisation hors comparaison | Le RAFP est PROVISIONNÉ : sa rente sort d'un placement, non de la cotisation des actifs. Une réforme de la répartition ne l'atteint pas — il est donc retiré des **six** totaux et servi à l'identique, à son propre barème, affiché à côté. Les assurances sociales de 1930 l'étaient aussi jusqu'à la fin de 1940 ; la loi du 14 mars 1941 les met en répartition, et leur part vieillesse entre au compte depuis |
| Le mois, là où le droit le date | Date de liquidation, année d'entrée et année de départ portées au compte au prorata de leurs mois, trimestres bornés aux trimestres civils écoulés, diviseur lu à l'âge exact, circulaire de revalorisation en vigueur à la date, générations que la loi coupe au 1<sup>er</sup> juillet 1951 et au 1<sup>er</sup> septembre 1961. Le pas du moteur reste l'année, parce que les séries le sont — voir [« Le mois, là où le droit le date »](docs/archives/limites.md#le-mois-là-où-le-droit-le-date) |
| Trimestres acquis par le revenu, pas par le temps | <!--chiffre:cellule(data/reference/legislation/validation_trimestres.csv:heures?annee=2014)-->150<!--/--> SMIC horaires depuis 2014, <!--chiffre:cellule(data/reference/legislation/validation_trimestres.csv:heures?annee=1972)-->200<!--/--> avant : un temps très partiel valide moins de quatre trimestres |
| Motif d'interruption lu, pas seulement enregistré | Un chômage indemnisé ouvre des points complémentaires financés par l'UNEDIC ; un chômage non indemnisé n'ouvre rien |
| La carrière peut s'arrêter avant le départ | Une ligne de carrière peut n'être pas un emploi — chômage indemnisé ou non, maladie, accident du travail, maternité, invalidité, élever un enfant, service militaire, inactivité. Sans elle, le calcul supposerait qu'on a travaillé jusqu'au mois du départ |
| Étalon fidèle au droit, minima compris | Le scénario 1 sert le minimum contributif (au taux plein, deux prorata, écrêté), le minimum garanti de la fonction publique, l'ASPA, la majoration pour enfants, les trimestres accordés au titre des enfants — MDA du régime général et des régimes alignés, bonification de la fonction publique —, la surcote parentale de 2023, l'AVPF et la garantie minimale de points de l'Agirc |
| Décote propre à la fonction publique | Article L. 14 : coefficient et âge d'annulation montent en charge de 2006 à 2020, et cet âge est la limite d'âge du grade, non <!--chiffre:maximum(data/reference/legislation/age_annulation_decote.csv:age)-->67<!--/--> ans |
| Catégorie active et militaires, au lieu d'être traités en sédentaires | Cinq statuts classés — catégorie active et super-active de l'État et de la CNRACL, ouvriers de l'État — et deux statuts militaires. Le classement tient à l'EMPLOI, qu'aucune donnée de carrière ne révèle : il se déclare. Le modèle oppose alors l'âge anticipé ou minoré de l'article L. 24 (<!--chiffre:cellule(data/reference/legislation/categorie_active.csv:age_ouverture?classement=active&generation=1960)-->57<!--/--> et <!--chiffre:cellule(data/reference/legislation/categorie_active.csv:age_ouverture?classement=super_active&generation=1965)-->52<!--/--> ans, <!--chiffre:maximum(data/reference/legislation/categorie_active.csv:age_ouverture?classement=active)-->59<!--/--> et <!--chiffre:maximum(data/reference/legislation/categorie_active.csv:age_ouverture?classement=super_active)-->54<!--/--> après 2023, avec leurs deux montées en charge), l'âge d'annulation de décote propre au classement (<!--chiffre:maximum(data/reference/legislation/categorie_active.csv:age_annulation?classement=active)-->62<!--/--> et <!--chiffre:maximum(data/reference/legislation/categorie_active.csv:age_annulation?classement=super_active)-->57<!--/--> ans, non 67), et la condition de durée de services classés (<!--chiffre:maximum(data/reference/legislation/duree_services_actifs.csv:annees_requises?classement=active)-->17<!--/--> et <!--chiffre:maximum(data/reference/legislation/duree_services_actifs.csv:annees_requises?classement=super_active)-->27<!--/--> ans) vérifiée sur la carrière. La pension militaire, elle, ne s'ouvre pas à un âge mais à une durée — <!--chiffre:maximum(data/reference/legislation/duree_services_militaires.csv:annees_requises?categorie=non_officier)-->17<!--/--> ans de services pour un non-officier, <!--chiffre:maximum(data/reference/legislation/duree_services_militaires.csv:annees_requises?categorie=officier)-->27<!--/--> pour un officier —, sans surcote et avec la décote du II de l'article L. 14, dix trimestres au plus |
| Chaque régime liquide sur ses années | Le salaire de référence ne balaie plus toute la carrière : un polypensionné ne liquide pas sa pension civile sur son dernier salaire privé |
| Chaque pension à sa date, et la vie après le départ | Chaque régime sert sa pension quand il l'ouvre, dès la sortie de l'armée pour le militaire, ou plus tard, à la date que l'assuré demande ; la retraite progressive sert sa fraction jusqu'au départ ; pendant une activité exercée après le départ, la pension est servie entière, réduite, suspendue ou non due, mois par mois, selon le droit du mois, et la page dit les droits que cette activité ouvre ou non, jusqu'à la nouvelle pension du cumul intégral. C'est le système actuel : la proposition n'en a encore rien dit |
| Les carrières hors de France | Les périodes passées dans un État que lie à la France un accord — les règlements européens, l'accord avec le Royaume-Uni, une convention bilatérale et les États tiers qu'elle fait compter, un seul accord à la fois —, dans une organisation internationale, ou à l'étranger avant le 1<sup>er</sup> avril 1983, comptent pour le taux et l'ouverture des droits, jamais pour la durée qui proratise ; quand l'accord compare, chaque régime qui porte le minimum contributif sert la plus élevée de la pension nationale et de la pension proratisée, chacune à son minimum, le salaire annuel moyen de la seconde réduit au prorata des régimes étrangers équivalents de 2004 à juin 2022, et l'écrêtement de ce minimum compte les pensions étrangères déclarées, même commencées après le départ ; l'ASPA les compte dans ses ressources, et ne se sert qu'à qui réside en France plus de six mois par an, neuf depuis septembre 2023. Le formulaire les demande dans « Carrière hors de France ». La proposition n'en fait pas exception : son compte ne connaît que les cotisations versées en France, et sa garantie vieillesse que les retraités qui y résident, comme l'ASPA qu'elle remplace |
| Le droit ouvre-t-il ce départ ? | Âge légal du régime ou carrière longue ; sinon le montant est marqué comme un contrefactuel, pas une pension servie |
| Suppression des minima | Ni minimum contributif, ni minimum garanti, ni ASPA : peu cotisé, peu de retraite |
| Suppression des avantages | Ni majorations enfants, ni MDA, ni bonifications, ni réversion, ni trimestres gratuits : ce que personne n'a cotisé n'existe pas. Une cotisation compte quel que soit celui qui la verse : la branche famille pour un parent au foyer, le fonds de solidarité vieillesse pour un chômeur ou un malade ; la proposition garde pourtant les réversions d'un décès d'avant la bascule, jusqu'à leur extinction |
| Tout le monde peut simuler | <!--chiffre:entrees(data/reference/legislation/affiliations.yaml:affiliations)-->93<!--/--> statuts d’affiliation, cinq informations suffisent |
| La cotisation de chaque année, pas une moyenne de période | Le compte notionnel reçoit le taux de l'année — <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=1967&mesure=taux_plafonne)-->8<!--/--> % en 1967, <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=1979&mesure=taux_plafonne)-->13<!--/--> % en 1979, <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=1991&mesure=taux_plafonne)-->16<!--/--> % en 1991 au régime général, sous le plafond —, lu dans `taux_cotisation_annuels.csv` (<!--chiffre:lignes_csv(data/reference/regimes/taux_cotisation_annuels.csv)-->1 254<!--/--> valeurs, lues dans les décrets datés ou, à défaut, dans les barèmes d'OpenFisca-France, pour le régime général, les salariés agricoles, les cultes, Mayotte, Saint-Pierre-et-Miquelon, les artisans, les commerçants et le RSI) et appliqué année par année au chargement des fiches, qui gardent leur moyenne pour les années d'avant 1967 |
| Le marin cotise et liquide sur le forfait de sa catégorie | Les <!--chiffre:distinctes(data/reference/regimes/salaires_forfaitaires.csv:categorie)-->20<!--/--> salaires forfaitaires des marins sont lus au Journal officiel, texte par texte depuis 1948 (`salaires_forfaitaires.csv`, <!--chiffre:lignes_csv(data/reference/regimes/salaires_forfaitaires.csv)-->1 560<!--/--> montants, dont <!--chiffre:lignes_csv(data/reference/regimes/salaires_forfaitaires.csv?fiabilite=certifiee)-->1 499<!--/--> certifiés), sauf les années dont le texte n'est pas encore lu, estimées de la grille lue la plus proche ; le moteur range le marin dans la catégorie la plus proche de son revenu — convention nommée — et cotise comme il liquide sur ce forfait, dans les deux moteurs |
| Avant 1967, la part vieillesse des assurances sociales, datée | Les taux de 1945 à 1966 viennent du tableau du COR d'après la Cnav, et la part vieillesse est la convention nommée de 8,5/21 — celle de l'ordonnance de 1967 —, au niveau estimé : le compte reçoit <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=1945&mesure=taux_plafonne)-->5<!--/--> % en 1945, <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=1947&mesure=taux_plafonne)-->6<!--/--> % en 1947, <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=1966&mesure=taux_plafonne)-->8<!--/--> % en 1966 ; la retenue des fonctionnaires est à <!--chiffre:valeur(data/reference/regimes/fonction_publique_etat.yaml:cotisation.du=1989-01-01.taux_cotisation_retraite*100)-->8,9<!--/--> % dès 1989 (loi n° 89-18, art. 23), les points CARMF d'avant 1991 valent <!--chiffre:cellule(data/reference/regimes/conversions_points.csv:coefficient?regime=carmf_complementaire)-->1,33<!--/--> point d'après |
| Un statut ne se déclare qu'aux dates où son régime recrutait | Le menu date chaque statut — « Mineur (recrutés avant septembre 2010) » — et grise ceux que l'entrée saisie ferme ; le calcul refuse un jeune d'aujourd'hui qui se déclarerait mineur, et nomme le statut de droit commun qui porte le même calcul. La fermeture se lit au mois, sur la date d'entrée dans le métier : la loi ferme la RATP « aux recrutés à compter du 1<sup>er</sup> septembre 2023 », et l'article 1<sup>er</sup> de la loi n° 2023-270 ne ferme que cinq régimes — RATP, IEG, clercs de notaires, Banque de France, CESE —, non l'Opéra ni la Comédie-Française, que le dépôt croyait fermés. Le port de Strasbourg, qu'elle ne nomme pas, avait fermé le sien de lui-même en 2015 |
| Un revenu se saisit comme un revenu | « Revenu brut mensuel : <!--chiffre:illustration()-->2 900<!--/--> € », en euros d'aujourd'hui — plus un multiple du salaire moyen que personne ne connaît, resté à un lien de là pour qui raisonne en relatif, montants convertis au passage. Le champ dit **brut** et donne l'échelle chiffrée (SMIC, salaire moyen) ; le modèle, lui, ne connaît toujours que le multiple, et l'euro n'entre qu'à un seul endroit |
| Une carrière, plusieurs métiers | On faisait autrefois le même métier toute sa vie, c'est devenu l'exception : la carrière se décrit comme une suite de métiers, chacun avec son statut et son niveau de revenu, et chaque changement fait passer d'un régime à un autre. L'année du changement se partage au mois : chacun y garde son revenu, ses trimestres et son régime |
| Utilisable sans rien installer | Le modèle s'exécute dans le navigateur, sur une simple adresse |
| Étalon confronté à une seconde implémentation | Les cinq familles de régimes qu'expose **OpenFisca-France-Pension** — régime général, pension civile (État et CNRACL), Arrco d'avant 2019, Agirc des cadres, Ircantec — sont rejouées sur <!--chiffre:mesure(profils_oracle)-->146<!--/--> profils par ce modèle écrit par d'autres à partir des mêmes textes ; les régimes alignés (MSA des salariés agricoles, artisans, commerçants), qu'il ne modélise pas, se confrontent à l'oracle du régime général, puisque la loi les calcule comme lui. Durée, décote, taux, proratisation, points, prix d'achat et valeur du point concordent, et chaque confrontation a fait trouver des erreurs des deux côtés — chez nous, le barème de décote de la fonction publique lu à l'année de liquidation au lieu de l'année d'ouverture du droit, la montée en charge 2004-2008 de sa durée de services, l'assiette de la tranche B de l'Ircantec et son coefficient d'anticipation |
| Salaires revalorisés par la circulaire, pas par une règle | Les coefficients qui revalorisent les salaires portés au compte sont LUS dans les circulaires de la Cnav — dix colonnes publiées, perceptions depuis 1930 : la règle « les salaires jusqu'en 1986, les prix depuis » les sur-revaluait, et le salaire de référence retient les N *meilleures* années — changer les coefficients change lesquelles |
| Deux durées là où le droit en a deux | La durée requise pour le taux plein (L. 161-17-3) et la durée maximale prise en compte par la proratisation (R. 351-6), que le modèle confondait |
| Points convertis à leur vraie unité | Les coefficients des fusions sont LUS dans les accords — un point Arrco vaut un point Agirc-Arrco, un point Agirc en vaut <!--chiffre:cellule(data/reference/regimes/conversions_points.csv:coefficient?regime=agirc)-->0,347791548<!--/-->, le rapport de leurs valeurs de service au 31 décembre 2018 —, et l'unification Arrco de 1999 est traitée comme le changement d'unité qu'elle est |
| Portage vérifié, pas cru sur parole | Le site rejoue <!--chiffre:entrees(tests/temoins/simulations.json:)-->1076<!--/--> simulations témoins figées depuis son moteur, que le modèle Python refait au bit près — chaque statut d’affiliation à six générations, née en 1925, 1935, 1945, 1955, 1965 et 1975, pour que les règles anciennes de chaque régime soient visitées autant que les récentes, et une fois né un 20 septembre, pour que chacun lise la naissance au jour ; un test oblige ce balayage à couvrir tous les statuts et toutes ces générations |

---

## Six résultats à connaître avant de lire les chiffres

### 1. Ce qui entre au compte, puis la règle qui le revalorise

Deux choses font l'écart entre un compte notionnel et le système actuel, et la
première pèse le plus. Pour un salarié moyen du privé né en 1975, au travail de
vingt et un à soixante-quatre ans :

| Ce qui entre au compte | Règle | Écart au système actuel |
|---|---|---|
| La part salariale (scénario 2) | masse salariale, le défaut | <!--chiffre:mesure(ecart?scenario=2&generation=1975&debut=21&depart=64)-->-71,7<!--/--> % |
| Les deux parts (scénario 4) | masse salariale, le défaut | **<!--chiffre:mesure(ecart?scenario=4&generation=1975&debut=21&depart=64)-->-30,0<!--/--> %** |
| Les deux parts | revalorisation réellement pratiquée | <!--chiffre:mesure(ecart?scenario=4&indexation=revalorisation_portee_au_compte&generation=1975&debut=21&depart=64)-->-44,8<!--/--> % |
| Les deux parts | triple lock inversé, la plus sévère | <!--chiffre:mesure(ecart?scenario=4&indexation=triple_lock_inverse&generation=1975&debut=21&depart=64)-->-55,4<!--/--> % |

La règle par défaut réduit donc l'écart, elle ne le creuse pas : elle rend plus
que la revalorisation que les arrêtés ont appliquée aux salaires. Ce qui reste
est ce que le système actuel sert au-delà des cotisations.

Le modèle revalorise **par défaut les comptes sur la croissance de la masse
salariale** — le taux d'équilibre de la répartition, celui que la théorie des
comptes notionnels désigne (voir §1 ter). Ce n'est pas la règle qui a motivé ce
dépôt : celle-là, le **triple lock inversé**, est à un paramètre de distance
(`indexation=triple_lock_inverse`). Un défaut doit être ce qu'on retient faute
d'instruction contraire, pas ce qu'on cherche à démontrer — et c'est bien la
règle demandée qui produit les écarts les plus spectaculaires.

Le triple lock inversé, pris à la lettre, compare deux taux **nominaux**
(inflation, salaire moyen) à un taux **réel** (productivité). Dès que l'inflation
dépasse la productivité — deux années sur trois de 1945 à 1985 — c'est la
productivité qui l'emporte.

<!-- indexation:debut -->
| Règle | Comptes 1941-2025 | Prix | Pouvoir d'achat conservé |
|---|---|---|---|
| Triple lock inversé, littéral | ×4,9 | ×322,2 | **1,5 %** |
| Moyenne des trois taux | ×175,7 | ×322,2 | 54,5 % |
| Triple lock inversé, tout en nominal | ×223,3 | ×322,2 | 69,3 % |
| Indexation sur les prix | ×322,2 | ×322,2 | 100,0 % |
| Médiane des trois taux | ×397,6 | ×322,2 | 123,4 % |
| Revalorisation réellement pratiquée | ×1 538,2 | ×322,2 | 477,4 % |
| Masse salariale (règle d'équilibre) | ×3 685,1 | ×322,2 | 1 143,7 % |
| PIB nominal | ×3 442,3 | ×322,2 | 1 068,3 % |
| PIB nominal lissé sur 5 ans (Italie) | ×4 152,7 | ×322,2 | 1 288,8 % |
<!-- indexation:fin -->

Sous le triple lock inversé, un euro cotisé en 1940 ne conserve donc, en 2025, que <!--chiffre:mesure(conserve?regle=triple_lock_inverse)-->1,5<!--/--> % de sa valeur réelle. Sur une
pension, l'effet est bien plus petit, parce que les cotisations d'une carrière
se concentrent sur ses dernières années : à part salariale seule, le salarié
moyen du premier tableau passe de <!--chiffre:mesure(ecart?scenario=2&indexation=revalorisation_portee_au_compte&generation=1975&debut=21&depart=64)-->-77,7<!--/--> % sous la revalorisation
réellement pratiquée à <!--chiffre:mesure(ecart?scenario=2&indexation=triple_lock_inverse&generation=1975&debut=21&depart=64)-->-81,9<!--/--> % sous cette règle.

C'est la règle telle qu'énoncée, appliquée sans correctif. Pour mesurer ce
qu'elle ajoute : `indexation=triple_lock_inverse_nominal` (règle homogène,
toujours austère) ou `indexation=revalorisation_portee_au_compte` (la
revalorisation du système actuel). Chaque simulation web affiche cette
décomposition d'office.

La revalorisation réellement pratiquée est la seule ligne du tableau qui ne soit
pas une hypothèse : c'est le coefficient que les arrêtés annuels ont appliqué
aux salaires portés au compte, celui dont le scénario 1 se sert pour son salaire
de référence. Il vaut ×<!--chiffre:mesure(cumul_indexation?regle=revalorisation_portee_au_compte&de=1940&a=2025)-->1 538<!--/-->, près de cinq fois les prix, parce que le régime
général a revalorisé sur les **salaires** jusqu'en 1986 et sur les prix
seulement depuis 1987. Ce README, la documentation et le site ont longtemps
désigné `indexation=prix` comme la règle qui neutralise l'indexation :
c'était faux d'un facteur cinq, et cela imputait aux comptes notionnels un
écart qui venait encore du choix de la revalorisation.

Ce que la correction déplace est plus modeste que ce facteur cinq ne le
suggère, et il faut le dire aussi : les cotisations d'une carrière se
concentrent sur ses dernières années — en euros courants, une année de fin de
carrière pèse plusieurs fois une année de début —, et c'est là que les deux
règles coïncident. Sur le scénario rétroactif, pour un salarié du privé non
cadre entré à <!--chiffre:mesure(constante?de=construire_tableaux_md&nom=AGE_DEBUT_GENERATIONS)-->20<!--/--> ans et parti à <!--chiffre:mesure(constante?de=construire_tableaux_md&nom=AGE_LIQUIDATION_GENERATIONS)-->62<!--/--> :

<!-- generations:debut -->
| Génération | Carrière | Ligne de référence « Prix » | Ligne corrigée | Écart |
|---|---|---|---|---|
| 1920 | 1940-1982 | -90,6 % | -85,2 % | **+5,4 pt** |
| 1930 | 1950-1992 | -89,3 % | -87,6 % | +1,7 pt |
| 1945 | 1965-2007 | -84,8 % | -84,8 % | 0,0 pt |
| 1958 | 1978-2020 | -80,5 % | -81,0 % | **-0,5 pt** |
| 1990 | 2010-2052 | -76,8 % | -76,8 % | -0,1 pt |
<!-- generations:fin -->

L'écart change même de signe pour les carrières entièrement postérieures à
1987 : depuis 1990 les arrêtés ont revalorisé un peu moins vite que les prix
(×<!--chiffre:mesure(cumul_indexation?regle=revalorisation_portee_au_compte&de=1990&a=2025)-->1,69<!--/--> contre ×<!--chiffre:mesure(cumul_indexation?regle=prix&de=1990&a=2025)-->1,79<!--/-->), l'indexation légale étant assise sur l'inflation de
l'année précédente. L'erreur portait donc sur l'indice cumulé et sur ce qu'on
en disait, pas sur l'ordre de grandeur des résultats — mais une ligne de
référence fausse reste une ligne de référence fausse.

### 1 bis. Le minimum n'est pas la seule statistique : médiane et moyenne

Le minimum de trois séries est une règle sévère par construction. Deux variantes
gardent **exactement les mêmes trois termes** et ne changent que ce qu'on en
retient — `indexation=mediane_trois_taux` et `indexation=moyenne_trois_taux`.
Elles isolent donc le coût du choix du minimum, à termes inchangés. Le résultat
n'est pas celui qu'on attend :

- la **médiane** est le plus souvent l'inflation (43 années sur 85) ou le
  salaire moyen (20) : deux taux **nominaux**. Elle suit donc les prix et les
  dépasse même légèrement — ×<!--chiffre:mesure(cumul_indexation?regle=mediane_trois_taux&de=1940&a=2025)-->397,6<!--/--> contre ×<!--chiffre:mesure(cumul_indexation?regle=prix&de=1940&a=2025)-->322,2<!--/--> — parce que le salaire moyen
  l'emporte quand la productivité est forte. Sur les 85 années, elle ne passe
  sous l'inflation que 18 fois, contre 61 pour le minimum. **Ce n'est plus une
  règle d'austérité** ; c'est, en pratique, une indexation prix-salaires ;
- la **moyenne** est plus sévère que la médiane, et même que les prix — ×<!--chiffre:mesure(cumul_indexation?regle=moyenne_trois_taux&de=1940&a=2025)-->175,7<!--/-->,
  soit <!--chiffre:mesure(conserve?regle=moyenne_trois_taux)-->54,5<!--/--> % du pouvoir d'achat. La raison n'est pas la statistique mais le
  mélange : la moyenne incorpore **un tiers de productivité réelle chaque
  année**, y compris pendant les années à dix ou vingt points d'inflation, là où
  le minimum et la médiane ne retiennent le terme réel que les années où il
  gagne. Le taux obtenu n'est en outre celui d'aucun agrégat observé.

Autrement dit : si l'objectif est d'adoucir la règle sans la vider, la médiane
le fait ; la moyenne, elle, est un objet composite dont la sévérité vient d'un
artefact de construction plutôt que d'un choix assumé. Les deux sont disponibles
dans le formulaire, et le tableau « D'où vient l'écart » de chaque simulation
les affiche côte à côte.

### 1 ter. La règle que la théorie désigne : la masse salariale

Les six règles précédentes sont des choix. Il en existe une septième qui n'en
est pas un : en répartition, le rendement qu'un système peut servir sans changer
son taux de cotisation est **la croissance de son assiette** — la masse
salariale, soit le salaire moyen multiplié par l'emploi salarié (Samuelson 1958,
Aaron 1966). C'est le taux d'indexation des comptes notionnels polonais et
lettons ; la Suède et l'Italie s'en approchent, par le revenu moyen et par le
PIB nominal lissé sur cinq ans ; et c'est le seul candidat qui découle d'un
argument plutôt que d'une intention.

`indexation=masse_salariale` la sert, depuis les salaires et traitements bruts
des comptes nationaux (D11, INSEE, idbank 011785411, certifiés depuis 1950).
Sur 1941-2025 elle vaut **×<!--chiffre:mesure(cumul_indexation?regle=masse_salariale&de=1940&a=2025)-->3 685<!--/-->, soit <!--chiffre:mesure(fois_prix?regle=masse_salariale)-->11,4<!--/--> fois les prix** : l'emploi salarié a
doublé depuis 1950, et cette croissance-là s'ajoute chaque année à celle des
salaires. Avec le PIB nominal, lissé ou non, c'est l'une des trois règles les
plus généreuses du tableau — une règle d'équilibre, pas une règle d'austérité.

Deux choses à savoir avant de s'en servir :

- **c'est un taux : il vaut pour chaque euro de cotisation**, que le compte n'en
  reçoive que la part salariale (scénarios 2 et 3) ou les deux parts (4 et 5).
  D'un cas à l'autre, seul change ce qui entre au compte : pour le salarié du
  privé du tableau précédent, l'écart au système actuel passe de <!--chiffre:mesure(ecart?scenario=2&generation=1930)-->-84<!--/--> % à <!--chiffre:mesure(ecart?scenario=4&generation=1930)-->-57<!--/--> % pour la
  génération 1930, de <!--chiffre:mesure(ecart?scenario=2&generation=1945)-->-78<!--/--> % à <!--chiffre:mesure(ecart?scenario=4&generation=1945)-->-43<!--/--> % pour 1945 ;
- **1930-1949 est estimé**, faute de comptes nationaux : ces vingt années
  supposent l'emploi salarié constant et reprennent la variation du salaire
  moyen. La fiabilité `estimee` le dit et se propage jusqu'au résultat.

Pour les curieux, une neuvième règle : **`indexation=pib_nominal`**,
l'assiette la plus large — elle capte ce que la masse salariale perd quand la
valeur ajoutée se déplace vers les revenus non salariaux.

### 1 quater. Le lissage pluriannuel, qui n'est pas une règle

Le lissage applique une moyenne glissante de N années au taux que la règle
produit — **n'importe laquelle des neuf**, et N est libre, de 1 à <!--chiffre:mesure(constante?de=moteur/js/saisie.js&nom=LISSAGE_MAXIMUM)-->30<!--/--> ans. Ce
n'est donc pas une dixième règle
mais un réglage orthogonal, et il répond à une question que le choix de la règle
ne pose pas : la **loterie de cohorte**.

Sur le PIB nominal brut, une cotisation de 1980 vaut ×<!--chiffre:mesure(cumul_indexation?regle=pib_nominal&de=1980&a=2019)-->5,44<!--/--> à une liquidation de
2019 et **×<!--chiffre:mesure(cumul_indexation?regle=pib_nominal&de=1980&a=2020)-->5,18<!--/--> en 2020** : attendre un an fait *perdre*, parce que l'année
traversée s'est mal passée. Rien dans la carrière ne le justifie — c'est le
calendrier qui tranche. Avec `lissage=5`, le recul disparaît (×<!--chiffre:mesure(cumul_indexation?regle=pib_nominal&lissage=5&de=1980&a=2019)-->6,64<!--/--> puis
×<!--chiffre:mesure(cumul_indexation?regle=pib_nominal&lissage=5&de=1980&a=2020)-->6,71<!--/-->) : le trou de 2020 est absorbé par les quatre années qui l'entourent. Sur
1950-2025, le PIB nominal brut compte deux années où liquider plus tard rapporte
moins ; lissé sur trois ou cinq ans, aucune.

C'est le mécanisme des comptes notionnels italiens —
`indexation=pib_nominal&lissage=5` **approche** la règle italienne, dont le
modèle ne reprend que le taux, pas le reste du système (les cinq années qui
précèdent l'année revalorisée, au lieu de l'année et des quatre précédentes ;
le plancher, qui interdit un coefficient sous un sauf à le rattraper ; les
coefficients de transformation). Mais rien n'oblige à le
réserver au PIB : le lissage s'applique aussi bien au triple lock inversé qu'à
la masse salariale.

Une réserve de lecture, valable pour toutes les lignes lissées du tableau
ci-dessus : sur quatre-vingts ans, une moyenne glissante **n'est pas neutre**.
Elle revient à mesurer la croissance depuis une base reculée d'environ la moitié
de la fenêtre, ce qui gonfle le cumul d'une vingtaine de pour cent à cinq ans —
sans qu'aucune série ait changé. Sur une carrière, l'écart entre lissé et non
lissé reste d'un à deux points (règle par défaut, génération 1930 : <!--chiffre:mesure(ecart?scenario=2&generation=1930)-->-83,8<!--/--> % sans
lissage, <!--chiffre:mesure(ecart?scenario=2&generation=1930&lissage=3)-->-82,7<!--/--> % à trois ans, <!--chiffre:mesure(ecart?scenario=2&generation=1930&lissage=5)-->-81,8<!--/--> % à cinq).

Et un résultat qui recadre tout le reste : même sous la règle par défaut, la masse
salariale, le scénario rétroactif reste loin sous le système actuel — de <!--chiffre:mesure(ecart?scenario=2&generation=1990)-->-73<!--/--> % (génération 1990) à <!--chiffre:mesure(ecart?scenario=2&generation=1930)-->-84<!--/--> % (1930) au
scénario 2, de <!--chiffre:mesure(ecart?scenario=4&generation=1990)-->-34<!--/--> % à <!--chiffre:mesure(ecart?scenario=4&generation=1930)-->-57<!--/--> % avec la cotisation entière au scénario 4. L'indexation
n'explique pas cet écart, qu'elle réduit : il tient d'abord à la part patronale
que le scénario 2 laisse de côté, puis à ce que le système actuel sert au-delà
des cotisations, même revalorisées comme la masse salariale.

### 2. Le régime unique n'appartient qu'à la proposition

Les scénarios 2 à 5 disent ce que rend ce que chacun verse : après la bascule,
chaque régime y garde ses taux et son assiette. Seule la proposition les réunit,
à <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % du revenu entier. Pour les professions libérales et les
indépendants, qui cotisent aujourd'hui moins au-dessus du plafond, la pension
suit ce nouveau prélèvement : un effort contributif différent, pas un avantage
accordé.

### 3. La part patronale pèse plus lourd que la part salariale

Une cotisation retraite a deux parts, et le modèle sait maintenant les
distinguer **symétriquement**, public et privé. C'est ce qui sépare les
scénarios 2 et 3 des scénarios 4 et 5, et rien d'autre.

Cela n'a pas toujours été possible. Les fiches de régime ne portaient pas la
même grandeur selon le secteur : le total salarié + employeur pour le privé, la
seule retenue de l'agent pour la fonction publique. Le modèle refermait cet
écart de périmètre par une convention — prêter au public la part employeur du
privé — qui rendait les statuts comparables au prix d'un chiffre inventé. Deux
séries l'en dispensent :

- **`part_salariale`** dans les fiches : la fraction du taux que l'assuré
  supporte. <!--chiffre:valeur(data/reference/regimes/regime_general.yaml:cotisation.du=2023-01-01.part_salariale*100)-->44,66<!--/--> % au régime général depuis 2023, <!--chiffre:valeur(data/reference/regimes/agirc_arrco.yaml:cotisation.du=2024-01-01;assiette=tranche_1.part_salariale*100)-->40<!--/--> % à l'Agirc-Arrco par la
  règle 40-60 de l'ANI du 17 novembre 2017, au centième de point près, <!--chiffre:illustration()-->100<!--/--> % pour un non-salarié qui paie tout.
- **La contribution employeur du public**, que le dépôt soutenait introuvable
  avant 2006. C'était vrai de l'État, et faux du reste : la CNRACL est une
  caisse depuis 1947 et publie son taux depuis 1948 ; l'État a un taux
  *implicite* reconstitué par le PLF 2011 depuis 1995 ; depuis 2006 le taux est
  appelé par décret — <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2006&regime=fonction_publique_etat)-->49,90<!--/--> %, puis <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2013&regime=fonction_publique_etat)-->74,28<!--/--> % de 2013 à 2024, <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2025&regime=fonction_publique_etat)-->78,28<!--/--> % en 2025 et
  **<!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82,28<!--/--> % en 2026** ; la SNCF publie ses composantes T1 et T2 de 2007 à 2018,
  et son taux d'avant est dans le décret qui fixe les cotisations des régimes
  spéciaux — <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=1992&regime=sncf)-->28,44<!--/--> % de 1992 à 2006. **Cinq régimes s'y sont ajoutés**, tous lus
  au *Journal officiel* : la RATP (<!--chiffre:minimum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=ratp)-->2007<!--/-->-<!--chiffre:maximum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=ratp)-->2025<!--/-->) et les IEG (<!--chiffre:minimum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=ieg)-->2005<!--/-->-<!--chiffre:maximum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=ieg)-->2020<!--/-->), dont
  l'employeur verse depuis l'adossement ce que les mêmes salariés coûteraient
  au régime général et à l'Agirc-Arrco, arrêté par arrêté ; les mines, <!--chiffre:maximum(data/reference/legislation/contribution_employeur_public.csv:taux*100?regime=mines)-->7,75<!--/--> % à
  la charge de l'exploitant sans bouger depuis <!--chiffre:minimum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=mines)-->1984<!--/--> ; l'Opéra de Paris et la
  Comédie-Française, <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=1992&regime=opera_de_paris)-->8,80<!--/--> % en 1992 et <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=opera_de_paris)-->9,56<!--/--> % en 2026.

Une fonctionnaire d'État née en 1975, entrée à vingt-deux ans avec vingt pour
cent de primes et partie à soixante-quatre, le montre ; le lien ouvre sa
carrière dans le simulateur du site, qui détaille aussi la pension du système
actuel, régime par régime.

<!-- exemple_fonctionnaire:debut -->
[Ouvrir cette carrière dans le simulateur du site](https://g-pliberal.github.io/retraitecomptenotionelle/simuler/#naissance=1975&sexe=F&statut=fonctionnaire_etat&debut=22&liquidation=64&unite_revenu=moyen&salaire=1&profil=ascendant&primes=0.2&montants=brut)

```
Fonctionnaire d'État née en 1975, 20 % de primes, partie à 64 ans

Scénario                                                          Courants   Constants   Mensuel    Écart
--------------------------------------------------------------------------------------------------------
1. Système actuel                                                  37,117€     29,623€    2,469€     réf.
2. Notionnel rétroactif, part salariale                             8,444€      6,739€      562€   -77.2%
3. Notionnel dès 2026, part salariale                              28,075€     22,406€    1,867€   -24.4%
4. Notionnel rétroactif, salariale + patronale                     42,671€     34,056€    2,838€   +15.0%
5. Notionnel dès 2026, salariale + patronale                       40,624€     32,422€    2,702€    +9.4%
6. Notionnel rétroactif, taux unique de 18 %, garantie vieillesse     35,357€     27,733€    2,311€    -6.4%
--------------------------------------------------------------------------------------------------------
   hors répartition (RAFP), servi à part, identique aux 6           1,335€      1,066€       89€
--------------------------------------------------------------------------------------------------------
   + rente capitalisée obligatoire, scénario 6                      1,874€      1,470€      122€
   + rente capitalisée volontaire, les 5 points rendus              1,874€      1,470€      122€
   = total servi par le scénario 6                                 39,105€     30,672€    2,556€    +3.5%

Qui verse la cotisation, en euros courants cumulés :
  part salariale           132,260 €   scénarios 2 et 3
  part patronale           540,310 €   soit 80% du total
  total                    672,569 €   scénarios 4 et 5
  contribution employeur publique trouvée sur 43 année(s)
```
<!-- exemple_fonctionnaire:fin -->

Le scénario 6 est ici nettement sous le scénario 4 sur sa ligne de répartition,
et c'est le taux, pas la garantie : jusqu'en 2025 son compte est celui du 4, et
sur les années 2026-2039 il reçoit <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % de la rémunération, quand celui du 4
reçoit, avec la retenue de l'agent, les <!--chiffre:mesure(retraite_seule?annee=2026)-->46,4<!--/--> % du traitement que pèse la part
« retraite » dans les <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82,28<!--/--> % que l'État verse. La proposition la fait partir à
<!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans et non à <!--chiffre:mesure(constante?de=mesures_prose&nom=EXEMPLES.fonctionnaire.depart)-->64<!--/--> : une année de cotisation en plus et un diviseur plus petit
n'en rattrapent qu'une partie. Le montant du scénario 6 est celui de son premier
mois, en janvier 2040, ramené en euros constants. La pension contributive dépasse
de toute façon le plancher.
Les quatorze années cotisées au pilier capitalisé
ajoutent <!--chiffre:mesure(pension?exemple=fonctionnaire&scenario=6&part=obligatoire)-->1 874<!--/--> € par an au titre des <!--chiffre:illustration()-->5<!--/--> % obligatoires, et <!--chiffre:mesure(pension?exemple=fonctionnaire&scenario=6&part=volontaire)-->1 874<!--/--> € de plus si
elle verse les <!--chiffre:illustration()-->5<!--/--> % rendus : le total du scénario 6 passe ainsi au-dessus du
système actuel, sans rejoindre le scénario 4. Les trois lignes ne promettent pas
la même chose — la pension de répartition s'éteint avec sa titulaire, le capital
des deux autres se serait transmis, et la dernière, elle, n'est due que si elle
décide de la verser.

L'employeur apporte ici <!--chiffre:mesure(part_employeur?exemple=fonctionnaire)-->80<!--/--> % de ce que le compte reçoit, et c'est moins que ce
qu'il verse. Le taux de l'État est un taux d'**équilibre** : <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82,28<!--/--> % ne
signifie pas qu'un fonctionnaire acquiert <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82<!--/--> % de son traitement en droits
nouveaux, mais qu'il faut aujourd'hui cette contribution pour payer les
pensions d'aujourd'hui — démographie et engagements hérités compris. La Cour
des comptes n'en rattache à la retraite de l'agent lui-même que <!--chiffre:cellule(data/reference/legislation/contribution_etat_retraite_seule.csv:taux*100?population=civils&poste=retraite_stricto_sensu)-->44,1<!--/--> % en
2025, et le compte ne reçoit que cette part (`contribution_etat=retraite_seule`,
le défaut). S'il recevait le taux entier (`contribution_etat=entiere`), l'écart
de cette fonctionnaire au système actuel serait de <!--chiffre:mesure(ecart?exemple=fonctionnaire&scenario=4&contribution_etat=entiere)-->+86,4<!--/--> % dans le
scénario 4, et non de <!--chiffre:mesure(ecart?exemple=fonctionnaire&scenario=4)-->+15,0<!--/--> %. Même réduite à
cette part, la contribution de l'État rapporte ici, dans un compte, plus que le
régime ne sert. `docs/limites.md` dit le reste, sous « La part patronale du
public, et ce qu'on n'en sait pas ».

Quatre limites à connaître. Pour le public, la série couvre <!--chiffre:distinctes(data/reference/legislation/contribution_employeur_public.csv:regime)-->11<!--/--> régimes :
six autres — marins, CRPCEN, Banque de France, port de Strasbourg, SEITA,
chemins de fer secondaires —, et le FSPOEIE avant 1983, voient leur part
patronale **estimée** par l'effort d'un salarié du privé, et le modèle affiche
sur combien d'années.
Aucun d'eux n'est couvert sur toute sa durée : l'État commence en <!--chiffre:minimum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=fonction_publique_etat)-->1995<!--/-->, la
RATP en <!--chiffre:minimum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=ratp)-->2007<!--/-->, les mines en <!--chiffre:minimum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=mines)-->1984<!--/-->, et les IEG s'arrêtent en <!--chiffre:maximum(data/reference/legislation/contribution_employeur_public.csv:annee?regime=ieg)-->2020<!--/-->, où le texte
cesse de chiffrer. Ces taux sont ceux de l'**employeur**, non ceux de
l'équilibre — la contribution que l'État verse par ailleurs à la RATP, aux
mines et à l'Opéra n'y est pas —, à la seule exception de la ligne de l'État,
dont le taux est précisément un taux d'équilibre. Enfin, après la bascule,
chaque employeur garde aux scénarios 4 et 5 son dernier taux connu ; seule la
proposition les remplace tous par le taux unique.

Un quatrième réglage conserve l'ancienne convention, comme contrefactuel :
`part_cotisation=totale_alignee` prête au public la part employeur du privé,
et fait retrouver à un fonctionnaire et à un salarié de même rémunération
exactement la même pension. Un cinquième ne touche que l'État, le seul
employeur dont le taux est un taux d'équilibre : `contribution_etat=entiere`
porte au compte d'un de ses agents ce taux entier, et non la seule part que la
Cour des comptes rattache à sa retraite, qui est le défaut.

---

### 4. Ce que la retraite a coûté depuis 1959

La page **Coût** répond à la question inverse de tout le reste du site : non pas
« que toucherait cet assuré ? », mais « qu'est-ce que tout cela a coûté ? ». Les
dépenses viennent des Comptes de la protection sociale de la DREES, risque
vieillesse-survie, **certifiées de 1959 à 2024** et recontrôlées contre l'API à
chaque exécution.

| | Montant |
|---|---|
| Dépense 2024, risque vieillesse-survie entier | **<!--chiffre:mesure(depense?annee=2024)-->426,7<!--/--> Md €** |
| dont répartition obligatoire | **<!--chiffre:mesure(depense?annee=2024&quoi=repartition)-->398,8<!--/--> Md €** |
| dont dépendance, capitalisation, minimum vieillesse | <!--chiffre:mesure(depense?annee=2024&quoi=hors_repartition)-->27,9<!--/--> Md € |
| Part du PIB en 2024 | <!--chiffre:mesure(depense?annee=2024&quoi=part_pib)-->14,5<!--/--> % |
| Cumul 1959-2024 de la répartition obligatoire, en euros constants de 2026 | **<!--chiffre:mesure(cumul_passe?scenario=1)-->13 767<!--/--> Md €** |

C'est la deuxième ligne — la répartition obligatoire seule — qu'il faut
rapprocher des « quelque <!--chiffre:illustration()-->420<!--/--> milliards » que l'on cite d'ordinaire pour l'année
en cours : le total publié est plus large, et la ventilation par système dit
exactement de combien.

La ventilation couvre 1990-2024 : de 1981 à 1989 la DREES publie une autre
nomenclature, dont les périmètres ne se raccordent pas à ceux d'après. Personne
n'ayant publié le raccord, ces neuf années restent une impasse, et le total,
lui, les couvre.

Sur la part de cette dépense observée qui est une pension de répartition
obligatoire, le modèle applique le rapport des masses de pension entre
systèmes. L'aide à l'autonomie, la retraite supplémentaire et le minimum
vieillesse n'y entrent pas : ils ne sont la pension d'aucun système, et le
rapport les réduisait jusqu'au 23 septembre 2026 comme des pensions, ce qui
grossissait les économies du passé de près d'un dixième. Avant 1990, que la DREES ne ventile pas, la part de la
répartition est celle de 1990. Le rapport vient des <!--chiffre:mesure(grille?quoi=cas_types)-->13<!--/--> cas types croisés avec <!--chiffre:mesure(grille?quoi=generations)-->29<!--/--> générations, pondérés
par l'effectif réel de chaque génération et par celui des retraités de la caisse
de chaque cas type :

| Système | Cumul 1959-2024, euros de 2026 | Écart |
|---|---|---|
| 1. Système actuel | <!--chiffre:mesure(cumul_passe?scenario=1)-->13 767<!--/--> Md € | réf. |
| 2. Notionnel rétroactif, part salariale | <!--chiffre:mesure(cumul_passe?scenario=2)-->2 457<!--/--> Md € | <!--chiffre:mesure(ecart_passe?scenario=2)-->−82,2<!--/--> % |
| 3. Notionnel dès 2026, part salariale | <!--chiffre:mesure(cumul_passe?scenario=3)-->13 767<!--/--> Md € | <!--chiffre:mesure(ecart_passe?scenario=3)-->+0,0<!--/--> % |
| 4. Notionnel rétroactif, salariale + patronale | <!--chiffre:mesure(cumul_passe?scenario=4)-->6 053<!--/--> Md € | <!--chiffre:mesure(ecart_passe?scenario=4)-->−56,0<!--/--> % |
| 5. Notionnel dès 2026, salariale + patronale | <!--chiffre:mesure(cumul_passe?scenario=5)-->13 767<!--/--> Md € | <!--chiffre:mesure(ecart_passe?scenario=5)-->+0,0<!--/--> % |
| 6. Notionnel rétroactif, taux unique de <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %, garantie vieillesse | <!--chiffre:mesure(cumul_passe?scenario=6)-->7 699<!--/--> Md € | <!--chiffre:mesure(ecart_passe?scenario=6)-->−44,1<!--/--> % |
| *s'ajoute au 6 : sa garantie vieillesse, payée par l'impôt, lue sur la distribution des pensions* | *<!--chiffre:mesure(cumul_passe?scenario=garantie)-->3 037<!--/--> Md €* | |

**Les scénarios 3 et 5 coûtent exactement ce que coûte le système actuel**, et
ce n'est pas un défaut du calcul : leur bascule est fixée à 2026, aucune pension
servie avant cette date n'en est modifiée, puisque les droits acquis sont
conservés. Une réforme prospective ne commence à compter qu'au premier assuré
qui liquide après elle — et cela vaut de toute réforme des retraites qui
respecte les droits acquis, pas seulement de celle-ci. Le calcul n'est d'ailleurs
pas écrit en dur : la page teste l'égalité des courbes, et les séparerait si la
bascule était avancée avant la dernière année observée.

L'écart du scénario 2 ne mesure pas, lui non plus, l'effet des comptes
notionnels : il mesure la part salariale seule — le scénario 4, qui ajoute la
part patronale, coûte <!--chiffre:mesure(surcout_passe?scenario=4&base=2)-->146<!--/--> % de plus. Le scénario 6 est ici le scénario 4,
et sa garantie vieillesse s'y ajoute : aucune pension servie avant 2026 n'a une année
cotisée à <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %.

**Les cas types ne pèsent plus d'un poids égal.** Chacun porte l'effectif des
retraités de sa caisse, publié par la DREES et lu année par année, divisé par
les têtes que la pyramide donne à ses cas types — le poids vaut pour chaque
génération, et un cas type qui part tôt passe plus d'années en retraite —,
puis réglé chaque année pour que chaque groupe de régimes pèse ce qu'il a coûté
cette année-là, selon les comptes de la DREES, ou ce que le COR lui projette
(`docs/limites.md` § 5 ter) : l'agent de
conduite pèse <!--chiffre:mesure(poids?cas=agent_sncf_conduite)-->1,1<!--/--> % et non <!--chiffre:mesure(poids?cas=agent_sncf_conduite&ponderation=egale)-->5,3<!--/--> %, les quatre carrières du privé <!--chiffre:mesure(poids?cas=smic_carriere_complete|salaire_moyen|cadre|carriere_interrompue)-->43<!--/--> % à elles
quatre. Ce que la convention égalitaire valait est désormais mesuré plutôt
qu'argumenté — elle donne <!--chiffre:mesure(ecart_passe?scenario=2&ponderation=egale)-->−83,9<!--/--> % au scénario 2 contre <!--chiffre:mesure(ecart_passe?scenario=2)-->−82,2<!--/--> %, et <!--chiffre:mesure(ecart_passe?scenario=4&ponderation=egale)-->−61,7<!--/--> % au
scénario 4 contre <!--chiffre:mesure(ecart_passe?scenario=4)-->−56,0<!--/--> %. Le biais allait dans le sens qu'on annonçait : la
surreprésentation des départs très précoces faisait des deux scénarios un
plancher, de peu pour le scénario 2, où les carrières du privé, que le compte
salarial seul pénalise davantage encore, pèsent plus aux effectifs.

**La garantie vieillesse du scénario 6 ne se chiffre pas sur des cas types, et
la ligne en italique ne l'est plus.** Elle ne fait pas partie du total du 6 : elle
s'y ajoute, payée par l'impôt et non par les cotisations. C'est une allocation sous condition de ressources : son
coût est celui du bas de la distribution des pensions, et <!--chiffre:mesure(grille?quoi=cas_types)-->13<!--/-->
carrières ne décrivent pas une distribution. Le barème est donc appliqué, année
par année, à la distribution que publie l'échantillon interrégimes de la DREES
pour 2020 — celle des retraités qui résident en France, les seuls que la
garantie sert, comme l'ASPA qu'elle remplace ; l'enquête compte aussi les
autres, et le dépôt les en retire —, déplacée du seul facteur que la grille sait donner — la pension
moyenne que la garantie regarde, rapportée à celle du système actuel en 2020 :
<!--chiffre:mesure(garantie?annee=2020&quoi=facteur)-->0,62<!--/--> cette année-là, <!--chiffre:mesure(garantie?annee=2070&quoi=facteur)-->0,95<!--/--> en 2070. Sur la trajectoire, elle coûte
**<!--chiffre:mesure(cout_annee?scenario=garantie&annee=2026)-->28<!--/--> milliards en 2026** (<!--chiffre:mesure(part_pib?scenario=garantie&annee=2026)-->0,9<!--/--> % du PIB), et <!--chiffre:mesure(cout_annee?scenario=garantie&annee=2070)-->39<!--/--> milliards en 2070
(<!--chiffre:mesure(part_pib?scenario=garantie&annee=2070)-->1,0<!--/--> %) : elle part de bas, les pensions déjà servies n'ayant encore fait qu'un
cinquième du chemin vers celles du compte. Ces
coûts comptent <!--chiffre:mesure(parametre?nom=taux_recours_garantie)-->100<!--/--> % des ayants droit : la garantie est servie d'office, là où la
DREES mesure qu'une personne seule éligible sur deux ne réclame pas l'ASPA. Elle remplace quatre minima, et la page Coût dit ce qu'ils
coûtent et ce que l'impôt paierait en plus.

Les poids de génération, eux, ne sont pas supposés non plus : ce sont les
effectifs de la **pyramide des âges de l'INSEE**, observés jusqu'en 2023. Reste
une limite énoncée sur la page : avant 1975 la reconstitution repose sur deux ou
trois générations. La dépense observée est certifiée ; ce qu'on en tire est
**estimé**, et ne peut pas être autre chose — aucune institution ne publie le
coût d'un système qui n'a pas existé.

### 5. Une réforme prospective ne fait rien économiser tout de suite, et beaucoup ensuite

Le passé ne se change pas ; l'avenir, si. La page **Coût** projette donc les six
systèmes jusqu'en **2070**, horizon des projections de population de l'INSEE — ni
plus, ni moins : c'est la source qui borne la page, pas une décision du dépôt.

La méthode ne change pas d'un mot. Le coût d'un système reste la dépense du
système actuel multipliée par le rapport des masses de pension ; ce qui change
est d'où vient cette dépense. Jusqu'en 2024 elle est **observée** par la DREES ;
au-delà, elle est **celle que le COR projette**, année par année, dans le
scénario de référence de son dernier rapport — et non plus celle que le modèle
se donnait lui-même, qui s'en écartait de deux points et demi en 2070. Le
modèle n'apporte que le rapport, sans dimension, et ce qui le fait bouger est
ce qui doit le faire bouger : la pyramide des âges, et les pensions que chaque
génération acquiert sous chaque règle.

| Système | Coût 2070 | Part du PIB 2070 | Cumul 2025-2070 | Écart |
|---|---|---|---|---|
| 1. Système actuel | <!--chiffre:mesure(cout_annee?scenario=1&annee=2070)-->606<!--/--> Md € | **<!--chiffre:mesure(part_pib?scenario=1&annee=2070)-->15,3<!--/-->** % | <!--chiffre:mesure(cumul_avenir?scenario=1)-->24 163<!--/--> Md € | réf. |
| 2. Notionnel rétroactif, part salariale | <!--chiffre:mesure(cout_annee?scenario=2&annee=2070)-->174<!--/--> Md € | <!--chiffre:mesure(part_pib?scenario=2&annee=2070)-->4,4<!--/--> % | <!--chiffre:mesure(cumul_avenir?scenario=2)-->7 138<!--/--> Md € | <!--chiffre:mesure(ecart_avenir?scenario=2)-->−70,5<!--/--> % |
| 3. Notionnel dès 2026, part salariale | <!--chiffre:mesure(cout_annee?scenario=3&annee=2070)-->284<!--/--> Md € | **<!--chiffre:mesure(part_pib?scenario=3&annee=2070)-->7,2<!--/-->** % | <!--chiffre:mesure(cumul_avenir?scenario=3)-->18 342<!--/--> Md € | <!--chiffre:mesure(ecart_avenir?scenario=3)-->−24,1<!--/--> % |
| 4. Notionnel rétroactif, salariale + patronale | <!--chiffre:mesure(cout_annee?scenario=4&annee=2070)-->442<!--/--> Md € | <!--chiffre:mesure(part_pib?scenario=4&annee=2070)-->11,2<!--/--> % | <!--chiffre:mesure(cumul_avenir?scenario=4)-->18 414<!--/--> Md € | <!--chiffre:mesure(ecart_avenir?scenario=4)-->−23,8<!--/--> % |
| 5. Notionnel dès 2026, salariale + patronale | <!--chiffre:mesure(cout_annee?scenario=5&annee=2070)-->480<!--/--> Md € | <!--chiffre:mesure(part_pib?scenario=5&annee=2070)-->12,1<!--/--> % | <!--chiffre:mesure(cumul_avenir?scenario=5)-->21 786<!--/--> Md € | <!--chiffre:mesure(ecart_avenir?scenario=5)-->−9,8<!--/--> % |
| 6. Notionnel rétroactif, taux unique de <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %, garantie vieillesse | <!--chiffre:mesure(cout_annee?scenario=6&annee=2070)-->355<!--/--> Md € | <!--chiffre:mesure(part_pib?scenario=6&annee=2070)-->9,0<!--/--> % | <!--chiffre:mesure(cumul_avenir?scenario=6)-->17 815<!--/--> Md € | <!--chiffre:mesure(ecart_avenir?scenario=6)-->−26,3<!--/--> % |

Ces chiffres sont recalculés par le modèle : l'emploi projeté suit le scénario
de référence du COR pour les systèmes 2 à 6. Les pensions déjà servies à la
bascule gardent les prix dans les systèmes 3 et 5 (actions 46, 48 et 199 de la
feuille de route), et suivent la transition décrite plus haut dans le système 6 ;
celles des systèmes 2 et 4, dont le compte a toujours existé,
suivent son indice. Le site ne compare
plus que quatre de ces six systèmes ; le modèle calcule toujours les six.

Trois choses à lire dans ce tableau.

**Le système actuel est celui du COR, et le modèle ne le refait pas seul.** Il
passe de <!--chiffre:mesure(part_pib?scenario=1&annee=2024)-->13,6<!--/--> % du PIB en 2024, la répartition obligatoire que la DREES
observe, à <!--chiffre:mesure(part_pib?scenario=1&annee=2070)-->15,3<!--/--> % en 2070, de <!--chiffre:mesure(cout_annee?scenario=1&annee=2024)-->410<!--/--> à <!--chiffre:mesure(cout_annee?scenario=1&annee=2070)-->606<!--/--> Md€ constants de 2026, alors que
le nombre de personnes de <!--chiffre:mesure(constante?de=retraite_notionnelle.cout&nom=AGE_DEPENDANCE)-->65<!--/--> ans ou plus rapporté aux 20-64 ans passe de
<!--chiffre:mesure(dependance?annee=2024)-->0,39<!--/--> à <!--chiffre:mesure(dependance?annee=2070)-->0,62<!--/-->. Ce sont les chiffres du COR, qui projette la même grandeur
avec un modèle de population complet : **<!--chiffre:cellule(data/reference/macro/comptes_retraite.csv:part_pib*100?annee=2024&poste=depenses)-->13,9<!--/--> % en 2024 et <!--chiffre:cellule(data/reference/macro/comptes_retraite.csv:part_pib*100?annee=2070&poste=depenses)-->15,3<!--/--> % en
2070** dans le scénario de référence de son dernier rapport annuel, que
`comptes_retraite.csv` porte — trois dixièmes de point séparant en 2024 son
périmètre de celui de la DREES. La grille donne
<!--chiffre:mesure(trajectoire_propre?annee=2025)-->13,75<!--/--> % du PIB en 2025. En partant des comptes de 2024,
on suit chaque génération entre deux débuts d'année, on compte les mois dus
par caisse et on estime la hausse du minimum vieillesse à partir de son
financement. On obtient
<!--chiffre:mesure(trajectoire_propre?annee=2025&champ=cor)-->14,10<!--/--> %, contre <!--chiffre:mesure(part_pib?scenario=1&annee=2025)-->14,12<!--/--> % au COR. En 2070, la même estimation atteint
<!--chiffre:mesure(trajectoire_propre?annee=2070&champ=cor)-->15,61<!--/--> % du PIB. Le [suivi des générations](docs/feuille_de_route/197/2026-12-29-les-generations-et-la-depense.md)
sert au contrôle du modèle. Le tableau conserve le compte officiel.
Sept autres contrôles cherchent d'où vient l'écart qui reste, le plus grand en
2039 : [le pic de 2038](docs/feuille_de_route/197/2026-12-29-le-pic-de-2038.md),
[la date de chaque pension](docs/feuille_de_route/197/2026-12-29-les-pensions-a-la-liquidation.md),
[les durées et les interruptions](docs/feuille_de_route/197/2026-12-29-les-durees-et-les-interruptions.md),
[les salaires et les points](docs/feuille_de_route/197/2026-12-29-les-salaires-et-les-points.md),
[les poids et les générations](docs/feuille_de_route/197/2026-12-29-les-poids-et-les-generations.md),
[les premiers départs](docs/feuille_de_route/197/2026-12-29-les-premiers-departs.md) et
[les choix autour du taux plein](docs/feuille_de_route/197/2026-12-29-les-comportements.md).
Chacun garde les chiffres de sa date, d'avant
[la reprise du 31 décembre 2026](docs/feuille_de_route/197/2026-12-31-la-reprise-des-projections.md),
qui dit lesquels ont changé.
L’[audit du code public de TRAJECTOiRE](docs/feuille_de_route/197/2026-12-30-audit-trajectoire.md)
montre que le calcul utilise déjà la répartition future des dépenses du COR.
Le [contrôle à population constante](docs/feuille_de_route/197/2026-12-30-agregation-constante.md)
retrouve le même bilan pour les six scénarios quand les dossiers sont
calculés par lots.
La [projection calée sur les cotisants et le chômage](docs/feuille_de_route/197/2026-12-30-calage-activite.md)
réserve les dépenses du COR après 2024 à la validation.
Son [module de réversion](docs/feuille_de_route/197/2026-12-30-reversion-autonome.md)
suit les bénéficiaires et les nouvelles attributions par âge et sexe.
Il distingue les [dates d’effet et les droits des ex-conjoints](docs/feuille_de_route/197/2026-12-30-reversion-differee.md).
Lancer `python scripts/projection_activite.py` pour la projection autonome
et ajouter `--valider` pour mesurer les écarts au COR. Le calcul suit
les [entrées et sorties par âge et par régime](docs/feuille_de_route/197/2026-12-30-reversion-regimes.md).
Avec `--flux /tmp/flux.csv`, il exporte les mouvements annuels et les
passages entre tranches d’âge des 19 caisses et du compte national.
Il distingue la [mortalité des bénéficiaires de quatre-vingt-dix ans et plus](docs/feuille_de_route/197/2026-12-30-mortalite-reversion.md)
par sexe à partir des données sur le veuvage. Pour reproduire un calcul
antérieur, choisir une seule option parmi `--mortalite-commune`,
`--sans-regimes`, `--immediate` et `--part-fixe`.
La page Coût conserve les six scénarios publiés.
Le [§ 5 ter](docs/limites/5-ter-trajectoire.md)
distingue les retraités de fin d’année et les mois de pension versés.

Le contrôle externe s'est dégradé deux fois, et l'histoire en est datée. L'écart
d'arrivée était de deux points tant que les cas types pesaient d'un poids égal ;
il est passé à quatre quand ils ont porté les effectifs de leur caisse, puis à
cinq quand chacun s'est mis à liquider à l'âge de SA génération. Les deux fois,
ce n'est pas le calcul qui s'est dégradé : c'est **une compensation accidentelle
qui a disparu**. L'ancienne convention égalitaire donnait un sixième du poids à
des carrières qui liquident à 52 et 57 ans, ce qui masquait un défaut ancien —
le modèle faisait liquider chaque cas type à l'âge légal d'AUJOURD'HUI, quelle
que soit sa génération.

**Ce défaut-là est corrigé, et il n'était pas la cause.** Un cas type ne porte
plus un âge de départ mais une règle : la plupart partent au taux plein de leur
génération, ceux dont un statut commande le départ à l'âge que ce statut ouvre,
le militaire à une durée de services. La génération 1940 part désormais à 60 ans
et non à 64, et l'agent de conduite né en 2000 — embauché après la fermeture du
statut SNCF — part à 63 ans au régime général, par la porte de la carrière
longue. La trajectoire 2070 est montée de 18,3 à 19,3 % au lieu de revenir vers
14,2, puis à 19,5 quand la règle a appris la carrière longue et les trimestres
pour enfants, et redescend à 19,4 avec la suspension de la réforme de 2023
(LFSS 2026), qui fait partir plus tôt les générations 1964 à 1970 : le diagnostic que
[`docs/feuille_de_route.md`](docs/feuille_de_route.md) avait posé était juste sur
le défaut et faux sur son sens, et c'est la mesure qui le dit.

Ces étapes sont celles de septembre 2026, et le tableau ci-dessus ne les
recopie pas. Avant rapprochement des périmètres, la grille donne
<!--chiffre:mesure(trajectoire_propre?annee=2070)-->14,9<!--/--> % en 2070, <!--chiffre:mesure(trajectoire_propre?annee=2070&en=milliards)-->589<!--/--> Md€ ; depuis le 5 octobre 2026, ce n'est plus celle du
tableau, qui prend la dépense du COR, et elle reste le contrôle de la
projection. [`docs/limites.md`](docs/limites.md) §5 ter porte le chiffrage et la
piste qui reste — la pension moyenne relative du modèle recule un peu moins
que celle du COR.

**Une réforme prospective met une génération à produire son effet.** Le scénario
3 n'économise en 2026 que la réversion, qu'il cesse de servir à la bascule —
<!--chiffre:mesure(economie_pib?scenario=3&annee=2026)-->1,5<!--/--> point de PIB, <!--chiffre:mesure(economie_pib?scenario=3&annee=2026&en=milliards)-->46<!--/--> Md€, les droits acquis étant conservés —, et <!--chiffre:mesure(economie_pib?scenario=3&annee=2070)-->8,1<!--/--> points en
2070, <!--chiffre:mesure(economie_pib?scenario=3&annee=2070&en=milliards)-->321<!--/--> Md€ constants de 2026. Décider vite ne fait pas économiser vite ; cela fait
économiser longtemps.

**L'écart entre 3 et 5 mesure encore une seule chose** : ce que verse
l'employeur. Le scénario 5 économise <!--chiffre:mesure(economie_pib?scenario=3&moins=5&annee=2070)-->5<!--/--> points de PIB de moins que le
scénario 3 en 2070, <!--chiffre:mesure(economie_pib?scenario=3&moins=5&annee=2070&en=milliards)-->196<!--/--> Md€ constants, parce que son compte est alimenté par la cotisation entière.

Ce que la projection suppose est écrit sur la page et dans
[`docs/limites.md`](docs/limites.md) §5 ter : la démographie de l'INSEE
(scénario central, seize autres existent), un PIB qui suit les hypothèses du COR
**trajectoire d'emploi de son scénario de référence comprise**, un taux
de couverture constant, et aucune règle de pilotage. Rien de tout cela n'est
certifié et ne peut l'être : une projection est une hypothèse, et la page
l'affiche parce qu'un ordre de grandeur documenté vaut mieux qu'un silence.

### 6. Un coût n'est pas un solde, et le coefficient d'équilibre le dit

Les cinq résultats qui précèdent disent ce qui SORT. Un système de répartition
se juge pourtant à son solde. La page Coût pose donc le second terme, et en tire
le **coefficient d'équilibre** de chaque système : le facteur par lequel il
faudrait multiplier toutes ses pensions pour que l'année tombe juste.

Les ressources ne viennent pas de la DREES, et ce n'est pas un choix : **les
Comptes de la protection sociale ne ventilent pas leurs ressources par risque.**
Une « recette du risque vieillesse » n'a pas de définition comptable, les
cotisations d'un régime polyvalent n'étant affectées à aucun risque. Ce qui
existe est le compte du *système de retraite*, que le COR consolide chaque année
depuis les rapports à la Commission des comptes de la Sécurité sociale. On lui
prend les **deux** colonnes, dépenses et ressources : un solde ne se fabrique pas
en soustrayant deux périmètres. Le sien — régimes légalement obligatoires, FSV
compris — vaut <!--chiffre:cellule(data/reference/macro/comptes_retraite.csv:part_pib*100?annee=2024&poste=depenses)-->13,86<!--/--> % du PIB en 2024, <!--chiffre:mesure(depense?annee=2024&quoi=cor)-->407<!--/--> Md€, contre <!--chiffre:mesure(depense?annee=2024&quoi=part_pib_repartition)-->13,59<!--/--> %, <!--chiffre:mesure(depense?annee=2024&quoi=repartition)-->398,8<!--/--> Md€, pour la répartition
obligatoire de la DREES ; les deux se recoupent à <!--chiffre:mesure(depense?annee=2024&quoi=ecart_cor)-->0,28<!--/--> point, <!--chiffre:mesure(depense?annee=2024&quoi=ecart_cor_milliards)-->8,2<!--/--> Md€, ce qui vaut
contrôle et non identité.

| Système | Solde 2025 | Solde moyen 2026-2070 | Coefficient 2070 |
|---|---|---|---|
| 1. Système actuel | <!--chiffre:mesure(solde?scenario=1&annee=2025)-->−0,17<!--/--> % du PIB, <!--chiffre:mesure(solde?scenario=1&annee=2025&en=milliards)-->−5,1<!--/--> Md€ | **<!--chiffre:mesure(solde_moyen?scenario=1)-->−1,13<!--/--> %**, <!--chiffre:mesure(solde_moyen?scenario=1&en=milliards)-->−34<!--/--> Md€ | **<!--chiffre:mesure(coefficient?scenario=1)-->0,84<!--/-->** |
| 2. Notionnel rétroactif, part salariale | <!--chiffre:mesure(solde?scenario=2&annee=2025)-->+10,10<!--/--> %, <!--chiffre:mesure(solde?scenario=2&annee=2025&en=milliards)-->+302<!--/--> Md€ | <!--chiffre:mesure(solde_moyen?scenario=2)-->+8,70<!--/--> %, <!--chiffre:mesure(solde_moyen?scenario=2&en=milliards)-->+260<!--/--> Md€ | <!--chiffre:mesure(coefficient?scenario=2)-->2,86<!--/--> |
| 3. Notionnel dès 2026, part salariale | <!--chiffre:mesure(solde?scenario=3&annee=2025)-->−0,17<!--/--> %, <!--chiffre:mesure(solde?scenario=3&annee=2025&en=milliards)-->−5,1<!--/--> Md€ | <!--chiffre:mesure(solde_moyen?scenario=3)-->+2,02<!--/--> %, <!--chiffre:mesure(solde_moyen?scenario=3&en=milliards)-->+60<!--/--> Md€ | **<!--chiffre:mesure(coefficient?scenario=3)-->1,75<!--/-->** |
| 4. Notionnel rétroactif, salariale + patronale | <!--chiffre:mesure(solde?scenario=4&annee=2025)-->+4,64<!--/--> %, <!--chiffre:mesure(solde?scenario=4&annee=2025&en=milliards)-->+139<!--/--> Md€ | <!--chiffre:mesure(solde_moyen?scenario=4)-->+1,96<!--/--> %, <!--chiffre:mesure(solde_moyen?scenario=4&en=milliards)-->+59<!--/--> Md€ | <!--chiffre:mesure(coefficient?scenario=4)-->1,13<!--/--> |
| 5. Notionnel dès 2026, salariale + patronale | <!--chiffre:mesure(solde?scenario=5&annee=2025)-->−0,17<!--/--> %, <!--chiffre:mesure(solde?scenario=5&annee=2025&en=milliards)-->−5,1<!--/--> Md€ | <!--chiffre:mesure(solde_moyen?scenario=5)-->+0,03<!--/--> %, <!--chiffre:mesure(solde_moyen?scenario=5&en=milliards)-->+0,8<!--/--> Md€ | <!--chiffre:mesure(coefficient?scenario=5)-->1,04<!--/--> |
| 6. Notionnel rétroactif, taux unique de <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %, garantie vieillesse | <!--chiffre:mesure(solde?scenario=6&annee=2025)-->+3,18<!--/--> %, <!--chiffre:mesure(solde?scenario=6&annee=2025&en=milliards)-->+95<!--/--> Md€ | **<!--chiffre:mesure(solde_moyen?scenario=6)-->−0,22<!--/--> %**, <!--chiffre:mesure(solde_moyen?scenario=6&en=milliards)-->−6,7<!--/--> Md€ | **<!--chiffre:mesure(coefficient?scenario=6)-->1,14<!--/-->** |

Les milliards sont ceux de 2025 pour le solde de 2025, et la même part du PIB
de 2025 pour la moyenne des années projetées : c'est la règle de la page Coût,
qui ne prête à aucune année projetée un PIB supposé. Ce sont les chiffres que la
page Coût affiche, Python et JavaScript à l'identique : la sonde de la prose
les recalcule, et
`test_le_README_donne_le_solde_que_la_page_cout_calcule` les confronte en plus
à la page, ligne par ligne. Ils ont été faux plusieurs jours de suite, chaque
fois que le modèle de coût a bougé. Le scénario 6 finit <!--chiffre:mesure(annees_equilibrees?scenario=6)-->15<!--/--> années de
l'horizon à l'équilibre ou en excédent, et toutes les autres en déficit : <!--chiffre:mesure(solde?scenario=6&annee=2026)-->−1,19<!--/--> point de PIB en 2026 (<!--chiffre:mesure(solde?scenario=6&annee=2026&en=milliards)-->−36<!--/--> Md€ au PIB de 2025),
<!--chiffre:mesure(solde?scenario=6&annee=2050)-->−0,64<!--/--> en 2050 (<!--chiffre:mesure(solde?scenario=6&annee=2050&en=milliards)-->−19<!--/--> Md€), <!--chiffre:mesure(solde?scenario=6&annee=2070)-->+1,26<!--/--> en 2070 (<!--chiffre:mesure(solde?scenario=6&annee=2070&en=milliards)-->+37,6<!--/--> Md€). C'est le
coût de la transition : les premières années, les pensions déjà servies ne
baissent que par étapes ; à partir de 2030, les salariés du privé versent le taux
unique. Le point de taxe sur la valeur du terrain en couvre une part (plus
bas, « La recette suit aussi le TAUX »). L'âge légal de <!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans en rend une part,
en faisant cotiser la moitié de ceux qu'il fait attendre, la part que le recul
de 60 à <!--chiffre:illustration()-->62<!--/--> ans a mise en emploi en 2010 : `docs/limites.md` dit ce qu'il en
serait si tous travaillaient, ou aucun. Le solde cumulé du scénario en
2070 est de <!--chiffre:mesure(dette?scenario=6)-->21<!--/--> % du PIB, <!--chiffre:mesure(dette?scenario=6&en=milliards)-->623<!--/--> Md€ — une dette quand il est positif, une
réserve quand il est négatif —, contre une dette de <!--chiffre:mesure(dette?scenario=1)-->66<!--/--> % pour le
système actuel, <!--chiffre:mesure(dette?scenario=1&en=milliards)-->1 970<!--/--> Md€.

**Le résultat dépend de la cause de l'écart au COR.** La page Coût
applique à la dépense du COR le rapport entre les deux masses de pensions
que le modèle calcule pour la proposition et pour le système actuel.
Si le modèle se trompe dans les mêmes proportions sous les deux règles,
l'erreur s'annule dans ce rapport. C'est l'hypothèse des chiffres ci-dessus.

Si l'écart tient tout entier au système actuel, il faut corriger le rapport
chaque année (`docs/limites.md`, § 5 ter). La correction vaut
<!--chiffre:mesure(derive_cor?annee=2050)-->−1,4<!--/--> % en 2050 et <!--chiffre:mesure(derive_cor?annee=2070)-->−0,09<!--/--> % en 2070.
Dans cette seconde lecture, les pensions contributives de la proposition
coûtent <!--chiffre:mesure(part_pib?scenario=6&annee=2070&borne=haute)-->8,962<!--/--> % du PIB en 2070
(<!--chiffre:mesure(part_pib?scenario=6&annee=2070)-->8,970<!--/--> % dans la première lecture). La dépense diminue sur la plupart des
années. Le solde moyen sur 2026-2070 s'améliore donc, à <!--chiffre:mesure(solde_moyen?scenario=6&borne=haute)-->−0,14<!--/--> % du PIB
(<!--chiffre:mesure(solde_moyen?scenario=6)-->−0,22<!--/--> % dans la première lecture). La dette nette en 2070 atteint
<!--chiffre:mesure(dette?scenario=6&borne=haute)-->16<!--/--> % du PIB (<!--chiffre:mesure(dette?scenario=6)-->21<!--/--> % dans la première lecture). Dans les deux cas, le
signe négatif indique une réserve, plus élevée dans la seconde lecture.

**Le solde du système actuel est celui que le COR publie**, au dixième près :
<!--chiffre:mesure(solde?scenario=1&annee=2025&en=milliards)-->−5,1<!--/--> milliards de solde en 2025. C'est la vérification que le raccord
entre deux périmètres ne triche pas — le rapport du scénario 1 vaut un par
construction, donc son solde doit être le solde publié, et il l'est.

**Un coefficient supérieur à un n'est pas une économie, c'est une marge.** Un
système notionnel réel *applique* son coefficient : il ne laisse pas dormir un
excédent, il relève les pensions jusqu'à l'équilibre. Lire les <!--chiffre:mesure(coefficient?scenario=3)-->1,75<!--/--> du
scénario 3 en 2070 comme une économie de <!--chiffre:mesure(coefficient?scenario=3&quoi=economie)-->43<!--/--> % est donc un contresens : à
prélèvement inchangé, ce système servirait autant que le nôtre, mais **autrement
réparti entre les carrières** — ce qui est exactement ce que le reste de ce dépôt
mesure. Le modèle calcule ce facteur ; il ne l'applique jamais, et toutes les
courbes de coût des sections précédentes sont celles d'un système qui ne se
pilote pas.

**Un quart des ressources n'est pas cotisé, et cette part grandit.** <!--chiffre:mesure(somme_postes?serie=structure_ressources_retraite.csv&annee=2024&postes=cotisations|contribution_equilibre_etat)-->77<!--/--> % des
ressources de 2024 sont des cotisations — en comptant la contribution
d'équilibre que l'État verse au régime de ses fonctionnaires, dont le modèle
porte au compte des scénarios 4 et 5 la part « retraite » — contre <!--chiffre:mesure(somme_postes?serie=structure_ressources_retraite.csv&annee=2004&postes=cotisations|contribution_equilibre_etat)-->80<!--/--> % en 2004 ; les impôts et
taxes affectés passent de <!--chiffre:mesure(somme_postes?serie=structure_ressources_retraite.csv&annee=2004&postes=impots_et_taxes)-->7<!--/--> % à <!--chiffre:mesure(somme_postes?serie=structure_ressources_retraite.csv&annee=2024&postes=impots_et_taxes)-->14<!--/--> %. Un compte notionnel ne sait créditer que
la part cotisée, et c'est ce qui borne la lecture de tout ce tableau.

**La recette suit le droit.** Le poste
« transferts d'organismes extérieurs » est ventilé par celui qui paie, lu dans
les rapports à la Commission des comptes de la Sécurité sociale : la branche
famille verse <!--chiffre:mesure(somme_postes?serie=transferts_retraite.csv&annee=2024&postes=cnaf_avpf|cnaf_majorations)-->10,9<!--/--> milliards en 2024 pour l'assurance vieillesse des parents au
foyer et les majorations pour enfants, l'assurance chômage <!--chiffre:mesure(somme_postes?serie=transferts_retraite.csv&annee=2024&postes=unedic_agirc_arrco|unedic_ircantec)-->3,9<!--/--> milliards pour
les points de retraite complémentaire des chômeurs, et le fonds de solidarité
vieillesse, par la CSG, <!--chiffre:mesure(somme_postes?serie=transferts_retraite.csv&annee=2024&postes=fsv_cotisations)-->15,2<!--/--> Md€ de cotisations pour des périodes non
travaillées et <!--chiffre:mesure(somme_postes?serie=transferts_retraite.csv&annee=2024&postes=fsv_prestations)-->4,3<!--/--> Md€ pour le minimum vieillesse. Deux de ces lignes paient un
droit que les scénarios notionnels ne servent pas, les majorations pour enfants
et le minimum vieillesse : leur coefficient ne les compte pas, et elles leur sont
retirées année par année de 2013 à 2024, à part constante des ressources avant
et sur tout l'horizon projeté — <!--chiffre:mesure(recette?quoi=retrait&annee=2025)-->0,35<!--/--> % du PIB en 2025, <!--chiffre:mesure(recette?quoi=retrait&annee=2025&en=milliards)-->10<!--/--> Md€. Les
autres sont des cotisations versées au nom de quelqu'un, parent au foyer, chômeur
ou malade : le compte les porte, et cette recette-là lui reste. Le modèle la
retirait jusqu'au 1er janvier 2027, et laissait vides les années qu'elle paie.
Après la bascule, la proposition perd la CSG du fonds avec les autres impôts
affectés ; l'assurance chômage et l'assurance maladie cotisent à sa place, au même
prix (décisions 97 et 99 du programme).
Les scénarios 3 et 5 ne les perdent qu'à la bascule : avant elle, ils
SONT le système actuel, en servent les pensions et en encaissent toutes les
recettes. Jusqu'au 23 septembre 2026, le modèle les leur retirait dès 2013, et
leur prêtait en 2025 un déficit de plus d'un point de PIB, plus de trente
milliards, que leur seule construction fabriquait. Après la bascule, ils
servent encore, telles quelles, les pensions liquidées avant elle, majorations
pour enfants comprises : la branche famille continue de leur rembourser
celles-là, <!--chiffre:mesure(recette?quoi=majorations_stock&annee=2026)-->0,19<!--/--> point de PIB en 2026, <!--chiffre:mesure(recette?quoi=majorations_stock&annee=2026&en=milliards)-->5,8<!--/--> Md€, puis de moins en
moins à mesure que ces retraités disparaissent. Le système actuel, lui,
encaisse tout, et son solde reste celui du COR.

**La recette suit aussi le TAUX, et cela ne concerne que le scénario 6.** Il
remplace tous les taux de cotisation par un seul, <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> %, parts salariale et
patronale additionnées, appliqué à l'assiette des revenus d'activité :
salaires et traitements bruts plus revenu mixte des non-salariés,
**<!--chiffre:mesure(somme_postes?serie=assiette_activite.csv&annee=2024&postes=salaires_bruts|revenu_mixte)-->1 249<!--/--> Md€ en 2024**, certifiés chez l'INSEE (`assiette_activite.csv`). Le
système de retraite y prélève aujourd'hui <!--chiffre:mesure(recette?quoi=taux_prelevement&annee=2025)-->32,8<!--/--> % de ressources en tout ; la
proposition en prélèverait <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/-->, et davantage tant que des caisses restent à
part : leurs cotisants gardent leur taux jusqu'à leur entrée au compte. Elle ne
reconduit pas non plus les
subventions d'équilibre, dont la fusion supprime l'objet, ni les impôts
affectés, qui n'acquièrent de droits à personne, la part de TVA versée à
l'Agirc-Arrco comprise. Ce taux unique a un coût de
transition — pendant trente ans, la caisse paie les pensions de l'ancien
système avec une cotisation ramenée à <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % de l'assiette —, et la
proposition y met une recette hors du travail : la taxe foncière devient une
taxe sur la valeur du terrain, dont une moitié va aux retraites et l'autre aux
communes (`Parametres.taux_lvt`, `donnees/lvt.py`). Une
TVA à taux unique l'a fait du 23 au 24 septembre 2026 ; elle est retirée, et les
quatre taux de TVA d'aujourd'hui restent ce qu'ils sont. L'âge légal de <!--chiffre:mesure(parametre?nom=age_legal_liberal)-->65<!--/--> ans en rend une part, et le solde
moyen du scénario s'établit à <!--chiffre:mesure(solde_moyen?scenario=6)-->−0,22<!--/--> % du PIB, <!--chiffre:mesure(solde_moyen?scenario=6&en=milliards)-->−6,7<!--/--> Md€ par an au PIB de 2025,
contre <!--chiffre:mesure(solde_moyen?scenario=1)-->−1,13<!--/--> %, <!--chiffre:mesure(solde_moyen?scenario=1&en=milliards)-->−34<!--/--> Md€, pour le système actuel : le déficit des
premières décennies, plus petit que sans cette recette, laisse la place à
un excédent. Son coefficient descend à <!--chiffre:mesure(coefficient?scenario=6&quoi=minimum)-->0,91<!--/--> au plus bas,
en <!--chiffre:mesure(coefficient?scenario=6&quoi=annee_minimum)-->2026<!--/-->, et atteint <!--chiffre:mesure(coefficient?scenario=6)-->1,140<!--/--> en 2070 ; `proposition/docs/chiffrage_plf.md` chiffre
ce déficit année par année. Les quatre autres scénarios notionnels ne changent que ce qui est PORTÉ
AU COMPTE, non ce qui est PRÉLEVÉ : l'employeur verse sa part dans tous les
cas, et leur recette ne bouge pas.

Le modèle sait aussi calculer la lecture inverse, où les <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % subissent la
même déperdition que les taux légaux d'aujourd'hui — allègements généraux,
assiettes réduites (`convention_recette="rapport"`). Elle suppose que la
proposition garde la même architecture d'exonérations, ce que son texte ne dit
pas ; `docs/limites.md` §5 dit ce qui sépare les deux.

**Et ce que la proposition n'encaisse plus, elle ne le garde pas.** Trois
postes sortent de son compte — la contribution d'équilibre de l'État, les
subventions d'équilibre, les impôts et taxes affectés. La règle, décidée le
20 septembre 2026 : **la moitié est rendue aux salaires, la moitié éteint de la
dette** (`Parametres.part_rendue_aux_salaires`, <!--chiffre:mesure(parametre?nom=part_rendue_aux_salaires)-->50<!--/--> %), et la même moitié vaut
pour les deux postes qui sortent d'une poche identifiable.

Les impôts et taxes affectés valent <!--chiffre:mesure(recette?quoi=impots&annee=2026)-->2,14<!--/--> % du PIB en 2026, <!--chiffre:mesure(recette?quoi=impots_milliards&annee=2026)-->64<!--/--> Md€ au PIB de 2025, dont la
moitié est rendue. Le droit dit dans quel ordre, et ce qu'il dit est
contre-intuitif. Deux impôts du poste seulement sortent d'une rémunération :
**la taxe sur les salaires**, dont l'article L. 131-8, 1° du code de la
sécurité sociale verse une part à la branche vieillesse, et **le forfait
social**, que l'article L. 241-3, 1° lui donne en entier — ensemble
<!--chiffre:mesure(restitution?quoi=part_du_poste&annee=2026)-->28<!--/--> % du poste. Ils sont supprimés. Le solde revient en
**<!--chiffre:mesure(restitution?quoi=points_csg&annee=2026)-->1,03<!--/--> point de CSG d'activité**, et il faut dire pourquoi ce n'est pas une
restitution : **la CSG sur les revenus d'activité ne finance aujourd'hui
aucune retraite.** L'article L. 131-8, 3° la répartit entre la CNAF,
l'assurance maladie, la CADES, l'Unédic et la CNSA, et rien à la vieillesse ;
`src/retraite_notionnelle/restitution.py` porte les taux et la version de
l'article. Ce que la retraite encaisse en CSG est assis sur le capital et sur
les pensions.

La contribution d'équilibre de l'employeur public suit la même règle :
<!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82,28<!--/--> % du traitement d'un fonctionnaire d'État en 2026, ramenés à la part
patronale du taux unique, et la moitié de ce qui est libéré remonte dans le
traitement — l'autre moitié paie la dette de pensions déjà promises, qui reste
due. Une part n'entre pas dans ce partage : ce que le taux payait de départs
anticipés, que la proposition supprime, et que l'État garde en entier. Sur la
fiche de paie de la fonctionnaire de l'exemple du §3, c'est
**+<!--chiffre:mesure(gain_net?exemple=fonctionnaire)-->25,4<!--/--> % de traitement net** en 2026, et à tous les niveaux de traitement :
ni réduction générale ni plafond ne viennent courber le calcul. Ce n'est ni
l'incidence intégrale, qui lui prêterait toute la contribution comme si elle
avait été son salaire différé, ni l'assiette fixe, qui ne lui en rendrait
rien : mettre le partage à zéro rend l'ancienne convention. Pour un militaire,
l'État verse <!--chiffre:cellule(data/reference/legislation/contribution_employeur_militaires.csv:taux*100?annee=2026)-->126,07<!--/--> % de la solde, dont <!--chiffre:cellule(data/reference/legislation/contribution_etat_retraite_seule.csv:taux*-100?population=militaires&poste=avantages_professionnels)-->33,8<!--/--> points paient ses départs anticipés (<!--chiffre:cellule(data/reference/legislation/contribution_etat_retraite_seule.csv:taux*-100?population=civils&poste=avantages_professionnels)-->1,5<!--/--> point
pour un civil, au tableau n° 15 de la Cour des comptes). L'État garde ces
points ; la même moitié de ce qui reste, un écart plus grand que celui d'un
civil, fait **+<!--chiffre:mesure(gain_net?exemple=fonctionnaire&affiliation=militaire)-->29,4<!--/--> %** de solde nette sur la même carrière.

**Et les pensions LIQUIDÉES suivent la règle d'indexation, comme le compte qui
les a produites.** Un système notionnel a deux règles d'indexation — celle du
compte pendant la carrière, celle de la pension une fois servie — et le modèle
n'en portait qu'une : ses masses figeaient la pension en euros constants pour
toute la retraite, soit une indexation sur les PRIX qui ne disait pas son nom.
C'est la loi pour le scénario 1 et pour la garantie vieillesse, qui suivent
l'article L. 161-25 ; ce n'est pas la proposition, où la pension suit la masse
salariale, 0,7 point par an au-dessus des prix. Les cinq scénarios notionnels
payaient donc moins que leur propre contrat, d'un dixième environ sur une
retraite. Corrigé le 19 septembre 2026 : **un point de PIB de solde moyen pour
le scénario 6**, qui passe de +0,12 % à −0,88 %, et l'équilibre du scénario 5
avec.

---

## Les données

Vingt-huit institutions sont recensées dans [`data/sources.yaml`](data/sources.yaml) :
INSEE, COR, Comité de suivi des retraites, DREES, CNAV, Service des retraites de
l'État, Caisse des dépôts, Direction de la Sécurité sociale, Cour des comptes,
Agirc-Arrco, Assemblée nationale, Union Retraite, CCMSA, CNAVPL, CNBF, DGAFP,
Direction du Budget, ERAFP, Ircantec, caisses des régimes spéciaux, Urssaf,
Légifrance, INED, Eurostat, OCDE, OpenFisca-France, Institut des politiques
publiques, et les sites des institutions dont le régime n'est dans aucun texte
de l'index.

**Chaque valeur porte son niveau de fiabilité** — `certifiee`, `haute`,
`moyenne`, `estimee` — et la fiabilité d'un résultat est celle de son maillon le
plus faible. `Parametres.fiabilite_minimale` fait échouer la simulation plutôt
que de produire un chiffre trompeur.

Une valeur n'est `certifiee` que si elle a été **confrontée à la source
elle-même**, téléchargée depuis le producteur. Une transcription tierce, même
sourcée et reprise automatiquement, plafonne à `haute`.

Quand deux institutions publient le même chiffre, quatre critères disent
laquelle aller chercher : le **producteur** prime sur le repreneur, l'**observé**
sur le projeté, le **montant servi** sur le montant calculé, le **recontrôlable**
sur le saisi. Ils sont écrits en tête de
[`data/sources.yaml`](data/sources.yaml) et détaillés dans
[`docs/methodologie.md`](docs/methodologie.md). Ce n'est pas un classement
d'institutions mais de natures de données : l'INSEE pour ce qu'il **mesure**, le
COR pour ce qu'il **décide**.

| Donnée | Période certifiée | Producteur |
|---|---|---|
| Inflation, salaire moyen, masse salariale, productivité | 1950-2025 | INSEE, Banque de données macroéconomiques |
| Espérance de vie à 0 et <!--chiffre:illustration()-->60<!--/--> ans | 1946-2025 | INSEE |
| Espérance de vie à <!--chiffre:illustration()-->65<!--/--> ans | 1960-2024 | OCDE (l'INSEE ne la publie pas) |
| Espérances de vie projetées | 2026-2125 | INSEE, projections de population 2026 (publiées avec ses quotients par âge) |
| Quotients de mortalité par âge, projetés | 2026-2125 | INSEE, projections de population 2026, hypothèse centrale, convertis à l'âge exact |
| Quotients de mortalité par âge | 1986-2024 | Eurostat |
| Quotients de mortalité par âge | 1899-1985, et 95-104 ans jusqu'en 1997 | INED, tables de Vallin et Meslé |
| Plafond de la Sécurité sociale | 2002-2025 | INSEE |
| Valeurs du point de l'Ircantec | 1971-2021 | Caisse des dépôts, qui gère le régime |
| Valeurs du point des avocats | 2017-2026 | CNBF, ses barèmes annuels |
| Valeur du point des professions libérales | 2021-2025 | CNAVPL, ses recueils statistiques |
| Taux des deux tranches du régime de base des libéraux | 2020-2026 | CNAVPL, le tableau des cotisations de ses recueils |
| Valeur du point de la complémentaire agricole | 2005-2024 | code rural D. 732-166, base LEGI de la DILA |
| Minimum contributif et plafond d'écrêtement | ancres 2007-2014 | code de la sécurité sociale, base LEGI de la DILA |
| Âge d'ouverture et coefficient de minoration, par génération | 1900-1975 | code de la sécurité sociale `D. 161-2-1-9` et `R. 351-27`, base LEGI |
| Durée d'assurance requise, par génération | 1958-1975 | code de la sécurité sociale `L. 161-17-3`, base LEGI |
| Bornes du départ pour carrière longue | depuis 2023 | code de la sécurité sociale `L. 351-1-1` et `D. 351-1-1`, base LEGI |
| Valeurs du point de l'Agirc | 1947-2018 | Agirc-Arrco, sa compilation des valeurs de point |
| Valeurs du point du RAFP | 2005-2026 | ERAFP, dont le conseil d'administration les fixe |
| Point d'indice de la fonction publique | 1996-2027 | décret n° 85-1148, article 3, base LEGI |
| SMIC horaire | 1997-2017, sauf 2002 | décrets de relèvement du SMIC, base LEGI |
| Valeurs du point de l'Arrco, et de l'UNIRS qui en tient lieu avant 1999 | 1999-2018 et 1961-1998 | Agirc-Arrco, la même compilation |
| Durée maximale prise en compte par la proratisation, par génération | avant 1944 à 1947 | code de la sécurité sociale `R. 351-6`, base LEGI |
| Années retenues au salaire annuel moyen, par génération | avant 1934 à 1948 | code de la sécurité sociale `R. 351-29-1`, base LEGI |
| Durée d'assurance requise, générations 1953-1957 | 1953-1957 | décrets d'application des lois de 2003 et de 2010, base LEGI |
| Contribution employeur de la CNRACL | 1993-2028 | décret n° 91-613, article 5 II, base LEGI |
| Contribution employeur de la CNRACL | 1984-1988 | décret n° 47-1846 du 19 septembre 1947, article 3, base LEGI |
| Montant du minimum vieillesse (ASPA) | ancres 2006-2020 | code de la sécurité sociale `D. 815-1`, base LEGI |
| Durée d'assurance requise, générations 1934-1942 | 1934-1942 | code de la sécurité sociale `R. 351-45` II, base LEGI |
| Minimum garanti, traitement de référence | 2004 et année courante | Service des retraites de l'État |
| Décote de la fonction publique, coefficient et âge d'annulation | 2006-2019 | loi n° 2003-775, article 66 III, base LEGI |
| Barème du minimum garanti, montée en charge | 2004-2013 | loi n° 2003-775, article 66 V, base LEGI |
| Heures de SMIC à cotiser pour valider un trimestre | 1972 et 2014 | code de la sécurité sociale `R. 351-9`, base LEGI |
| Plafond de la Sécurité sociale | 1963, 1965-1981, 1984, 1987, 1988, 1990-1993, 1996-2001 | décrets portant fixation du plafond, base **JORF** |
| Contribution employeur de la SNCF (T1 + T2) | 2007-2011 | arrêtés annuels du taux T1 (**JORF**) et décret n° 2007-1056, article 2 IV (LEGI) |

Ce qu'**OpenFisca-France** garde, ce sont les périodes que le *Journal officiel*
lui-même ne rend pas : le plafond de la Sécurité sociale des années dont la
notice ancienne ne porte pas le montant de janvier, le point d'indice d'avant
1996, le SMIC d'avant 1997 et d'après 2017, le barème du minimum garanti. Ce
sont des transcriptions, pas des sources primaires : elles plafonnent au niveau
`haute`.

**Le reste est désormais lu dans le décret qui le fixe.** Le SMIC et le point
d'indice ne sont pas des articles de code — le premier est relevé par un décret
annuel, le second par l'article 3 du décret du 24 octobre 1985 —, mais la base
LEGI garde les uns et les autres, datés. Là où la chaîne des textes est
complète, la valeur passe à `certifiee` ; là où le dump en saute un, l'année
reste à la transcription plutôt que d'être devinée. C'est le cas de 2002 pour le
SMIC, dont l'arrondi en euros — <!--chiffre:cellule(data/reference/macro/smic_horaire.csv:smic_horaire?annee=2002)-->6,67<!--/--> € et non <!--chiffre:illustration()-->6,6651<!--/--> € — vient d'un texte de
conversion absent de la base, et des années d'avant 1996 pour le point d'indice,
dont deux relèvements manquent.

**Le plafond de la Sécurité sociale a suivi le même chemin, et par l'autre
porte.** Il n'est pas dans LEGI, qui ne garde que les codes : il est dans le
*Journal officiel* lui-même, dont la DILA ouvre un second dump. La chaîne des
décrets y est complète depuis 1963, et **trente et une années d'avant 2002** en
sont lues, qui confirment la transcription à l'euro près. Ce qui reste dehors
tient à la rédaction et non à l'accès : avant 1963 le décret ne nomme pas
l'année qu'il commande, et sept années plus récentes ou bien n'ont pas de
notice, ou bien n'annoncent qu'un taux, ou bien laissent leur tableau en image.
`docs/limites.md` les dit une à une.

**Les valeurs du point de l'Agirc et de l'Arrco en venaient aussi, et elles
viennent désormais de la caisse qui les a décidées.** Elles pèsent, dans la
pension d'un salarié du privé, plus lourd que tous les autres barèmes réunis, et
la fédération publie chaque automne l'historique complet des siens — le régime
unifié depuis 2019, l'Agirc depuis 1947, l'Arrco depuis 1999, et les caisses
qu'elle a fédérées, dont l'UNIRS dont le barème tient lieu de point Arrco avant
l'unification. Ces <!--chiffre:lignes_csv(data/reference/regimes/valeurs_point.csv?regime=agirc|arrco|unirs|agirc_arrco&fiabilite=certifiee)-->276<!--/--> valeurs sont donc lues chez le producteur, et le
recontrôle a confirmé la transcription à cinq centièmes de millime près — l'écart
tenant à ce qu'elle arrondissait la conversion en euros quand le document donne
le franc exact. Elles restent en outre recoupées à la série que l'INSEE publie
depuis 2001 : sur les 42 années communes, les deux ne divergent pas une fois.

```bash
python scripts/fetch/insee_bdm.py               # séries longues INSEE (BDM)
python scripts/fetch/oecd_esperance_vie.py      # espérance de vie à 65 ans
python scripts/fetch/eurostat_mortalite.py      # tables de mortalité par âge
python scripts/fetch/openfisca_plafond.py       # plafond ancien
python scripts/fetch/openfisca_cotisations.py   # taux de cotisation du RG, du public, des non-salariés
python scripts/fetch/openfisca_points.py        # valeurs du point, depuis 1947
python scripts/fetch/openfisca_point_indice.py  # point d'indice, minimum garanti
python scripts/fetch/dila_legi_point_indice.py  # point d'indice, dans son décret (index LEGI)
python scripts/fetch/dila_legi_smic.py          # SMIC, dans ses décrets (index LEGI)
python scripts/fetch/dila_legi_duree_requise.py # durée requise 1953-1957 (index LEGI)
python scripts/fetch/dila_legi_cnracl.py        # contribution employeur CNRACL (index LEGI)
python scripts/fetch/dila_legi_decote_fonction_publique.py  # décote FP (index LEGI)
python scripts/fetch/dila_legi_minimum_garanti.py  # barème du minimum garanti, dans l'index LEGI
python scripts/fetch/erafp_valeurs_point.py     # valeurs du point du RAFP, par l'ERAFP
python scripts/fetch/cnav_baremes_rci.py        # valeurs du point RCI depuis 2024, par la Cnav
python scripts/fetch/jorf_plafond_securite_sociale.py  # plafond ancien, dans ses décrets (index JORF)
python scripts/fetch/sncf_contribution_employeur.py  # contribution SNCF, dans les deux index
python scripts/fetch/dila_legi_minimum_vieillesse.py  # montants de l'ASPA, seule et en couple, dans le code (index LEGI)
python scripts/fetch/cnav_minimum_vieillesse.py  # ASPA du couple entre les ancres, barèmes de la Cnav
python scripts/fetch/sre_minimum_garanti.py     # référence du minimum garanti, par le service qui la sert
python scripts/fetch/cdc_ircantec.py            # barèmes Ircantec, par son gestionnaire
python scripts/fetch/cnbf_baremes.py            # valeurs du point des avocats
python scripts/fetch/cnavpl_recueils.py         # valeur du point des libéraux
python scripts/fetch/dila_legi_msa.py           # point agricole (index LEGI)
python scripts/fetch/dila_legi_minimum_contributif.py   # minimum contributif (index LEGI)
python scripts/fetch/dila_legi_parametres_retraite.py   # âges, durées, décotes, carrière longue (index LEGI)
python scripts/fetch/ined_vallin_mesle.py       # quotients de mortalité d'avant 1986
python scripts/fetch/eurostat_hicp.py           # contrôle croisé de l'inflation
python scripts/veille_droit.py                  # d'abord : les règles à relire, dans la carte (data/reference/regles/)
python scripts/fetch/openfisca_regime_general.py  # contre-expertise du scénario 1 : régime général
python scripts/fetch/openfisca_fonction_publique.py  # la même, pension civile (État, CNRACL)
python scripts/fetch/openfisca_arrco.py         # la même, Arrco 1999-2018
python scripts/fetch/openfisca_agirc.py        # la même, Agirc des cadres
python scripts/fetch/openfisca_ircantec.py     # la même, Ircantec des non-titulaires
python scripts/fetch/openfisca_minimum_contributif.py  # montants du minimum contributif
python scripts/fetch/openfisca_parametres_generation.py  # durée requise, âge d'annulation, par génération
python scripts/fetch/cnav_revalorisation_salaires.py  # revalorisation des salaires portés au compte
python scripts/fetch/agirc_arrco_valeurs_point.py  # valeurs du point, par la fédération

python scripts/fetch/dila_index.py jorf --recuperer   # l'index plein texte du JO, publié (1 min)
python scripts/fetch/dila_index.py legi --recuperer   # le même pour LEGI
python scripts/fetch/dila_cherche.py jorf 'plafond NEAR("securite sociale") FRS' --jusqu 1981

python scripts/verifier_donnees.py              # confronte, sans rien écrire
python scripts/verifier_donnees.py --appliquer  # aligne sur la source et certifie
```

> **Chercher dans le Journal officiel sans le retélécharger.** Les scripts
> `dila_legi_*` et `jorf_*` lisaient le dump global de la DILA en flux — une
> demi-heure par passe, pour un dump qui n'a pas changé depuis
> juillet 2025 ; ils lisent l'index depuis le 17 septembre 2026, `--dump`
> gardant l'ancienne voie. `scripts/fetch/dila_index.py` construit une fois
> une base SQLite FTS5 du champ social du JORF et de LEGI (titres et textes,
> tenue à jour par les incréments quotidiens), publiée comme fichier de la
> release `index-dila` du dépôt par le workflow GitHub Actions `index-dila.yml`
> (chaque lundi, ou à la demande) d'où `--recuperer` la rapatrie en une minute ;
> `dila_cherche.py` y répond en quelques millisecondes, par des extraits et
> non des textes entiers. La certification, elle, continue de lire le dump :
> l'index n'en garde que ce qui touche au champ du dépôt.

> **Ce qui reste saisi à la main :** le salaire moyen et la productivité
> d'avant 1950, les taux de cotisation d'avant 1967 et ceux des régimes autres
> que le privé, les montants servis des trois minima — transcrits de leur
> publication, et préférés à toute projection parce qu'ils disent ce qui a été
> payé — et les barèmes que personne ne publie en série. L'âge d'annulation de
> la décote, lui, n'est pas saisi mais CALCULÉ : l'article `L. 351-8` le définit
> comme l'âge d'ouverture majoré de cinq ans, et le vérificateur le recalcule à
> chaque exécution depuis la table certifiée.
> Les autres tables par génération, elles, ne sont plus saisies : elles sont
> lues dans le texte des articles du code, dans la base LEGI de la DILA.
> `docs/limites.md` dit, pour chaque limite restante, dans quel sens elle joue
> et de combien, et recense les sources essayées sans succès, pour éviter de les
> rechercher deux fois.
> Lire [`docs/limites.md`](docs/limites.md) avant de citer un chiffre.

---

## Organisation

```
data/
  sources.yaml                  manifeste des sources institutionnelles
  reference/
    macro/                      inflation, salaire moyen, productivité, plafond, PIB,
                                dépenses de retraite observées, ressources et solde
                                du système de retraite, pyramide des âges,
                                projections
    mortalite/                  espérances de vie et quotients par âge, observés et projetés
    regimes/                    les fiches de régime, un fichier par régime
                                nommé de son code, + schéma + valeurs du point,
                                et l'inventaire de tous les régimes (inventaire.yaml),
                                fabriqué depuis ces fichiers
    legislation/                âges et durées par génération, barèmes des
                                minima, décote de la fonction publique,
                                catégorie active et pension militaire,
                                carrière longue, contribution employeur des
                                régimes publics, profils d'affiliation,
                                prélèvements sur salaire hors retraite
  brut/                         téléchargements bruts, non versionnés
  derive/                       calibrations et journal de certification

src/retraite_notionnelle/
  config.py                     toutes les décisions de modélisation, en un seul endroit
  carriere.py                   description d'une carrière, trois niveaux de précision
  donnees/                      chargement, fiabilité, macro, mortalité, régimes,
                                courbe des taux sans risque et frais d'épargne retraite
  moteur/                       indexation, âge de référence, conversion, fusion, compte,
                                pilier de capitalisation obligatoire
  scenarios/                    système actuel (ses tables), comptes notionnels
  chronologie.py                la personne : ses faits datés, ses présomptions
  droit/                        le système actuel en étapes : la chronologie
                                préparée, les affiliations coordonnées, les
                                durées comptées, les droits acquis — le relevé
                                des droits —, puis la liquidation, une fonction
                                pure : le droit ouvert, chaque régime liquidé,
                                les compléments de tous les régimes, l'ASPA
  echeancier.py                 les événements dans l'ordre des dates : le départ
                                liquidé, puis les pensions menées à l'échéance
  journal.py                    l'état de l'échéancier, où l'on ajoute sans effacer
  pilote.py                     ce que le droit ne décide pas : l'âge de départ des cas types
  simulateur.py                 façade et restitution
  remuneration.py               la fiche de paie d'un actif : coût du travail,
                                revenu brut, revenu net, en quatre profils —
                                la seule grandeur du dépôt qui ne soit pas
                                une pension
  restitution.py                ce que la proposition rend au salaire
                                sur les impôts qu'elle n'encaisse plus,
                                et ce qu'elle éteint en dette
  castypes.py                   cas général
  cout.py                       ce que chaque système a coûté, coûterait,
                                et le solde qu'il laisserait
  contexte.py                   le centre du coût : les données de la fabrique,
                                et le jeu de règles sous lequel elle calcule
  web/
    site.py                     le site lu depuis le Python, par node : ses
                                pages et ses modules, pour les tests et la prose

proposition/                    ce qui n'est qu'au parti, rangé comme à la racine : le
                                scénario 6, ses couches et ses fiches (data/), ses
                                études (scripts/), ses documents (docs/), dont le
                                chiffrage de la proposition, année par année ;
                                le mode d'emploi est dans LISEZ-MOI.md

index.html                      l'accueil du site, écrit tout fait par scripts/construire_pages.py
simuler/ cout/ risque/ ...      les neuf autres pages, chacune son index.html, faite de même
sitemap.xml                     le plan du site, que lisent les moteurs de recherche
neutre/                         l'édition sans le parti : huit pages, faites de même
.nojekyll                       servir les fichiers sans transformation
moteur/                         ce que le navigateur charge, et rien d'autre
  donnees.json                  séries, tables, régimes et inventaire (produit par script)
  style.css                     la feuille de style, écrite une fois
  theme-neutre.css              les couleurs de l'édition neutre
  js/                           moteur d'une carrière, qui fait foi, et texte du site,
                                écrit une fois : sans bibliothèque ni étape de build

docs/
  carte_du_depot.md             la vue d'ensemble, en schémas, et où suivre l'avancement
  methodologie.md               ce que le modèle calcule, et pourquoi ainsi
  limites.md                    ce qu'il ne calcule pas, et ce qui reste à certifier
  comptes_notionnels.md         la théorie : ce qu'est un compte notionnel, et d'où vient chaque règle
  veille_droit.md               comment le scénario 1 reste le droit applicable : le registre, le script, la règle

tests/                          les tests : python -m pytest, et -m rapide en travaillant
  temoins/                      chiffres et pages figés depuis le JavaScript du site,
                                et les relevés d'OpenFisca-France-Pension qui
                                servent de contre-expertise au scénario 1
  js/                           le portage rejoué contre ces témoins (node --test)
```

---

## Principales options

Ce sont les champs de `Parametres`. Le formulaire du site les expose sous
« Options de modélisation », et l'adresse de la page les porte tous : une
simulation se cite telle quelle.

```python
mode_indexation        ModeIndexation.{TRIPLE_LOCK_INVERSE
                       | TRIPLE_LOCK_INVERSE_NOMINAL | MEDIANE_TROIS_TAUX
                       | MOYENNE_TROIS_TAUX | REVALORISATION_PORTEE_AU_COMPTE
                       | PRIX | SALAIRES | MASSE_SALARIALE | PIB_NOMINAL}
                       défaut : MASSE_SALARIALE
lissage_indexation     moyenne glissante appliquée à la règle choisie (défaut 1,
                       aucun lissage). PIB_NOMINAL lissé sur 5 ans est la règle
                       italienne
mode_age_reference     ModeAgeReference.{CLIQUET_LEGAL
                       | CLIQUET_PUIS_ESPERANCE_VIE | LEGAL_SANS_CLIQUET
                       | FIXE_APRES_BASCULE}   défaut : FIXE_APRES_BASCULE
age_conversion_droits_acquis  AgeConversionDroitsAcquis.{REFERENCE | LIQUIDATION}
part_cotisation        PartCotisation.{SALARIALE | TOTALE | TOTALE_ALIGNEE}
contribution_etat      ContributionEtat.{RETRAITE_SEULE | ENTIERE}
                       (défaut : RETRAITE_SEULE ; ne joue que sous TOTALE)
table_conversion       TableConversion.{UNISEXE | PAR_SEXE}
scenario_projection    cor_reference | cor_productivite_basse
                       | cor_productivite_haute   (défaut : cor_reference,
                       scénario de référence du COR, productivité 0,7 %)
annee_bascule          année où commence la réforme (défaut 2026)
annee_euros_constants  année des euros constants (défaut 2026)
fiabilite_minimale     refuse de calculer sous un certain niveau de fiabilité
```

`Comparaison.dictionnaire()` donne le résultat en structure de données plutôt
qu'en tableau — c'est ce que la page publie sous « Les résultats complets en
JSON ».

---

## Tests

```bash
python -m pytest
```

Sans cible, la suite se répartit d'elle-même sur les cœurs (pytest-xdist) ;
avec une cible — un fichier, un test —, elle tourne en série, ce qui est plus
lisible pour un seul test.

Les tests couvrent le chargement et la fiabilité des données, la
règle de certification, la calibration des tables de mortalité et sa concordance
avec les tables observées, les propriétés du moteur (monotonie du diviseur,
cliquet de l'âge de référence, règles de fusion), le comportement des scénarios,
le rendu des pages et la fraîcheur de ce que charge le site. Leur nombre, qui
change à chaque session, ne s'écrit plus ici : `python scripts/tableau_de_bord.py
--cout` l'affiche. Aucun test n'accède au réseau : les sources sont simulées.

Une vingtaine d'entre eux tiennent l'accessibilité : contrastes mesurés dans les
deux thèmes, titres et en-têtes de ligne des tableaux, étiquettes et groupes du
formulaire, zones défilantes atteignables au clavier, absence d'information
enfermée dans une infobulle, et focus reposé après chaque rendu. Le site ne
déclare plus son accessibilité — cette déclaration appartient à l'éditeur du
site d'accueil —, mais il continue de la mesurer à chaque modification : une
promesse écrite se périme, ces contrôles-là non.

Une douzaine d'entre eux lancent `node` pour rejouer le calcul côté
JavaScript — les cas-témoins figés, des carrières et des pages tirées au
hasard, les refus de saisie, les pictogrammes ; ils sont ignorés si `node` est
absent. On peut exécuter les témoins seuls :

```bash
node --test tests/js/moteur.test.js
```

---

## Licence

Le code est sous licence Apache 2.0 ; les infographies, graphiques, tableaux
et textes que le site affiche sont sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.fr)
(reprise et adaptation libres, à condition de citer le site et de republier
toute version modifiée sous la même licence) ; le nom et le logo du Parti
Libéral Français ne sont couverts par aucune des deux — voir [LICENSE](LICENSE).
Les données publiques référencées restent
soumises aux licences de leurs producteurs respectifs (licence ouverte Etalab
pour la plupart), qui imposent toutes la citation de la source : elle est dans
[`data/sources.yaml`](data/sources.yaml), valeur par valeur.
