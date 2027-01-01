# Consignes de `moteur/` : le portage et le site

Claude Code les charge à la première lecture d'un fichier de `moteur/`, en
plus de `CLAUDE.md`. Le dossier porte deux zones : le portage JavaScript du
modèle et le site. Chaque étape s'écrit une fois, dans le langage de
l'endroit où elle tourne (principe 4, note de décision 0003) : ce que le site
calcule chez son lecteur, ici seulement. Le moteur d'une carrière fait foi
ici (note de décision 0005) : une règle s'écrit d'abord dans `moteur/js/`,
avec son test tiré de la source, et son jumeau Python, tant qu'il en a un, la
suit dans le même commit, au bit près des témoins (`src/CLAUDE.md`), jusqu'au
retrait de la paire (action 161, `python scripts/jumeaux.py <nom>`). Le
portage ne calcule que ce que le simulateur calcule, une carrière : le coût
n'y est pas, et Coût, Carrières types et Droits non cotisés lisent ce que le
Python en a fabriqué (`agregats.js`, `docs/architecture.md`, § 7.1). Un calcul
agrégé que le coût fait aussi ne s'écrit ici que si le lecteur peut en
changer le résultat, si le site chiffre d'autres cas que la fabrique ou s'il
appelle une règle du moteur, et le coût le demande alors au pont, par lot ;
sinon il se fabrique en Python, et le site le lit figé au paquet (notes de
décision 0006 et 0007). Le portage ne lit pas le YAML : le paquet qu'il lit, le Python le
fabrique par ses chargeurs, qui restent en Python au retrait de leur jumeau,
comme les types que le pont échange.

- **Le minimum contributif s'écrit en Catala** (action 198) : la règle est dans
  `catala/minimum_contributif/src/`, sous chaque article, et
  `droit/minimum-compile.js` est fabriqué par
  `catala/minimum_contributif/js/faire.sh`, à relancer après tout changement
  de ces sources (`LISEZ-MOI.md` de ce dossier : l'installer) ;
  `droit/minimum.js` seul l'appelle, et n'écrit aucune règle.
- **Une adresse par page** (action 174, note de décision 0004) : l'accueil est
  la racine du site, `index.html` ; chaque autre page est un dossier de son
  nom, qui porte son `index.html` (`cout/`, `simuler/`…). Le lecteur, sa
  carrière et ses réglages, est derrière le `#`, et un mot sans `=` y désigne
  une section. `moteur/js/adresses.js` lit les deux formes d'adresse, l'ancienne
  (`#/cout?indexation=prix`) comprise, et écrit la nouvelle ; le gabarit écrit
  chaque lien relatif à la page rendue (`lien`, `route`, `versLaPage`), et le
  routeur redirige les anciennes adresses.
- **Les dix pages sont écrites toutes faites, et fabriquées** : aucune ne se
  retouche. `scripts/construire_pages.py` met dans la coquille
  `moteur/page.html` le rendu de chaque page pour ses réglages par défaut — le
  titre, la description, l'adresse canonique de la copie du parti, le corps, le
  pied —, avec `sitemap.xml` ; `regenerer.py` les refait, `.gitattributes` les
  déclare fabriquées. On retouche `moteur/page.html`, `pages.js` ou
  `gabarit.js`, jamais une page. Chaque page porte en tête les règles de
  `moteur/style.css` qui peuvent la toucher (`scripts/feuille_de_page.py`) et
  ne demande avant de peindre que ses deux polices : la feuille entière suit
  sans bloquer (`media="print"`, rendue effective par son `onload` ou par le
  routeur), et `routeur.js` s'exécute après. Ni `modulepreload` ni
  préchargement du paquet : chaque octet demandé avant la peinture la retarde.
- **Le routeur anime la page, il ne la recalcule pas** (`hydrater`,
  `peutHydrater`, dans `routeur.js`) : il replie les tableaux, branche le
  formulaire, ouvre la section de l'adresse. Il ne prépare le moteur (le
  paquet de données, le simulateur : `moteur()`) que pour ce que la page toute
  faite ne porte pas — des réglages ou une carrière derrière le `#`, une saisie
  retenue à reprendre, un tracé qui ne convient plus à la colonne
  (`dessinConvient`) — et garde alors la hauteur de la page le temps du premier
  calcul. Une page recalculée perd sa marque `data-prerendu`.
