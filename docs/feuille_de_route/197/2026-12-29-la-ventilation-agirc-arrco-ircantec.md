# La dépense de l’Agirc-Arrco et de l’Ircantec

En 2024, la grille donne **107,286 Md€** aux deux complémentaires des
salariés avant l’ancrage national. Les droits directs de décembre, sur
douze mois, représentent **87,038 Md€**. La [correction de la pension
moyenne de l’Agirc-Arrco](2026-12-29-la-pension-moyenne-de-l-agirc-arrco.md)
avait isolé les **20,249 Md€** de différence. La dépense commune les
comptait, mais chaque caisse considérée séparément les omettait.

Le calcul répartit désormais la dépense entière entre les deux caisses
selon les proportions des comptes de la protection sociale (CPS). Il
préserve les deux pensions de droit direct, les effectifs et le total.
Le rapprochement explique les différences d’échelle et de périmètre.
La nature précise de **2,591 Md€** reste à établir.

## D’où vient la différence de 2024 ?

Les montants sont en millions d’euros courants. Les deux colonnes de
la grille utilisent la nouvelle clé. Les éventuels écarts d’un millier
d’euros entre colonnes tiennent à l’arrondi.

| Grandeur | Agirc-Arrco | Ircantec | Ensemble |
|---|---:|---:|---:|
| Dépense de la grille avant ancrage | 102 758,247 | 4 527,958 | 107 286,205 |
| Dépense de la grille après ancrage | 101 616,450 | 4 477,646 | 106 094,095 |
| Prestations annuelles des CPS | 98 306,600 | 4 331,800 | 102 638,400 |
| Droits directs annualisés de l’EACR | 83 254,255 | 3 783,440 | 87 037,695 |
| Réversions annualisées de l’EACR | 12 733,300 | 276,700 | 13 010,000 |

Le passage de la première ligne aux droits directs se décompose ainsi.

| Composante de l’écart | Agirc-Arrco | Ircantec | Ensemble |
|---|---:|---:|---:|
| Effet de l’ancrage national | 1 141,797 | 50,312 | 1 192,109 |
| Écart entre les poids de la grille ancrée et les CPS | 3 309,850 | 145,846 | 3 455,695 |
| Réversions annualisées | 12 733,300 | 276,700 | 13 010,000 |
| Autres différences entre CPS et EACR | 2 319,045 | 271,660 | 2 590,705 |
| **Écart avant ancrage** | **19 503,992** | **744,518** | **20 248,510** |

**Échelle.** Le rapport entre la dépense nationale de répartition
observée et la masse brute des cas types vaut 0,9888885, à unité monétaire
identique. Appliqué aux deux caisses, il ramène la grille de 107,286 à
106,094 Md€. L’ancrage règle le total national.

**Poids des deux caisses.** Sur les 398,7597 Md€ de répartition, la
grille ancrée leur donne 26,6060 %, les CPS 25,7394 %. Le calcul
`_poids_par_groupe` part des poids que le COR de juin 2026 donne aux six
groupes en 2025. Les complémentaires du COR comprennent aussi, entre
autres, le RCI et les complémentaires des professions libérales. Pour
remonter le passé, le modèle utilise les *variations* des CPS depuis
2024. Le rapport 2024 sur 2024 vaut un. Ce choix conserve donc la
structure issue du COR à la jonction et laisse 3,456 Md€ de plus au duo.

Avant la répartition des personnes et des droits, les carrières de la
grille produisent 96,276 Md€ côté privé et 11,010 Md€ côté public
contractuel. Le cas type cadre pèse 54,084 Md€ côté privé. Côté Ircantec,
8,219 Md€ viennent des contractuels et 2,791 Md€ des passages des
titulaires par un contrat public. Ces masses de cas types ne permettent
pas d’attribuer l’écart à une catégorie de personnes. Les 5,196 Md€
attribués au seul côté privé dans la note précédente incluaient aussi
les 548,360 M€ entre les CPS et les droits directs de l’Ircantec.

**Réversions.** L’enquête annuelle de la DREES auprès des caisses de
retraite (EACR) donne le droit direct (`ddir`, montant `m1`) et le droit
dérivé (`ddert`, montant `m2`). Chaque masse est le produit du nombre de
bénéficiaires par le montant mensuel moyen et par douze. Utiliser le
montant total touché par les survivants compterait aussi leurs droits
propres. La réversion de 13,010 Md€ sert à rapprocher les sources. Elle
n’est jamais ajoutée à la grille. Le facteur annuel de réversion vaut
un à l’ancrage et intervient une seule fois dans la dépense rapportée au PIB.

