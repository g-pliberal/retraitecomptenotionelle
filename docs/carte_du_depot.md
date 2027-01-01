# Carte du dépôt

Une vue d'ensemble, en schémas : d'où viennent les chiffres, ce qui se passe
pendant une visite du site, comment se bâtissent les six scénarios, et comment
un changement arrive en ligne. Elle ne dit rien que d'autres documents ne
disent en détail (l'architecture, `docs/architecture.md` ; le tableau de bord,
`docs/etat.md` ; la feuille de route, `docs/feuille_de_route.md`) : elle est
là pour s'y retrouver, et dit en bas où suivre l'avancement.

Ce n'est pas une page du site : le simulateur ne la charge pas et n'y renvoie
nulle part. Elle reste juste d'elle-même. Ses chiffres sont ancrés, et GitHub
les recalcule à chaque envoi ; `tests/test_carte_du_depot.py` vérifie que les
fichiers qu'elle cite existent, que ses adresses sont celles du site et que
ses scénarios sont ceux des univers de droit (partie 3). Un fichier renommé,
une page ou une couche de plus, et ce test demande à la carte de suivre.

## Les six zones

| Zone | Où | Ce qu'on y trouve |
|---|---|---|
| Données | `data/` | Ce que le modèle sait du droit et de l'économie : les fiches de règles, les régimes, les séries, les scénarios. En YAML et en CSV, chaque valeur rattachée à sa source. Consignes : `data/CLAUDE.md`. |
| Modèle | `src/` | Le coût, que seule la fabrique calcule, en Python ; ce que le Python garde du moteur, les chargeurs du paquet et les types du pont (note de décision 0006) ; les règles du moteur d'une carrière n'y sont plus, le JavaScript seul les écrit (action 161). Consignes : `src/CLAUDE.md`. |
| Site | `index.html` et un dossier par page (`cout/`…), `moteur/` | Les dix pages toutes faites, le moteur d'une carrière en JavaScript, qui fait foi, le texte des pages, la feuille de style : des fichiers servis tels quels, sans rien à construire. Consignes : `moteur/CLAUDE.md`. |
| Atelier | `scripts/`, `tests/`, `.github/` | Ce qui fabrique et vérifie : le paquet de données, les témoins, les tests, la publication. |
| Proposition | `proposition/` | Ce qui n'est qu'au parti, rangé comme à la racine : le scénario 6, ses couches et ses fiches, ses études, ses documents. Les scénarios 1 à 5 se lisent sans lui. Mode d'emploi : `proposition/LISEZ-MOI.md`. |
| Hors du dépôt | | Les sources officielles, les visiteurs du site, et les sessions Claude qui font le travail. |

Dans les schémas, le bord d'une boîte dit sa zone : vert pour les données,
bleu pour le modèle, cyan pour le site, rose pour l'atelier, gris hors du
dépôt.

## 1. D'où viennent les chiffres

```mermaid
flowchart LR
  sources["Sources officielles<br/>Légifrance, INSEE, DREES,<br/>COR, CNAV, OpenFisca…"]
  donnees["Données de référence<br/>data/<br/>règles, régimes, séries,<br/>univers et couches"]
  python["Modèle Python<br/>src/<br/>le coût, les chargeurs"]
  paquet["Paquet de données<br/>moteur/donnees.json<br/>coût calculé d'avance compris"]
  temoins["Témoins et tests<br/>tests/temoins/"]
  jumeau["Moteur JavaScript<br/>moteur/js/<br/>il fait foi"]
  pages["Texte des pages<br/>pages.js, edition.js,<br/>gabarit.js, style.css"]
  toutes["Pages toutes faites<br/>index.html et un dossier par page,<br/>construire_pages.py"]
  site["Site en ligne<br/>servi par GitHub Pages,<br/>calcule dans le navigateur"]

  sources -->|"relevées, citées"| donnees
  donnees -->|"lues"| python
  python -->|"construire_donnees.py"| paquet
  paquet -->|"chargé une fois"| site
  jumeau -->|"simule les témoins, par le pont"| temoins
  pages -->|"figées elles aussi"| temoins
  temoins -->|"lus par les tests"| python
  jumeau -->|"calcule"| pages
  pages -->|"écrites d'avance"| toutes
  toutes -->|"servies"| site
  pages -->|"recalculées si les réglages changent"| site

  classDef z_dehors stroke:#8a9a97,stroke-width:2px
  classDef z_donnees stroke:#4f9a2b,stroke-width:2px
  classDef z_modele stroke:#4a78d6,stroke-width:2px
  classDef z_site stroke:#129bb8,stroke-width:2px
  classDef z_atelier stroke:#c9506d,stroke-width:2px
  class sources z_dehors
  class donnees z_donnees
  class python z_modele
  class paquet,temoins z_atelier
  class jumeau,pages,toutes,site z_site
```

