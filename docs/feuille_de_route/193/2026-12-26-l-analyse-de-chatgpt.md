# L'analyse de ChatGPT : aucun régime ne manquait, le port de Strasbourg était faux (26 décembre 2026)

Le propriétaire a donné le répertoire des régimes fait par ChatGPT : neuf pages, 92 entrées,
chacune avec ses sources. Même méthode que pour Mistral, Gemini et Grok : chaque entrée
cherchée dans les fiches, chaque écart vérifié dans un texte ou un document officiel.

**Ce que ChatGPT avait, et nous non : aucun régime.** Il nomme 62 de nos 68 régimes en cours,
quand Grok en nommait 44, et nous n'y avons pas trouvé d'erreur. Il oublie les pilotes de port,
les titulaires des ports de Bordeaux, du Havre et de Marseille, le personnel des Journaux
officiels, et trois caisses de retraite supplémentaire obligatoire (Kerialis, CPCEA, CCPMA).

**Ce que ses sources ont fait corriger.**

- *Le port de Strasbourg* a fermé son régime le 1er janvier 2015, et non en 2016 (étude
  d'impact du projet de loi n° 2623, 24 janvier 2020, page 881). La même étude donne la retenue
  des agents, 8,69 % en 2018 et 10,58 % en 2025. La fiche disait 10,85 % depuis 1930, sans
  source.
- *L'avocat au Conseil d'État et à la Cour de cassation* est à la caisse des avocats (L. 651-1).
  Notre menu l'envoyait à la CAVOM, avec les officiers ministériels.
- *L'expert-comptable et l'avocat salariés* n'étaient pas nommés dans les fiches de leurs
  caisses. Le simulateur ne les calcule pas ; les fiches le disent maintenant.
- *Les élus* : les deux associations des anciens conseillers de Paris, les ministres polynésiens
  passés à la caisse des salariés en juin 2024, les élus de Wallis-et-Futuna.
- *L'Agirc-Arrco à Mayotte* : possible par un accord d'entreprise, et non « pas applicable ».
- *Les clercs de notaire d'Alsace-Moselle* ont aussi le régime général, que la CRPCEN complète
  (décret n° 90-1215, articles 124 et 130). La fiche et sa ligne « simulateur » le disent. Le
  total est celui des autres départements depuis juillet 1951, sauf de 1991 à août 2008.

**Ce qui bouge dans le simulateur.** Pensions brutes par an, l'année du départ, à 64 ans :

| Qui | Avant | Après |
|---|---|---|
| Agent du port né en 1990, recruté en janvier 2015, au salaire moyen | 62 982 € | 43 888 € |
| Avocat au Conseil d'État né en 1963, de 28 à 64 ans, 2 fois le salaire moyen | 31 356 € | 29 287 € |
| Le même, 4 fois le salaire moyen | 51 053 € | 47 128 € |

Aucun des 1 026 témoins ne bouge au scénario 1. L'agent du port entré avant 2015 garde sa
pension ; sa fiche de paie de 2026 retient 10,58 % au lieu de 10,85 %. Le scénario 2, qui ne
compte que ce que l'agent a versé lui-même, baisse fort pour les plus anciens : ils n'ont sans
doute rien versé avant 1984.

**La retenue du port d'avant 2018 est déduite, et non lue.** Les agents embauchés avant 1984
payaient 0,84 % en 2018 et devaient payer 2,73 % en 2025, les autres 7,85 points de plus.
- *Avant 1984*, rien : 0,84 et 2,73 sont les seules hausses des années 2010 (0,30 + 2 × 0,27, et
  0,30 + 9 × 0,27).
- *De 1984 à 2013*, la retenue des fonctionnaires, qui était de 7,85 % de 1991 à 2010.
- *De 2014 à 2017*, celle de la SNCF moins 0,10 point, l'écart exact de 2018 et de 2025.

Un second Opus a relu ces règles avant l'envoi. Il a fait remplacer un taux unique de 7,85 %
par ces marches, et préciser six citations.

**Le compte** ne change pas : 68 régimes en cours, 105 fiches.

**Reste.**

- *La retenue des agents de cinq autres régimes spéciaux est fausse*, trouvée dans le tableau de
  la même étude (pages 408 et 409). Nos fiches portent un taux unique depuis des années, quand
  des décrets en donnent les marches :

  | Régime | 2018, notre fiche | 2018, le texte | Où lire les marches |
  |---|---|---|---|
  | SNCF | 10,85 % | 8,79 % | décret n° 2007-1056, article 2, VI (LEGIARTI000048896711) |
  | RATP | 12,29 % | 12,55 % | décret n° 2005-1638, article 1er (LEGIARTI000050710633) |
  | Électricité et gaz | 12,29 % | 12,68 % | décret n° 2006-110, article 1er (LEGIARTI000029924593) |
  | Opéra de Paris | 10,85 % | 8,84 % | décret n° 91-613, article 6 (LEGIARTI000053302488) |
  | Comédie-Française | 10,85 % | 8,84 % | décret n° 91-613, article 7 (LEGIARTI000053302491) |

  Les mines sont à 7,85 %, et notre fiche à 8,05 %. Aucune pension du scénario 1 n'en dépend :
  la fiche de paie et le scénario 2, si. À faire après le chantier du service national dans les
  régimes spéciaux, qui touche les mêmes fiches.
- Un statut pour l'expert-comptable salarié, l'avocat salarié et l'officier ministériel salarié.
- Les clercs d'Alsace-Moselle partis de 1991 à août 2008 : leur complément avait sa formule
  (décret n° 90-1215, articles 130 à 132, versions de 1990). Il faudrait demander le département.
- La clerc partie à cinquante-cinq ans entre février 1977 et juillet 1978 a droit à des
  soixantièmes, et non à des cinquantièmes. Le décret n° 78-780, qui les abroge, est lu (JO du
  26 juillet 1978), mais le moteur ne porte qu'un âge avant 2008, et ne la distingue pas.

Le détail et les sources : `docs/regimes.md`, « l'analyse de ChatGPT ». Tests :
`tests/test_port_de_strasbourg.py`, `tests/test_listes_officielles.py`,
`tests/test_fiche_date_d_entree.py`.
