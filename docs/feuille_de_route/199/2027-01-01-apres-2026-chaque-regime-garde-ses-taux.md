# Après 2026, chaque régime garde ses taux dans les scénarios purs

Suite de `2027-01-01-les-sommes-des-liberaux-et-la-remise.md`. Le propriétaire a répondu
le 1er janvier 2027 à « Créditer après 2026 ce que chaque régime prélève vraiment ? » :
« Oui, les vrais taux de chaque régime ».

## Ce qui était faux

Les scénarios 2 à 5 quittaient la réalité en 2026 : tout le monde y passait au régime
unique, au taux d'un salarié du privé, 27,98 % des deux parts. Or ce régime est une mesure
de la proposition. Un compte théorique dit ce que rendrait ce qui a été cotisé ; il ne
change pas ce que l'on cotise. Le taux prêté était faux dans les deux sens : trop bas pour
l'agent de l'État, dont l'employeur verse 46,4 % du traitement pour sa seule retraite, trop
haut pour l'exploitant agricole ou pour l'assuré de Nouvelle-Calédonie.

## Ce que fait le modèle

La fusion a quitté la couche commune `comptes_notionnels` pour une couche à elle,
`regime_unique`, que seuls empilent l'univers de la proposition et ses variantes. Dans les
scénarios 2 à 5, chaque régime prélève après 2026 son dernier taux connu, avec ses plafonds,
et l'employeur public verse le sien. Le cycle de vie fait payer à ces scénarios ce que paie
le scénario 1, toute la vie. Les comparaisons entre la proposition et un régime unique au
taux d'aujourd'hui demandent désormais la fusion explicitement (`scripts/solde_fusion.py`,
variantes `*_regime_unique`).

## Ce qui bouge

Scénario 4, au salaire moyen de 21 à 64 ans, pension nette par mois en euros constants.
Les scénarios 1 et 6 ne bougent pour personne ; le salarié du privé, non plus.

| Statut | Né en 1965 | Né en 1985 | Né en 2000 |
|---|---:|---:|---:|
| Fonctionnaire de l'État | 2 392 → 2 554 € | 2 098 → 3 240 € | 1 677 → 3 395 € |
| Fonctionnaire territorial | 2 166 → 2 284 € | 1 948 → 2 928 € | 1 655 → 3 209 € |
| Agent de la SNCF | 2 503 → 2 606 € | 2 222 → 3 014 € | |
| Agent de la RATP | 1 791 → 1 821 € | 1 837 → 2 060 € | 1 686 → 2 045 € |
| Agent des industries électriques | 2 147 → 2 229 € | 2 119 → 2 740 € | 1 767 → 2 746 € |
| Médecin libéral | 2 181 → 2 232 € | 1 916 → 2 328 € | 1 674 → 2 334 € |
| Exploitant agricole | 1 212 → 1 234 € | 1 523 → 1 478 € | 1 621 → 1 527 € |
| Contractuel public | 1 517 → 1 512 € | 1 611 → 1 593 € | 1 630 → 1 605 € |
| Salarié de Nouvelle-Calédonie | 1 309 → 1 291 € | 1 561 → 1 419 € | 1 621 → 1 393 € |

Sur la page Coût, la dépense rapportée à celle du système actuel : le scénario 4 passe de
0,86 à 0,87 en 2043 et de 0,72 à 0,76 en 2070 ; le 5, de 1,01 à 1,03 à son sommet et de 0,79
à 0,83 en 2070 ; le 3, de 0,51 à 0,49 en 2070. La proposition reste à 0,61.

**À lire avec prudence.** La fonctionnaire de l'exemple du README passe au-dessus du système
actuel dans le scénario 4, de 1 % en dessous à 17 % au-dessus : la contribution de l'État,
même réduite à la part que la Cour des comptes rattache à la retraite de l'agent, rapporte
plus dans un compte que le régime ne sert. C'est un taux d'équilibre, que l'État relève
quand il recrute moins ; le modèle le prolonge tel quel jusqu'en 2070.