Le modèle Python lit les données et fabrique le paquet que charge le site,
`moteur/donnees.json`
(<!--chiffre:poids(moteur/donnees.json)-->5 906<!--/--> Ko, par
`scripts/construire_donnees.py`). Les témoins, dans `tests/temoins/`, le
moteur JavaScript les simule, par le pont (`scripts/construire_temoins.py`).
Le moteur d'une carrière n'a plus qu'un exemplaire, en JavaScript : ses
jumeaux Python sont partis (action 161). Les témoins le tiennent :
<!--chiffre:entrees(tests/temoins/simulations.json:)-->1076<!--/--> simulations
complètes, que le portage refait à l'octet (`tests/test_pont.py`), et
<!--chiffre:entrees(tests/temoins/pages.json:)-->88<!--/--> pages figées, que
`node --test` rejoue ;
<!--chiffre:portage(valeurs)-->203 992<!--/--> nombres comparés, dont
<!--chiffre:portage(identiques)-->100,0<!--/--> % identiques au bit près.

Une exception, voulue : le coût pour toute la population ne se calcule qu'en
Python. Il voyage tout fait dans le paquet (`data/derive/agregats.json`), et
le site le lit sans le recalculer (`moteur/js/agregats.js`).

## 2. Une visite sur le site

```mermaid
flowchart LR
  adresse["L'adresse<br/>simuler/#…"]
  faite["Page toute faite<br/>le HTML servi à cette adresse"]
  releve["Relevé de carrière<br/>du visiteur, lu sur place"]
  paquet["Paquet de données<br/>moteur/donnees.json"]
  routeur["Routeur<br/>moteur/js/routeur.js, puis<br/>rendre() de pages.js"]
  simuler["Simuler<br/>saisie.js lit et vérifie"]
  agregees["Coût, Carrières types,<br/>Droits non cotisés"]
  texte["Programme, Pourquoi changer,<br/>Partager, Le saviez-vous ?,<br/>Les régimes de retraite, Méthode et sources"]
  simulateur["Simulateur<br/>simulateur.js, six scénarios"]
  agregats["Tables du coût<br/>agregats.js, lues sans recalcul"]
  ecran["Page affichée<br/>gabarit.js, style.css"]

  adresse -->|"le chemin"| faite
  faite -->|"animée par"| routeur
  adresse -->|"le #, lu à chaque changement"| routeur
  paquet -->|"chargé à la demande,<br/>devient le Contexte"| routeur
  routeur -->|"simuler/"| simuler
  routeur -->|"cout/, cas-types/, avantages/"| agregees
  routeur -->|"les autres adresses"| texte
  simuler -->|"carrière et réglages"| simulateur
  agregees -->|"lisent"| agregats
  simulateur -->|"montants"| ecran
  agregats -->|"chiffres"| ecran
  texte -->|"texte et graphiques"| ecran
  releve -->|"remplit le formulaire"| adresse
  ecran -->|"un lien, un réglage, Calculer"| adresse

  classDef z_dehors stroke:#8a9a97,stroke-width:2px
  classDef z_site stroke:#129bb8,stroke-width:2px
  classDef z_atelier stroke:#c9506d,stroke-width:2px
  class releve z_dehors
  class paquet z_atelier
  class adresse,faite,routeur,simuler,agregees,texte,simulateur,agregats,ecran z_site
```

