# Les recettes au rythme des caisses : la règle du propriétaire, ce qu'elle remplace, et sa mesure

**Le 31 décembre 2026, au soir.** La transition venait d'entrer au calcul (note
`186/2026-12-31-transition-des-pensions-en-cours.md`) et la présentation disait
qu'il manquerait environ 100 Md€ en 2026. Le propriétaire : « C'est bizarre. On
baisse les recettes tout de suite alors qu'on baisse les dépenses en 5 ans. »
Le calcul suivait deux de ses décisions, prises séparément : 18 % pour tous dès
le premier jour (111, 139), les pensions par cinquièmes (87, 109).

## La règle, dans ses mots

- « La condition la plus grosse est qu'on ferme les régimes quand ils n'ont plus
  d'argent. On coupe les rentrées d'argent de l'État. Ça modifie les recettes et
  les dépenses. »
- « Par exemple, on garde des cotisations élevées de l'agirc-arrco jusqu'en
  2030 d'après ce que tu dis. »
- « Pour les caisses sans réserves, on coupe tout de suite. C'est uniquement la
  retraite de base qui baisse en 5 ans. On remplace la retraite de base par
  trimestre indexée sur l'inflation par la retraite notionnelle à valeur
  actuarielle indexée sur les salaires. »
- « On intègre les régimes autres que la retraite de base dans cette retraite de
  base au fur et à mesure qu'ils n'ont plus d'argent. […] on passe au fur et à
  mesure tout le monde dans ce système. »

C'est la décision 154. À la question « Quand couper la TVA que l'État verse à
l'Agirc-Arrco ? », il a répondu : « Tout de suite, en 2026 ». C'est la 155. En
clair :

1. **En 2026**, la retraite de base devient le compte : régime général,
   agricoles et leur complémentaire, État, CNRACL, régimes spéciaux. L'argent de
   l'État est coupé d'un coup ; il cotise à 18 %, comme tout employeur. Les
   pensions en cours passent au compte par cinquièmes, de 2026 à 2030.
2. **Une caisse qui a des réserves** garde ses pensions et ses cotisations
   jusqu'à ce qu'elles s'épuisent. Dès 2026, elle perd la CEG et la CET (36), et
   l'Agirc-Arrco la TVA que l'État lui verse. Qui part à la retraite entre-temps
   touche sa base du compte, et sa complémentaire de sa caisse, à ses règles,
   comme le précisait déjà la 86.
3. **À son entrée**, la cotisation est de 18 % en tout, d'un coup (40), et ses
   pensions passent au compte par cinquièmes, sur les cinq ans qui suivent.
4. **Au compte**, on porte ce qui est vraiment cotisé (27) : pour un salarié du
   privé parti après l'entrée de l'Agirc-Arrco, 25,83 % sous le plafond et
   24,10 % au-dessus jusqu'en 2029, puis 18 %.

## Ce qu'elle remplace

- *111 et 139*, « 18 % dès le premier jour », « 18 % partout » : elles tombent.
  Le salarié du privé verse 25,83 % jusqu'à l'entrée de l'Agirc-Arrco, comme aux
  décisions 40 et 48.
- *43 et 86*, la baisse, dès 2026, des complémentaires dont l'État fixe les
  pensions : l'Ircantec, les indépendants, les libéraux, les avocats et les
  navigants attendent leur tour.
- *47, 79 et 105*, la TVA de l'Agirc-Arrco gardée : elle s'arrête en 2026. Les
  allègements de cotisations, eux, ne bougent pas.
- *36, 37, 39, 40 et 48* valent de nouveau telles quelles.

La présentation du 17 novembre disait déjà cette règle : l'Agirc-Arrco vers
2032, les avocats vers 2042, l'Ircantec vers 2055, et 25,83 % puis 18 % dans le
privé. La copie du 31 décembre les avait remplacées par ce que le calcul
donnait sous les décisions 111 et 139 : c'était une erreur, elle les reprend,
l'Agirc-Arrco venant en 2030 sous la 155.

## Les dates d'entrée

`projeter_les_caisses`, sans baisse des pensions avant l'entrée (`baisses={}`)
et sans la tranche 2 ramenée à 18 % :

| Caisse | Décisions 43 et 139 | 154, TVA gardée | 154 et 155 |
| --- | --- | --- | --- |
| Complémentaire agricole | 2026 | 2026 | 2026 |
| Agirc-Arrco | 2030 | 2032 | 2030 |
| Avocats | 2049 | 2042 | 2042 |
| Ircantec | après 2070 | 2055 | 2055 |
| Indépendants, libéraux, navigants | après 2070 | après 2070 | après 2070 |

