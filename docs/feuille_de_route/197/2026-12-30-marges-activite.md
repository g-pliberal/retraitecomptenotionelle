# Marges d’activité pour les dix secteurs de la grille

**En 2038, le calage vise 31,923 millions de personnes en emploi et
2,436 millions au chômage.** Les caisses retenues représentent ensemble
32,496 millions d’affiliations après regroupement. Additionner directement
ces lignes ajouterait 573 000 personnes à l’emploi de référence. Le
[lecteur des marges](../../../scripts/marges_activite.py) ramène les poids
sectoriels à l’emploi total de chaque année de 2024 à 2070.

Le lecteur fonctionne avec trois fichiers du dépôt, sans aucun compte
de dépenses du COR. Les trajectoires futures des cotisants, de l’emploi et
du chômage du COR demeurent des hypothèses du calcul. La séparation entre
calage et validation porte sur les dépenses.

## Ce qui vient de TRAJECTOiRE

Le [lecteur des paramètres de la DREES](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/gestionParametres.R#L574-L634)
regroupe certaines caisses et transforme le taux de chômage BIT en
effectif. Pour un emploi total E et un taux u exprimé en fraction, on a
**chômeurs = E × u / (1 − u)** et **actifs = E / (1 − u)**. Le contrôle
sur u entre 1 % et 30 % détecte notamment une erreur de conversion entre
pourcentages et fractions.

Dans [la préparation des marges](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsImputations.R#L4259-L4492),
TRAJECTOiRE distingue quatorze marges sectorielles et le chômage. Il peut
répartir une année entre un état principal et un état secondaire, souvent
à raison de deux tiers et un tiers. Il compte le chômage principal pour
un et le chômage secondaire pour un tiers. Par défaut, l’emploi total sert
de contrôle séparé car les marges se recouvrent. La DREES
[applique les variations du COR](https://github.com/benbel/drees_trajectoire/blob/ce13fe743f138388d6944589033bb7f3f99e8700/R/fonctionsImputations.R#L5054-L5079)
aux effectifs simulés.

Notre grille regroupe 19 profils en dix secteurs exclusifs. Elle ne contient
aucun état secondaire individuel. Chaque année, la cible du secteur vaut
**E × poids sectoriel / somme des poids**. Cette convention conserve les
proportions entre les secteurs couverts et permet de respecter le total des
emplois. Elle ne reconstitue ni les affiliations multiples ni les transitions
individuelles de la DREES. Le classeur 2026 de TRAJECTOiRE
`hypo_cotisants_chomage_2026.xlsx` est resté un pointeur Git LFS dans le
[miroir de l’audit](2026-12-30-audit-trajectoire.md). Les cibles ci-dessous
sont donc reconstruites avec les séries disponibles dans le dépôt.

## Sources et hypothèses de raccord

- En 2024, [les comptes nationaux repris par la DREES](../../../data/reference/macro/rapport_emploi_retraites.csv)
  donnent 30 623,3 milliers de personnes en emploi intérieur. Seul cet
  indicateur est lu. On retient 7,4 % de chômage en moyenne annuelle
  (Insee, enquête Emploi 2024, France hors Mayotte).
- En 2025, l’en-tête du fichier [emploi projeté](../../../data/reference/macro/emploi_projete.csv)
  reprend 30,6 millions de cotisants et 7,7 % de chômage du COR de juin 2026.
  Les 30,6 millions servent d’approximation arrondie du nombre de personnes
  en emploi. Le champ des cotisants diffère de celui de l’emploi intérieur
  et de celui de l’enquête Emploi. Les effectifs de chômeurs déduits de
  ces niveaux sont donc des cibles de modèle.
- De 2026 à 2070, on applique annuellement `croissance_emploi` et on lit
  `taux_chomage` dans le même fichier. La croissance de l’emploi comprend
  déjà l’effet de la variation du chômage. En 2070, on obtient 28,751 millions
  d’emplois pour 28,9 millions de cotisants cités dans le rapport du COR.
- Les [cotisants par régime](../../../data/reference/regimes/cotisants.csv)
  proviennent des compléments du COR de **juin 2024**. Le calcul associe
  donc des poids sectoriels de 2024 et une trajectoire d’ensemble de 2026.
  L’écart entre les deux totaux peut venir du millésime, des champs
  statistiques, de la couverture des profils et des polyaffiliations.
  Il ne mesure pas directement les doublons.

## De douze séries à dix secteurs

| Secteur de la grille | Poids brut retenu |
| --- | --- |
| Salariés du privé | CNAV diminuée de l’Ircantec, plus salariés MSA |
| Contractuels publics | Ircantec, supposée incluse dans la CNAV |
| Fonctionnaires civils de l’État | Part civile du SRE, plus FSPOEIE |
| Militaires | Part militaire du SRE |
| Territoriaux et hospitaliers | CNRACL |
| Cheminots | SNCF |
| Industries électriques et gazières | CNIEG |
| Artisans et commerçants | RCI pris comme approximation des indépendants |
| Exploitants agricoles | MSA exploitants |
| Professions libérales | CNAVPL et CNBF |

La [clé de partage de l’État](../../../src/retraite_notionnelle/donnees/cotisants.py)
reste celle de 2025, avec 1 584 758 civils pour 321 432 militaires.
On classe ensuite les ouvriers de l’État avec les civils. Les lignes
Agirc-Arrco, ERAFP et CRPNPAC sont exclues pour ne pas additionner des
complémentaires à leurs bases. La substitution du RCI à la série des
non-salariés du régime général est une approximation. Les appartenances
conjointes avec la CNAV ne sont pas identifiables dans ces agrégats.

La CANSSM, la RATP, l’ENIM, la CRPCEN et la Banque de France n’ont pas de
profil distinct dans les 19 cas. Leurs affiliations n’entrent pas dans les
poids. L’emploi total est réparti sur les profils disponibles, y compris
lorsqu’un petit régime ferme. En 2070 la SNCF garde ainsi une cible nulle
et la CNIEG conserve ses 51 affiliations brutes.

## Contrôles sur les cibles

Les nombres sont arrondis à la personne après calcul.

| Année | Affiliations regroupées | Emplois | Chômage | Chômeurs | Actifs |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2024 | 30 864 772 | 30 623 300 | 7,40 % | 2 447 218 | 33 070 518 |
| 2025 | 30 963 291 | 30 600 000 | 7,70 % | 2 552 763 | 33 152 763 |
| 2026 | 31 231 138 | 30 611 322 | 8,07 % | 2 687 190 | 33 298 512 |
| 2038 | 32 495 752 | 31 923 127 | 7,09 % | 2 436 067 | 34 359 194 |
| 2040 | 32 443 412 | 32 021 844 | 7,00 % | 2 410 246 | 34 432 090 |
| 2070 | 31 345 813 | 28 750 725 | 7,00 % | 2 164 033 | 30 914 758 |

Les [tests](../../../tests/test_marges_activite.py) contrôlent chaque
année, notamment le partage de l’État, le retrait des contractuels de la
ligne CNAV et le total des emplois. Une valeur négative, une année
manquante ou une ligne en double dans les séries retenues interrompt le
calcul. Pour reproduire ces vérifications, exécuter
`python -m pytest -q tests/test_marges_activite.py`.