Le site n'a pas de serveur de calcul. Chaque page arrive toute faite, pour ses
réglages par défaut (`scripts/construire_pages.py` l'écrit depuis
`moteur/page.html` et le texte de `moteur/js/pages.js` : l'accueil à la racine, les huit
autres chacune dans son dossier, avec `sitemap.xml`) : le serveur la sert à son
adresse, `cout/`, sans réglage, avec en tête le style qui la touche
(`scripts/feuille_de_page.py`), et elle se lit sans le moteur. Le routeur
l'anime ; il ne charge le moteur — son code, `moteur/js/saisie.js`,
`moteur/js/pages.js` et ce qu'ils importent, puis le paquet de données — que
pour ce que la page toute faite ne porte pas, une carrière ou des réglages
derrière le `#`. Le navigateur du visiteur fait alors le reste ; rien de ce
qu'il saisit ne quitte sa machine.
Le visiteur, sa carrière et ses réglages, vit derrière le `#`, que le
navigateur ne transmet à aucun serveur
(`#naissance=1965-03-01&sexe=H`, derrière `simuler/`) : l'adresse porte toute
la simulation, elle se cite et se partage telle quelle. Les adresses du site sont sa surface publique
(`docs/architecture.md`, annexe C) : elles ne changent pas sans note de
décision (`docs/decisions/0004-une-adresse-par-page.md`). Les anciennes, la
page derrière le `#` (`#/cout?indexation=prix`), et celles des deux pages
fondues, `#/trajectoire` et `#/donnees`, mènent à la nouvelle ou à ce qui les a
remplacées, par une redirection que fait le routeur
(`moteur/js/adresses.js`). Le relevé de carrière déposé par le visiteur se lit
dans le navigateur (`moteur/js/lecture-pdf.js`, `moteur/js/releve-lu.js`), sans
rien envoyer.

| Page | Adresse | Ce qu'elle montre | Calcul |
|---|---|---|---|
| Programme | `./` | L'accueil : la proposition, ce qu'elle change, les questions d'un électeur. | texte et paquet |
| Simuler | `simuler/` | Une carrière, saisie ou lue sur le relevé : les montants, le détail du calcul, l'écart décomposé règle par règle. | en direct |
| Coût | `cout/` | Ce qui rentre, ce qui sort, ce qui manque, et qui paie quoi. | précalculé |
| Pourquoi changer | `risque/` | Votre retraite sera-t-elle payée, et ce qu'en sait la recherche. | texte et paquet |
| Partager | `partager/` | Les chiffres du programme, en cartes à partager en image. | texte et paquet |
| Le saviez-vous ? | `saviez-vous/` | Des règles du système actuel, chacune avec son texte officiel. | texte et paquet |
| Les régimes de retraite | `regimes/` | Chaque régime de retraite et sa caisse : qui paie pour qui, comment on y gagne des droits, d'où vient son argent, qui décide. | texte et paquet |
| Carrières types | `cas-types/` | La grille des carrières types, génération par génération. | précalculé |
| Droits non cotisés | `avantages/` | Ce que le système donne sans cotisation, et ce qu'on paie sans rien recevoir. | précalculé |
| Méthode et sources | `methode/` | Comment le calcul se fait, la fiabilité des séries, les licences. | texte et paquet |

Les pages précalculées montrent toujours la référence : une adresse qui leur
porte d'autres réglages rend la référence, sous un encadré qui le dit.

Le même site se fabrique une seconde fois sans le parti : l'édition neutre, dans
`neutre/`. Elle s'ouvre sur le simulateur, compare le système actuel aux deux comptes
théoriques, et n'a ni Programme ni Partager ; ses sept autres pages gardent leur
adresse (`moteur/js/edition.js`). Aucun lien n'y mène et les moteurs de recherche ne la
retiennent pas, tant qu'elle n'a ni nom ni porteur (action 200).

## 3. Six scénarios, un seul droit réel

Chaque scénario est un univers de droit (`data/reference/univers/`) : le droit
réel, sur lequel se posent des couches (`data/reference/couches/`) qui
retirent, remplacent ou ajoutent des règles. Les scénarios 2 à 5 sont des
comptes notionnels théoriques, sans rien d'un programme ; le 6 est la
proposition du parti, dont l'univers, les couches et les fiches sont à part,
sous les mêmes noms, dans `proposition/data/reference/`. Le calcul ne la
connaît pas par son nom : elle se branche, une autre peut prendre sa place, et
sans elle il rend les mêmes scénarios 1 à 5. Ce qu'une couche ajoute a sa
fiche — celles de la théorie sont dans `data/reference/regles/theorie/` —, et
chacune cite son propre texte. Une variante s'écrit en couche, jamais dans
le code, et le moteur refuse ce qu'il ne sait pas calculer.

