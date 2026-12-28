# Les années sans vol des navigants, et leurs carrières de plus de vingt-cinq ans (action 193, 28 décembre 2026)

Suite de `2026-12-28-les-allocations-chomage-et-les-annees-d-armee.md`, dont elle ferme le premier reste, le navigant sans emploi.
Elle ferme aussi la question que `191/2026-12-04-crpn-la-limite-des-annuites.md` laissait au propriétaire.

## Les années sans vol

**Ce qui était faux.** Le modèle comptait à la caisse des navigants (CRPN) toute année sans vol que le régime général valide,
comme une annuité entière au salaire moyen de la carrière. La caisse sépare deux durées (code de l'aviation civile, R. 426-13 et
R. 426-14 ; code des transports, R. 6527-28 à R. 6527-30) :

- **les services valables** ouvrent le droit et font la décote. Le congé de maternité y entre sans cotisation, depuis juillet
  1995, et le service militaire à qui a vingt ans de services ;
- **les annuités validées à titre onéreux** font le montant : les mois de maladie que l'employeur, puis la prévoyance, paient,
  et, depuis 1997, le chômage que l'Unédic indemnise, chacun sur le salaire que ce versement représente. L'Unédic cotise sur
  60 % du salaire, aux taux de l'Arrco et de l'Agirc (conventions du 24 mai 2006, du 4 décembre 2009 et du 14 octobre 2022).

Le chômage sans allocation et l'invalidité ne comptent plus : la caisse ne les prend qu'à qui les rachète. La bonification pour
trois enfants, la majoration temporaire et le minimum par annuité suivent les seules annuités cotisées, comme la caisse les
compte.

## Les vingt-cinq meilleures années, et les deux tranches

**Ce qui était faux.** Le modèle prenait la moyenne de toute la carrière, et coupait en deux tranches le salaire de chaque
année. Le texte coupe la moyenne, au plafond de l'année du départ (R. 6527-43 et R. 6527-44). Au-delà de vingt-cinq annuités, il
compte les vingt-cinq meilleures en entier et les autres à une part, TV (R. 426-5, d ; R. 6527-39 à R. 6527-41) :

- **0,4 jusqu'en juin 1995** (question écrite n° 39733 à l'Assemblée nationale, et sa réponse du 8 juillet 1996) ;
- **depuis juillet 1995**, 0,4 plus une part qui croît avec l'âge au-delà de cinquante ans et avec les annuités au-delà de
  vingt-cinq. LEGI ne reproduit aucune des deux formules ; elles sont lues aux fac-similés du Journal officiel du 1er juillet
  1995 (pages 9869 et 9870) et du 13 novembre 2011 (texte 7).

**La question du 4 décembre** opposait la limite « a » du texte à la notice de la caisse. Elles disent la même chose : « a »
divise le salaire moyen et multiplie les annuités, et s'y simplifie. Le plancher de trente annuités que le modèle s'était donné
est retiré.

| Carrière | Avant | Après |
|---|---|---|
| Née en janvier 1972, navigante à deux fois le salaire moyen depuis janvier 1998, partie en janvier 2027 | 41 696 € par an | 39 959 € |
| La même, en congé de maternité en 2005 | 41 813 € | 39 045 € |
| La même, malade en 2005 | 41 813 € | 38 562 € |
| La même, au chômage indemnisé en 2005 | 41 813 € | 39 418 € |
| La même, au chômage sans allocation en 2005 | 41 813 € | 36 990 € |
| Née en janvier 1974, navigante depuis janvier 2005, en congé de maternité en 2010, partie en janvier 2025 | départ refusé | 14 749 € |
| Né en janvier 1958, navigant à deux fois le salaire moyen depuis janvier 1978, parti en janvier 2010 | 23 918 € | 28 562 € |
| Né en janvier 1970, navigant à cinq fois le salaire moyen depuis janvier 2000, parti en janvier 2025 | 84 393 € | 74 414 € |

Ce sont les pensions de la seule caisse des navigants.

**Le compte notionnel** porte, pour les mêmes années, ce que l'Unédic et l'employeur ont versé à la caisse.

**Les vérifications.** Un second Opus a relu le code et les textes deux fois, et refait les formules à part, salaire par salaire,
sur près de sept mille six cents carrières : aucun écart de plus de deux centimes. Les fautes qu'il a trouvées sont corrigées,
chacune avec son test écrit d'abord (`tests/js/crpn-annees-sans-vol.test.js`, `tests/js/crpn-tranches-du-salaire.test.js`,
`tests/js/crpn-vingt-cinq-meilleures.test.js`). Aucun autre régime ne bouge.

Les règles sont dans les fiches `crpn_annees_sans_vol` et `crpn_pension_des_navigants` ; le code, dans `navigants.js`.

**Reste**, pour les navigants, ce que la caisse seule sait :

- la valeur de sa réserve, chaque année de 1995 à 2011, dont dépendent les annuités du taux plein, le taux appelé et le
  coefficient de qui part avant elles. La formule de ce coefficient est lue (Journal officiel du 1er juillet 1995, page 9872) ;
- son indice de revalorisation des salaires, dont seule la valeur de 2026 est publiée, et la limite de ses tranches avant 2005 ;
- la formule de 1984 elle-même (décret n° 84-469), au Journal officiel de juin 1984.

Et, pour les militaires, ce que la note précédente laisse.
