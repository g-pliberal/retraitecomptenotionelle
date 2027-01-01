# Partir un 1er janvier dans un régime spécial (action 193, 1er janvier 2027)

Suite de `2026-12-31-le-salaire-minimal-des-electriciens-et-gaziers.md`, qui laissait ce point en reste.

**Les deux erreurs.** Dans un régime spécial, la pension se calcule sur le dernier salaire. Au départ d'un 1er janvier, le modèle
ajoutait à ce salaire une année entière de prix, alors que l'agent venait de le toucher en décembre. Puis il ajoutait à la pension la
hausse que les pensions reçoivent ce jour-là. Un électricien né en décembre 1961, payé au salaire moyen depuis ses vingt ans et parti
le 1er janvier 2024, recevait ainsi 7,4 % de trop pour toute sa retraite.

**La règle.**

- *La pension qui suit les services* se calcule sur le dernier salaire, tel quel. Les règlements ne le revalorisent que « lorsque la
  liquidation de la pension n'est pas concomitante à la cessation définitive de l'activité » (électriciens et gaziers, annexe 3 au
  statut, article 18 ; SNCF, décret n° 2008-639, article 14 ; RATP, décret n° 2008-637, article 22).
- *La pension qui attend* — l'agent a quitté son entreprise des années plus tôt — se calcule sur un salaire qui a suivi les hausses
  des pensions, celle du jour comprise. Le modèle lui donnait les prix, année par année.
- *La hausse du jour* ne va pas à la pension qui commence ce jour-là. L'instruction que le ministère adresse chaque année aux caisses
  ne vise que les pensions « liquidées avec entrée en jouissance antérieure au 1er janvier ». Partir le 1er janvier plutôt que le
  1er décembre fait donc perdre cette hausse : 5,3 % en 2024. Une exception, le 1er juillet 2022 : la loi du 16 août 2022 revalorise
  toutes les pensions ce jour-là. Avant 2009, la pension suivait les salaires, et le modèle garde la hausse du jour.
- *À l'Opéra et à la Comédie-Française*, chacun des six derniers salaires est revalorisé de la fin de son mois à la pension, même sans
  attente. Parti un 1er janvier, l'agent a donc la hausse du jour par ses salaires. Le texte de la Comédie-Française se lit aussi
  autrement : seuls ses artistes auraient cette revalorisation. L'Opéra, qui avait la même phrase, l'a récrite en 1995 sans ce doute.
- *L'agent en congé* — malade, en congé de maternité ou parental — n'a pas quitté son poste : sa pension n'attend pas, et se calcule
  sur le salaire de ce poste.
- *Le marin* a le salaire forfaitaire de sa catégorie, à la grille en vigueur le jour où sa pension commence. Elle change le 1er avril
  depuis 2009 : de janvier à mars, c'est encore celle de l'année d'avant. Le modèle prenait celle de l'année qui commence. Après 2026,
  la dernière grille suit désormais les prix, comme la loi le dit, et non plus les salaires : le marin né en 1985, parti à soixante ans,
  a 12 % de pension de moins.
- *Le minimum de pension de la SNCF* est celui du jour, et la hausse de ce jour n'y compte plus deux fois : le cheminot au minimum
  parti le 1er janvier 2024 a 1 392 € par mois, et non 1 466.

**Ce qui bouge.** Pension brute par mois, au salaire moyen depuis vingt ans. À gauche, le départ à soixante-deux ans, le 1er janvier
2024 ; à droite, l'agent né en mars 1963, passé dans le privé à cinquante ans, pension en avril 2025.

| Régime | Janvier 2024, au départ | En 2026 | Sorti à 50 ans, au départ |
|---|---|---|---|
| Industries électriques et gazières | 3 074 € → 3 014 € | 3 338 € → 3 108 € | 2 242 € → 2 186 € |
| SNCF | 2 911 € → 2 854 € | 3 161 € → 2 943 € | 1 978 € → 1 928 € |
| RATP | 2 875 € → 2 818 € | 3 122 € → 2 906 € | 1 907 € → 1 859 € |
| Banque de France | 3 045 € → 2 985 € | 3 306 € → 3 078 € | 1 996 € → 1 946 € |
| Opéra de Paris | 2 936 € → 3 031 € | 3 188 € → 3 126 € | 2 191 € → 2 109 € |
| Comédie-Française | 2 900 € → 2 994 € | 3 149 € → 3 087 € | 1 956 € → 1 883 € |
| Port de Strasbourg | 2 875 € → 2 818 € | 3 122 € → 2 906 € | 2 158 € → 2 104 € |
| Marins | 2 930 € → 2 873 € | 3 182 € → 2 962 € | 2 167 € → 2 091 € |