| Couche, dans l'ordre où elle se pose | 1 actuel | 2 rétroactif | 3 prospectif | 4 rétroactif et patronal | 5 prospectif et patronal | 6 proposition |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| `droit_reel` : le droit en vigueur, toutes ses fiches | ● | ● | ● | ● | ● | ● |
| `contributif_seul` : la liquidation fictive à la bascule, sans les droits non cotisés | | | ● | | ● | |
| `valorisation_des_droits_acquis` : le droit réel jusqu'à la bascule, puis ses droits convertis en capital | | | ● | | ● | |
| `comptes_notionnels` : les cotisations portées au compte, revalorisées, puis converties en rente | | ● | ● | ● | ● | ● |
| `part_patronale` : la cotisation de l'employeur portée au compte avec celle du salarié | | | | ● | ● | ● |
| `regime_unique` : tous les régimes fondus en un à la bascule ; aux scénarios 2 à 5, chacun garde ses taux | | | | | | ● |
| `taux_unique` : <!--chiffre:mesure(parametre?nom=taux_cotisation_liberal)-->18<!--/--> % pour tous, à compter de la bascule | | | | | | ● |
| `capitalisation_obligatoire` : <!--chiffre:mesure(parametre?nom=taux_capitalisation_obligatoire)-->5<!--/--> points obligatoires et <!--chiffre:mesure(parametre?nom=taux_capitalisation_volontaire)-->5<!--/--> volontaires, capitalisés | | | | | | ● |
| `garantie_vieillesse` : la garantie qui remplace le minimum vieillesse | | | | | | ● |
| `age_legal_de_la_proposition` : l'âge légal des départs à compter de la bascule | | | | | | ● |
| `transition_des_pensions_en_cours` : les pensions déjà servies, par cinquièmes, chaque caisse à sa date | | | | | | ● |
| `fonds_des_mauvaises_annees` : <!--chiffre:mesure(parametre?nom=taux_fonds_mauvaises_annees)-->1<!--/--> % de chaque pension du compte, mis de côté pour l'année où la masse salariale recule | | | | | | ● |

Lecture : le scénario 4 est le droit réel, plus les comptes notionnels, plus
la part patronale. L'ordre compte : posée au-dessus de la valorisation des
droits acquis, la couche des comptes notionnels n'agit qu'à compter de la
bascule, en <!--chiffre:mesure(parametre?nom=annee_bascule)-->2026<!--/-->
par défaut. C'est toute la différence entre le 2, rétroactif depuis
l'origine, et le 3, prospectif.

### Deux façons de calculer une pension

```mermaid
flowchart LR
  subgraph s1["Droit en vigueur (1)"]
    direction TB
    chrono["Chronologie<br/>la personne, ses faits datés"]
    preparer["Préparer<br/>présomptions, dates"]
    coordonner["Coordonner<br/>régimes successifs, étranger"]
    compter["Compter<br/>trimestres, services, enfants"]
    acquerir["Acquérir<br/>points, salaires portés au compte"]
    releve["Relevé des droits"]
    ouvrir["Ouvrir le droit<br/>âge légal, taux plein"]
    liquider["Liquider chaque régime<br/>décote, surcote"]
    completer["Compléter<br/>minimum, majorations, ASPA"]
    pension1["Pension, puis revalorisée"]
    echeancier["Échéancier<br/>relance tout à chaque événement"]
    chrono --> preparer --> coordonner --> compter --> acquerir --> releve
    releve --> ouvrir --> liquider --> completer --> pension1
    echeancier -.-> preparer
  end
  subgraph s2["Compte notionnel (2 à 6)"]
    direction TB
    cotisations["Cotisations<br/>réellement versées"]
    compte["Compte notionnel<br/>aucun capital placé"]
    revalorisation["Revalorisation<br/>masse salariale, par défaut"]
    conversion["Conversion<br/>capital ÷ espérance de vie"]
    pension2["Pension<br/>ni minimum ni majoration"]
    cotisations --> compte --> revalorisation --> conversion --> pension2
  end
  s1 -->|"3 et 5 : les droits acquis à la bascule, convertis en capital"| s2
```

À gauche, le droit en vigueur : on construit le relevé des droits, puis on
liquide, en lisant à chaque étape les fiches de la carte des règles
(`data/reference/regles/`) dans leur version en vigueur. Chaque étape est un
module du JavaScript (`moteur/js/droit/`). À droite, le compte notionnel : ce
qui a été cotisé, revalorisé, puis divisé par l'espérance de vie au départ
(`moteur/js/compte.js`). La garantie du
scénario 6 vient s'y ajouter.

