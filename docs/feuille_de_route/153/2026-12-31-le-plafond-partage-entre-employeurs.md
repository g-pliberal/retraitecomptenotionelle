# Action 153 : deux employeurs à la fois se partagent un seul plafond

Le 31 décembre 2026. La correction de la limite de l'Ircantec, le même jour,
avait montré que le modèle donnait à chaque emploi simultané un plafond de la
sécurité sociale entier.

**Le droit.** Au régime général, « la part des cotisations incombant à chacun
des employeurs est déterminée au prorata des rémunérations qu'ils ont
respectivement versées » (L. 242-3, repris du décret n° 46-1378, article 147).
L'Agirc et l'Arrco suivent « le principe adopté par le régime général », et la
garantie minimale de points se réduit comme le plafond (guide réglementaire de
2016, V.1.2.3.1 ; circulaire 2019-1-DRJ, fiche 3). L'Ircantec partage ses deux
tranches entre ses employeurs depuis le 29 juin 1979, et avec ceux du régime
général depuis le 7 septembre 1993 (décret n° 70-1277, article 7), mais pas
entre un emploi et un mandat d'élu.

**L'erreur.** Chaque emploi avait son plafond : le salarié restait en tranche 1
des deux côtés, où un seul emploi au même salaire serait passé en tranche 2,
qui donne près de trois fois plus de points par euro. Le compte notionnel, à
l'inverse, portait une cotisation du régime général prélevée au-delà du plafond.

**Ce qui change.**

- La règle est `partDuPlafond` (`moteur/js/droit/acquerir.js`) : la moyenne, sur
  les mois de l'emploi, de son salaire rapporté à ceux du même mois. Les points,
  la garantie du cadre, le compte et les contributions d'équilibre la lisent.
  Un emploi seul a une part de 1 : rien n'y bouge.
- Sa fiche, `plafond_partage_entre_employeurs`, dit par période quels employeurs
  s'additionnent, et ce que le modèle suppose.
- La page « Simuler » dit, à qui déclare deux tels emplois, que le calcul suppose
  chaque salaire déclaré à tous les employeurs.
- `tests/test_plafond_partage.py` part des exemples publiés et d'une loi : deux
  emplois valent un seul au même salaire. Chaque test a été vu rouge.

**Ce qui bouge.** Née en 1960, partie à 64 ans en 2024, par an :

| Carrière, salaires en plafonds | Avant | Après |
|---|---:|---:|
| privé 0,9 de 1983 à 2023, contractuelle 0,6 de 2010 à 2019 | 27 000 € | 28 902 € |
| contractuelle 0,6 et privé 0,9, de 1985 à 2023 | 28 114 € | 32 852 € |
| cadre 0,8 et non-cadre 0,6, de 1985 à 2023 | 27 725 € | 29 770 € |
| contractuelle 0,5 et privé 0,5, de 1985 à 2023 | 24 644 € | 24 644 € |

La pension du régime général ne change jamais : elle ne comptait déjà qu'un
plafond de salaires. Aucun des 1 064 témoins de simulation ne bouge ; des
quarante carrières cumulées tirées au hasard, une seule.

**La relecture.** Un second Opus a relu la règle avant l'envoi, textes d'abord :
elle est juste, citations et calculs refaits. Il a fait ajouter six cas de test
et compléter la fiche : le texte agricole en vigueur (L. 741-11 du code rural),
le choix fait à l'Ircantec pour l'employeur du fonctionnaire titulaire, le
salaire que le relevé retrouve depuis des points.

**Reste.**

- Lire à leur source l'exemple de l'Ircantec de 2025, qu'un moteur de recherche
  a rendu, et la règle de l'Agirc et de l'Arrco avant 2016 : leurs sites ne
  répondaient pas.
- Le temps partiel : l'employeur « est en droit de corriger le plafond »
  (R. 242-2). Le modèle garde le plafond entier ; les limites le disent
  désormais. Savoir ce que font les employeurs avant d'y toucher.
