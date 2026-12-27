# L'analyse de DeepSeek : aucun régime ne manquait, aucune fiche n'était fausse (27 décembre 2026)

Le propriétaire a donné la liste des régimes de retraite faite par DeepSeek. Même méthode que
pour les six IA d'avant : chaque nom cherché dans les fiches, chaque écart vérifié dans un
texte ou un document officiel, chaque source qu'elle cite ouverte.

**Ce que DeepSeek avait, et nous non : aucun régime.** Sa liste nomme 52 de nos régimes en
cours, quand celle de Perplexity en nommait 38, celle de Grok 44, celle de ChatGPT 62 et la
meilleure de Claude 64. Elle nomme aussi dix de nos régimes fermés.

**Ce que ses sources ont fait corriger : rien.** Elle en cite vingt-quatre :

- dix-huit ont été lues, aux pages qui parlent des régimes. Deux d'entre elles ont été
  confrontées règle à règle à nos fiches : la page de la Douane sur les buralistes et celle de
  Service-Public sur la retraite additionnelle des fonctionnaires ;
- deux servaient déjà au dépôt, le rapport de 2026 du Conseil d'orientation des retraites et
  l'enquête de la DREES, dont nous avons l'édition suivante ;
- quatre ne se laissaient pas lire (« Reste », plus bas).

**Une liste officielle de plus** (`comptes_2025_complementaires`) : les huit régimes
complémentaires dont la loi approuve les comptes de 2025. Tous avaient leur fiche. Ses effectifs
sont des estimations provisoires : les fiches gardent ceux des caisses.

**Ce qui bouge dans le simulateur** : rien.

**Le compte** : inchangé, 67 régimes en cours, dont 58 calculés, et 23 fermés ; 107 fiches.

**Ce que DeepSeek dit de faux** est à `docs/regimes.md`, « l'analyse de DeepSeek », chaque point
avec son texte. Le plus visible : elle additionne 26, 16 et 3 régimes et trouve 42. Il y a 45
régimes, et quarante-deux situations professionnelles.

**Reste.**

- Les pages de la Caisse des dépôts sur la Banque de France et sur les ouvriers de l'État,
  fermées du 25 au 27 décembre.
- Deux pages du ministère du Travail, le panorama des régimes de janvier 2024 et la fermeture des
  régimes spéciaux, derrière un contrôle anti-robot.
- Les listes de la Cnav : leur site, legislation.lassuranceretraite.fr, était toujours en
  maintenance le 27 décembre.
- Ce que DeepSeek trouvera dans les fiches elles-mêmes. Lui redemander la liste n'apprendrait
  plus rien : la question suivante porte sur les règles, une fiche à la fois.

Test : `tests/test_listes_officielles.py`.