## 4. D'une session à la mise en ligne

```mermaid
flowchart LR
  session["Session Claude<br/>lit son bloc Reprise,<br/>puis joue les tests<br/>de ce qu'elle change"]
  pousser["scripts/pousser.sh<br/>rattrape main, ne force jamais"]
  branche["Branche main<br/>sur GitHub"]
  tests["tests.yml<br/>regenerer.py, puis la suite complète"]
  robot["Commit du robot<br/>les fichiers refaits, si vert"]
  verdict["Le verdict<br/>.github/etat_suite.yaml"]
  pagesgh["GitHub Pages<br/>sert la racine de main"]
  suivante["Session suivante<br/>lit le verdict d'abord"]

  session -->|"hook Stop, à chaque fin de tour"| pousser
  pousser -->|"pousse"| branche
  branche -->|"déclenche"| tests
  tests -->|"publie"| robot
  robot -->|"commite"| branche
  robot -->|"écrit"| verdict
  branche -->|"sert"| pagesgh
  verdict -->|"hook SessionStart"| suivante
  suivante -.->|"l'étape d'après"| session

  classDef z_dehors stroke:#8a9a97,stroke-width:2px
  classDef z_site stroke:#129bb8,stroke-width:2px
  classDef z_atelier stroke:#c9506d,stroke-width:2px
  class session,suivante z_dehors
  class pousser,branche,tests,robot,verdict z_atelier
  class pagesgh z_site
```

Plusieurs sessions travaillent en parallèle, chacune sur sa zone, et publient
toutes sur `main` par `scripts/pousser.sh`, que le hook Stop lance à chaque
fin de tour (`.claude/settings.json`). Personne ne régénère à la main avant
d'envoyer : à chaque envoi, `.github/workflows/tests.yml` refait sur le
dernier `main` tout ce qui se fabrique (`scripts/regenerer.py`), puis lance
la suite complète ; `scripts/publier_fabrique.sh` commite le résultat sous
`github-actions[bot]` : les fichiers refaits si la suite est verte, le
verdict dans tous les cas. GitHub Pages sert la racine de `main` telle
quelle. Deux autres courses, à heure fixe, ne touchent pas à `main` :
`.github/workflows/index-dila.yml` tient l'index des textes de loi,
`.github/workflows/documents-apportes.yml` publie les documents que leur
licence permet de rediffuser.

## Suivre où en est le projet

Quatre endroits, dans cet ordre :

1. **Le verdict de la suite**, `.github/etat_suite.yaml` : écrit par GitHub
   après chaque envoi, affiché à l'ouverture de chaque session. Rouge, il se
   répare avant tout le reste.
2. **Le tableau de bord**, `docs/etat.md` : refait par GitHub à chaque envoi
   (`scripts/tableau_de_bord.py`). Sa partie 1 dit où l'on en est, la 2 ce
   qui ne va pas encore, la 3 les actions en cours et par quoi commencer.
3. **Les blocs « Reprise »** : `python scripts/reprise.py` imprime le
   sommaire des actions en cours de la feuille de route, une ligne chacune ;
   `python scripts/reprise.py 138`, pour une action, où elle en est et par
   quoi reprendre, avec ses dernières notes.
4. **Les notes d'étape**, `docs/feuille_de_route/<action>/` : une par étape,
   datée. Les actions closes passent dans `docs/archives/`.

L'inventaire compte
<!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire)-->140<!--/-->
régimes : <!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire?couverture=modelise)-->30<!--/-->
modélisés, <!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire?couverture=partiel)-->60<!--/-->
partiels, <!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire?couverture=a_modeliser)-->8<!--/-->
à modéliser, <!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire?couverture=hors_champ)-->37<!--/-->
hors champ et <!--chiffre:entrees(data/reference/regimes/inventaire.yaml:inventaire?couverture=routage)-->3<!--/-->
routages. Les autres comptes, ceux des fiches de règles et de leurs exemples
officiels, sont dans la partie 1 du tableau de bord.

## Où lire quoi