*La TVA de l'Agirc-Arrco, sans la compter deux fois.* Elle compense 6,01 points
de cotisation patronale, dont 1,29 de CEG (`donnees/compensation_agirc_arrco.py`).
La CEG partie, il ne s'en perd plus que 4,72/6,01. Les réserves passent de 3,80
points de PIB fin 2025 à 0,22 fin 2029, et s'épuisent en 2030 ; en retirant les
11,1 Md€ entiers, elles s'épuiseraient dès 2029, à tort.

Avec toutes ses cotisations, CEG et CET comprises, l'Agirc-Arrco n'épuiserait
jamais ses réserves : c'est la décision 36 qui la fait entrer.

## La mesure, à côté du modèle

Scénario central du COR, régime unique et Agirc-Arrco réunis, garantie vieillesse
à part, en points de PIB (30 Md€ d'aujourd'hui) :

| Solde | Le calcul d'aujourd'hui | Décisions 154 et 155 |
| --- | --- | --- |
| 2026 | − 3,35 | − 2,08 |
| 2027 | − 2,56 | − 1,26 |
| 2028 | − 1,90 | − 0,62 |
| 2029 | − 1,31 | − 0,08 |
| 2030 | − 0,81 | − 1,26 |
| 2032 | − 0,76 | − 1,18 |
| 2036 | − 0,72 | − 1,11 |
| 2040 | − 0,84 | − 1,25 |
| 2050 | − 0,50 | − 0,98 |
| 2070 | + 1,58 | + 1,07 |
| Équilibre pour de bon | 2056 | 2061 |
| Moyenne, 2026-2070 | − 0,30 | − 0,61 |
| Dette en 2070, en part du PIB | 31 % | 48 % |

Il manque donc 63 Md€ en 2026 au lieu de 100, mais 38 en 2040 au lieu de 26. De
2026 à 2029, 0,9 point par an, 28 Md€, est le déficit de l'Agirc-Arrco, que ses
réserves paient (38) : il resterait 35 Md€ à emprunter en 2026, 10 en 2027, puis
plus rien jusqu'à son entrée.

Sous le système actuel, la dette atteindrait 66 % du PIB en 2070. Avec la TVA
gardée pour toujours, l'équilibre viendrait vers 2059 et la dette ferait environ
24 % ; avec la TVA jusqu'à l'entrée, en 2032, ce serait 2061 et environ 43 %.

*Comment.* Les recettes : à celles du modèle, moins la TVA, s'ajoute jusqu'en
2029 ce que le privé verse au-delà de 18 % — 7,83 % de la tranche 1, 6,10 % de la
tranche 2, 57 Md€ sur les assiettes de 2024 —, moins ce que les allègements en
effacent. Les dépenses : le coût du modèle, dans une copie de travail où le
compte d'un salarié du privé porte ces taux ; puis ce que coûtent les pensions
que l'Agirc-Arrco accorde à ses règles de 2026 à 2029, 0,03 à 0,13 point,
résorbés par cinquièmes.

*Ce qu'elle ne compte pas* : les cinq autres complémentaires, dont les
cotisations et les pensions resteraient les leurs (0,5 point de PIB des deux
côtés), et le fonds de la décision 147. Le calcul exact revient à la session de
la transition.

*Écarté par lui* : baisser l'argent de l'État par cinquièmes. Il aurait ramené le
manque de 2026 à 5 Md€, et la dette de 2070 à 13 % du PIB, la TVA gardée.

## Ce qui lui revient

- Quand commencent les 5 % épargnés du salarié du privé : ajoutés dès 2026 aux
  25,83 %, ils porteraient le total à 30,83 %, contre 28 % aujourd'hui. La
  présentation de novembre laissait ce calendrier « à préciser ». Posé le soir
  même ; en attendant, ils commencent à l'entrée de la caisse.
  *Suite, le 1er janvier 2027* : « Quand il passe à 18 %, en 2030 » (décision 156).
- Un versement de l'État reste dans le calcul : la cotisation que les allègements
  effacent à la retraite de base, 24 à 31 Md€ par an, qu'il avait gardée le
  9 novembre (96). La TVA de l'Agirc-Arrco, qu'il vient de couper, est de même
  nature. Sans ce versement, la dette de 2070 dépasserait 100 % du PIB, et
  l'équilibre ne viendrait qu'à la fin des années 2060.
