# Les gérants de débits de tabac : quatre fiches versées, sans les points d'avant 2005

**La demande.** Le 4 décembre, l'intégration de la proposition du dossier
des gérants de débits de tabac (RAVGDT), préparée du 24 au 29 novembre. Sur
Opus 5.5, relue sur Fable 5.2 avant l'envoi. Seul chantier sur le régime.

**Fait.** Versées dans `regles/` : `ravgdt_age_et_reduction` (6 versions),
`ravgdt_cotisation` (6), `ravgdt_rente_ou_capital` (8), `ravgdt_reversion`
(9). Versées dans `textes/apportes/` : les 23 arrêtés et le décret lus au
Journal officiel, de 1963 à 1996 (fac-similés du projet). Le bloc `code` de
chaque fiche dit ce qui tourne aujourd'hui ; ce qui reste à écrire (réduction
de 60 à 64 ans, rente ou capital, plafond des remises, valeur de service,
réversion propre) est en prose, avec les tables marquées « à poser ».
`reformes.yaml` : `ravgdt_1990` est l'arrêté du 10 octobre 1990, non du 16.
Sept couples fiche-réforme classés. `tests/test_ravgdt.py` : chaque passage
cité d'un arrêté lu au Journal officiel se retrouve dans sa transcription
(38 citations pour la réversion), et les versions se suivent sans trou.

**Laissé dehors** : tout ce qui touche aux points d'avant 2005, au choix du
propriétaire. La fiche `ravgdt_allocation_viagere` de `main` reste telle ;
les en-têtes des transcriptions ne renvoient pas aux versions proposées
pour ces points (`remises_corrigees_de_1963`, `tranches_a_120_pour_cent`,
`tranches_a_130_pour_cent`, et `services_d_avant_1963` dans sa forme
proposée).

**Trouvé à la relecture.** Le modèle ne sert aucune réversion au RAVGDT :
aucune fiche de `Reversions.FICHES` ne porte le régime, et `reversion`
pose sa ligne à 0 (`non_portee`). La fiche est donc `manquante`. Au texte,
la réversion de 2018 est la moitié des points retenus, 200 points au moins
après quinze ans.

**Ce qui bouge.** Aucun calcul : aucun témoin ne bouge.

**Reste.** Le moteur (points depuis 2005, réduction, rente ou capital,
réversion), les taux de cotisation de 2006 à 2025, le fichier de régime
proposé, l'exemple de la Douane, les réformes de 1981 et de 2006.
