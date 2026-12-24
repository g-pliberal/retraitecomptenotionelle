# L'estimation donne les âges de chaque régime (action 193, 24 décembre 2026)

Suite de `2026-12-24-la-duree-du-cumul-integral.md`, qui demandait au propriétaire quel âge
du taux plein proposer à une carrière mixte. Sa réponse : « il faut trouver dans les
textes ». Ils le disent. L'estimation officielle donne « le montant total et le montant de
chacune des pensions » à l'âge légal, à l'âge où chacune est, « selon les régimes, au taux
plein ou sans coefficient d'abattement », puis à soixante-sept ans ; pour un régime
spécial, à son âge d'ouverture, à son taux plein et à sa limite d'âge (D. 161-2-1-7 du code
de la sécurité sociale). Quand un texte ne veut qu'une date, c'est celle où « l'ensemble
des pensions » est au taux plein (décret n° 98-1024, article 3).

« Comme votre estimation officielle » donnait à toute la carrière les âges du régime le
plus précoce. Le bloc donne ceux de chacun, et le nomme (`agesDeLEstimation`,
`moteur/js/pilote.js`). Le taux plein est le premier mois où la pension du régime,
liquidée, est entière. Agent de conduite de la SNCF né en mai 1975, entré en juin 1997,
libéral depuis juin 2010, en euros de 2026 par mois :

| Départ | Régime | Total |
|---|---|---|
| 52 ans et 9 mois | SNCF, avec décote | 1 415 € |
| 57 ans | SNCF, taux plein | 1 860 € |
| 64 ans | libéraux, avec décote | 2 555 € |
| 65 ans et 1 mois | libéraux, taux plein | 2 795 € |
| 67 ans | libéraux, taux plein automatique | 3 122 € |

L'estimation s'arrêtait à la deuxième ligne. Sur 928 carrières, dont 756 de deux régimes,
562 changent d'âges d'un trimestre ou plus. Au taux plein qu'elle annonçait, une pension
n'était pas ouverte dans 261 carrières, et restait minorée dans 72 autres ; 120 n'avaient
aucun âge, et les ont. Un calcul à part le vérifie : à chaque taux plein annoncé, la
pension est entière ; un mois plus tôt, elle est minorée ou pas ouverte. Un départ à l'âge
d'un premier régime ignore les métiers pris après lui (`Saisie.partantA`) : ils cachaient
tout le bloc.

Trois erreurs trouvées en chemin :

- une année sans activité comptait comme un service dans sept régimes spéciaux
  (`compter.js` ; règlement de la SNCF, article 7, I). Agent né en 1975, entré en 1995,
  sans activité de 2010 à 2030, parti en 2039 : 92 trimestres sur 170, et non 170,
  49 054 → 26 547 € par an ;
- les droits acquis du marin de moins de cinquante-cinq ans, dans les scénarios en comptes
  notionnels, s'arrêtaient à vingt-cinq annuités (`liquider.js`, fiche
  `marins_ouverture_cinquante_ans`) : 100/150 au lieu de 136/150 à cinquante-quatre ans ;
- la limite d'âge d'un militaire datait aussi sa pension de territorial, et inversement
  (`limite_age.js` ; L. 77 du code des pensions). Né en 1980, territorial puis militaire :
  6 915 → 7 578 € par an de la CNRACL à soixante-sept ans.

**Reste.** L'âge atteint l'année de l'estimation, que D. 161-2-1-7 veut aussi, et les
départs avant quarante ans, que la saisie refuse. L'âge propre des complémentaires
libérales. Le « pourcentage maximum » des régimes sans décote. Les maîtres du privé, « avec
décote » à l'âge où leur avantage temporaire est servi. L'indemnisation du chômage, arrêtée
aux âges du régime le plus précoce (`finIndemnisation`), quand L. 5421-4 du code du travail
nomme ceux du régime général. La durée requise de l'ancien militaire devenu libéral, 167 au
résultat principal et 172 à la CNAVPL.