- **Le site se fabrique dans deux éditions** (action 200, étape 4) : celle du
  parti, à la racine, et la neutre, dans `neutre/`, qui s'en tient au système
  actuel et aux deux comptes théoriques. Ce qui change de l'une à l'autre — le
  nom, la marque, le menu, l'accueil, l'adresse, la signature des images, les
  couleurs (`theme-neutre.css`), le scénario défendu — est dans `edition.js`.
  Dans `pages.js`, un passage qui parle de la proposition, ou qui plaide,
  s'écrit `surLaProposition(pourLeParti, pourLaNeutre)` ; un système se cherche
  dans `SCENARIOS_MONTRES`, jamais par son rang ; sans la proposition, ses
  résultats et sa fiche de paie sont nuls. `tests/test_editions.py` refuse un
  mot du parti dans la neutre et compare les montants des deux. Une édition se
  choisit au lancement : `data-edition` sur `<html>` dans le navigateur,
  `site("neutre")` en Python ; sans rien dire, c'est celle du parti.
- **Le moteur n'importe rien du site** (action 187, étape 2) : le site, c'est
  `pages.js`, `edition.js`, `gabarit.js`, `routeur.js` et `adresses.js` (`SITE`,
  dans `tests/test_moteur_a_part.py`) ; tout autre module de `moteur/js/` est du
  calcul et n'en importe aucun, même à la demande, et `pont.mjs` n'en charge
  rien. Une mise en forme que le calcul écrit aussi va dans `format.js`, que
  le gabarit reprend ; un module neuf du site s'ajoute à `SITE`.
- **Le calcul ne nomme pas la proposition** (action 200) : il la reconnaît à ce
  qu'elle ajoute au compte (`propositionBranchee`, `simulateur.js`), lit sa clé
  dans `simulateur.cleProposition`, `null` quand le paquet n'en porte pas, et
  rend sans elle les mêmes scénarios 1 à 5
  (`tests/js/proposition-branchee.test.js`). Seul le site la nomme.
- **Le démarrage n'importe que de quoi animer la page** (action 174, étape 5) :
  `routeur.js`, `adresses.js`, `cles.js`, `edition.js`, `gabarit.js`, `format.js`,
  `calendrier.js`. La saisie, le contexte, le texte des pages et la lecture du
  relevé s'importent à la demande (`lesModules`, que `moteur()` attend), et un
  geste qui s'en sert les attend d'abord. Une constante que le démarrage lit va
  dans `cles.js`, que `saisie.js` reprend ; `tests/test_demarrage.py` refuse
  tout import statique de plus.
- **Un tracé qui dépend de l'écran s'écrit deux fois** dans la page toute
  faite, pour une colonne de téléphone (<!--chiffre:tenu(test_les_constantes_du_pre_rendu_sont_celles_du_gabarit)-->360<!--/--> points) et pour le large (1040,
  schémas de front à 480, graphiques à la largeur de leur carte, la colonne
  moins ses deux retraits) ; `.variante-etroite` et `.variante-large`, dans la
  feuille de style, en montrent un seul (seuil de <!--chiffre:tenu(test_la_feuille_de_style_montre_un_seul_dessin_a_la_fois)-->800<!--/--> points). Un dessin
  convient à une colonne à <!--chiffre:tenu(test_un_dessin_convient_a_la_colonne_dans_la_tolerance)-->12<!--/--> % près (`tracesConviennent`) : au-delà, la
  fenêtre redessine la page par le moteur. `marquerLesTraces` ne sert qu'au
  générateur, qui retrouve ainsi chaque tracé.
- **Les exponentielles du moteur passent par `libm.js`** : `exp`, `log` et
  `pow`, au bit près de la libm de Linux, dont le Python tient les siennes ;
  jamais `Math.exp`, `Math.log` ni `**`, qui rendraient celles du navigateur,
  et les témoins cesseraient d'être identiques (`tests/test_libm.py`). Seuls
  la présentation et le relevé lu gardent celles du navigateur.
- **Le texte du site ne s'écrit qu'en JavaScript** : `moteur/js/pages.js`,
  `gabarit.js`, et `moteur/style.css`, sa propre source. Le Python le lit par
  `web/site.py`, qui le fait rendre par node ; les témoins de pages se refont
  par `construire_temoins.py`, après le paquet, et leur diff montre ce qu'une
  page a changé. Seules les pages dont le formulaire est le sujet le figent
  entier (`FORMULAIRE_ENTIER`) ; les autres n'en gardent que la balise.
- **Les mesures que l'accueil cite** (`MESURES_BLOCAGES`, dans `pages.js`) ne
  s'écrivent pas à la main : `proposition/scripts/mesures_accueil.py` les
  refait comme leurs tests, et GitHub les récrit à chaque fabrique (action
  163). Une mesure de plus s'y déclare, avec sa précision et son calcul.
