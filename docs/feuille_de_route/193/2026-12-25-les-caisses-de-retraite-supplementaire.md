# Les caisses de retraite supplémentaire, une famille qui manquait (25 décembre 2026)

Le propriétaire : « oui je veux que tu creuses tout ; je pense qu'il ne faut pas
négliger les caisses qu'on aurait manquées ou les anciennes caisses ; il se peut que
nous ayons manqué des caisses qui délivrent encore des retraites ; par exemple, on
vient de voir la caisse des assurances ». Il rouvrait une liste arrêtée le matin même
(`193/2026-12-25-un-seul-compte-de-regimes.md`), et il avait raison.

**Ce que la session lui avait dit était faux.** À midi, elle répondait qu'une
dizaine de régimes au plus pouvaient manquer, presque tous minuscules. Elle
comparait des listes officielles qui s'arrêtent toutes au même endroit, aux
régimes de base et aux complémentaires. Aucune ne dit l'étage du dessus, et c'est
là que tout manquait : une famille de 80 caisses qui versaient, en 2007, environ un
milliard d'euros par an à environ 400 000 personnes. Des listes qui s'accordent ne
prouvent rien de ce qu'aucune ne compte.

**Ce qui entre.** Six fiches, toutes hors du calcul :

| Fiche | Qui | État |
|---|---|---|
| `kerialis` | le personnel des cabinets d'avocats, par la loi | en vie |
| `carco` | les employés de commissaires de justice | en vie |
| `cpcea_retraite_supplementaire` | les salariés des exploitations agricoles | en vie |
| `ccpma_retraite_supplementaire` | Crédit agricole, coopératives, Mutualité sociale agricole | en vie |
| `orpesc` | les courses de chevaux, payées par les gains non réclamés | fermée |
| `caisses_entreprise_fermees` | 57 caisses d'entreprise et celle des potasses d'Alsace | fermées |

La page passe de 98 à 104 fiches, de 63 à 67 régimes en cours, de 19 à 21 fermés.
Quatre fiches sont corrigées : la Compagnie générale maritime, les ports, les
régimes intégrés, la Banque de France. Le détail, les textes et les noms qui
restent en doute sont dans `docs/regimes.md`, « Ce qu'une sixième passe a trouvé ».

**La preuve qu'elles paient encore**, trouvée pour chacune ou dite manquante :
Esso, 52,1 millions d'euros en 2025 (North Atlantic Energies, rapport financier
annuel, p. 162) ; Caisses d'épargne et Banques populaires, 1 015 et 185 millions à
verser de 2026 à 2030 (groupe BPCE, document d'enregistrement universel 2025, note
8.2.4) ; courses, 531,62 millions dus aux retraités fin 2024 (France Galop, comptes
annuels, p. 95) ; CPCEA et CCPMA, 33,9 et 134 millions versés en 2024 (rapports sur
la solvabilité) ; CARCO, près de 8 000 allocataires. Pour la plupart des 57, rien
n'a été cherché dans les comptes de chaque entreprise : la fiche ne le prétend pas.

**La règle**, dans `docs/definitions.md` : une fiche pour la caisse que la loi ou un
accord impose à tout un métier, une seule pour celles des entreprises, aucune pour
la retraite qu'une entreprise ou une branche achète à un assureur. La même page dit
quand la liste se relit : en octobre, avec le Journal officiel de l'année, et
aussitôt pour une caisse qui paie encore.

**Une erreur évitée de peu.** Deux des 78, la caisse du Crédit mutuel
Centre-Est Europe et celle de la banque Rothschild, étaient d'abord rangées avec
les banques de l'accord du 13 septembre 1993. Rien ne le dit pour elles : elles sont
à la fiche des entreprises, qui n'affirme rien de plus que le rapport de 2010.

**Reste.** Kerialis est la seule des quatre que la loi impose : la valeur de ses
points et ses taux, année par année, permettraient de l'ajouter au droit applicable.
Le nombre de retraités de la CPCEA, de la CCPMA et des courses n'est publié nulle
part où la session a cherché.
Un défaut plus ancien, vu en passant : un nombre écrit dans une phrase de fiche
(« 21 008 retraités ») se coupe en fin de ligne sur un téléphone, `typographier`, dans
`moteur/js/gabarit.js`, ne liant pas les milliers.

**Aucune simulation ne bouge.** Tests : `tests/test_listes_officielles.py`,
`tests/test_page_caisses.py`.