**Limite des sources.** Les CPS mesurent les prestations vieillesse-survie
de l’année entière (poste E11-2). L’EACR mesure les pensions de décembre,
hors notamment majoration pour trois enfants et versements uniques pour
le droit direct. Les entrées, décès et revalorisations de l’année rendent
les deux mesures différentes. L’écart après déduction des deux droits
annualisés peut même changer de signe. Pour l’Agirc-Arrco, il vaut
−69,747 M€ en 2023 et +2 319,045 M€ en 2024. Les sous-postes des CPS
disponibles dans le dépôt sont nationaux. On ne peut pas isoler, par
caisse, l’effet des dates et celui des autres prestations. Une estimation
du [coût des majorations familiales](../186/2026-11-07-enfants-etude-et-couts.md)
sur un ensemble plus large ne permet pas de solder la différence.

Les cinq fichiers de référence se trouvent sous `data/reference/`.
Les CPS viennent de `macro/depenses_retraite_regimes.csv`, les réversions
de `macro/droits_derives.csv`, les droits directs de
`regimes/effectifs_retraites.csv` et `regimes/pensions_moyennes.csv`,
et les charges du COR de `regimes/comptes_regimes.csv`.

## Comment se répartit la dépense ?

De 2018 à 2024, la référence de chaque caisse est sa prestation annuelle
des CPS. Après 2024, on suppose que chacune suit l’évolution de ses
charges totales en euros constants du COR de juin 2024. On prend le
rapport des charges de deux années du même classeur. La différence de
base monétaire entre les CPS et le COR s’élimine dans ce rapport.

    référence(c, t) = CPS(c, 2024) × charges(c, t) / charges(c, 2024)
    part(c, t) = référence(c, t) / somme des deux références en t
    dépense(c, t) = enveloppe des deux caisses en t × part(c, t)

L’enveloppe peut varier avec la démographie. Les proportions suivent le
même scénario de référence. En 2024 elles valent **95,77955 %** pour
l’Agirc-Arrco et **4,22045 %** pour l’Ircantec. Aucun écart n’est écrêté.
Répartir l’enveloppe entière évite de donner aux seuls 20,249 Md€ une clé
qui ignorerait les droits directs déjà attribués. La grille conserve son
écart de niveau aux prestations observées.

`AvenirAnnuel.depense_regime` rend la dépense de chaque caisse avant
le facteur annuel de réversion. La somme des différences avec
`masses_regimes` donne `ecart_complementaires`. On peut désormais ajouter
les dépenses des deux caisses sans terme supplémentaire. Les pensions
moyennes utilisent exclusivement `masses_regimes` et restent à 542,20 €
et 149,50 € en 2024. Avant 2018, faute de droits directs unifiés dans
l’EACR, et en dehors de la grille nationale, le calcul reste inchangé.

## Comparaison au COR

Les valeurs « avant » sont celles de la dépense de chaque caisse prise
isolément après la correction des pensions moyennes. L’ancien calcul
n’affectait l’écart qu’au groupe comprenant les deux caisses.

| Part de l’Ircantec dans le total | Avant | Après | Référence |
|---|---:|---:|---:|
| 2024, CPS | 4,347 % | 4,220 % | 4,220 % |
| 2025, COR | 4,435 % | 4,299 % | 4,363 % |
| 2040, COR | 5,409 % | 5,344 % | 5,423 % |
| 2050, COR | 6,578 % | 6,149 % | 6,238 % |
| 2070, COR | 8,684 % | 8,015 % | 8,129 % |

L’écart absolu moyen de cette part sur 2025–2070 passe de **0,240 à
0,089 point**. Il augmente certaines années, dont 2040. Le COR de
juin 2024 fournit aussi la tendance qui sert au partage. Le rapprochement
ne constitue donc pas une validation indépendante.

Pour chaque caisse, on compare aussi l’évolution de sa dépense en euros
constants à celle des charges du COR, chaque série ramenée à 100 en 2025.
L’écart est le rapport des indices moins un.

