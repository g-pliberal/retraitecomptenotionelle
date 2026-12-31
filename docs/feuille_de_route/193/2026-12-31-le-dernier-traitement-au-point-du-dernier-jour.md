# Le dernier traitement d'un fonctionnaire se lit au point du dernier jour de service (action 193, 31 décembre 2026)

Le fil sur les pensions calédoniennes l'avait vu : le modèle comptait une fois et demie la hausse du point d'indice
survenue l'année d'avant le départ, et oubliait celle de l'année même.

**La règle.** La pension est un pourcentage du « traitement ou la solde soumis à retenue afférents à l'indice » tenu « au
moment de la cessation des services » (code des pensions, L. 15 ; CNRACL, décret n° 2003-1306, article 17 ; ouvriers de
l'État, décret n° 2004-1056, article 14). Le code de 1964 et la loi de 1948 le disaient déjà. C'est donc le point du dernier
jour travaillé. La hausse du 1er juillet 2022 l'a montré : l'agent radié ce jour-là a gardé l'ancien point et reçu les 4 % des
pensions ; radié le lendemain, il a eu le nouveau point, et pas les 4 %. Avant 2004, la pension suivait ensuite le traitement :
elle se prenait au point du jour où elle commençait. Le personnel de la caisse des mines a la même règle : son statut lui
donne les traitements de l'État (titre II, article 34), et sa pension renvoie au code (article 40).

**L'erreur.** Une carrière bâtie par le modèle paie l'année à son salaire moyen, qui porte déjà une part de la hausse. Le modèle
le multipliait par le rapport des points de deux 1ers janvier. Il lit maintenant le point moyen des mois payés, et celui du
dernier jour. La pension différée part du même point ; la pension servie avant 2004 suit chaque hausse à sa date ; l'agent
mort en service laisse la pension du mois de sa mort, et non du premier jour du trimestre ; le retraité aussi, et non celle du
31 décembre suivant. La série datée du point, qui commençait en 1976, remonte à 1960.

Pension annuelle au départ d'agents entrés à vingt ans, au salaire moyen :

| Qui | Avant | Après |
|---|---:|---:|
| Agent de l'État né le 1er janvier 1961, parti le 1er janvier 2023 | 35 797 € | 35 182 € |
| Agent territorial né en avril 1961, parti le 1er janvier 2024 | 33 823 € | 33 571 € |
| Sous-officier né le 1er janvier 1981, parti le 1er janvier 2023 | 17 501 € | 17 200 € |
| Agent de l'État né le 1er juillet 1960, parti le 1er juillet 2022 | 35 047 € | 34 445 € |
| Agent de l'État né le 1er octobre 1960, parti le 1er octobre 2022 | 35 047 € | 35 650 € |
| Agent de l'État né le 1er janvier 1956, parti le 1er janvier 2018 | 32 273 € | 32 096 € |
| Agent de l'État né le 1er janvier 1921, parti le 1er janvier 1981 | 9 554 € | 9 008 € |
| Agent de l'État né le 1er octobre 1921, parti le 1er octobre 1981 | 9 665 € | 10 261 € |
| Agent de la caisse des mines né le 1er janvier 1961, parti le 1er janvier 2023 | 35 159 € | 34 101 € |
| Conjoint de l'agent de l'État né en 1970, mort en service en juillet 2022 | 11 684 € | 11 885 € |
| Conjoint de l'agent de l'État né en février 1960, parti le 1er février 2022, mort en mars | 18 225 € | 17 222 € |

À brut égal, la caisse des mines et l'État donnent la même pension ; le tableau part du même net. Un départ à venir ne bouge
pas : aucune hausse du point n'est encore décidée. Soixante-treize des 1 072 cas témoins bougent,
tous passés par la fonction publique ou la caisse des mines : −0,84 % en médiane au scénario 1, de −5,72 % à +0,25 %, et, pour
les droits d'avant la bascule, aux scénarios 3 et 5.

**Contrôles.** Les 149 cas de `tests/test_dernier_traitement.py` viennent des textes et des valeurs publiées du point ; 125
échouaient avant. L'écart avec Destinie 2, le modèle de l'Insee, tombe de 0,6 % à 0,05 % sur une pension de l'État de 2018.
OpenFisca, qui ne lit le point qu'au 1er janvier, a la même erreur ; une fois sa lecture convertie, les deux traitements
s'accordent au millionième. TRAJECTOiRE revalorise le salaire comme une pension : 0,74 % de plus que nous pour un départ de
janvier 2024. Une trentaine de tests figeaient l'erreur, et sont repris.

**Relecture.** Un second Opus 5.6 a relu la règle et le code. Il a refait le tableau et comparé 936 départs au point publié :
la règle tient. Il a trouvé deux défauts, corrigés avec leurs tests : le calcul s'arrêtait en erreur pour des agents morts
en service avant décembre 1984, et la réversion d'un retraité prenait les hausses de l'année venues après sa mort, le quart
que la loi n° 64-1339 accordait chaque 1er décembre jusqu'en 1967 compris. Le personnel de la caisse des mines s'y est ajouté
après, sur un refus des tests de l'envoi ; il l'a relu aussi : 510 carrières sur 510 y ont la pension de l'État.

**Reste** :

- **La même erreur, plus grosse, dans les régimes spéciaux** qui calculent sur le dernier salaire : SNCF, RATP, industries
  électriques et gazières, Banque de France, marins, Comédie-Française, Opéra, port de Strasbourg, Seita. Un départ au
  1er janvier y porte le salaire de l'année d'avant par l'inflation de l'année qui commence : 4,9 % de trop en janvier 2023,
  2,0 % en janvier 2024, 1,75 % à chaque 1er janvier à venir. S'y ajoute la revalorisation des pensions de ce jour. Le fil
  « Corriger les départs au 1er janvier » la prend.
- **La hausse des pensions du 1er janvier, servie à tort à qui part ce jour-là.** L'instruction que la direction de la sécurité
  sociale adresse chaque année aux caisses, dont le service des retraites de l'État et la CNRACL, ne vise que les pensions
  « liquidées avec entrée en jouissance antérieure » à ce jour. Le modèle la sert encore à la fonction publique, et la
  compte deux fois sur le minimum garanti et sur les pensions différées, qui la contiennent déjà : l'envoi suivant.
- **Le personnel de la caisse des mines** n'a ni la réversion de L. 38, ni la majoration pour enfants de L. 18, que son statut
  lui donne par renvoi : avec cinq enfants, 3 183 € par an au lieu de 6 365 €. Le modèle n'y sert aucune réversion.
- **La pension d'un retraité mort dans l'année**, hors de la fonction publique, est encore celle du 31 décembre : pour un décès
  de janvier à juin 2022, la réversion a déjà les 4 % de juillet. La plupart des fiches de réversion le déclarent, sans le
  chiffrer.
- L'agent radié le jour d'une revalorisation et payé plus tard la reçoit-il ? À lire sur le site de la CNRACL, fermé jusqu'au
  3 janvier.
- Le point monte de 21 % le 1er novembre 1961 et de 16 % le 1er décembre 1962 : lire les décrets n° 61-1101 et n° 62-1382, et
  dire si ces hausses ont relevé les pensions déjà prises.
- L'histoire du coût (`revalorisation_servie.py`) lit encore le point du 1er janvier avant 2004, 0,56 % d'écart en 2003.
