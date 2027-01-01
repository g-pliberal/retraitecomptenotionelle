# Action 194 : ce que prouvent les tests, dit par chacun d'eux

Le 1er janvier 2027. Le propriétaire demandait si tant de tests aident à
trouver le réel, ou figent nos erreurs. Le constat du 31 décembre : trois tests
sur quatre du système actuel tiennent notre propre lecture du texte, et restent
verts quand elle est fausse ; quatre erreurs étaient tenues par des tests verts
(CARPIMKO, Ircantec, anciens policiers, majoration Arrco pour enfants, toutes
corrigées depuis). Il a choisi « Oui, les chiffres extérieurs d'abord ».

**Fait.** Chaque test dit ce qu'il prouve par une marque posée sur lui ou sur
son fichier, et `scripts/etiquettes.py` les lit et les compte : 140 preuves
extérieures, avec leur source ; 151 comparaisons à un autre modèle ; 24 photos
du modèle, dont quatorze montants qu'on disait posés à la main et qui avaient
été recopiés du calcul. Les 8 550 autres ne portent rien : notre lecture, les
données, la page Coût ou le programme. Aucun test supprimé. Les règles sont
dans `.claude/rules/tests.md`, et dans `src/CLAUDE.md` pour une règle neuve.

**Ce que le tableau de bord montre depuis** (`docs/etat.md`, section 1, à la
place d'un nombre de tests) : 40 pensions entières comparées en euros, et 18 en
part du salaire. Rien pour l'Agirc-Arrco, l'Ircantec, la MSA, la complémentaire
des indépendants ni la SNCF. Pour le régime général, 2 en euros, au minimum
contributif : le salaire moyen d'une carrière entière n'a jamais été comparé.

**Ce qui reste, régime par régime**, dans l'ordre des retraités :

1. le régime général et les salariés agricoles ;
2. l'Agirc-Arrco et l'Ircantec ;
3. la fonction publique d'État, territoriale et hospitalière, les ouvriers de
   l'État (trois exemples du FSPOEIE ne se retrouvent pas : la fiche
   `limite_age_ouvriers_etat` suppose que tous partaient à soixante ans) ;
4. les exploitants agricoles et la complémentaire des indépendants ;
5. les libéraux, caisse par caisse ;
6. les régimes spéciaux : SNCF, RATP, électriciens et gaziers, mines, marins,
   clercs de notaires.

**La consigne de chacun.** Chercher les pensions entières en euros que la caisse
ou l'administration publie, avec la carrière qui va avec (guides, pages,
circulaires, rapports). Les rejouer ; inscrire chacune dans
`tests/temoins/exemples_officiels.yaml`, à côté de celles du même régime, avec
sa source et sa date ; `pensions_annuelles_des_regimes` convient à toutes. Pour
chaque écart, lire le texte : corriger si l'erreur est à nous, sinon l'écrire en
`ecart_connu`. Comparer ensuite la pension moyenne publiée à durée égale, quand
la caisse la donne. Ni montant tiré du modèle, ni cas rare d'un régime fermé.
Rendre compte en quatre nombres : essayées, retrouvées, corrigées, inexpliquées.

Le quota du propriétaire n'est pas illimité : un régime à la fois, et il décide
du rythme après le premier bilan, celui du régime général.
