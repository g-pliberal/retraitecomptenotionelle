# Les années ajoutées aux agents de la SNCF et de la RATP entrés avant 2009 (action 193, 27 décembre 2026)

Suite de `2026-12-27-l-emploi-des-agents-de-la-sncf-et-de-la-ratp.md`. Qui conduit un train ou un métro a droit à plus
d'années qu'il n'en a fait. Le modèle, qui sait depuis hier l'emploi de l'agent, ne les lui comptait pas.

**La règle**, pour qui est entré à l'entreprise avant le 1er janvier 2009, dans quelque emploi que ce soit :

| Emploi | Ce qui s'ajoute | Texte |
|---|---|---|
| Conduite des trains (SNCF) | un trimestre par année de conduite, au-delà de la troisième | décret n° 2008-639, article 9, 1° |
| Tableau B (RATP) | un cinquième des années qu'on y a faites | décret n° 2008-637, article 20, 1° |
| Ateliers, seconde partie du tableau A (RATP) | la moitié des années faites après 50 ans, puis 52 et 54, selon la génération | même article, 2° |

Vingt trimestres au plus en tout. Ils s'ajoutent aux services, sous le maximum de 75 %, et à la durée d'assurance, donc
à la décote ; la surcote ne les lit plus depuis 2017. À la SNCF, une maladie de plus de trois mois n'est pas bonifiée ; la
RATP ne le dit pas. Le temps partiel compte à sa quotité.

Pension de l'entreprise en euros par an, au salaire moyen, à qui est né en janvier :

| Carrière | Départ | Avant | Après |
|---|---|---|---|
| Conduite ou tableau B, né en 1970, depuis janvier 1995 | janvier 2026, à 56 ans | 25 732 € | 29 882 € |
| Conduite ou tableau B, né en 1972, depuis janvier 1995 | janvier 2026, à 54 ans | 21 962 € | 25 504 € |
| Conduite de 1995 à 2010, puis un autre emploi, né en 1970 | janvier 2032, à 62 ans | 36 451 € | 39 407 € |
| Ateliers de la RATP, né en 1965, depuis janvier 1990 | janvier 2026, à 61 ans | 30 540 € | 34 782 € |
| Conduite de 1990 à 2005, puis le privé, né en 1965 (toutes pensions) | janvier 2029, à 64 ans | 27 654 € | 32 189 € |
| Conduite depuis janvier 2010, né en 1980 | janvier 2040, à 60 ans | 34 735 € | 34 735 € |

**Le minimum de pension de la SNCF** demande vingt-cinq à vingt-sept ans « de services valables pour la retraite ». Il
compte désormais ces années : la caisse écrit « y compris bonifications de traction ». Le conducteur né en 1967, entré
en 2001 à 30 % du salaire moyen et parti en février 2023, a 15 867 € par an, et non 5 304.

**Une erreur plus ancienne, trouvée à la relecture.** Ce minimum ne comptait que les mois travaillés, quand l'article 7
prend toute « la durée de l'affiliation » : congés de maladie, de maternité et d'accident, service national, congé
parental dans sa limite. L'agent né en 1955, entré en 1985 à 30 % du salaire moyen, malade en 2000 et parti en février
2010, a 13 653 € par an, et non 4 996.

**L'agent du tableau A** est supposé aux ateliers : sa première partie, 464 agents contre 3 877 en 2022, n'a rien. La page
de résultat le lui dit, quand cela change sa pension.

**Avant juillet 2008**, le modèle sert les mêmes années à tous. Le Conseil d'orientation des retraites les décrivait déjà
en juillet 2006 (document 690, p. 33), et les décrets du 15 janvier 2008 n'y ajoutent que la condition d'être entré avant 2009.
L'ancien règlement de la RATP est dans les statuts que sa caisse publie. Son site refuse la lecture directe ; un moteur de
recherche en montre les articles 29 et 30 : les mêmes bonifications, mais un total arrondi au semestre, et non au trimestre.

**Les documents.** Les bonifications de l'inventaire ne sont plus « absentes », et se chiffrent par retrait. La liste des
changements de règle (`frontiere_contributive.yaml`) datait de 2025 l'emploi équivalent de la RATP, qui est de décembre 2024,
et étendait à la conduite les quinze ans de services de 2017, qui ne touchent que les bénéfices de campagne. Trois
changements y manquaient : l'âge des ateliers, relevé en 2011 et en 2025, et le congé de mobilité, compté à la RATP depuis
décembre 2021. Trois sections de son document sont désormais tenues par leur test (`zones.yaml`), et ne sont plus gelées :
onze de leurs paragraphes sont récrits, et la référence de la conservation refaite pour ce seul document.

**Les vérifications.** Un second Opus a relu deux fois les règles contre les textes. Sur 3 256 carrières tirées au hasard,
comparées avant et après, aucune ne baisse ; les 979 sans la SNCF ni la RATP et les 202 des seuls emplois sédentaires de la
RATP ne bougent pas, ni les 274 de la SNCF sans conduite, que seul son minimum peut toucher. Les années ajoutées, refaites par
un calcul à part, sont les mêmes. Les attendus des tests sont posés à la main (`tests/test_bonifications_sncf_ratp.py`,
`tests/test_minimum_pension_sncf.py`) ; vingt-deux autres tests, qui comptaient un conducteur sans ses années ajoutées, les
comptent, ou prennent un agent sédentaire.

Le code est dans `moteur/js/droit/sncf_ratp.js` (`anneesBonifiees`, `anneesValables`) et `compter.js` ; les règles, dans
les fiches `bonification_conduite_sncf`, `bonification_emplois_actifs_ratp` et `minimum_pension_sncf`.

**Reste** :

- les services d'avant dix-huit ans, que la SNCF ne compte pas à qui y est entré avant juillet 2008 (article 37) : le
  modèle les compte ;
- à la RATP, le minimum de pension (article 27), et l'arrondi au semestre des pensions d'avant juillet 2008 ;
- la pension de réforme, à tout âge et sans décote, et l'agent handicapé.
