# L'analyse de Perplexity : aucun régime ne manquait, ceux des ports étaient fermés (26 décembre 2026)

Le propriétaire a donné la liste des régimes de retraite faite par Perplexity. Même méthode
que pour Mistral, Gemini, Grok et ChatGPT : chaque ligne cherchée dans les fiches, chaque
écart vérifié dans un texte ou un document officiel.

**Ce que Perplexity avait, et nous non : aucun régime.** Sa liste nomme 38 de nos régimes en
cours, quand celle de Grok en nommait 44 et celle de ChatGPT 62.

**Ce que ses sources ont fait corriger : les ports.** Perplexity renvoie aux régimes spéciaux
de l'Assurance retraite. En cherchant, de là, ceux que la Cnav dit supprimés, on a trouvé que
la fiche des titulaires des ports de Bordeaux, du Havre et de Marseille
(`ports_autonomes_titulaires`) était fausse sur quatre points :

| | La fiche disait | Les textes disent |
|---|---|---|
| Le régime | en cours | fermé : Bordeaux en 1952, Marseille le 1er juillet 1959, Le Havre le 1er janvier 1962 |
| Les règlements | « pas publiés » | au Journal officiel, en annexe des décrets de Marseille et du Havre |
| La pension | « s'ajoute au régime général » | un minimum garanti : la caisse ne paie que ce qui manque |
| Bordeaux | « on ne sait pas si la pension est entière » | au régime général depuis 1952 |

Un exemple, au Havre : 37 ans de service garantissent 37/60 du dernier traitement, soit 1 233 €
par mois pour un traitement de 2 000 €. Si le régime général et la complémentaire en versent
1 100, la caisse ajoute 133 €. À lire la fiche, elle en ajoutait 1 233.

Les textes, lus sur le fac-similé : décret n° 59-809 du 4 juillet 1959 (JO du 8, p. 6803 à
6805) et décret n° 62-152 du 18 janvier 1962 (JO du 10 février, p. 1470 à 1472). Pour Bordeaux,
le Sénat dit la date et cite le décret n° 52-286 du 27 février 1952 (rapport n° 134
(2015-2016), tome VII, article 18, note 21), dont l'index ne porte que le titre, sans la ville.
Marseille payait encore 220 personnes en 2016 (Cour des comptes, rapport délibéré le 18 juillet
2016, p. 92). Les mêmes textes étaient transcrits depuis novembre au dossier du projet, sauf
celui de Bordeaux ; la fiche ne les avait pas repris.

**Une liste officielle de plus**, confrontée ligne à ligne : les dix régimes spéciaux du décret
n° 2014-1617, article 1er. Tous avaient leur fiche.

**Ce qui bouge dans le simulateur** : rien. Il ne calcule pas les ports, et la fiche dit
maintenant pourquoi : les derniers agents concernés ont plus de quatre-vingts ans.

**Le compte** : 67 régimes en cours, dont 58 calculés, et 24 fermés ; 107 fiches.

**Ce que Perplexity dit de faux, ou de dépassé.**

- *« 26 régimes de base, dont 19 encore ouverts »* est le compte du Sénat (rapport général
  n° 139 (2025-2026), tome III, annexe 24, p. 18 et 19). Deux de ces lignes ne sont pas des
  régimes de retraite : la SASPA, qui verse le minimum vieillesse, et le RISP, qui indemnise les
  accidents des pompiers volontaires. Quatre, que son tableau ne grise pas, sont fermées depuis
  longtemps : la Seita, la préfecture du Haut-Rhin, les chemins de fer d'Éthiopie et d'outre-mer.
  Selon nos fiches, il reste 24 lignes, dont 14 prennent encore de nouveaux affiliés.
- *Les salariés agricoles* ne sont pas à la complémentaire de la MSA, propre aux non-salariés :
  ils sont à l'Agirc-Arrco.
- *La Sécurité sociale des indépendants* ne gère plus leur complémentaire : ses caisses ont
  disparu en 2020, et l'Assurance retraite verse leurs pensions.
- *La RAFP* est gérée par son établissement public, l'ERAFP. La Caisse des dépôts n'en est que
  l'opérateur.
- *Le décret du 24 décembre 2014* n'est pas la liste légale des régimes spéciaux : il nomme ceux
  que le compte pénibilité écarte. La liste est à l'article R. 711-1 du code de la sécurité
  sociale.
- *La retraite supplémentaire* n'est pas toute facultative : quatre caisses de métier sont
  obligatoires (Kerialis, CARCO, CPCEA, CCPMA).

**Reste.**

- La garantie des ports n'est pas calculée. Le dossier de novembre proposait trois voies au
  propriétaire. L'avis de cette session : ne pas la calculer, faute de carrière à simuler.
- Les listes de la Cnav, « régimes spéciaux », « régimes de base obligatoires » et « régimes
  spéciaux supprimés » : leur site, legislation.lassuranceretraite.fr, était en maintenance. Seuls
  des extraits de moteur de recherche ont été lus. À confronter ligne à ligne dès son retour.
- Ce que le décret n° 52-286 a laissé du règlement de Bordeaux de 1946 : ce numéro du Journal
  officiel, celui du 8 mars 1952, n'est pas dans nos fac-similés.
- Ce que Marseille paie encore après 2016 : un extrait de moteur de recherche donne une provision
  pour sa caisse dans les comptes de 2024 du port, mais le site des impôts, qui les publie, était
  en maintenance.

Le détail et les sources : `docs/regimes.md`, « l'analyse de Perplexity ». Tests :
`tests/test_ports_fermes.py`, `tests/test_listes_officielles.py`, `tests/test_page_caisses.py`.