Le même départ, un mois plus tôt, ne bouge pas : l'électricien parti le 1er décembre 2023 a 3 014 € au départ, et 3 273 € en 2026. Le
personnel de la Seita, fermé aux embauches depuis 1980, suit la règle de la Banque de France. Les clercs de notaires n'avaient pas
cette erreur : leur pension se calcule sur la moyenne de plusieurs années, portée au mois du départ.

Les scénarios 3 et 5 gardent les droits acquis avant la réforme, et les comptent comme un départ le 1er janvier : la pension des agents
de ces régimes y baisse d'environ 1,6 %.

Le code est dans `moteur/js/droit/dernier_salaire.js` ; la règle, dans la fiche `dernier_salaire_regimes_speciaux` ; les tests, dans
`tests/test_dernier_salaire_regimes_speciaux.py`.

**Reste**, laissé de côté pour finir cet envoi.

*Des règles que le modèle n'a pas encore.*

- *La réversion des retraités payés par trimestre d'avance.* Le trimestre entamé restait acquis à la famille, et la réversion ne
  commençait qu'au trimestre suivant. Le modèle la fait commencer le mois d'après. C'était la règle des électriciens et gaziers
  jusqu'en mars 2013, de la SNCF jusqu'en décembre 2015, et de l'Agirc et de l'Arrco jusqu'en décembre 2013. L'écart est de deux
  mensualités au plus par décès, et ne concerne que ces décès passés. Fin 2024, 35 000 personnes ne recevaient de la caisse des
  électriciens et gaziers qu'une réversion, et 64 000 de celle de la SNCF ; le dépôt ne dit pas combien l'ont depuis ces années-là. Le
  code de ces deux caisses est commencé sur la branche `attente/reversion-payee-au-trimestre` ; sa note dit ce qui manque avant
  l'envoi.
- *Les veufs d'avant juillet 2008.* Chez les électriciens et gaziers comme à la SNCF, le veuf d'une agente n'avait la réversion qu'à
  soixante ans (Sénat, rapport n° 314 de 2006-2007, annexe 1). Le modèle la lui donne à tout âge. Nombre inconnu.
- *Les pensions d'avant 2009 à l'Opéra, à la Comédie-Française et à la Seita* suivaient le traitement des fonctionnaires (décrets
  n° 68-382, article 17, n° 68-960, article 15, et n° 62-766, article 140). Le modèle leur donne les hausses du régime général : parti
  en 1990, le retraité a aujourd'hui environ 9 % de trop. Ces trois caisses versaient 8 500 pensions en 2024, dont 6 100 à la Seita ;
  seules celles d'avant 2009 sont touchées.
- *Les pensions de réforme de la SNCF et de la RATP* suivent depuis avril 2014 les pensions d'invalidité, avec une hausse au 1er avril.
  Le modèle leur donne celle des autres retraités. Nombre inconnu.
- *Les marins* (62 600 retraités) : la grille du 1er septembre 2008, et celles d'avant 1993 qui ne sont pas du 1er juillet, manquent à
  la table. Leurs cotisations d'après 2026 suivent encore les salaires dans le modèle, quand la loi les fait suivre les prix.
- *La hausse des pensions du 1er janvier 2027* est de 1,8 % (instruction du 23 décembre 2026). Le modèle en est resté à la prévision,
  1,75 % : il manque 75 centimes par mois à une pension de 1 500 €. Tous les retraités sont concernés.
- *Les fonctionnaires* ont la même question ; un autre chantier s'en charge, avec le minimum garanti que plusieurs régimes spéciaux
  servent, et qui comptait la hausse du jour deux fois.

*Des questions à poser.*

- La réversion qui commence un 1er janvier, après un décès de décembre, reçoit-elle la hausse du jour ? L'instruction vise aussi les
  pensions « de droit dérivé », mais le défunt, lui, touchait déjà la sienne.
- À la Comédie-Française (440 pensions) : la revalorisation des six derniers salaires vaut-elle pour tous, ou pour les seuls
  artistes ? Dans le second cas, les autres agents partis le 1er janvier 2024 auraient 5 % de moins.
- À la CNIEG : un tract syndical de juillet 2022 annonçait les 4 % aux départs du second semestre 2022. La loi ne le dit pas, et deux
  retraités de la caisse disent ne pas les avoir reçus.
