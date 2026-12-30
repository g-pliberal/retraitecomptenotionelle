# Les définitions : régime, caisse, cotisant, retraité

À lire avant d'ajouter un régime, un effectif ou un compte, ou de diviser un
nombre par un autre. Dans les sources officielles, les mêmes mots désignent
des choses différentes, et deux chiffres justes peuvent se contredire. Ce
document fixe le sens que chaque mot a ici. Les décisions du propriétaire dont
il vient sont dans `docs/decisions/0010-les-definitions-des-regimes.md`.

Il dit la règle à suivre. La page « Les régimes de retraite » l'applique : ses
fiches, leur compte, leurs familles et leurs chiffres de tête. Ce qui reste à y
faire est à l'action 193 de `docs/feuille_de_route.md`.

## Trois réflexes

1. **Nommer l'objet** : un statut, un régime, un organisme, ou une ligne
   d'une publication ?
2. **Qualifier le chiffre** : qui il compte, à quelle date, dans quel champ,
   en quelle unité, selon quelle édition de quelle source. Ce qui manque
   s'écrit comme manquant, et ne s'estime pas en silence.
3. **Vérifier que deux chiffres se comparent** avant de les additionner, de
   les diviser ou de lire une évolution.

## Quatre objets à ne pas confondre

| Objet | Ce que c'est | Où il est |
|---|---|---|
| Statut | la situation professionnelle d'une personne à une date ; elle mène à un ou plusieurs régimes | `data/reference/legislation/affiliations.yaml` |
| Régime | un ensemble de règles de cotisation et de pension pour une population | un fichier de `data/reference/regimes/` |
| Organisme | la personne morale qui gère le régime ; dans la langue courante, la caisse | `data/reference/regimes/_gestionnaires.yaml` |
| Ligne statistique | le découpage d'une publication : un code de la DREES, une ligne des Comptes de la Sécurité sociale | les tableaux d'effectifs ; le bloc `caisse.chiffres` d'un régime, et `drees` dans `_gestionnaires.yaml`, disent lesquelles sont les siennes |

« Régime » désigne toujours les règles, jamais la caisse. Un policier et un
contrôleur aérien ont deux statuts et un même régime de base ; un salarié du
privé a un statut et deux régimes. Un organisme peut gérer plusieurs régimes.

Le `gestionnaire` répond du régime. L'`operateur` est l'organisme à qui il
confie la gestion quotidienne, quand il ne la fait pas lui-même : la Caisse
des dépôts pour la CNRACL, la Cnav pour le régime complémentaire des
indépendants. « Qui décide » (`decide`) et qui paie sont deux autres
questions.

