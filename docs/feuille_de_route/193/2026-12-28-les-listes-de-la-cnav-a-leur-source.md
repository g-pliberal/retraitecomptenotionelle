# Les listes de la Cnav, lues à leur source : l'Assemblée nationale paie encore trois régimes fermés, dont deux inconnus de nous (28 décembre 2026)

Le 26 décembre, les trois listes de régimes que la Cnav publie n'avaient été lues que par les
extraits d'un moteur de recherche. Son site a rouvert. Elles ont été relues à leur source, et
recopiées ligne à ligne dans `_listes_officielles.yaml`, où le test des listes officielles les
confronte désormais à nos fiches : trente-sept lignes de régimes de base, vingt-quatre de régimes
spéciaux, vingt-deux de régimes supprimés.

**Aucun régime en cours ne manquait.** Mais une ligne n'avait pas de réponse chez nous : le « Régime
des fonctionnaires de l'Assemblée nationale, de l'Union française et du Conseil de la
République ». Les comptes de l'Assemblée nationale disent ce qu'il en reste, et davantage.

**Ce qui était faux ou inconnu chez nous.**

| | Le dépôt disait | Les textes et les comptes disent |
|---|---|---|
| Conseillers de l'Assemblée de l'Union française | la loi du 27 juin 1962 organise leur caisse ; « source cherchée » pour leur nombre | elle la supprime (n° 62-698, article 3), et la caisse des députés sert leurs pensions ; 17 personnes et 247 506 € en 2025 |
| Personnel de cette assemblée | rien | l'Assemblée nationale le paie encore : 13 personnes et 190 397 € en 2025, contre 49 personnes en 2018 (décrets n° 59-616 et n° 74-474) |
| Délégués de l'Assemblée algérienne | rien | elle paie aussi leurs ayants droit : 2 personnes et 53 792 € en 2025 |
| Personnel de l'Assemblée nationale | retenue non lue depuis 2015 | 10,85 % depuis le 1er janvier 2020, et le double versé par l'Assemblée |
| Députés, sénateurs | la base légale de leurs caisses n'était pas citée | elles « sont maintenues » (ordonnance n° 58-1210, article 5, `LEGIARTI000006275772`) |
| Port du Havre | « source cherchée » pour le nombre de pensionnés | 19 personnes fin 2025, 27 un an plus tôt (comptes du port, page 27) |
| Port de Marseille | rien depuis 2016 | 623 000 € de provision fin 2025, moitié moins qu'en 2021 ; le nombre de personnes n'est pas publié |
| Régimes spéciaux supprimés | vingt, d'après les extraits | vingt-deux : les maîtres auxiliaires de l'État (11 février 1954) et l'Office scientifique et technique des pêches maritimes (1er avril 1953) avaient échappé |

Deux fiches sont donc nées, `personnel_union_francaise` et `assemblee_algerienne`, fermées toutes
deux ; `docs/definitions.md` le veut : un régime qui verse encore des retraites entre aussitôt.
L'Assemblée nationale devient l'organisme qui gère les trois, à la place d'une caisse que la loi
de 1962 a supprimée. Une quatrième liste officielle les garde : les neuf lignes d'engagements de
ses états financiers de 2025 (note 15), 3 248,39 millions d'euros, dont 2,87 pour ces trois régimes.

**Les huit décrets que la Cnav publie** disent la même chose des régimes supprimés entre 1948 et
1954 : les agents et les retraités sont rétablis au régime général comme s'ils y avaient cotisé
depuis juillet 1930, et un capital est versé à la Caisse nationale de sécurité sociale. Rien n'en
reste à payer, et aucun des vingt-deux n'a besoin d'une fiche de plus.

**Le « nom sans texte » du 26 décembre est clos.** Quatre circulaires (n° 2005/4, 2007/8, 2008/65 et
2013/32) rangent les organismes de sécurité sociale d'Alsace-Moselle parmi les régimes en voie
d'extinction, dans une annexe « à titre indicatif ». Les listes de la Cnav ne les ont pas, et
aucun texte ne les nomme.

**Les liens morts.** L'ancienne adresse des textes de la Cnav, www.legislation.cnav.fr, n'existe
plus. Les sept liens de `docs/regimes.md` qui y menaient vont maintenant au site neuf ; chacun a
été ouvert dans un navigateur.

**Ce qui bouge dans le simulateur** : rien. La page des régimes gagne deux fiches, et trois
nombres de pensionnés de plus.

**Reste.**

- Le texte qui charge l'Assemblée nationale des pensions des délégués algériens : cherché au
  Journal officiel, dans LEGI, au Sénat et dans les archives de l'Assemblée, sans être trouvé. Le
  budget de l'Algérie les payait encore en 1962.
- Le texte de quatre décrets ou lois dont l'index n'a que la notice : n° 59-616 et n° 74-474 (le
  personnel de l'Union française), n° 62-698 au Journal officiel (lu au Sénat, tel qu'adopté), et
  n° 56-379, qui dissout l'Assemblée algérienne. Leurs numéros du Journal officiel sont dans
  `recherches.yaml`, au dossier des sources.
- Combien de personnes le port de Marseille paie encore.

Sources : legislation.lassuranceretraite.fr, lu le 28 décembre 2026 ; rapports du collège des
Questeurs sur les comptes de 2019 à 2025 et états financiers de 2025 ; comptes de 2025 des ports
de Marseille et du Havre (impots.gouv.fr) ; Sénat, rapports n° 59 et n° 227 (1961-1962). Tests :
`tests/test_listes_officielles.py`, `tests/test_page_caisses.py`.
