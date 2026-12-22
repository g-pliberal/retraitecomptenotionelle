# Note de décision 0010 — les définitions des régimes, et le chiffre observé en tête des fiches

*Six décisions arrêtées par le propriétaire le 8 décembre 2026, dans deux
notes de travail (`definitions_1.md`, `alignement_1.md`, au dossier du
projet). Les deux premières changent le 22 décembre 2026 : après une
évaluation de ces notes et d'un dossier de GPT 6.3 Astra sur les caisses, il
répond « D'accord sur les quatre, on commence » aux quatre choix qu'elle lui
soumettait. L'évaluation :
https://claude.ai/artifact/WKyA8TBAkfFiD1LgPbTeY5. Les règles qui en sortent
sont dans `docs/definitions.md`, qui vit ; cette note reste à sa date.*

## Le problème

La page « Les caisses » donne pour chaque régime un nombre de cotisants par
retraité. Pour ses vingt grandes fiches, elle prend les deux termes chez le
Conseil d'orientation des retraites (COR), à l'année 2024 : c'est une
projection faite en juin 2024, et la phrase de tête ne le dit pas.

Des chiffres observés existent. En 2024, les cotisants du COR s'écartent de
plus de 5 % des Comptes de la Sécurité sociale dans quatre régimes de base
sur quatorze.

| Régime | COR, projeté pour 2024 | Comptes, observé en 2024 | Écart |
|---|---|---|---|
| Clercs de notaires | 71 544 | 55 263 | +29 % |
| Mines | 765 | 699 | +9 % |
| Professions libérales | 936 708 | 869 724 | +8 % |
| Avocats | 73 497 | 78 047 | −6 % |

(Comptes de la Sécurité sociale, octobre 2025, p. 143 ; pour les libéraux,
octobre 2026, p. 199, qui révise les 882 980 de l'édition précédente.) Les
clercs montrent le défaut : leur régime est fermé aux nouveaux depuis le
1er septembre 2023, et la série du COR monte de 60 378 en 2023 à 71 544 en
2024. Le rapport affiché, 1,02, est de 0,79 avec les chiffres observés.

## Les six décisions

1. **Les cotisants : une seule série de référence, celle des Comptes de la
   Sécurité sociale.** *Changée le 22 décembre* : le 8, c'était celle du COR,
   sous réserve de la vérifier régime par régime. Le chiffre de tête est le
   dernier observé, avec son année ; le COR ne sert plus qu'à la courbe de
   l'avenir. Pour une complémentaire, la caisse donne ses cotisants.
2. **Les retraités : de droit direct, vivants au 31 décembre, selon l'enquête
   de la DREES.** La définition est celle du 8 décembre ; *l'ordre des sources
   change le 22* : la DREES d'abord, le rapport de la caisse à défaut, et non
   plus le COR en premier. Le nombre de veuves et de veufs se donne à côté,
   parce que les Comptes de la Sécurité sociale les comptent. Quand la source
   ne les sépare pas, la fiche écrit « bénéficiaires ».
3. **Une fiche de données par unité qui publie des comptes.** Un régime plus
   fin porte la mention « inclus dans … ». *Inchangée.*
4. **Une seule liste de familles**, celle du simulateur (`FAMILLES_STATUT`),
   avec des exceptions déclarées et motivées. *Inchangée.*
5. **Les collectivités d'outre-mer hors départements et l'international à
   part**, jamais dans un total national ; les cinq départements d'outre-mer y
   sont. *Inchangée* ; elle vaut pour les totaux que le dépôt additionne, un
   total publié gardant le territoire de sa source.
6. **Le gestionnaire, l'opérateur, « qui décide ».** La bulle nomme le
   gestionnaire ; la liste des régimes nomme aussi son opérateur, quand le
   référentiel en déclare un ; « qui décide » est sur chaque fiche.
   *Inchangée, et déjà tenue.*

## Les trois règles qui en découlent

1. Une seule source par terme, et la même année.
2. Des retraités de droit direct ; sinon, « bénéficiaires ».
3. L'année, et le mot « observé » ou « projeté », à côté de chaque chiffre.

Quand l'une manque, la fiche donne les deux nombres sans les diviser.

## Les deux autres choix du 22 décembre

- **Le gros correctif de GPT est écarté.** Il laissait en tête deux rapports
  que les Comptes contredisent, et en retirait cinq qui étaient justes. Ses
  bonnes corrections se prennent une par une, avec sa correction de la
  relecture des fichiers, sa preuve par Z3 et sa description du régime des
  buralistes.
- **La page change de nom** : « Les régimes de retraite », la caisse de chacun
  écrite sur sa fiche. Son titre : « 89 fiches : 59 régimes, 14 régimes fermés
  qui versent leurs dernières pensions et 16 fiches annexes ». Son adresse
  devient `/regimes`, sans garder l'ancienne, que le propriétaire n'a pas
  partagée.

## Ce qui a été corrigé dans la note du 8 décembre

- **Un repère retiré** : « 2,25 cotisants par retraité au régime général,
  1,29 chez les fonctionnaires de l'État, en 2020 ». Ces rapports comptent les
  retraités « en équivalent carrière complète » (Institut des politiques
  publiques, chapitre sur le CAS Pensions, p. 58). En personnes, les
  fonctionnaires sont à 1,14. Pris tels quels, ils feraient passer nos chiffres
  pour faux.
- **Une date ajoutée** : le 1er janvier 2025, la Cnav prend en charge
  l'équilibre des régimes de la SNCF, de la RATP, des mines et de l'ex-SEITA ;
  l'État la rembourse (Comptes d'octobre 2026, p. 216, 226 et 227).
- **Les champs qu'elle proposait et que le dépôt n'a pas** (`nature`,
  `rattachement`, `liste_robss_vieillesse`, `equilibre_par_etat`…) ne sont pas
  créés. Un champ naît avec le test qui en a besoin.
- **Ses valeurs de contrôle et sa bibliographie** ne sont pas reprises : elles
  vieilliraient sans que rien ne le dise.
- **Le régime des sapeurs-pompiers volontaires** : la fiche du dépôt traite de
  leur prestation de fidélisation, non du régime qui indemnise leurs accidents.

## Les solutions écartées

- **Garder le COR en tête, en écrivant « projection »** : le lecteur lirait un
  chiffre que l'observé contredit, et l'observé existe.
- **Prendre les rapports que les Comptes calculent eux-mêmes** : ils ajoutent
  les veuves et les veufs, et ne diraient plus la même chose que les autres
  fiches. La SNCF y est à 0,48, contre 0,69 en droit direct.
- **Reprendre le référentiel de GPT**, de 6 800 mots, qu'il faudrait tenir à
  jour à la main.

## La migration

Cette note ne change ni la page ni un calcul. La page suit par étapes, une
session chacune : les phrases fausses, les chiffres observés en tête, puis son
nom, son titre et ses familles.

Un cas reste à régler à l'étape des chiffres observés. Pour la complémentaire
des indépendants et pour l'Ircantec, aucun nombre de cotisants observé en 2024
n'a été trouvé. La décision 1 interdit d'y mettre la projection du COR en tête.
