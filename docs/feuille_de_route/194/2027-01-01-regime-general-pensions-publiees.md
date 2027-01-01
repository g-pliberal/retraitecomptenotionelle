# Action 194 : le régime général, comparé aux pensions qu'on publie

Le 1er janvier 2027, premier régime de la liste
(`2027-01-01-ce-que-prouvent-les-tests.md`). Vingt pensions publiées, avec la
carrière qui va avec : **19 retrouvées, 0 corrigée, 0 inexpliquée, et 1 où c'est
la page officielle qui se trompe**. Le tableau de bord n'avait que 2 pensions du
régime général en euros, au minimum contributif ; il en a 14, et 21 en part du
salaire.

**Ce que les sources publient, et ce que le modèle rend.**

| Source | Carrière | Publié | Modèle |
|---|---|---|---|
| estimation indicative globale de 2013, document du COR | salarié et fonctionnaire, départ de 2015 à 2020 | 1 799 à 4 128 € par an | 1 771 à 4 182 €, soit de − 1,6 à + 1,3 % |
| Direction de la sécurité sociale, janvier 2023 | complète, au Smic | 781 € par mois | 779,41 € |
| la même, minimum contributif majoré | 80 % du Smic, Smic, chômage, commerçant | 748, 847, 808 et 847 € | à l'euro près |
| service-public.gouv.fr, fiche F21552 | 135 trimestres cotisés sur 170 | 909,17 € par mois | 909,18 € |

L'écart de l'estimation de 2013 n'est pas à nous : elle suppose une
revalorisation en 2014, qui a été nulle. Refaite avec 1,7 % cette année-là, elle
tombe à moins de 0,1 % du modèle aux six dates.

**La page fausse.** La fiche F21552, lue le 1er janvier 2027, donne 42,5 % à qui
part à 65 ans avec 158 trimestres sur 170, comme si les 12 trimestres manquants
comptaient tous. L'article R. 351-27 retient le plus petit des deux nombres, ici
les 8 qui séparent de 67 ans, et la fiche F19666 du même site le dit aussi : le
taux est de 45 %. Le modèle et le témoin gardent 45 %.

**Un champ neuf**, `a_pres`, dit la précision d'un montant que sa source estime
ou arrondit, de 3 % au plus, avec sa raison. Trois versions de règles qui
n'avaient aucun exemple en ont un : la décote du début de 2026, la proratisation
de 2004 à 2025, le minimum écrêté de 2012 à 2023.

**En moyenne** (`scripts/controle_ancetre.py`), la carrière complète du régime
général touche 1 987 € par mois chez nous et 2 020 € selon la DREES : 2 % de moins.

**Une convention à connaître.** Notre Smic annuel compte 35 heures dès 2000. Un
salarié resté à sa paie de 39 heures, garantie jusqu'en 2005, aurait une pension
de base de 1,4 % plus haute, sans effet depuis que le minimum la dépasse (2023).

**Ce qui ne se compare pas** : le minimum à 67 ans de la fiche F21552, servi en
2031 à un montant qu'on ne connaît pas ; les cas types 6 et 7 de la Direction de
la sécurité sociale, l'un de 2029, l'autre sans le salaire ni le statut ; les
exemples du dossier de presse de janvier 2023, dont la loi a changé.

**Pour l'Agirc-Arrco, commencer par là.** La même carrière complète au Smic y
reçoit 337 € par mois en 2023, avant la réforme, selon la Direction de la sécurité
sociale (cas type 8) ; le modèle rend 295 €, 12 % de moins. La cause est vérifiée :
le simulateur prête à chacun le taux minimal de l'accord, 4 % sur la tranche 1
jusqu'en 1995, quand les entreprises cotisaient à 5,42 % en moyenne. Aux taux
moyens, ceux de la page Coût (`Parametres.conventions_cor`), il rend 343 €, à 2 %
près du montant publié. Le choix attend le propriétaire au registre des modèles
(chantier 138.13, « à trancher ») ; ce chiffre extérieur penche pour le taux
moyen, tant que l'assuré n'a pas donné ses points. Il touche toutes les pensions
des salariés du privé, et davantage les cadres : 8 % contre 13,9 % sur la tranche B.

L'estimation de 2013 donne aussi, aux mêmes six dates, la pension de l'État,
l'Arrco, l'Agirc, et les capitaux de l'Ircantec et du RAFP.