| Indicateur en euros constants | Avant | Après |
|---|---:|---:|
| Agirc-Arrco, écart moyen absolu 2025–2070 | 4,13 % | 0,90 % |
| Ircantec, écart moyen absolu 2025–2070 | 3,10 % | 0,90 % |
| Agirc-Arrco, écart en 2070 | −10,86 % | +1,14 % |
| Ircantec, écart en 2070 | −5,82 % | +1,14 % |

Le même écart après partage est une conséquence de la formule. Les deux
caisses suivent les charges du COR à un facteur commun près.

**Le dénominateur compte.** Les chiffres qui suivent précèdent le
[calage du PIB réel sur le COR de 2026](2026-12-29-le-pib-reel-et-les-parts-de-pib.md).
Ce calage ramène l'écart relatif d'évolution à +20,93 % par caisse
avec le PIB de chaque source et laisse l'écart à PIB commun inchangé.

Comparer chaque dépense en part de son
propre PIB au classeur de juin 2024 (`regimes/comptes_complementaires.csv`)
donne un résultat moins favorable. De 2025 à 2070, le PIB réel du modèle
croît de 27,91 %, celui qu’impliquent les comptes de juin 2024 de 55,54 %.
L’écart relatif des indices de dépense en part de PIB passe en 2070 de
+8,39 % pour l’Agirc-Arrco et +14,52 % pour l’Ircantec à **+22,98 %**
pour chacune. Ce sont des pourcentages relatifs à la croissance, pas des
points de PIB. Avec un PIB commun, on retrouve +1,14 %.

Le contrôle habituel sur le COR de **juin 2026** porte sur le groupe
plus large des complémentaires. Son écart de dépense en part de PIB reste
de **+2,09 %** en 2070. La masse des pensions tous régimes reste à
**+2,08 %**, la pension relative tous régimes à +1,77 % et la pension
relative de l’Agirc-Arrco à +1,91 %. Les 81 années conservent leurs
effectifs, leurs droits directs, leurs recettes et leur dépense totale.

## Vérification et performances

Avec Catala dans le chemin et le complément Python `[z3]`, lancer
`python scripts/verifier_ventilation_complementaires.py`. La commande
refait les deux tableaux de rapprochement avec les sources et le COR.
Catala calcule les parts en fractions exactes sur 2018–2070 et le
reste des deux CPS en 2024. L’écart maximal à la grille sur les 106
montants est de 0,000032 €. Z3 vérifie la proportionnalité, la positivité
des deux dépenses, leur somme et le traitement des écarts signés.

Les tests de `tests/test_ventilation_complementaires.py` contrôlent
aussi les groupes mixtes. Le contrôle indépendant de l’enveloppe dans
`tests/test_effectifs_ircantec.py` refait les 81 années sans le partage.
Après régénération, les 1 064 simulations et les 175 valeurs témoins
restent identiques à celles de l’étape précédente. Sur les 86 pages
témoins, seules les cinq variantes de la page Coût ont changé.

Les comparaisons partent de la version qui isolait le solde de
l’Agirc-Arrco. Pour les cohortes qui perçoivent déjà l’année entière,
la ventilation évite de recalculer la fraction des mois servis. Elle
calcule la pension servie une seule fois avant de la partager entre
les caisses. Les 81 agrégats bruts et les poids sont identiques.

| Opération | Médiane avant | Médiane après | Variation du temps |
|---|---:|---:|---:|
| Masses et effectifs par caisse, 81 ans | 0,505 s | 0,482 s | −4,5 % |
| Pondération des 81 années | 0,776 s | 0,754 s | −2,8 % |
| Six scénarios avec carrières simulées | 6,234 s | 6,121 s | −1,8 % |
| Calcul complet à cache vide | 39,90 s | 39,93 s | +0,07 % |

Les trois premières lignes mesurent le temps processeur sur un même
cœur avec CPython 3.12.14, à carrières et données identiques. Les deux
premières sont comprises dans la troisième. Un tour d’échauffement
précède six passages par version, en alternant l’ordre. Les six scénarios
prennent de 6,09 à 6,49 s avant et de 5,94 à 6,34 s après. Le gain
mesuré reste modeste. À cache vide, on chronomètre le premier appel à
`memoire.cout()` en temps écoulé dans trois processus neufs par version.
Les durées vont de 37,99 à 39,90 s avant et de 39,33 à 40,05 s après.
On ne constate pas d’effet net sur le temps complet.
