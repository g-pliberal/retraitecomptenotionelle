# Chaque régime s'ouvre par son propre droit (action 193, 24 décembre 2026)

Trouvé en faisant relire `2026-12-24-les-ages-de-chaque-regime.md`. Dans une carrière mixte,
ce qui ouvrait le plus précoce des régimes tenait lieu de motif à tous les autres ; la
limite d'âge d'un agent public ne lui ouvrait rien ; et ses services se comptaient par
années entières. En euros de 2026 par mois :

| Ce qui manquait | Exemple | Avant | Après |
|---|---|---|---|
| le taux plein et la majoration du handicap | ex-cheminot handicapé né en 1980, au privé depuis ses 35 ans, parti à 55 ans | 1 516 € | 2 237 € |
| le coefficient de la longue carrière | ex-cheminot né en 1966, agent général, parti à 62 ans et 3 mois : la CAVAMAC | 849 € | 947 € |
| la pension à la limite d'âge | aide-soignant embauché à 50 ans, né en 1981, parti à 62 ans : la CNRACL | 779 €, à 64 ans | 935 €, à 62 ans |
| les services comptés au mois | militaire de 20 à 37 ans, né en mai 1980, puis salarié, parti à 67 ans | 2 688 € | 3 081 € |
| les mêmes, à l'hôpital | aide-soignant de 31 à 48 ans, né en mai 1970, puis salarié, parti à 67 ans | 2 085 € | 2 449 € |
| la pension unique de l'État | militaire à 20 ans, né en 1980, fonctionnaire à 38, parti à 67 ans | 4 009 € | 4 610 € |

- **Le motif de chaque régime** : quand un régime ouvre à son âge, `ouvrir` redemande le
  motif des autres (`motifsDesRegimesDevances`), et la liquidation lit celui du régime
  (`Ouverture.motifDe`). Le fonctionnaire parti à son âge, lui, n'a pas la majoration du
  handicap, réservée à qui part par le 5° de L. 24.
- **La limite d'âge** ouvre la pension de l'État, de la CNRACL et du FSPOEIE, sans les
  dix-sept ans de services actifs (L. 24, I, 6°, du code des pensions ; décrets
  n° 2003-1306, article 25, et n° 2004-1056, article 21). Où et quand elle annule la
  décote : fiche `pension_a_la_limite_d_age` (`limite_age.ouvertureALaLimite`). Elle donne
  aussi au policier et au surveillant leur bonification du cinquième, quelle que soit la
  durée de leurs services (loi n° 57-444, article 1er, et loi n° 96-452, article 24) :
  né en 1985, entré à 33 ans, radié à 57, dix-neuf trimestres au lieu d'aucun. Un contrat
  pris ensuite, ou tenu en même temps, n'y change rien, et a sa propre limite
  (`limite_age.radiations`). Le contractuel qui l'atteint et garde ou prend un autre
  métier reçoit ses pensions quand il cesse le dernier, et non dès la fin du contrat
  (`travailleEncore` ; R. 351-37 du code de la sécurité sociale) : né en 1960, cadre et,
  en même temps, contractuel depuis ses 60 ans, parti à 72 ans, 3 312 → 3 752 € par mois.
  La date plus tardive qu'il demande est suivie elle aussi.
- **Les services se comptent au mois** à l'entrée et à la sortie de chaque métier
  (`Carriere.tranchesDeService`) ; l'année d'un changement allait entière au métier qui en
  occupe le plus. Dix-sept ans tout juste suffisent : le militaire du tableau est servi dès
  37 ans, et non à 54 ; l'aide-soignant dès 58 ans, et non à 64.
- **Le militaire devenu fonctionnaire de l'État** n'a qu'une pension, acquise « au titre
  dudit emploi » (L. 77) : elle s'ouvre, se décote et se surcote comme celle d'un civil
  (`ouvrir.pensionneAuTitreCivil`). Celui du tableau part dès 63 ans et 1 mois. Un emploi
  civil de quelques mois, dont aucune année ne lui revient, lui laisse sa pension
  militaire ; et sa bonification du cinquième se compte avant celle du policier.
- **Sans droit à pension, pas de bonification** : le contrôleur aérien parti après treize
  ans de services est rétabli au régime général, qui comptait sa bonification
  (`coordonner.droitAPension`) : 21 745 → 20 333 € par an.
- **Deux pages en erreur** : l'ancien officier devenu policier, à trois enfants ; et le
  libéral parti avant 2023 dont la petite pension du régime général a été versée en une
  fois.

**La page Coût** bouge à peine : le solde du système actuel ne change pas, et le coût des
scénarios notionnels baisse d'un à deux centièmes de point de PIB en 2070. De sa grille,
seul le policier change. Né depuis 1977, il entre dans la police après trente ans et part à
cinquante-sept, sa limite d'âge. Sa pension, différée jusque-là à soixante-quatre ans,
commence à ce départ, et le total est de 41 à 46 % plus haut. La pension moyenne de l'État
s'écarte ainsi de celle du COR de 7,5 % en 2070, au lieu de 4,9 % (les cliquets de
`tests/test_cout.py`). La grille date aussi ses départs sur la carrière que la limite d'âge
arrête (`pilote.ageDeDepart`).

**Reste.** Le policier et le surveillant pénitentiaire partis avant leur limite avec
dix-sept à vingt-sept ans de services attendent l'âge légal au modèle : L. 24, I, 1° les
compte comme services actifs, et leur ouvre 59 ans. De même, les services actifs de deux
emplois ne s'additionnent pas (`derogationActive`). Le handicap des régimes que la fiche
ne nomme pas (L. 732-18-2 du code rural, L. 643-3, III, et L. 653-2 du code de la sécurité
sociale). La pension de l'État ne se scinde pas : l'ancien militaire qui garde la sienne
en a deux ; et celui qui n'en a pas perd au modèle, après quelques mois d'emploi civil, le
droit que L. 4 lui ouvre au bout de deux ans. Avant septembre 2023, L. 14 comptait la
décote jusqu'à la limite du « grade détenu », même quitté tôt ; le modèle n'y annule que
celle de l'agent resté jusqu'au bout. Le montant d'une pension et les règles des enfants
comptent encore l'année d'un changement entière. L'ex-invalide qui reprend un contrat
public attend sa limite d'âge pour la pension que L. 341-15 du code de la sécurité sociale
lui donne d'office à 62 ans.
