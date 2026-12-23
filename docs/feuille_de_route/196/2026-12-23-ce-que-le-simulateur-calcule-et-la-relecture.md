# Ce que le simulateur calcule, et la relecture des fiches

*Action 196, lot 8 de l'évaluation du dossier GPT, 23 décembre 2026.*

**Ce que le simulateur calcule.** Chaque fiche le dit, selon la couverture de
son régime à l'inventaire. Quand il n'est pas calculé en entier, la phrase
`caisse.simulateur` dit ce qui manque, version courte de `manque` ou de
`raison_hors_champ`. « Modélisé » veut dire « à toutes les époques », non « sans
rien oublier » : le régime général, les salariés agricoles, les IEG et la RAFP
nomment aussi leurs règles non calculées (rachats, amiante, minimum…).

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
sans changer ne la redemande pas, mais le script la nomme ; les règles communes
à plusieurs régimes et les tables annuelles restent hors de l'empreinte.

**Relu.** Un second Opus 5.6 a lu les 89 fiches contre leur règle : onze
phrases corrigées dans dix fiches. Mayotte et l'ASV des médecins redisaient un
`manque` périmé, corrigé aussi ; la SEITA passe de « modélisé » à « partiel »
(départ à 55 ans des ouvrières, salaire de référence de l'article 117) ; les
chemins de fer secondaires disaient l'État payeur, quand L. 715-1 et L. 134-3
nomment la complémentaire des transports et la Cnav.

**Les textes.** Huit fiches, et non dix-huit, ne citaient aucun texte de leur
ligne d'inventaire ; six en citent un de plus (RATP, IEG, navigants,
indépendants, avocats, Polynésie). Les vétérinaires et le Cese citaient déjà
les leurs, sous un autre nom.

**Reste.** Les codes de données de chaque caisse dans le bloc (étape B) ; la
population, dite en trois endroits, chacun pour un lecteur : le modèle, le
tableau des régimes, la fiche.

**Pour l'étape C : un test trop faible.**
`test_une_fiche_cite_un_des_textes_de_sa_ligne_d_inventaire` compare aussi les
22 premiers signes des références. « code de la sécurité sociale » suffit donc
à le satisfaire : la CNAVPL, la CNBF, la MSA des salariés et celle des
exploitants passent sans citer un seul texte de leur ligne. À durcir avec la
liste unique.

**Les rachats.** Le simulateur ne compte ni les trimestres rachetés ni les
versements pour la retraite (`rachats_et_versements`, pas encore modélisée) :
la saisie et la méthode le disent, et un test lie la phrase à la règle.
