# La présentation des adhérents, refaite sur le calcul du 1er janvier 2027

**Fait, au 1er janvier 2027.**
`docs/presentation_adherents_corrigee_1er_janvier_2027.pptx` remplace la version
du 31 décembre. Elle part toujours de celle de la réunion du 17 novembre, qui
n'est pas touchée ; la mise en page est la même.

## Ce qui change

- *La règle du propriétaire revient* (décisions 154 à 156). Le 31 décembre, la
  copie avait mis 18 % dès le premier jour pour le salarié du privé, et repoussé
  les avocats et l'Ircantec. Elle redit ce que disait celle de novembre : 25,83 %,
  puis 18 % et 5 % épargnés quand l'Agirc-Arrco entre ; les avocats vers 2042,
  l'Ircantec vers 2055.
- *L'Agirc-Arrco entre en 2030*, et non vers 2032 : elle perd aussi la TVA de
  l'État. L'équilibre vient au début des années 2060, et non des années 2050.
- *La courbe de la diapositive 18 est tracée année par année.* De cinq en cinq
  ans, une droite reliait 2026 à 2030 et cachait la règle : les recettes restent
  hautes jusqu'en 2029, où elles rejoignent les dépenses, puis baissent en 2030.
- *Diapositive 20* : la condition des 18 % vaut pour toutes les complémentaires.
  Un indépendant, un libéral ou un contractuel du public garde lui aussi ses
  cotisations tant que sa caisse est à part.

## D'où vient chaque chiffre qui dépend du calcul

À relire quand le calcul bouge ; aucun test ne lit un fichier binaire.

| Diapositive | Ce qu'elle dit | Où le lire |
| --- | --- | --- |
| 12, notes | un salarié au SMIC né en 2005, de 18 à 65 ans : environ 1 120 € de pension, épargne comprise, et 230 € de garantie | simulateur |
| 14, 15 | entrée en 2030, 2042 et 2055 | fiche `transition_des_pensions_en_cours.yaml` |
| 15, 18 | il manque 56 Md€ en 2026, rien en 2029, 36 en 2030, autour de 40 jusque vers 2045 ; équilibre en 2063 | page Coût, le solde, au PIB de 2025 |
| 16 | 26 % de baisse médiane sur les treize carrières types | page Coût, le bilan |
| 16 | environ 70 Md€ par an sans toucher aux pensions actuelles | `scripts/proposition_prospective.py` |
| 18 | les courbes ; 13,2 % du PIB en 2026, 11,0 en 2030, 8,8 en 2070 ; la dette, 58 % contre 66 | page Coût |
| 18 | la garantie vieillesse, 1,1 % du PIB en 2030, 1,0 en 2070, 0,4 une fois les successions reprises | page Coût |
| 25 | 273 exemples officiels reproduits sur 283 | `docs/etat.md` |

*Les 70 Md€* : la variante rend − 2,45 points de PIB en moyenne, soit 73 Md€,
avec 18 % dès 2026 pour tous. Avec les cotisations gardées jusqu'en 2029, ce
serait environ 69, estimé à côté. Les deux s'arrondissent à 70.

## Ce qui reste

- *Les deux autres diaporamas*, du 10 novembre, gardent leurs chiffres d'alors.
- *Le fonds de 1 %* est dit à part des courbes ; ce qu'il devient s'il ne sert
  pas revient au propriétaire.

## Suite, le même jour

Le propriétaire a répondu à trois questions (décisions 157 à 159), et deux endroits
changent.

- *Diapositive 19* : elle baissait la CSG sur les pensions et sur les revenus du
  capital, comme les décisions du 9 novembre, quand le calcul la baisse sur les
  salaires. Il garde la règle du calcul : 1,03 point de moins sur les salaires, et
  rien sur les deux autres. Le tableau a donc six lignes au lieu de sept.
- *Notes des diapositives 16 à 18* : la retenue de 1 % ne s'arrête pas, et le fonds,
  s'il ne sert jamais, contient 357 Md€ fin 2070.

| Diapositive | Ce qu'elle dit | Où le lire |
| --- | --- | --- |
| 16 à 18, notes | 357 Md€ au fonds fin 2070 | page Coût, le fonds des mauvaises années |
| 19 | 1,03 point de CSG de moins ; en notes, 62 Md€ partagés en deux, dont 18 de taxe sur les salaires et de forfait social | page Coût, ce que deviennent les impôts |

## Suite, l'après-midi

Le calcul compte maintenant les cotisations qu'un tiers paie : les chiffres des
diapositives 15, 16, 18 et 25 ont bougé, et les 357 Md€ du fonds, qui étaient en euros de
2070, deviennent 127 (note `186/2027-01-01-presentation-cotisations-de-tiers.md`).
