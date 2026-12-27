# La pension des hospitaliers et territoriaux, corrigée année par année (action 197, 27 décembre 2026)

La grille de la page « Coût » servait à un retraité de la CNRACL de 21 à 24 % de moins que la vraie
pension, toutes les années. Elle en sert maintenant de 7 à 11 % de moins. Le droit n'était pas en
cause : aucune règle du simulateur ne change, ni aucune des simulations témoins. C'était la carrière
prêtée à l'agent sédentaire, qui porte quatre départs sur cinq.

**Deux causes.**

1. *Ses services étaient trop courts d'un dixième.* Ils venaient du tableau B-5 du jaune pensions,
   que le jaune contredit lui-même. Ses tableaux par motif de départ (B-3bis) donnent 97,9
   trimestres en moyenne, quand le B-1 en donne 109,5 aux mêmes départs ; au B-5, la moyenne des
   carrières longues, 116,3, dépasse celle de chacun des deux versants, 111,3 et 105,3. Le taux de
   liquidation du même tableau suppose 111 trimestres, services et bonifications, quand le modèle
   en avait 100. La DGAFP et la Caisse des dépôts disent comme le taux : 116 à 121 trimestres pour
   l'ensemble des départs pour ancienneté. La note de la veille disait les services bons ; ils ne
   l'étaient pas.
2. *Un agent moyen n'a jamais le minimum garanti*, quand un départ sur quatre y est porté. Son
   indice et ses services, moyens l'un et l'autre, le passent.

**Ce qui est fait.** Le sédentaire est devenu deux agents (`castypes.AGENT_SEDENTAIRE_CNRACL`,
`AGENT_AU_MINIMUM_CNRACL`) : celui que le minimum garanti porte, 27 % des départs sédentaires, à
l'indice 413 et au taux de 39 % (jaune, tableaux 83 et 85) ; et les autres, à l'indice 516. Leur
entrée à la caisse ne se lit plus sur les services, mais sur le taux de liquidation, que la DGAFP
puis le jaune publient chaque année depuis 2000 : elle tarde de plus en plus depuis la génération
1948 (`macro/hypotheses_projection.yaml`).

**Avant et après.**

| | Avant | Après | Publié |
|---|---|---|---|
| Pension moyenne en 2024, CNRACL | 1 163 € | 1 364 € | 1 470 € |
| Écart à la DREES, 2011-2024 | de −21 à −24 % | de −7 à −11 % | |
| Retraités de la CNRACL dans la grille en 2024 | 1,95 million | 1,67 | 1,39 |
| Nés en 1953 au minimum garanti | 0 % | 20 % | 22 % |
| Hommes nés en 1953, part de la CNRACL | 13,9 % | 11,6 % | 5,3 % |
| Pension relative en 2070 contre le COR, depuis 2027 | +5,2 % | −0,9 % | |
| Dette de la proposition en 2070 | −8,1 % du PIB | −8,9 % | |
| Dépense refaite contre observée, 2009, la pire année | −6,3 % | −6,7 % | |

La dernière ligne recule : le surcroît de retraités prêtés à la CNRACL compensait une part de ceux
qui manquent ailleurs. Le cliquet de `test_cout.py` remonte de 6,5 à 7 %, et le dit.

**La pension relative se compare au COR depuis 2027, et non 2026.** Celle que le COR publie à la
CNRACL monte de 4,7 % entre ces deux années, les premières de sa série, puis recule chaque année ;
ni la Cnav ni l'État n'ont ce saut. Depuis 2026, l'écart passait de −0,1 à −6,3 % : le saut entier,
qu'un écart contraire cachait. Je n'ai pas trouvé d'où il vient.

**Ce que cela laisse ouvert.**

- *Les 7 à 11 % qui restent.* La surcote, que touche un départ sur quatre (170 € par mois), fait
  environ 2 %, décote déduite. Le reste est dans la diversité : les plus longues carrières ont aussi
  les plus hauts indices, et la part des actifs, tenue à un départ sur cinq, celle de 2025, était
  sans doute plus forte autrefois, faute de source.
- *Les retraités pour invalidité*, un départ sur six en 2025, ne sont pas dans la grille.
- *Le minimum garanti du tableau des avantages* (7 millions d'euros) se calcule toujours sur les
  treize carrières de la page « Cas types », où aucun agent ne le touche : le vrai coût est bien
  plus haut. C'est à reprendre avec ce tableau (`avantages.py`).
- La complémentaire des indépendants, première des autres pentes fausses de la note de la veille.

Suite du même jour : le premier envoi a laissé la suite de GitHub rouge, faute d'avoir joué
`test_grille_large.py`, `test_solde_fusion.py` et `verifier_prose.py`. Réparé : la grille compte 19
cas types, l'accueil dit neuf points de PIB de réserves en 2070 au lieu de huit, et la fenêtre de la
garantie au jeu « jour 1 » est mesurée, non plus déduite.
