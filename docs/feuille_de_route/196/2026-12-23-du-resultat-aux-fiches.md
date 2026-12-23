# Du résultat du simulateur aux fiches des régimes

*Action 196, lot 8 de l'évaluation du dossier GPT, 23 décembre 2026. Le
propriétaire, le 22 : « le statut dans le simulateur, les régimes dans la page
des caisses, et l'on lie ces deux pages par les fiches ».*

**Le nom.** 23 des 88 régimes calculés portaient le nom d'un organisme : un
salarié lisait « Association pour le régime de retraite complémentaire des
salariés ». Le champ `nom` nomme désormais le régime, sa caisse entre
parenthèses ; onze régimes sans calcul et l'Agirc-Arrco suivent. Le nom de la
ligne d'inventaire et le titre de la fiche, qui le redisaient, sont partis de
37 fichiers : sans titre à elle, une fiche prend le nom de son régime.

**Le lien.** Dans le résultat, chaque régime mène à sa fiche, sa caisse à côté
quand son nom ne la dit pas (`fichesDesRegimes`, `pages.js`). Un ancien régime
mène à la fiche de celui qui l'a repris, au bout de sa chaîne `integre_dans`,
et le dit.

**Une ligne par régime d'aujourd'hui.** L'Arrco, sa tranche 2 et l'Agirc-Arrco
se réunissent, dans le détail du système 1 comme dans le tableau des quatre
systèmes ; leurs parts s'ouvrent d'un clic. Le chemin de la pension depuis le
départ et la réversion gardent une ligne par régime d'origine : les
coefficients et les règles y diffèrent.

**Vérifié.** Les simulations témoins ne bougent d'aucun chiffre ; les sept
tests de `tests/test_du_resultat_aux_fiches.py`, vus rouges d'abord.
