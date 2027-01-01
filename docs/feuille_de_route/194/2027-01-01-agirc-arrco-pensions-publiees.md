# Action 194 : l'Agirc-Arrco, comparée aux pensions qu'on publie

Le 1er janvier 2027, deuxième régime de la liste. Trente et une pensions
publiées avec leur carrière : **24 retrouvées à 1,5 % près, 6 écarts dont la
cause est connue, 1 qu'on ne peut pas départager, aucun inexpliqué**. **Deux
erreurs étaient à nous**, corrigées toutes les deux. Le tableau de bord n'avait
aucune pension de l'Agirc-Arrco en euros.

**La première erreur : le taux de l'entreprise.** Jusqu'en 2018, l'accord ne
fixait qu'un minimum, et chaque entreprise pouvait cotiser au-dessus (guide
réglementaire, titre V) : 5,42 % en moyenne sous le plafond quand le minimum
était de 4 %, 13,9 % au-dessus, à l'Agirc, quand il était de 8 %. Le simulateur
prêtait le minimum à tous. Il prend désormais la moyenne que publie la DREES,
comme la Direction de la sécurité sociale et le COR pour leurs cas types. Depuis
2019 le taux est unique, et rien ne change. Fiche
`taux_des_entreprises_agirc_arrco`.

**Le chômage se coupe en deux.** Ses points suivent l'entreprise, dans une limite
(annexe A, article 23) ; mais l'Unédic ne paie que le taux obligatoire (protocole
du 2 janvier 1990, article 3). Les points montent, le compte notionnel ne bouge
pas.

**La seconde : les années d'avant 21 ans.** L'Arrco n'affiliait qu'à 21 ans
jusqu'à la fin de 1973, et le modèle ne donnait rien pour ces années. La caisse
les valide pourtant, aux trois quarts, dès 16 ans, au titre des services passés
(circulaires Arrco n° 97-50 et 98-15). Fiche `services_passes_unirs`. Le compte
notionnel n'en porte rien : rien n'a été versé.

**Ce que les sources publient, et ce que le modèle rend, par mois.**

| Source | Carrière | Publié | Avant | Après |
|---|---|---|---|---|
| DSS, janvier 2023 | complète, au Smic | 337 € | 295 € | 340 € |
| DSS, septembre 2012 | né en 1948, 20 à 60 ans, au plafond, Arrco | 549 € | — | 542 € |
| la même | deux plafonds, Agirc | 1 345 € | 962 € | 1 340 € |
| la même | 15 à 60 ans, un demi-plafond, Arrco | 306 € | — | 290 € |
| la même | cadre, de 0,8 à 1,2 plafond, Agirc | 37 € | — | 87 € |

**Les six écarts connus** viennent de la maquette du ministère, non de la caisse.
Quatre (3a, 3d, 4a, 4d), de 2,3 à 5,4 % plus bas chez nous à l'Arrco : elle
compte entières les années d'avant 21 ans, quand la circulaire dit 75 %. Deux
(2e, 2f), plus hauts à l'Agirc : elle laisse de côté la garantie minimale de
points ; sans elle, nos 87 € en font 37,5. La carte de justesse range pourtant
les deux règles parmi les fausses : tout écart à un chiffre publié l'y met, même
quand le texte nous donne raison. Ne pas les « corriger » pour rejoindre la
maquette.

**Les carrières montantes.** La source ne dit pas comment leur salaire monte,
mais elle en publie quatre chiffres : le dernier salaire et trois moyennes. Une
montée régulière les retrouve à l'euro près pour trois cas ; pour les neuf autres,
le salaire de chaque année en est déduit, et aucune pension publiée n'entre dans
ce calcul. Le cas 2l est le seul qui éprouve la tranche 2 de l'Arrco : 661 €
contre 671.

**Deux modèles le confirment.** Nos points de salarié du privé sont maintenant,
jusqu'en 2018, ceux de Destinie 2 (Insee) à 0,15 % près et ceux de TRAJECTOiRE
(DREES) à 0,1 % près. Il en manquait de 10 à 30 %, et les tests le déclaraient
en écart admis, au lieu d'y voir une erreur.

**L'effet.** Le non-cadre né en 1950, au salaire moyen de 16 à 62 ans, a 22 447 €
par an au lieu de 20 560 : 1 316 € pour le taux, 571 € pour les années d'avant
21 ans. Le taux ne déplace aucune dépense projetée : la projection avait déjà le
sien. Les années d'avant 21 ans y ajoutent 0,1 % au plus.

**Un choix réservé au propriétaire.** Le registre des modèles lui laissait
décider du taux à montrer (chantier 138.13). Il a demandé de continuer par
l'Agirc-Arrco après avoir lu la cause de l'écart : la correction est faite, et
se défait en retirant `taux_propres` des cinq statuts du privé de
`legislation/affiliations.yaml`. La page dit au visiteur que le taux est une
moyenne, et que ses vrais points sont sur son relevé de carrière.

**La seconde lecture** (Opus 5.6, en deux fois) a refait à la main deux années de
points, recompté les six carrières de la réversion, et mis en doute le compte du
chômage au taux de l'entreprise, que cette étape introduisait : le protocole de
1990 lui donne raison. Corrigé avant l'envoi, avec l'entreprise créée depuis 1981
ou 1997, qui restait au minimum pour les années d'avant sa création. Elle a aussi
demandé pourquoi deux cadres montants manquaient : ils sont retrouvés à 0,3 %.

**Ce qui reste hors de portée.** Le taux de chaque entreprise ; les taux de
l'Arrco d'avant 1994, que la DREES tient constants ; une seule pension publiée
avec du chômage (DSS 2023, cas 9 : 290 €, sans les dates du chômage ; le modèle
rend 2,7 % de moins). De la maquette de 2012 ne sont pas rejoués un huitième de
plafond, huit et douze plafonds, ni les départs de 2013, aux valeurs supposées.

**La suite** : l'Ircantec, puis la fonction publique
(`2027-01-01-ce-que-prouvent-les-tests.md`), au rythme du propriétaire.