- **Ce qu'un écran montre se vérifie dans un vrai navigateur** :
  `tests/test_ecrans.py` pilote Chromium à plusieurs largeurs, du plus petit
  téléphone au bureau — rien ne déborde ni ne défile en largeur, une légende
  touche son tracé, les quatre systèmes du simulateur tiennent dans un écran,
  aucun grand vide (action 173) ; l'onglet « Issues » de Chrome ne porte
  aucune alerte qu'`ALERTES_ADMISES` ne déclare avec sa raison. Un graphique
  se dessine à la largeur de la colonne, que `rendre` reçoit et pose au
  gabarit (`g.poserEcran`) ; les témoins sont rendus au large. Un tableau trop
  large ne défile pas : il se replie (`plierLesTableaux`, dans
  `moteur/js/routeur.js`).
- **Le lecteur règle l'affichage** (action 189, étape 7) : le panneau
  « Affichage » du bandeau (`panneauAffichage`, `REGLAGES_AFFICHAGE`, dans
  `gabarit.js`) pose la taille du texte, la police très lisible et
  l'espacement en attributs sur `<html>` (`data-taille`, `data-police`,
  `data-interligne`), que la feuille de style lit ; le navigateur les garde
  (`MEMOIRE_AFFICHAGE`), et le script d'en-tête de `moteur/page.html` les
  repose avant la première peinture. La taille grandit la racine : une taille
  s'écrit donc en `rem`, jamais en pixels, et ce qui ne doit pas grandir avec
  le texte — la largeur de la colonne, sa marge, le retrait d'une carte de
  figure — se compte en `--point`. Une carte à publier garde ses polices et
  son espacement, un tracé son espacement. `tests/test_ecrans.py` joue le
  panneau sur les dix pages, réglé au plus fort.
- **L'outillage d'audit d'interface** (Impeccable, Web Interface Guidelines,
  Playwright CLI) : `.claude/skills/`, mis en place par
  `scripts/setup_ui_tools.sh` ; les notes Lighthouse des dix routes, par
  `python scripts/notes_lighthouse.py` (`--local` pour l'arbre de travail) ;
  voir `docs/outillage_interface.md`.

## Listes de contrôle

- **Une retouche de `moteur/js/pages.js`** : d'abord le test de ce que la
  page doit montrer de neuf, vu rouge (`tests/test_web.py` et ses deux
  voisins) ; le budget de mots du formulaire vierge
  (`test_le_simulateur_tient_en_peu_de_mots`) ; toute phrase en gras d'une
  page figée au catalogue `data/reference/site/affirmations.yaml`, avec son
  contrôle, sous `neutre:/cout` si seule l'édition neutre l'écrit ;
  `python scripts/construire_temoins.py`, puis
  `python scripts/resumer_temoins.py` ; `python scripts/construire_pages.py`,
  qui refait les pages des deux éditions (`regenerer.py` aussi,
  `tests/test_pages_en_dossier.py` les juge périmées) ;
  `python -m pytest -m site`, qui joue aussi le site dans le navigateur.
- **Une retouche de `moteur/style.css` ou d'un dessin du gabarit** : d'abord
  la mesure qui dit ce qui doit changer, vue rouge, dans
  `tests/test_ecrans.py` ; puis `python scripts/construire_pages.py`, chaque
  page portant en tête les règles qui la touchent, et
  `python -m pytest tests/test_ecrans.py`, où
  `test_chaque_page_se_peint_avec_son_seul_style` dit s'il en manque une — une
  classe que le routeur pose autrement que par une chaîne ou par `dataset`.
- **Un champ de saisie de plus** : d'abord le test qui le lit et le vérifie,
  vu rouge ; la saisie, `saisie.js`, seule depuis l'action 161 — la lecture,
  la vérification, la réécriture de l'adresse — ; toute borne `min` ou `max` du
  formulaire opposée aussi par la saisie ; le contexte du portage
  (`contexte.js`), seul à bâtir la carrière depuis l'action 161 ; la
  chronologie s'il porte un fait ; un témoin de simulation, et de page si la
  page change ; `python -m pytest -m site`.
- **Un chiffre de plus sur une page qui agrège** : d'abord ses tests, vus
  rouges — ce que la table en porte, dans `tests/test_agregats.py`, et ce
  que l'accesseur en lit, par un essai de `tests/js/` ; il se fabrique en
  Python, dans `_agregats` (`scripts/construire_donnees.py`) et les écrivains
  de `donnees/agregats.py`, et se lit par `agregats.js` seul, sans rien
  calculer qu'une règle décide : les lecteurs Python de la table sont partis,
  et aucun ne s'y ajoute (note de décision 0005). La version du paquet monte
  des deux côtés (`VERSION`, `VERSION_PAQUET`) ; ses tests au vert, puis la
  liste d'une retouche de `pages.js`.
