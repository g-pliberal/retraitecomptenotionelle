# Les recherches d'une autre IA, confrontées aux fiches (25 décembre 2026)

Le propriétaire a demandé la liste des régimes à Mistral, une fois simplement, une
fois en recherche approfondie, et veut savoir ce qu'elle apprend. D'autres IA
suivront. Une recherche est une piste, pas une source : chaque nom a été cherché
dans les fiches, et chaque écart dans un texte ou un document officiel.

**Ce que Mistral avait, et nous non.** Tout vient de sa recherche approfondie ; la
simple n'a fait changer aucune fiche.

- *Le bâtiment.* La complémentaire des entrepreneurs du bâtiment n'existe plus depuis
  le 1er janvier 2023 : ses points sont devenus des points du RCI (Assurance retraite,
  1er décembre 2022 ; Conseil d'orientation des retraites, juillet 2024). Notre fiche
  la disait servie à part. Elle est retirée ; celle du RCI le dit.
- *L'électricité et le gaz d'Algérie, du Maroc et de Tunisie.* L'État paie encore ces
  retraites, et le Sénat les compte comme un régime. Une fiche de plus, parmi les
  régimes fermés (`electricite_gaz_afrique_nord`).
- *La Nouvelle-Calédonie.* Les réserves de la caisse sont épuisées depuis mai 2026, et
  une réforme a été votée le 22 décembre, sans être promulguée. Notre fiche disait que
  la caisse y puisait encore.
- *Wallis-et-Futuna.* La caisse existe depuis 1978 ; le simulateur la faisait cotiser
  dès 1975, en sachant l'écart.

**Une liste de plus, que Mistral cite.** Le tableau des quarante-deux situations, au
budget de 2027, nomme quarante-cinq régimes : tous avaient leur fiche, et un test le
relit désormais.

**Le compte ne change pas** : une fiche fermée part, une autre arrive. Toujours 104
fiches, 67 régimes en cours et 21 fermés.

**Ce qui bouge dans le simulateur** : les seules carrières de Wallis-et-Futuna d'avant
1978. Au salaire moyen, un salarié né en 1935 et parti à 64 ans, en 1999, a 21 ans de
cotisation au lieu de 24 : sa pension passe de 984 à 861 € par mois, en euros de 1999.
Né en 1945 et parti au même âge, il ne perd rien : le barème de la fiche s'arrête à
trente ans, une approximation déjà déclarée (`wallis_et_futuna_pension_des_salaries`).
Les pensions en comptes notionnels perdent les mêmes années, de 1 à 12 % selon la
génération.

**Ce que Mistral n'avait pas** : les pilotes maritimes, les quatre caisses de métier où
l'employeur doit cotiser, les anciennes caisses d'entreprise (Esso, Saint-Gobain),
celles des assurances et des courses de chevaux. Elle rangeait la retraite du
personnel de la caisse des mines dans le régime des mines : cette retraite a pourtant
son arrêté et ses comptes.

**Reste.**

- Porter la réforme calédonienne une fois promulguée (règle `cafat_pension_de_base`).
- Lire la circulaire qui a converti les points du bâtiment, et son coefficient : le
  site des circulaires de l'Assurance retraite ne répondait pas.
- Relire à la source la date de Wallis-et-Futuna : les sites de l'IEOM et de la caisse
  ne répondaient pas, et leurs phrases viennent des extraits d'un moteur de recherche.
- Le complément de retraite que l'État paie aux conducteurs routiers (décret
  n° 55-1297, article 42) : le simulateur ne demande pas ce métier, et ne le sert pas.

Le détail et les sources : `docs/regimes.md`, « Ce qu'une septième passe a trouvé ».
Tests : `tests/test_listes_officielles.py`, `tests/test_caisses_du_pacifique.py`.
