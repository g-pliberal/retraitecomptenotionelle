# Ce que le simulateur calcule, et la relecture des fiches

*Action 196, lot 8 de l'évaluation du dossier GPT, 23 décembre 2026.*

**Ce que le simulateur calcule.** Chaque fiche le dit, selon la couverture de
son régime à l'inventaire. Quand il n'est pas calculé en entier, la phrase
`caisse.simulateur` dit ce qui manque, version courte de `manque` ou de
`raison_hors_champ` ; elle est exigée de ces fiches, et d'elles seules.

**Une situation à simuler.** Chaque fiche d'un régime calculé ouvre le
simulateur sur une carrière où ce régime sert une pension, ce qu'un test
vérifie une par une ; `caisse.exemple` ne porte que ce qui s'écarte de la
situation d'office (`EXEMPLE_D_OFFICE`, `pages.js`).

**Les nombres lus dans la règle.** Un taux, un montant ou un âge que la règle
porte s'écrit `{regle.cotisation.1.taux_cotisation_retraite}` dans la phrase :
la ligne en vigueur au jour de la relecture. Un test refuse qu'un taux de
cotisation ou une valeur de point soient retapés.

**La relecture.** `caisse.relue` garde le jour où les phrases ont été relues et
l'empreinte de la règle de ce jour. Une règle qui change rougit la suite ;
`python scripts/relire_fiche.py <régime>` montre la règle et les phrases,
`--relue` inscrit la relecture. Une règle écrite d'avance qui entre en vigueur
sans changer ne la redemande pas.

**Relu.** Un second Opus 5.6 a lu les 89 fiches contre leur règle : onze
phrases corrigées dans dix fiches. Mayotte et l'ASV des médecins redisaient un
`manque` périmé, corrigé aussi ; la SEITA passe de « modélisé » à « partiel »
(départ à 55 ans des ouvrières, salaire de référence de l'article 117) ; les
chemins de fer secondaires disaient l'État payeur, quand L. 715-1 et L. 134-3
nomment la complémentaire des transports et la Cnav.

**Reste.** Les codes de données de chaque caisse dans le bloc (étape B) ; dix-huit
fiches ne citent aucun texte de leur ligne d'inventaire ; la population se dit
encore en trois endroits.