Ne sont pas des régimes : une prestation (le minimum vieillesse, le minimum
contributif, la réversion), un secteur conventionnel, une catégorie active, une
épargne facultative, une retraite supplémentaire qu'un employeur ou une branche
achète à un assureur pour son personnel (France Travail pour les anciens agents
de l'ANPE, décret n° 99-528). L'inventaire en garde quelques-unes, pour que rien ne
manque, et le dit : l'allocation aux vieux travailleurs salariés (`avts`), que
le modèle calcule, ou la prestation de fidélisation des sapeurs-pompiers
volontaires, qui n'est pas non plus le régime qui indemnise leurs accidents.

**Une caisse de retraite supplémentaire**, au-dessus de la Sécurité sociale et
de l'Agirc-Arrco, a sa fiche quand la loi ou un accord l'impose, ou l'a imposée, à
tout un métier, et qu'elle a ses propres comptes : les employés d'avocats
(`kerialis`) ou de commissaires de justice (`carco`), les salariés agricoles, les
courses de chevaux. Celles d'une seule entreprise partagent une fiche
(`caisses_entreprise_fermees`) : elles ont fermé, et plusieurs paient encore. Les
retraites de branche que tient un assureur n'ont pas de fiche ; `docs/regimes.md`
les nomme.

Il n'y a pas « un » nombre de régimes. La liste officielle des régimes de base
(annexe 1 du PLFSS), les membres de l'Union Retraite, les codes de l'enquête
de la DREES et l'inventaire du dépôt ne comptent pas la même chose : un
nombre s'écrit avec ce qu'il compte.

**Le site n'en donne qu'un, partout le même** : celui des régimes en cours, une
fiche sans `role` chacun, avec, à côté, celui des régimes fermés
(`comptesDesRegimes`, dans `moteur/js/pages.js`). Les lignes de l'inventaire, où
sont aussi les régimes disparus, et les régimes que le simulateur calcule, où
sont aussi des disparus et des parts de régime, ne s'y écrivent jamais comme un
nombre de régimes sans dire ce qu'ils comptent.

**Une liste se vérifie contre les sources, pas contre nos fiches.**
`data/reference/regimes/_listes_officielles.yaml` recopie les listes
officielles, ligne à ligne, avec le régime qui répond à chacune ou la raison de
son absence. Deux lignes qui mènent à une même fiche demandent une raison
écrite : c'est ainsi que se voit une fusion à tort. Un régime qu'aucune ne nomme
s'y déclare, avec son texte. Une liste s'y recopie avant qu'on dise ce qu'elle
apprend : lue à l'œil, un sigle échappe.

**Aucune liste officielle n'est complète**, et le nombre du site ne change pas à
chaque recherche. Chaque octobre, l'annexe 1 du PLFSS, les Comptes de la Sécurité
sociale et le projet de budget se relisent ligne à ligne. Aucun des trois ne dit
les caisses de retraite supplémentaire : le Journal officiel de l'année se relit
aussi, sous « retraite professionnelle supplémentaire ». Ce que cette relecture
ajoute entre en une seule fois, fiches et compte ensemble. Entre deux mois
d'octobre, un nom croisé se cherche : s'il verse encore des retraites, il entre
aussitôt ; sinon, ou dans le doute, il se note dans `docs/regimes.md`.

## Ranger un régime

- **L'étage** (`etage`) : `base` ; `complementaire`, le deuxième étage
  obligatoire ; `integre`, quand une seule pension tient les deux rôles ;
  `additionnel`, un étage de plus, comme la RAFP ou l'ASV.
- **La famille.** La liste de référence est celle du simulateur : `prive`,
  `public`, `independant`, `agricole`, `special`, `outre_mer`, `elus`,
  `hors_emploi`. La fiche d'un régime en prend une que porte l'un de ses
  statuts ; une exception se déclare, avec sa raison.
- **L'ouverture.** Un régime **fermé** (`fermeture`) ne prend plus de nouveaux
  entrants, mais des affiliés peuvent y cotiser encore ; **éteint**
  (`extinction`), il n'existe plus ; **absorbé** (`integre_dans`), un autre
  sert ses droits. Le mois exact d'une fermeture est au statut
  (`entres_avant`).
- **Absorbé, garde-t-il une fiche ?** Oui, comme `part` du régime qui l'a repris,
  tant que ses droits se calculent encore à part : les points des artisans et
  des commerçants d'avant 1973 ont leur propre valeur. Non, si la reprise les a
  changés en droits de l'autre régime, une rente ou des trimestres : le Crédit
  foncier, la Compagnie générale des eaux, les chambres de commerce de Paris et
  de Roubaix.

## Compter les cotisants et les retraités

**Un cotisant** est une personne dont l'activité a donné lieu à un versement
au régime. Les sources le comptent dans l'année, en moyenne de l'année ou un
jour donné : le tableau dit laquelle. Un affilié sans activité dans l'année et
un micro-entrepreneur qui n'a rien facturé n'ont rien cotisé ; une source qui
les compte se signale.

**Un retraité** est une personne vivante au 31 décembre qui touche une pension
acquise par son propre travail : le « droit direct ». Celle qui touche une
réversion est une veuve ou un veuf, qu'on donne à côté. Quand la source ne
sépare pas les deux, on écrit **bénéficiaires**.

Pour un même régime, à la même date et dans la même source :

- tous les bénéficiaires = le droit direct + la réversion seule ;
- toutes les réversions = la réversion seule + ceux qui ont les deux.

Additionner le droit direct et toutes les réversions compte deux fois ceux qui
ont les deux. De même, additionner les régimes compte des pensions, non des
personnes : un retraité en touche souvent plusieurs. Seule la DREES publie un
nombre de personnes tous régimes confondus.

## Comparer des pensions moyennes

**La pension moyenne d'un régime** est ce qu'il verse, en moyenne, à chacun de
ses retraités de droit direct le 31 décembre : brute, minimum de pension
compris, sans la réversion ni la majoration pour trois enfants. C'est celle que
la DREES publie sous le nom d'« avantage principal de droit direct », et la
seule que montre une fiche ; Mayotte fait exception, et sa fiche le dit.

- **Ce n'est pas la retraite d'une personne.** Un retraité touche souvent
  plusieurs pensions : fin 2024, <!--chiffre:cellule(data/reference/regimes/pensions_moyennes.csv:pension?annee=2024&caisse=cnav)-->777<!--/--> € de la Cnav,
  mais <!--chiffre:cellule(data/reference/regimes/pensions_moyennes.csv:pension?annee=2024&caisse=tous_regimes)-->1 647<!--/--> € tous
  régimes réunis. La fiche écrit les deux.
- **Elle ne dit pas quel régime est généreux.** Une carrière courte dans un
  régime n'y laisse qu'une petite pension, et un étage n'est qu'une part de la
  retraite.
- **Deux années se comparent prix déduits**, par l'indice des prix de décembre,
  comme le fait la DREES. En euros de chaque année, presque toute pension monte.
- **Un autre montant du même régime** compte souvent autre chose : la pension
  avec ses majorations, celle des seuls nouveaux retraités, celle d'une carrière
  complète. Il ne prolonge pas la série.

## Trois règles pour diviser

1. **Une seule source par terme, et la même année.** Les cotisants viennent des
   Comptes de la Sécurité sociale, les retraités de l'enquête de la DREES
   auprès des caisses. Pour une complémentaire, la caisse donne ses cotisants.
   Quand l'une des deux sources manque, le rapport de la caisse la remplace, ou
   l'annexe 1 du PLFSS, si elle compte les mêmes personnes.
2. **Des retraités de droit direct.** Si la source ne donne que le total avec
   les veuves et les veufs, la fiche écrit « bénéficiaires ».
3. **L'année, et le mot « observé » ou « projeté », à côté de chaque
   chiffre.**

**Quand l'une des trois manque, on donne les deux nombres sans les diviser.**

Le rapport tiré de ces deux sources croise une moyenne de l'année (les Comptes)
et un compte au 31 décembre (la DREES). C'est le seul croisement admis
d'office, et la page le dit une fois ; tout autre se déclare sur la fiche.

La règle vaut pour les phrases et les graphiques comme pour le grand chiffre :

- **Le dernier chiffre observé passe en tête.** Les projections du Conseil
  d'orientation des retraites (COR) dessinent la courbe de l'avenir, et rien
  d'autre ; la page « Coût », qui projette, les garde.
- **Pas de recopie de la base vers la complémentaire**, ni l'inverse, sauf
  quand la loi affilie les mêmes personnes aux deux, et en le disant : les
  exploitants agricoles et les avocats.
- **Le rapport démographique du COR** divise des classes d'âge de la
  population. Ce n'est pas un nombre de cotisants par retraité. Un rapport dont
  les retraités sont comptés « en équivalent carrière complète » non plus.
- **Un régime fermé** se compare mal à un régime ouvert : sa fiche dit la
  fermeture à côté du rapport. Celui-ci ne baisse pas toujours ; il remonte si
  les retraités diminuent plus vite que les cotisants.
- **La RAFP** place l'argent de ses cotisants : ce rapport n'en dit rien.

## Quelle source pour quoi

| Besoin | Source | Dans le dépôt |
|---|---|---|
| cotisants d'un régime de base | Comptes de la Sécurité sociale, chaque octobre | `data/reference/regimes/effectifs_ccss.csv` |
| retraités d'un régime | DREES, enquête annuelle auprès des caisses, chaque printemps | `data/reference/regimes/effectifs_retraites.csv` |
| veuves et veufs qui n'ont que la réversion | la même enquête de la DREES | `data/reference/regimes/effectifs_reversions.csv` |
| bénéficiaires de réversion par régime, cumul avec une pension propre compris | DREES, Panorama 2026, fiche 3, tableau 2 complémentaire | `data/reference/regimes/stocks_reversion.csv` |
| ensemble des bénéficiaires de réversion, entrées et répartition par âge | DREES, Panorama 2026, fiches 3 et 5 | `data/reference/macro/reversion_drees.csv` |
| pension moyenne d'un régime, chaque année | la même enquête de la DREES, de 2004 à 2024 selon la caisse | `data/reference/regimes/pensions_moyennes.csv` |
| prix entre deux 31 décembre | INSEE, indice mensuel des prix à la consommation | `data/reference/macro/ipc_decembre.csv` |
| ce que ni l'une ni l'autre ne compte, ou compte depuis trop peu d'années | rapport de la caisse | `data/reference/regimes/effectifs_caisses_propres.csv`, `data/reference/regimes/effectifs_sections_cnavpl.csv` |
| projections par régime | COR, compléments au rapport annuel | `data/reference/regimes/cotisants.csv`, `data/reference/regimes/retraites_projetes.csv` |
| liste officielle des régimes de base | annexe 1 du PLFSS, chaque octobre | `data/reference/regimes/_listes_officielles.yaml` |
| règles et paramètres | les textes, sur Légifrance | `docs/veille_droit.md` |

Une édition nouvelle révise parfois une année passée : on cite l'édition dont
vient le chiffre, et on prend la plus récente. Une mise à jour par an suffit,
fin novembre, quand toutes ont paru : `effectifs_ccss.csv` et
`effectifs_caisses_propres.csv` se complètent à la main, une ligne par régime
et par année ; `scripts/fetch/drees_eacr.py`, puis
`scripts/verifier_donnees.py`, refont les trois fichiers de la DREES. La tête
des fiches suit d'elle-même la dernière année que les deux sources ont en
commun. Une année en retard ne bloque rien : les tests en avertissent.

**Deux sources en désaccord** : garder les deux, afficher celle que désigne ce
tableau, et ne jamais faire la moyenne. On cherche l'écart dans la définition
d'abord, dans la date ensuite, dans une erreur en dernier. Au-delà de cinq pour
cent, la fiche l'explique, ou dit qu'il reste inexpliqué.

## Les comptes

- **Ne pas mêler les périmètres** : le compte d'un régime, l'ensemble des
  régimes de base (les lois de financement), le système de retraite au sens du
  COR (base et complémentaires, sans la RAFP) et les administrations de
  sécurité sociale de la comptabilité nationale sont quatre ensembles
  différents.
- **Un solde nul ne prouve pas l'équilibre.** Quand l'État ou la Cnav comble le
  déficit d'un régime, on écrit qui paie et combien, jamais « excédent » ou
  « déficit ».
- **Un régime sans compte publié à part** porte la mention « inclus dans … »,
  jamais une part estimée sans le dire.
- **Une fiche par règlement qui a ses comptes** : les députés, les sénateurs et
  le personnel de chaque assemblée font quatre régimes. Quand personne ne
  publie à part les comptes de petits régimes voisins, une fiche les réunit et
  dit lesquels (`caisse.reunit`).
- **Les totaux.** Ceux que le dépôt additionne lui-même comptent les cinq
  départements d'outre-mer, et laissent à part les autres collectivités
  d'outre-mer et l'international. Un total publié garde le territoire de sa
  source, qu'on nomme.

## Les ruptures de série

Une variation qui tombe sur l'une de ces dates n'est pas d'abord un fait
démographique ou financier.

| Date | Ce qui change | Ce que cela fait aux séries |
|---|---|---|
| 1er janvier 1973 | artisans et commerçants alignés sur le régime général | les périodes d'avant restent en points |
| 1er janvier 2013 | les deux complémentaires des indépendants fusionnent (RCI) | les séries d'avant s'additionnent |
| 1er juillet 2017 | une seule pension pour les régimes alignés, pour les assurés nés depuis 1953 | moins de nouvelles pensions à compter, et de plus fortes à la MSA salariés |
| 1er janvier 2019 | l'Agirc et l'Arrco fusionnent | un cadre comptait dans les deux |
| 1er janvier 2020 | les indépendants entrent au régime général ; la SNCF ferme aux nouveaux | la Cnav change de code à la DREES, qui lui compte les indépendants dès 2019 |
| 1er novembre 2021 | la garantie de pension des chefs d'exploitation agricole est relevée, déjà retraités compris | la pension moyenne de leur complémentaire monte de moitié en un an |
| 1er janvier 2023 | les points des entrepreneurs du bâtiment, régime fermé en 1998, deviennent des points du RCI | quelques milliers de retraités de plus au RCI |
| 1er septembre 2023 | ferment aux nouveaux : RATP, industries électriques et gazières, clercs de notaires, Banque de France, CESE | les nouveaux cotisent au régime général et à une complémentaire |
| 1er janvier 2025 | la Cnav équilibre les régimes de la SNCF, de la RATP, des mines et de l'ex-SEITA, et l'État la rembourse | la subvention de l'État à ces régimes tombe à zéro |
| 1er janvier 2026 | le Fonds de solidarité vieillesse passe à la branche vieillesse | les comptes de la Cnav changent de contenu |

## Avant d'écrire

**Un régime de plus** : est-ce bien un régime, et non un statut, un organisme
ou une prestation ? Puis son étage, sa famille, ses dates et leurs textes, son
gestionnaire, les lignes statistiques qui le comptent, et ses statuts
(`data/reference/regimes/_schema.yaml` décrit chaque champ).

La fiche dit ce qu'elle décrit : `role`, dans son bloc `caisse`, marque un
régime fermé qui verse encore, un renvoi vers une autre fiche, une part de
régime ou une prestation ; absent, c'est un régime en cours. La page compte les
fiches par rôle, et l'inventaire compte les mêmes lignes
(`regimes_des_fiches`). Sa famille est celle du statut de ses affiliés ; une
exception s'explique dans `raison_de_la_famille`, sans quoi un test la refuse.

**Un chiffre de plus** : lire la note de champ de la source avant le chiffre ;
écrire en tête du tableau qui il compte et à quelle date ; quand personne ne le
publie, nommer la source cherchée (`cotisants_manquent`, `effectifs_manquent`)
plutôt que de laisser croire à un zéro.

**Une évolution** : passer d'abord par les ruptures ci-dessus.