| Pour savoir… | Lire | Ou lancer |
|---|---|---|
| ce que le modèle calcule, et ce qu'il trouve | `README.md` | |
| comment le dépôt est construit, et où va chaque chose | `docs/architecture.md` : « L'essentiel », § 13, annexe C | |
| où en est le dépôt, ce qui ne va pas, ce qui reste | `docs/etat.md` | `python scripts/tableau_de_bord.py` |
| ce qui est en cours, et par où reprendre | `docs/feuille_de_route.md`, le bloc « Reprise » de chaque action | `python scripts/reprise.py`, puis `python scripts/reprise.py 138` |
| ce qu'une session a fait | `docs/feuille_de_route/<action>/` | `git log` |
| ce que le modèle ne calcule pas | `docs/limites.md` et `docs/limites/` | |
| comment le scénario 1 reste le droit en vigueur | `docs/veille_droit.md`, et `data/reference/legislation/journal_de_veille/` | `python scripts/veille_droit.py` |
| ce que veulent dire régime, caisse, cotisant, retraité | `docs/definitions.md` | |
| ce qu'est un compte notionnel, et d'où vient chaque règle des scénarios 2 à 5 | `docs/comptes_notionnels.md` | |
| ce qui n'est qu'au parti, et comment il se branche | `proposition/LISEZ-MOI.md` | |
| combien coûte la proposition | `proposition/docs/chiffrage_plf.md`, fabriqué | `python proposition/scripts/chiffrage_plf.py` |
| si la suite de tests est verte | `.github/etat_suite.yaml` | |
| les règles que suivent les sessions | `CLAUDE.md`, puis `src/CLAUDE.md`, `moteur/CLAUDE.md`, `data/CLAUDE.md`, `proposition/CLAUDE.md` et les règles de `.claude/rules/` | |
| ce qui a été fait et clos | `docs/archives/` | |

## Le vocabulaire du dépôt

- **Scénario 1, l'étalon** : le droit en vigueur à la date d'effet de la
  pension, tel que la caisse l'applique. Les cinq autres scénarios s'y
  comparent.
- **Fiche** : une règle du droit, dans `data/reference/regles/`, avec ses
  versions datées, les textes qui la fondent et ses exemples officiels.
- **Univers de droit, couche** : un scénario, c'est le droit réel plus des
  couches qui retirent, remplacent ou ajoutent des règles (partie 3).
- **La bascule** : l'année où la proposition entre en vigueur, réglable.
- **Relevé des droits** : ce qu'une demande de pension fait valoir (durées,
  points, salaires portés au compte), avant qu'on la liquide.
- **Liquider** : calculer la pension à sa date d'effet : ouvrir le droit,
  liquider chaque régime, compléter.
- **Échéancier** : il parcourt les événements d'une vie dans l'ordre des
  dates, et relance le calcul à chacun.
- **Jumeaux** : les deux exemplaires, JavaScript et Python, d'une même étape
  du moteur, sous les mêmes noms ; le JavaScript fait foi, et le Python le
  suit jusqu'au retrait de la paire (action 161), qui n'en ôte que les
  règles : les chargeurs du paquet et les types du pont restent en Python
  (note de décision 0006).
- **Paquet** : `moteur/donnees.json`, toutes les données que le site charge,
  coût précalculé compris.
- **Témoin** : un résultat figé, simulation ou page, que le moteur
  JavaScript doit retrouver à l'identique, au bit près.
- **Fichier fabriqué** : un fichier qu'un script écrit, jamais une personne :
  le paquet, les témoins, `docs/etat.md`, les tableaux du README. GitHub les
  refait après chaque envoi.
- **Chiffre ancré** : un nombre de la prose encadré d'un commentaire
  `<!--chiffre:…-->`, qu'une sonde recalcule à chaque fabrication.
- **Bloc « Reprise »** : le paragraphe de 150 mots au plus qui ouvre chaque
  action en cours, écrit pour qui n'a rien lu d'autre : où elle en est, par
  quoi reprendre.
- **Noyau** : les principes et les contrats de données (`docs/architecture.md`,
  § 13 et annexe C). Il ne change que par une décision écrite.
- **Présomption** : ce que le modèle suppose quand on ne le lui dit pas, par
  exemple des enfants nés aux
  <!--chiffre:valeur(data/reference/vocabulaire/valeurs.yaml:listes.presomptions.valeurs.naissance_des_enfants.valeur)-->30<!--/-->
  ans de l'assuré, et qu'il affiche toujours.
